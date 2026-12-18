"""Catalogue loading and KPI resolution (his catalogue.json format + optional fields).

Optional kpis[] fields (all backward compatible; a catalogue without them still works):
  targetMeasure, pyMeasure, statusMeasure, trendMeasure   names of existing model measures
  targetIsAssumed   true -> renders the diamond mark next to the target
  targetValue / targetExpression / pyExpression   used only by model_addons to emit missing measures
  displayScale ("", "K", "M", "B"), sampleValue   number formatting / fit check hints
Optional top-level fields for the AGENT (all optional; none changes a report):
  synonyms {term: KPI}, fieldRules [text], statusCodes [text], caveats [text], notAvailable [what the model does not hold],
  industryContext [text], narrowBy [words], excludeColumns ["Table[Column]" | "Column"], includeColumns ["Table[Column]"]
  dimensions[].agentColumn   the model column the agent uses when it differs from the one the reports bind to
Fallback when a field is absent: naming convention "<KPI> Target" / "<KPI> PY" / "<KPI> Status"
(only if that measure exists in the model, or will be emitted by model_addons). If neither exists the
card shows the value only with a muted note. Nothing here ever raises for a missing optional field.
"""
import json
import re
from pathlib import Path

STATUS_WORDS = ("On track", "Watch", "Off track")
CALENDAR_ATTRS = {"Year", "Quarter", "Month", "Week", "Date"}
INDUSTRY_SPEC = ("industry", "industry-process")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def measures_table(cat):
    """His rule (semantic-modeller 5b): one measures table named '<process> Measures'."""
    return cat.get("measuresTable") or f"{cat['process']} Measures"    # optional override for an existing model


def kpi_index(cat):
    return {k["name"]: k for k in cat.get("kpis", [])}


def stage_kpis(cat):
    """Ordered {stage: [kpi names]} using the questions of each stage (his display-folder rule: one folder per stage)."""
    out, seen = {}, set()
    for st in cat.get("stages", []):
        names = []
        for q in st.get("questions", []):
            for k in q.get("kpis", []):
                if k not in seen:
                    seen.add(k)
                    names.append(k)
        out[st["name"]] = names
    # KPIs defined but used by no question go to the last stage so nothing is dropped silently
    orphans = [k["name"] for k in cat.get("kpis", []) if k["name"] not in seen]
    if orphans and out:
        out[list(out)[-1]].extend(orphans)
    return out


def kpi_stage(cat):
    return {k: s for s, ks in stage_kpis(cat).items() for k in ks}


def tmdl_quote(name):
    return "'" + name.replace("'", "''") + "'"


def read_model_measures(src):
    """Set of measure names. src: None, a .json list (or {"measures": [...]}), a .tmdl file or a folder of .tmdl files."""
    if src is None:
        return None
    p = Path(src)
    if p.is_dir():
        files = list(p.rglob("*.tmdl"))
    elif p.suffix.lower() == ".json":
        d = json.loads(p.read_text(encoding="utf-8-sig"))
        return set(d["measures"] if isinstance(d, dict) else d)
    else:
        files = [p]
    names = set()
    for f in files:
        for m in re.finditer(r"^\s*measure\s+('((?:[^']|'')+)'|([^\s=]+))\s*=", f.read_text(encoding="utf-8-sig"), re.M):
            names.add((m.group(2) or m.group(3)).replace("''", "'"))
    return names


def unit_class(unit):
    u = (unit or "").strip().lower()
    if "%" in u or u in ("pct", "percent"):
        return "pct"
    if u in ("eur", "usd", "gbp", "€", "$", "£", "chf", "model currency", "currency") or u.startswith(("eur", "usd", "gbp", "€", "$")):
        return "money"
    if u in ("d", "day", "days"):
        return "days"
    if u in ("h", "hour", "hours", "hrs"):
        return "hours"
    if u in ("", "count", "#", "orders", "lines", "rate", "ratio"):
        return "count"
    return "qty"


def kpi_kind(k):
    """'share' (concentration / share-of-total: never broken down by the dimension it is computed over), 'rate' (other %), 'value'.
    Explicit catalogue field kpiType wins."""
    if k.get("kpiType") in ("share", "rate", "value", "contribution"):
        return k["kpiType"]
    if re.search(r"^contribution\b", k["name"], re.I):
        return "contribution"          # always 100% at total: shown only as a breakdown, never as a total card
    if re.search(r"\b(share|concentration)\b|^top\s*\d+", k["name"], re.I):
        return "share"
    return "rate" if unit_class(k.get("unit")) == "pct" else "value"


def badge_label(industry, override=None):
    """'Chemicals' -> 'Chemical' (singular, per the style standard); override via reportStyle.industryBadge."""
    if override:
        return override
    w = (industry or "").strip()
    return w[:-1] if w.endswith("s") and not w.endswith(("ss", "us", "ics")) else w


def resolve(cat, model_measures=None, addons=None):
    """Return {kpi name: info}. model_measures: set or None (None = trust explicit fields only).
    addons: set of measure names that model_addons will emit (treated as present)."""
    present = None if model_measures is None else (set(model_measures) | set(addons or ()))
    stages = kpi_stage(cat)
    out = {}
    for k in cat.get("kpis", []):
        n = k["name"]
        notes = []

        def pick(field, conv):
            if k.get(field):
                if present is not None and k[field] not in present:
                    notes.append(f"{field} '{k[field]}' is not in the model: not bound")
                    return None                      # never bind a measure the model does not have
                return k[field]
            if present is not None and conv in present:
                return conv
            return None

        vm = k.get("valueMeasure") or n          # optional: the model's own name for this KPI's value measure
        value_ok = present is None or vm in present
        if not value_ok:
            notes.append("value measure is not in the model: tile will show the name only")
        tgt = pick("targetMeasure", f"{n} Target")
        py = pick("pyMeasure", f"{n} PY")
        st = pick("statusMeasure", f"{n} Status")
        tr = pick("trendMeasure", f"{n} Trend") or (vm if value_ok else None)
        vs = pick("vsLabelMeasure", f"{n} vs PY Label")
        vd = pick("vsDirMeasure", f"{n} vs PY Dir")
        out[n] = {
            "name": n, "stage": stages.get(n), "unit": k.get("unit", ""), "uclass": unit_class(k.get("unit")),
            "lower_better": str(k.get("betterWhen", "Higher")).lower().startswith("lower"),
            "assumed": bool(k.get("targetIsAssumed")), "industry": k.get("specialisation") in INDUSTRY_SPEC,
            "value": vm if value_ok else None, "target": tgt, "py": py, "status": st, "trend": tr, "vs_label": vs, "vs_dir": vd, "kind": kpi_kind(k),
            "scale": k.get("displayScale"), "sample": k.get("sampleValue"), "definition": k.get("definition", ""),
            "notes": notes, "raw": k,
        }
    return out


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def bind_dimension(cat, dim, attr):
    """(table, column) the visuals bind to. Default = (dimension, attribute) as in his catalogue; a dimensions[] entry may add
    optional "table" / "column" when the model's names differ (the title / slicer header keeps the catalogue attribute)."""
    for d in cat.get("dimensions", []):
        if d.get("dimension") == dim and d.get("attribute") == attr:
            return d.get("table", dim), d.get("column", attr)
    return dim, attr


def agent_binding(cat, dim, attr):
    """(table, column) the AGENT uses for a catalogue attribute: like bind_dimension, but an optional dimensions[].agentColumn wins
    (e.g. reports bind the product group code, the agent answers with the product group label)."""
    for d in cat.get("dimensions", []):
        if d.get("dimension") == dim and d.get("attribute") == attr:
            return d.get("table", dim), d.get("agentColumn") or d.get("column", attr)
    return dim, attr


def is_calendar(cal_table, dim, attr):
    return dim == cal_table or dim == "Calendar" or (attr in CALENDAR_ATTRS and dim in ("Calendar", "Date"))


def has_target(info, present_known):
    """A KPI has a target when the model has (or the add-ons will emit) its target measure. Without a model list: when the catalogue gives one."""
    if info["target"]:
        return True
    r = info["raw"]
    return (not present_known) and any(r.get(f) not in (None, "") for f in ("targetMeasure", "targetValue", "targetExpression"))
