"""model_addons: emit TMDL for the Target / PY / Status / vs PY Label measures the report generators expect and the
model does not have yet. OUTPUT ONLY: it never edits a model. The semantic-modeller step 5b appends the snippet to
'<process> Measures' (same display folder = the KPI's catalogue stage).

Status rule (favourable variance v = (value - target)/|target| for Higher-is-better, (target - value)/|target| for Lower):
    v >= 0 -> "On track" ; v >= -2% -> "Watch" ; otherwise "Off track" ; BLANK when value or target is blank/zero.
Never invents data: a Target is emitted only from catalogue fields targetValue / targetExpression. A PY is emitted from
pyExpression, or (autoPY, opt-in per KPI: "autoPY": true; default off) as CALCULATE([KPI], SAMEPERIODLASTYEAR(Calendar[Date])) and listed in ASSUMPTIONS.md
because TD (cut-off) KPIs may need their own PY.

  python developer/model_addons/gen_measures.py --catalogue C --model-measures M --out-dir OUT [--config reportStyle.json]
         [--merge-into "<process> Measures.tmdl" ]      (writes a merged COPY into OUT, never in place; the copy also gets each KPI's catalogue
                                                         definition as its measure description where it has none, see descriptions_report.json)
"""
import argparse
import json
import re
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C, config as CFG  # noqa: E402

FORMATS = {"pct": "0.0%", "money": "#,##0", "count": "#,##0", "days": "#,##0.0", "hours": "#,##0.0", "qty": "#,##0.0"}
SYM = {"eur": "€", "usd": "$", "gbp": "£"}


def q(name):
    return C.tmdl_quote(name)


def fmt_for(k):
    f = FORMATS[C.unit_class(k.get("unit"))]
    if C.unit_class(k.get("unit")) == "money":
        f = SYM.get((k.get("unit") or "").strip().lower()[:3], "") + f
    return f


def measure(name, expr, folder, fmt=None, doc=None, hidden=False):
    lines = []
    if doc:
        lines.append(f"\t/// {doc}")
    lines.append(f"\tmeasure {q(name)} = {expr}")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines.append(f"\t\tdisplayFolder: {folder}")
    if hidden:
        lines.append("\t\tisHidden")
    return "\n".join(lines)


def status_word(v, t, lower, band=0.02):
    """Python reference of the status rule (the DAX below must agree; checks/selftest.py tests both).
    favourable variance f = (v - t)/|t| (Higher is better) or (t - v)/|t| (Lower). f >= 0 On track, f >= -band Watch, else Off track."""
    if v is None or t is None or t == 0:
        return None
    f = ((t - v) if lower else (v - t)) / abs(t)
    return "On track" if f >= 0 else ("Watch" if f >= -band else "Off track")


def vs_dir_word(v, p, lower):
    """Python reference of '<KPI> vs PY Dir': depends only on the direction of the change and betterWhen, never on the status."""
    if v is None or p is None:
        return None
    d = v - p
    if d == 0:
        return "Flat"
    return "Better" if (d < 0) == lower else "Worse"


def vs_label_text(v, p, uclass):
    if v is None or p is None or (uclass != "pct" and p == 0):
        return "No prior"
    d = (v - p) * 100 if uclass == "pct" else (v - p) / abs(p) * 100
    unit = " pp vs PY" if uclass == "pct" else "% vs PY"
    return ("\u25b2 +" if d >= 0 else "\u25bc \u2212") + f"{abs(d):.1f}" + unit


def dir_dax(v, p, lower):
    better = "_d < 0" if lower else "_d > 0"
    return (f"VAR _v = [{v}] VAR _p = [{p}] VAR _d = _v - _p "
            f"RETURN IF ( ISBLANK ( _v ) || ISBLANK ( _p ), BLANK (), IF ( _d = 0, \"Flat\", IF ( {better}, \"Better\", \"Worse\" ) ) )")


def status_dax(v, t, lower, band):
    sign = "( _t - _v )" if lower else "( _v - _t )"
    return (f"VAR _v = [{v}] VAR _t = [{t}] VAR _f = IF ( ISBLANK ( _v ) || ISBLANK ( _t ) || _t = 0, BLANK (), DIVIDE ( {sign}, ABS ( _t ) ) ) "
            f"RETURN IF ( ISBLANK ( _f ), BLANK (), IF ( _f >= 0, \"On track\", IF ( _f >= -{band}, \"Watch\", \"Off track\" ) ) )")


def label_dax(v, p, uclass):
    if uclass == "pct":
        d, unit = "( _v - _p ) * 100", ' & " pp vs PY"'
    else:
        d, unit = "DIVIDE ( _v - _p, ABS ( _p ) ) * 100", ' & "% vs PY"'
    return (f"VAR _v = [{v}] VAR _p = [{p}] VAR _d = {d} "
            f"RETURN IF ( ISBLANK ( _v ) || ISBLANK ( _p ) || ISBLANK ( _d ), \"No prior\", "
            f"IF ( _d >= 0, UNICHAR ( 9650 ) & \" +\", UNICHAR ( 9660 ) & \" \" & UNICHAR ( 8722 ) ) & FORMAT ( ABS ( _d ), \"0.0\" ){unit} )")


def generate(cat, model_measures=None, cfg=None):
    cfg = cfg or CFG.report_cfg()
    present = set(model_measures or [])
    cal = cfg["calendar"]
    band = cfg["statusRule"]["watchBand"]
    stages = C.kpi_stage(cat)
    blocks, emitted, skipped, assumptions = [], [], [], []

    def emit(name, expr, folder, fmt=None, doc=None, hidden=False):
        if name in present or name in emitted:
            return False
        blocks.append(measure(name, expr, folder, fmt, doc, hidden))
        emitted.append(name)
        return True

    for k in cat.get("kpis", []):
        n, folder = k["name"], stages.get(k["name"], "Report")
        if model_measures is not None and n not in present:
            skipped.append({"kpi": n, "reason": "value measure not in the model: nothing emitted for it"})
            continue
        uc = C.unit_class(k.get("unit"))
        tname = k.get("targetMeasure") or f"{n} Target"
        pname = k.get("pyMeasure") or f"{n} PY"
        sname = k.get("statusMeasure") or f"{n} Status"
        target_ok = tname in present
        if not target_ok:
            expr = None
            if k.get("targetValue") is not None:
                expr = repr(k["targetValue"]) if not isinstance(k["targetValue"], str) else k["targetValue"]
            elif k.get("targetExpression"):
                expr = k["targetExpression"]
            if expr is not None:
                emit(tname, expr, folder, fmt_for(k), f"Target for {n}" + (" (assumed, marked with a diamond)" if k.get("targetIsAssumed") else ""))
                target_ok = True
                if k.get("targetIsAssumed"):
                    assumptions.append(f"{n}: target is ASSUMED ({expr})" + (f", because {k['targetRationale']}" if k.get("targetRationale") else "") + ". The report marks it with a diamond.")
            else:
                skipped.append({"kpi": n, "reason": "no target in the model and no targetValue/targetExpression: no Target, no Status"})
        py_ok = pname in present
        if not py_ok:
            if k.get("pyExpression"):
                emit(pname, k["pyExpression"], folder, fmt_for(k), f"Prior-year value of {n}")
                py_ok = True
            elif k.get("autoPY") is True:
                emit(pname, f"CALCULATE ( [{n}], SAMEPERIODLASTYEAR ( {q(cal['table'])}[{cal['date']}] ) )", folder, fmt_for(k), f"Prior-year value of {n}")
                assumptions.append(f"{n}: PY = same period last year on {cal['table']}[{cal['date']}]. Review for to-date (cut-off) measures and Direct Lake date relationships.")
                py_ok = True
        if py_ok:
            emit(f"{n} vs PY Label", label_dax(n, pname, uc), folder, None, f"Text 'vs PY' line for {n}", hidden=True)
            emit(f"{n} vs PY Dir", dir_dax(n, pname, str(k.get("betterWhen", "Higher")).lower().startswith("lower")), folder, None,
                 f"Better / Worse / Flat vs PY for {n}: PY direction and betterWhen only (colours the vs PY line, independent of status)", hidden=True)
        if target_ok and sname not in present:
            emit(sname, status_dax(n, tname, str(k.get("betterWhen", "Higher")).lower().startswith("lower"), band), folder, None,
                 f"Status of {n} vs target: On track / Watch / Off track (favourable variance, watch band {int(band * 100)}%)")
    emit("Notes Label", 'UNICHAR ( 9432 ) & " Notes"', "Report", None, "Label of the Notes tooltip card", hidden=True)
    # No header comment in the snippet: a column-0 '///' line inside a table file makes the service fail the import ('Unexpected line type: Empty').
    # The rule text goes to ASSUMPTIONS.md instead.
    assumptions.append(f"Generated measures ('{C.measures_table(cat)}'): do not hand-edit, change the catalogue and regenerate. Status rule: v>=0 On track, v>=-{int(band * 100)}% Watch, else Off track.")
    return {"tmdl": "\n\n".join(blocks) + "\n", "emitted": emitted, "skipped": skipped, "assumptions": assumptions}


def add_descriptions(tmdl_text, cat):
    """Write each KPI's catalogue definition into its model measure as the TMDL description (a '///' line directly above the measure).
    An existing description is never overwritten. Returns (new text, {"added": [...], "kept": [...], "kept_different": [...], "no_definition": [...]})."""
    defs = {k["name"]: " ".join(k.get("definition", "").split()) for k in cat.get("kpis", [])}
    out, rep = [], {"added": [], "kept": [], "kept_different": [], "no_definition": []}
    seen = set()
    for line in tmdl_text.split("\n"):
        m = re.match(r"^\t(?:measure)\s+(?:'((?:[^']|'')+)'|([^\s=]+))\s*=", line)
        if m:
            name = (m.group(1) or m.group(2)).replace("''", "'")
            if name in defs:
                seen.add(name)
                d = defs[name]
                prev = out[-1].strip() if out else ""
                if not d:
                    rep["no_definition"].append(name)
                elif prev.startswith("///"):
                    rep["kept"].append(name)
                    if prev[3:].strip().rstrip(".") != d.rstrip("."):
                        rep["kept_different"].append(name)
                else:
                    out.append("\t/// " + d)
                    rep["added"].append(name)
        out.append(line)
    rep["not_in_model"] = sorted(set(defs) - seen)
    return "\n".join(out), rep


def strip_column0_comments(snippet_body):
    """The snippet file starts with two '///' header lines at column 0. Inside a table file they are a description with no object to
    describe (the service fails the import: 'Unexpected line type: Empty'), so they are never merged. Indented '///' lines (the
    measure descriptions) stay."""
    lines = snippet_body.split("\n")
    out = [l for l in lines if not l.startswith("///")]
    while out and out[0].strip() == "":
        out.pop(0)
    return "\n".join(out)


def insert_into_table(tmdl_text, snippet_body):
    """Insert the generated measures before the table's partition (copy-then-fill; returns new text). Column-0 '///' header lines are dropped."""
    snippet_body = strip_column0_comments(snippet_body)
    m = re.search(r"^\tpartition ", tmdl_text, re.M)
    if not m:
        return tmdl_text.rstrip("\n") + "\n\n" + snippet_body
    return tmdl_text[:m.start()] + snippet_body.rstrip("\n") + "\n\n" + tmdl_text[m.start():]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalogue", required=True)
    ap.add_argument("--model-measures")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--config")
    ap.add_argument("--merge-into")
    a = ap.parse_args(argv)
    cat = C.load(a.catalogue)
    mm = C.read_model_measures(a.model_measures) if a.model_measures else None
    r = generate(cat, mm, CFG.report_cfg(a.config))
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{C.measures_table(cat)}.addons"
    (out / f"{stem}.tmdl").write_text(r["tmdl"], encoding="utf-8", newline="\n")
    (out / "addons_manifest.json").write_text(json.dumps({"emitted": r["emitted"], "skipped": r["skipped"]}, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "ASSUMPTIONS.md").write_text("# model_addons assumptions\n\n" + ("\n".join(f"- {x}" for x in r["assumptions"]) or "- none") +
                                        "\n\n## Skipped\n" + ("\n".join(f"- {s['kpi']}: {s['reason']}" for s in r["skipped"]) or "- none") + "\n", encoding="utf-8")
    if a.merge_into:
        merged = insert_into_table(Path(a.merge_into).read_text(encoding="utf-8"), r["tmdl"])
        merged, drep = add_descriptions(merged, cat)          # the catalogue definition becomes the measure description (never overwrites one)
        (out / f"{Path(a.merge_into).stem}.merged.tmdl").write_text(merged, encoding="utf-8", newline="\n")
        (out / "descriptions_report.json").write_text(json.dumps(drep, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"descriptions: added {len(drep['added'])}, kept {len(drep['kept'])} ({len(drep['kept_different'])} differ from the catalogue), no definition {len(drep['no_definition'])}, not in model {len(drep['not_in_model'])}")
    print(f"emitted {len(r['emitted'])} measures, skipped {len(r['skipped'])} -> {out}")


if __name__ == "__main__":
    main()
