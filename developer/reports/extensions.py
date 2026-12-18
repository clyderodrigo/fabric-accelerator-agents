"""Report-level measures (definition/reportExtensions.json) for the generated reports. The semantic model is never changed.

Why report measures: number text (K/M/bn, price per tonne, percentages, pp), vs PY lines, status words and colours are computed in DAX
with FORMAT, so the visual shows exactly the text that was designed: no display-unit or scaling format strings on cards (those rendered
as '€0MM' in a live test), and nothing depends on a measure the model may not have.

Per KPI (names are prefixed 'G' so they never collide with model measures):
  GV <KPI>  value text            GL <KPI>  vs PY line text        GC <KPI>  vs PY colour (favourable / unfavourable / flat)
  GS <KPI>  status word (only when the model has none)             GK <KPI>  pill fill colour (blank status = transparent)
  GE <KPI>  top-rule colour (the status colour; grey when there is no status)    GT <KPI>  'Target ...' line
Constants: 'G Notes Label', 'G Edge Grey'.
"""
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import fmt as F  # noqa: E402

GOOD, BAD, FLAT = "#0E7A4B", "#B42318", "#5A5F73"
CLEAR, GREY = "#FFFFFF00", "#9AA5B1"


def q(s):
    """DAX string literal."""
    return '"' + str(s).replace('"', '""') + '"'


def cur(sym):
    return q(f'"{sym}"#,0.0') if sym else q("#,0.0")


def cur0(sym):
    return q(f'"{sym}"#,0') if sym else q("#,0")


def is_price(info):
    return info["uclass"] == "money" and "/" in (info["unit"] or "")


def text_expr(info, x):
    """DAX expression (a text) that formats number expression x by the rules: currency in M with one decimal (bn from 10,000M up), counts under 100K in full,
    price as €2,385/t, percent with one decimal, quantities K/M with one decimal."""
    c, unit = info["uclass"], (info["unit"] or "").strip()
    sym = F.currency_symbol(unit) if c == "money" else ""
    if c == "pct":
        return f'FORMAT({x}, "0.0%")'
    if c == "money" and is_price(info):
        per = unit.split("/", 1)[1]
        return f'FORMAT({x}, {cur0(sym)}) & "/{per}"'
    if c == "money":
        return (f'IF(ABS({x}) >= 1E10, FORMAT({x} / 1E9, {cur(sym)}) & "bn", IF(ABS({x}) >= 1E6, FORMAT({x} / 1E6, {cur(sym)}) & "M", '
                f'FORMAT({x}, {cur0(sym)})))')
    if c == "index":
        return f'FORMAT({x}, "0.000")'
    suffix = F.unit_suffix(info) if c in ("qty", "days", "hours") else ""
    if c in ("days", "hours"):
        return f'FORMAT({x}, "#,0.0")' + (f' & "{suffix}"' if suffix else "")
    sfx = f' & "{suffix}"' if suffix else ""
    return (f'IF(ABS({x}) >= 1E6, FORMAT({x} / 1E6, "#,0.0") & "M"{sfx}, IF(ABS({x}) >= 1E5, FORMAT({x} / 1E3, "#,0.0") & "K"{sfx}, '
            f'FORMAT({x}, "#,0"){sfx}))')


def label_formats(info):
    """(display units, precision, projection format) for chart data labels, matching text_expr. Display units are the live approach
    (1 = none, 1000 = K, 1000000 = M); the format string never contains ',,'."""
    c = info["uclass"]
    sym = F.currency_symbol(info["unit"]) if c == "money" else ""
    if c == "pct":
        return 1, 1, "0.0%"
    if c == "money" and is_price(info):
        return 1, 0, f'"{sym}"#,0' if sym else "#,0"
    if c == "money":
        return 1000000, 1, f'"{sym}"#,0.0' if sym else "#,0.0"
    if c == "qty":
        return 1000, 1, "#,0.0"
    if c in ("days", "hours"):
        return 1, 1, "#,0.0"
    if c == "index":
        return 1, 3, "0.000"
    return 1, 0, "#,0"


def table_formats(info):
    """(projection format, display units, precision, header suffix) for table columns: full values with thousands separators, except
    money, which is millions with one decimal and says so in the header. Same choice on every table."""
    c = info["uclass"]
    sym = F.currency_symbol(info["unit"]) if c == "money" else ""
    if c == "pct":
        return "0.0%", 1, 1, ""
    if c == "money" and is_price(info):
        return (f'"{sym}"#,0' if sym else "#,0"), 1, 0, ""
    if c == "money":
        return (f'"{sym}"#,0.0' if sym else "#,0.0"), 1000000, 1, f" ({sym}M)"
    if c in ("days", "hours"):
        return "#,0.0", 1, 1, ""
    if c == "index":
        return "0.000", 1, 3, ""
    return "#,0", 1, 0, ""


class Measures:
    def __init__(self, report, ctx):
        self.R, self.ctx = report, ctx
        self.cal = ctx.cal
        self.colours = ctx.cfg["statusColours"]
        self.band = ctx.cfg["statusRule"]["watchBand"]
        self.notes = report.ext_measure("G Notes Label", q("ⓘ Notes"))
        self.edge_grey = report.ext_measure("G Edge Grey", q(GREY))
        self.no_py = report.ext_measure("G No Prior Note", q("No prior-year comparison"))
        self.no_target = report.ext_measure("G No Target Note", q("No target"))
        self.names = {}

    def py_expr(self, info):
        """The prior-year value: the model's own PY measure (pyMeasure / '<KPI> PY'). A KPI may opt in to 'autoPY': true in the catalogue, which
        uses SAMEPERIODLASTYEAR on the calendar. Opt-in only: it is wrong for 'to date' measures with their own cut-off date (they compare with
        the whole prior year) and for snapshot measures (they ignore the date), so it is never applied by default."""
        if info["py"]:
            return f"[{info['py']}]"
        if info["raw"].get("autoPY") is True:
            c = self.cal
            return f"CALCULATE([{info['value']}], SAMEPERIODLASTYEAR('{c['table']}'[{c['date']}]))"
        return None

    def build(self, info):
        """Register this KPI's report measures; return {role: measure name} for the visuals (names for roles that exist)."""
        n, V = info["name"], info["value"]
        out = {}
        if not V:
            return out
        R = self.R
        out["value"] = R.ext_measure(f"GV {n}", f"VAR v = [{V}] RETURN IF(ISBLANK(v), {q('–')}, {text_expr(info, 'v')})", kpi=n, role="value")
        py = self.py_expr(info)
        lower = info["lower_better"]
        if py:
            if info["uclass"] == "pct":
                d, unit = "(v - p) * 100", " pp vs PY"
            else:
                d, unit = "DIVIDE(v - p, ABS(p)) * 100", "% vs PY"
            guard = "ISBLANK(v) || ISBLANK(p)" + ("" if info["uclass"] == "pct" else " || p = 0")
            out["label"] = R.ext_measure(
                f"GL {n}",
                f"VAR v = [{V}] VAR p = {py} VAR d = {d} RETURN IF({guard}, {q('No prior year')}, "
                f"IF(ROUND(d, 1) = 0, UNICHAR(9679) & {q(' no change vs PY')}, IF(d >= 0, UNICHAR(9650) & \" +\", UNICHAR(9660) & \" \" & UNICHAR(8722)) & FORMAT(ABS(d), \"0.0\") & {q(unit)}))",
                kpi=n, role="label")
            good, bad = ("v < p", "v > p") if lower else ("v > p", "v < p")
            out["delta_color"] = R.ext_measure(
                f"GC {n}",
                f"VAR v = [{V}] VAR p = {py} RETURN IF(ISBLANK(v) || ISBLANK(p), {q(FLAT)}, IF({good}, {q(GOOD)}, IF({bad}, {q(BAD)}, {q(FLAT)})))",
                kpi=n, role="delta_color")
        status = info["status"]
        if not status and info["target"]:
            T = info["target"]
            sign = f"([{T}] - [{V}])" if lower else f"([{V}] - [{T}])"
            status = R.ext_measure(
                f"GS {n}",
                f"VAR f = IF(ISBLANK([{V}]) || ISBLANK([{T}]) || [{T}] = 0, BLANK(), DIVIDE({sign}, ABS([{T}]))) "
                f"RETURN IF(ISBLANK(f), BLANK(), IF(f >= 0, \"On track\", IF(f >= -{self.band}, \"Watch\", \"Off track\")))",
                kpi=n, role="status")
        if status:
            c = self.colours
            out["status"] = status
            out["pill_color"] = R.ext_measure(
                f"GK {n}",
                f"SWITCH([{status}], \"On track\", {q(c['On track'])}, \"Watch\", {q(c['Watch'])}, \"Off track\", {q(c['Off track'])}, {q(CLEAR)})",
                kpi=n, role="pill_color")
            out["edge"] = R.ext_measure(
                f"GE {n}",
                f"SWITCH([{status}], \"On track\", {q(c['On track'])}, \"Watch\", {q(c['Watch'])}, \"Off track\", {q(c['Off track'])}, {q(GREY)})",
                kpi=n, role="edge")
        else:
            out["edge"] = self.edge_grey
        if info["target"]:
            T = info["target"]
            label = "Target ◆ " if info["assumed"] else "Target "
            out["target"] = R.ext_measure(f"GT {n}", f"VAR t = [{T}] RETURN IF(ISBLANK(t), \"\", {q(label)} & {text_expr(info, 't')})", kpi=n, role="target")
        self.names[n] = out
        return out
