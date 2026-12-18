"""Binding list + checks read from the GENERATED PBIR (not from the mock).

  python developer/checks/list_bindings.py <report folder> [--catalogue C] [--md out.md]
Per chart / sparkline / table it lists: category field, value measures, category-axis visibility, data-label visibility, table columns.
Checks (ERROR): a chart without a category or a value measure; a bar/column/line chart with the category axis hidden or data labels off;
a table with fewer than 2 columns or no measure; a card without a measure; and the KPI-type rule: a share / concentration KPI
(kpiType share or a name like 'Top 10 Share %') must not be broken down by a non-calendar dimension (it gets a trend instead).
"""
import argparse
import json
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C, config as CFG  # noqa: E402


def _lit(node, default=None):
    try:
        v = node["expr"]["Literal"]["Value"]
    except (KeyError, TypeError):
        return default
    return v[1:-1] if v.startswith("'") else v.rstrip("DL")


def _field(proj):
    f = proj["field"]
    for kind in ("Measure", "Column"):
        if kind in f:
            return kind, f[kind]["Expression"]["SourceRef"]["Entity"], f[kind]["Property"]
    if "NativeVisualCalculation" in f:
        return "Calc", "", f["NativeVisualCalculation"]["Name"]
    return "?", "", "?"


def _prop(obj, name, key):
    try:
        return _lit(obj[name][0]["properties"].get(key))
    except (KeyError, IndexError, TypeError):
        return None


def rows(report):
    rep = Path(report)
    out = []
    for pj in sorted((rep / "definition" / "pages").glob("*/page.json")):
        pg = json.loads(pj.read_text(encoding="utf-8"))
        for vj in sorted((pj.parent / "visuals").glob("*/visual.json")):
            v = json.loads(vj.read_text(encoding="utf-8"))
            vis = v["visual"]
            t = vis["visualType"]
            if t not in ("barChart", "columnChart", "clusteredBarChart", "clusteredColumnChart", "lineChart", "tableEx", "cardVisual", "slicer"):
                continue
            qs = vis.get("query", {}).get("queryState", {})
            fields = {role: [_field(p) for p in d.get("projections", [])] for role, d in qs.items()}
            o = vis.get("objects", {})
            title = _lit(vis.get("visualContainerObjects", {}).get("title", [{}])[0].get("properties", {}).get("text"), "")
            cond = None
            try:
                ex = o["value"][0]["properties"]["fontColor"]["solid"]["color"]["expr"]
                cond = (ex["Conditional"]["Cases"][0]["Condition"]["Comparison"]["Left"] if "Conditional" in ex else ex)["Measure"]["Property"]
            except (KeyError, IndexError, TypeError):
                pass
            out.append({"cond": cond, "page": pg["displayName"], "tooltip": pg.get("type") == "Tooltip", "visual": v["name"], "type": t,
                        "spark": t == "lineChart" and any(x[0] == "Calc" for xs in fields.values() for x in xs), "title": title, "fields": fields,
                        "axis": _prop(o, "categoryAxis", "show"), "labels": _prop(o, "labels", "show"),
                        "size": (v["position"]["width"], v["position"]["height"])})
    return out


def check(report, catalogue=None):
    res, bad = [], 0
    err = lambda m: res.append(("ERROR", m))
    R = rows(report)
    cal = CFG.REPORT_DEFAULTS["calendar"]["table"]
    st = Path(str(report) + ".meta") / "settings.json"
    if st.exists():
        cal = json.loads(st.read_text(encoding="utf-8")).get("calendarTable", cal)
    kinds = {}
    if catalogue:
        for k in catalogue["kpis"]:
            kinds[k.get("valueMeasure") or k["name"]] = C.kpi_kind(k)
    n_chart = n_table = n_card = 0
    for r in R:
        f, where = r["fields"], f"page '{r['page']}' {r['type']} '{r['title'] or r['visual'][:8]}'"
        if r["type"] == "cardVisual":
            n_card += 1
            if not f.get("Data") or f["Data"][0][0] != "Measure":
                err(f"{where}: card without a measure"); bad += 1
            elif f["Data"][0][2].startswith("GL ") and not (r["cond"] or "").startswith("GC "):
                err(f"{where}: vs PY colour is driven by '{r['cond']}'; it must come from the KPI's 'GC' colour measure (PY direction + betterWhen), never from the status"); bad += 1
            elif f["Data"][0][2].endswith("vs PY Label") and r["cond"] and not r["cond"].endswith("vs PY Dir"):
                err(f"{where}: vs PY colour is driven by '{r['cond']}'; it must depend only on '<KPI> vs PY Dir' (PY direction + betterWhen)"); bad += 1
        elif r["type"] == "tableEx":
            n_table += 1
            vals = f.get("Values", [])
            if len(vals) < 2 or not any(x[0] == "Measure" for x in vals) or not any(x[0] == "Column" for x in vals):
                err(f"{where}: table needs >= 1 column and >= 1 measure ({len(vals)} fields)"); bad += 1
        elif r["type"] in ("barChart", "columnChart", "clusteredBarChart", "clusteredColumnChart", "lineChart"):
            n_chart += 1
            cat, y = f.get("Category", []), f.get("Y", [])
            if not cat or cat[0][0] != "Column":
                err(f"{where}: no category column"); bad += 1
            if not any(x[0] == "Measure" for x in y):
                err(f"{where}: no value measure"); bad += 1
            if not r["spark"]:
                if r["axis"] == "false":
                    err(f"{where}: category axis is not shown"); bad += 1
                if r["type"] != "lineChart" and (r["labels"] == "false" or r["labels"] is None):   # trend lines: value axis + gridlines, no label clutter
                    err(f"{where}: data labels are off"); bad += 1
            if cat and y and cat[0][1] != cal:
                m = next((x[2] for x in y if x[0] == "Measure"), None)
                if kinds.get(m) == "share":
                    err(f"{where}: share/concentration KPI '{m}' is broken down by {cat[0][1]}.{cat[0][2]} (use a trend, or the underlying value KPI)"); bad += 1
    # navigator on every visible page of a multi-page report
    pages = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((Path(report) / "definition" / "pages").glob("*/page.json"))]
    vis = [(p, p["name"]) for p in pages if p.get("type") != "Tooltip"]
    if len(vis) > 1:
        for p, name in vis:
            btn = 0
            for vj in (Path(report) / "definition" / "pages" / name / "visuals").glob("*/visual.json"):
                v = json.loads(vj.read_text(encoding="utf-8"))
                if v["visual"]["visualType"] == "actionButton" and v["position"]["y"] >= 660:
                    btn += 1
            if not btn:
                err(f"page '{p['displayName']}': no bottom navigator buttons"); bad += 1
    sizes = {(p["width"], p["height"]) for p, _ in vis}
    if sizes - {(1280, 720)}:
        err(f"visible pages must all be 1280x720, found {sorted(sizes)}"); bad += 1
    if not bad:
        res.append(("OK", f"navigator on all {len(vis)} visible pages, all 1280x720; bindings: {n_chart} charts (category axis, data labels, category + measure bound), {n_table} tables (columns + measures), {n_card} cards (measure bound)"))
        if kinds:
            res.append(("OK", "no share/concentration KPI is broken down by a non-calendar dimension"))
    return res


def to_markdown(report, catalogue=None):
    rep = Path(report)
    lines = [f"# Bindings read from the generated PBIR: {rep.name}", "",
             "Source: `visual.json` files of the report folder (not the layout mock). Cards, slicers and buttons are summarised at the end.", ""]
    page = None
    cards = slic = 0
    for r in rows(rep):
        if r["type"] == "cardVisual":
            cards += 1; continue
        if r["type"] == "slicer":
            slic += 1; continue
        if r["page"] != page:
            page = r["page"]; lines += ["", f"## {page}", "", "| Visual | Type | Category (axis) | Values / measures | Category axis | Data labels |", "|---|---|---|---|---|---|"]
        f = r["fields"]
        fmt = lambda xs: ", ".join(f"{e}[{p}]" if k == "Column" else f"[{p}]" for k, e, p in xs) or "-"
        if r["type"] == "tableEx":
            lines.append(f"| {r['title'] or 'table'} | table | columns: {fmt([x for x in f['Values'] if x[0]=='Column'])} | {fmt([x for x in f['Values'] if x[0]=='Measure'])} | - | - |")
        else:
            kind = "sparkline" if r["spark"] else r["type"]
            lines.append(f"| {r['title'] or kind} | {kind} | {fmt(f.get('Category', []))} | {fmt(f.get('Y', []))} | {r['axis'] or '-'} | {r['labels'] or '-'} |")
    lines += ["", f"Cards: {cards} (each bound to one measure); slicers: {slic}.", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report"); ap.add_argument("--catalogue"); ap.add_argument("--md")
    a = ap.parse_args(argv)
    cat = C.load(a.catalogue) if a.catalogue else None
    for lvl, m in check(a.report, cat):
        print(f"{lvl:5} {m}")
    if a.md:
        Path(a.md).write_text(to_markdown(a.report, cat), encoding="utf-8")
    return 1 if any(l == "ERROR" for l, _ in check(a.report, cat)) else 0


if __name__ == "__main__":
    sys.exit(main())
