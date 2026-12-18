"""Extract parameterised visual templates from LIVE reports (read-only input) into this folder.

  python developer/reports/templates/extract_templates.py --scorecard <folder of a live scorecard definition> --hybrid <folder of a live hybrid definition>

Input folders are the PBIR `definition` parts of two live reports, saved locally by a read-only getDefinition (the path is an argument; nothing
about the workspace is stored here). Each template is the live visual.json with
  * position, name, z-order replaced by @@x@@ @@y@@ @@w@@ @@h@@ @@z@@ @@name@@,
  * measure / column / entity names, texts, colours, sizes, links replaced by @@tokens@@ (see SPECS),
  * every live id, name, label scrubbed (a scrub check fails the run if a live name is left behind).
The generators (common/tpl.py + common/pbir.py) copy a template and fill the tokens: copy-then-fill, no visual is built from scratch.
INDEX.md lists each template with the live visual it came from (by role, not by id).
"""
import argparse
import copy
import glob
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def W(v):                      # wrap a literal the way PBIR stores it
    return {"expr": {"Literal": {"Value": v}}}


def find_visual(root, prefix):
    hits = glob.glob(str(Path(root) / "definition" / "pages" / "*" / "visuals" / (prefix + "*") / "visual.json"))
    if len(hits) != 1:
        raise SystemExit(f"visual {prefix}: {len(hits)} matches in {root}")
    return json.loads(Path(hits[0]).read_text(encoding="utf-8"))


# op = ("sub", path_suffix, find, token)  find "=X" means leaf must equal X exactly
#      ("drop", path_suffix)              delete the key
#      ("set", path_suffix, value)        replace the value
# path = dotted keys, list indexes omitted
SIZE = ("sub", "fontSize.expr.Literal.Value")
SPECS = {
    "glass_tile": dict(src=("scorecard", "359cf5d9"), role="KPI tile: textbox whose container is the glass card (radius 12, white 70%, shadow); the text is the tile title", ops=[
        ("sub", "textRuns.value", "Revenue", "@@text@@"),
        ("sub", "textStyle.fontSize", "11.5pt", "@@size@@pt"),
        ("sub", "textStyle.color", "#113f79", "@@color@@"),
        ("sub", "background.properties.color.solid.color.expr.Literal.Value", "'#FFFFFF'", "'@@fill@@'"),
        ("sub", "background.properties.transparency.expr.Literal.Value", "70D", "@@fill_transp@@D"),
        ("sub", "border.properties.radius.expr.Literal.Value", "12D", "@@radius@@D"),
        ("sub", "padding.properties.top.expr.Literal.Value", "6D", "@@pad_top@@D"),
        ("sub", "padding.properties.bottom.expr.Literal.Value", "4D", "@@pad_bottom@@D"),
        ("sub", "padding.properties.left.expr.Literal.Value", "8D", "@@pad_left@@D"),
        ("sub", "padding.properties.right.expr.Literal.Value", "6D", "@@pad_right@@D"),
    ]),
    "edge_rule": dict(src=("scorecard", "df7a6156"), role="2 px top rule of a tile: image whose background colour comes from a report measure (transparent when the tile has a status pill)", ops=[
        ("sub", "Property", "SC Revenue Edge", "@@m@@"),
        ("sub", "SourceRef.Entity", "SalesMeasures", "@@ent@@"),
    ]),
    "status_pill": dict(src=("scorecard", "43dc3ffe"), role="Status pill: card whose fill colour is a report measure (transparent when blank, so no grey block)", ops=[
        ("sub", "", "SC Revenue Status Colour", "@@m_color@@"),
        ("sub", "", "SC Revenue Status", "@@m_text@@"),
        ("sub", "SourceRef.Entity", "SalesMeasures", "@@ent@@"),
        ("sub", "value.properties.fontSize.expr.Literal.Value", "8D", "@@size@@D"),
    ]),
    "value_card": dict(src=("scorecard", "2fbaaa3c"), role="KPI value: card showing a text measure (formatting is done in the measure, no display-unit tricks)", ops=[
        ("drop", "queryState.Tooltips"),
        ("drop", "value.properties.customFormatString"),
        ("drop", "value.properties.labelDisplayUnits"),
        ("drop", "value.properties.labelPrecision"),
        ("sub", "", "Revenue TD", "@@m@@"),
        ("sub", "SourceRef.Entity", "SalesMeasures", "@@ent@@"),
        ("sub", "value.properties.fontSize.expr.Literal.Value", "22D", "@@size@@D"),
        ("sub", "value.properties.fontColor.solid.color.expr.Literal.Value", "'#113F79'", "'@@color@@'"),
    ]),
    "delta_card": dict(src=("scorecard", "e1bc7363"), role="vs PY line: card showing a text measure; font colour comes from a colour measure", ops=[
        ("drop", "queryState.Tooltips"),
        ("sub", "", "Revenue Label", "@@m@@"),
        ("sub", "SourceRef.Entity", "SalesMeasures", "@@ent@@"),
        ("sub", "value.properties.fontSize.expr.Literal.Value", "10.5D", "@@size@@D"),
        ("set", "value.properties.fontColor", {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "@@ent@@"}}, "Property": "@@m_color@@"}}}}}),
    ]),
    "text_card": dict(src=("scorecard", "2d661ef3"), role="Muted text line (no-prior note, target line): card showing a text measure", ops=[
        ("sub", "", "SC No PY Note", "@@m@@"),
        ("sub", "SourceRef.Entity", "SalesMeasures", "@@ent@@"),
        ("sub", "value.properties.fontSize.expr.Literal.Value", "10D", "@@size@@D"),
        ("sub", "value.properties.fontColor.solid.color.expr.Literal.Value", "'#5A5F73'", "'@@color@@'"),
    ]),
    "sparkline": dict(src=("scorecard", "29bf7c87"), role="Sparkline: line chart with area and a 'Latest' dot (native visual calculation)", ops=[
        ("drop", "projections.format"),
        ("sub", "", "Date.Month_Number", "@@cat_ent@@.@@cat_col@@"),
        ("sub", "", "Revenue TD", "@@m@@"),
        ("sub", "", "=SalesMeasures", "@@ent@@"),
        ("sub", "", "SalesMeasures.", "@@ent@@."),
        ("sub", "", "=Date", "@@cat_ent@@"),
        ("sub", "", "=Month_Number", "@@cat_col@@"),
        ("sub", "color.expr.Literal.Value", "'#113F79'", "'@@color@@'"),
    ]),
    "slicer": dict(src=("scorecard", "2f4e778d"), role="Header slicer (dropdown, white header text, blue items, 1 px outline)", ops=[
        ("drop", "filterConfig"),
        ("drop", "syncGroup"),
        ("sub", "", "Date.Year", "@@ent@@.@@col@@"),
        ("sub", "", "=Date", "@@ent@@"),
        ("sub", "", "=Year", "@@col@@"),
        ("sub", "header.properties.text.expr.Literal.Value", "'Year'", "'@@header@@'"),
        ("sub", "Values.Literal.Value", "2026L", "@@default@@L"),
    ]),
    "open_button": dict(src=("hybrid", "26fb33e9"), role="Open <stage> button under an overview panel", ops=[
        ("sub", "text.properties.text.expr.Literal.Value", "'Open Sales overview ›'", "'@@text@@'"),
        ("sub", "text.properties.fontSize.expr.Literal.Value", "11D", "@@size@@D"),
        ("sub", "navigationSection.expr.Literal.Value", "", "'@@link@@'"),
        ("sub", "tooltip.expr.Literal.Value", "'Go to Sales overview'", "'@@tooltip@@'"),
        ("sub", "altText.expr.Literal.Value", "'Go to Sales overview'", "'@@tooltip@@'"),
    ]),
    "nav_button": dict(src=("hybrid", "fcf81d75"), role="Bottom navigator pill with icon (active = blue fill)", ops=[
        ("sub", "", "ic2_overview_113f79_pill.svg", "@@icon@@"),
        ("sub", "text.properties.text.expr.Literal.Value", "'Overview'", "'@@text@@'"),
        ("sub", "fontColor.solid.color.expr.Literal.Value", "'#113F79'", "'@@color@@'"),
        ("sub", "fill.properties.fillColor.solid.color.expr.Literal.Value", "'#FFFFFF'", "'@@fill@@'"),
        ("sub", "fill.properties.transparency.expr.Literal.Value", "35D", "@@fill_transp@@D"),
        ("sub", "iconSize.expr.Literal.Value", "26D", "@@icon_size@@D"),
        ("sub", "text.properties.fontSize.expr.Literal.Value", "12D", "@@size@@D"),
        ("sub", "navigationSection.expr.Literal.Value", "", "'@@link@@'"),
        ("sub", "tooltip.expr.Literal.Value", "'Go to Overview'", "'@@tooltip@@'"),
        ("sub", "altText.expr.Literal.Value", "'Go to Overview'", "'@@tooltip@@'"),
    ]),
    "back_button": dict(src=("hybrid", "8a76a1c9"), role="'Back to overview' button on detail pages", ops=[
        ("sub", "text.properties.text.expr.Literal.Value", "'‹ Back to overview'", "'@@text@@'"),
        ("sub", "text.properties.fontSize.expr.Literal.Value", "12D", "@@size@@D"),
        ("sub", "navigationSection.expr.Literal.Value", "", "'@@link@@'"),
        ("sub", "tooltip.expr.Literal.Value", "'Back to overview'", "'@@tooltip@@'"),
        ("sub", "altText.expr.Literal.Value", "'Back to overview'", "'@@tooltip@@'"),
    ]),
    "panel": dict(src=("hybrid", "ca108ace"), role="Overview column panel: shape with pixel-based rounding (radius 12), white 55% fill, white outline", ops=[
        ("sub", "fill.properties.fillColor.solid.color.expr.Literal.Value", "'#FFFFFF'", "'@@fill@@'"),
        ("sub", "fill.properties.transparency.expr.Literal.Value", "55D", "@@fill_transp@@D"),
    ]),
    "bar": dict(src=("hybrid", "a0593c9b"), role="Breakdown bar: clusteredBarChart, glass container, display units on the data labels", ops=[
        ("sub", "", "abc_class.Class", "@@cat_ent@@.@@cat_col@@"),
        ("sub", "", "Customer Revenue in Class", "@@m@@"),
        ("sub", "", "=abc_class", "@@cat_ent@@"),
        ("sub", "", "=Class", "@@cat_col@@"),
        ("sub", "", "=SalesMeasures", "@@ent@@"),
        ("sub", "", "SalesMeasures.", "@@ent@@."),
        ("sub", "title.properties.text.expr.Literal.Value", "'Customer ABC Segmentation'", "'@@title@@'"),
        ("drop", "subTitle"),
        ("sub", "labels.properties.labelDisplayUnits.expr.Literal.Value", "1000000D", "@@disp@@D"),
        ("sub", "labels.properties.labelPrecision.expr.Literal.Value", "1L", "@@prec@@L"),
    ]),
    "line": dict(src=("hybrid", "1c480510"), role="Trend line (month names Jan-Dec): lineChart, glass container, one series", ops=[
        ("set", "queryState.Y.projections", ["@@y_projection@@"]),
        ("sub", "", "Date.MonthShort", "@@cat_ent@@.@@cat_col@@"),
        ("sub", "", "=Date", "@@cat_ent@@"),
        ("sub", "", "=MonthShort", "@@cat_col@@"),
        ("set", "objects.dataPoint", [{"properties": {"fill": {"solid": {"color": W("'@@color@@'")}}, "transparency": W("80D")}}]),
        ("set", "objects.lineStyles", [{"properties": {"strokeWidth": W("2D"), "areaShow": W("true"), "areaMatchStrokeColor": W("false"),
                                                       "areaColor": {"solid": {"color": W("'@@color@@'")}}, "showMarker": W("false")}}]),
        ("set", "objects.legend", [{"properties": {"show": W("false")}}]),
        ("set", "objects.labels", [{"properties": {"show": W("false")}}]),
        ("set", "objects.valueAxis", [{"properties": {"show": W("true"), "gridlineShow": W("true"), "fontFamily": W("'''Segoe UI'', wf_segoe-ui_normal, helvetica, arial, sans-serif'"),
                                                      "fontSize": W("10.5D"), "labelColor": {"solid": {"color": W("'#5A5F73'")}}}}]),
        ("drop", "subTitle"),
        ("sub", "title.properties.text.expr.Literal.Value", "", "'@@title@@'"),
    ]),
    "table": dict(src=("hybrid", "8598fdec"), role="Detail table: tableEx, navy header, thin grid, glass container", ops=[
        ("set", "queryState.Values.projections", "@@projections@@"),
        ("set", "sortDefinition", "@@sort@@"),
        ("set", "objects.columnFormatting", "@@col_fmt@@"),
        ("set", "objects.columnWidth", "@@col_w@@"),
        ("sub", "title.properties.text.expr.Literal.Value", "'At-Risk Accounts'", "'@@title@@'"),
        ("drop", "subTitle"),
    ]),
    "notes_card": dict(src=("scorecard", "c688b122"), role="'ⓘ Notes' link: card showing a text measure, hover opens the Notes tooltip page", ops=[
        ("sub", "", "SC Notes Label", "@@m@@"),
        ("sub", "SourceRef.Entity", "SalesMeasures", "@@ent@@"),
        ("sub", "section.expr.Literal.Value", "'pnotes'", "'@@section@@'"),
    ]),
    "badge": dict(src=("scorecard", "136c292f"), role="Industry badge ('⬢ <industry>'): copied exactly from the live scorecard, a textbox with its own bordered, 25% white container (radius 10, border #8FC1EC), 8pt Segoe UI Semibold, centred, 26 px high", ops=[
        ("sub", "textRuns.value", "⬢ Chemical", "@@text@@"),
        ("sub", "textStyle.fontSize", "8pt", "@@size@@pt"),
        ("sub", "textStyle.color", "#113f79", "@@color@@"),
        ("sub", "background.properties.transparency.expr.Literal.Value", "25D", "@@fill_transp@@D"),
    ]),
    "title": dict(src=("scorecard", "d57232b3"), role="Plain text label: page title in the header band, headings, footnotes (no container)", ops=[
        ("sub", "textRuns.value", "Sales & Customer Scorecard", "@@text@@"),
        ("sub", "textStyle.fontSize", "20pt", "@@size@@pt"),
        ("sub", "textStyle.color", "#ffffff", "@@color@@"),
        ("sub", "textStyle.fontFamily", "Segoe UI Semibold", "@@font@@"),
    ]),
    "logo": dict(src=("scorecard", "b5006982"), role="Logo slot (image)", ops=[
        ("resub", "", r"[^'\"/\\]+\.png", "@@item@@"),                      # whatever image file the live logo uses
        ("resub", "altText.expr.Literal.Value", r"'[^']*'", "'Logo'"),
    ]),
}


def walk(node, path, fn):
    """Apply fn(path, key, parent) over a JSON tree; path is dotted keys without list indexes."""
    if isinstance(node, dict):
        for k in list(node.keys()):
            p = path + [k]
            fn(".".join(p), k, node)
            if k in node:
                walk(node[k], p, fn)
    elif isinstance(node, list):
        for item in node:
            walk(item, path, fn)


def leaves(node, path=()):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from leaves(v, path + (k,))
    elif isinstance(node, list):
        for v in node:
            yield from leaves(v, path)
    else:
        yield ".".join(path), node


def apply_ops(vis, ops):
    for op in ops:
        kind, suffix = op[0], op[1]
        if kind == "drop":
            walk(vis, [], lambda p, k, par, s=suffix: par.pop(k, None) if p.endswith(s) else None)
        elif kind == "set":
            walk(vis, [], lambda p, k, par, s=suffix, v=op[2]: par.__setitem__(k, copy.deepcopy(v)) if p.endswith(s) else None)
        elif kind == "resub":                    # regex substitution on string leaves: ("resub", path_suffix, pattern, replacement)
            pat, token = re.compile(op[2]), op[3]

            def rrec(node, path):
                if isinstance(node, dict):
                    for k in list(node.keys()):
                        node[k] = rrec(node[k], path + [k])
                    return node
                if isinstance(node, list):
                    return [rrec(x, path) for x in node]
                if isinstance(node, str) and ".".join(path).endswith(op[1]):
                    return pat.sub(token, node)
                return node
            rrec(vis, [])
        elif kind == "sub":
            find, token = op[2], op[3]

            def rec(node, path):
                if isinstance(node, dict):
                    for k in list(node.keys()):
                        node[k] = rec(node[k], path + [k])
                    return node
                if isinstance(node, list):
                    return [rec(x, path) for x in node]
                if isinstance(node, str) and (".".join(path).endswith(suffix)):
                    if find == "":
                        return token
                    if find.startswith("="):
                        return token if node == find[1:] else node
                    return node.replace(find, token)
                return node
            rec(vis, [])                      # mutates in place


def scrub(vis):
    def rm(p, k, par):
        if k == "Schema" and par.get(k) == "extension":
            par.pop(k)
        if k in ("howCreated", "filterConfig_live"):
            par.pop(k, None)
    walk(vis, [], rm)


TOKEN_RE = re.compile(r"@@[a-z_]+@@")
BASE_VOCAB = r"SalesMeasures|Revenue|Customer|Sales|OTIF|Orders|abc_class|[0-9a-f]{20}"


def build_vocab(extra=""):
    """Words that must not survive in a template. Company, workspace and client names are NOT listed here: pass them with --scrub-words."""
    words = [re.escape(w.strip()) for w in re.split(r"[,;]", extra or "") if w.strip()]
    return re.compile("|".join([BASE_VOCAB] + words), re.I)


LIVE_VOCAB = build_vocab()


def tokenise_position(v):
    p = v["position"]
    v["name"] = "@@name@@"
    v["position"] = {"x": "@@x@@", "y": "@@y@@", "z": "@@z@@", "height": "@@h@@", "width": "@@w@@", "tabOrder": "@@z@@"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scorecard", required=True)
    ap.add_argument("--hybrid", required=True)
    ap.add_argument("--scrub-words", default="", help="comma list of extra internal words (company, workspace, client names) that must not survive in a template")
    a = ap.parse_args(argv)
    global LIVE_VOCAB
    LIVE_VOCAB = build_vocab(a.scrub_words)
    roots = {"scorecard": a.scorecard, "hybrid": a.hybrid}
    index = ["# Templates extracted from live reports", "",
             "Each file is a live visual.json with its position, name and every model-specific value replaced by `@@tokens@@`. The generators copy a template and",
             "fill it (`common/tpl.py`). The live source is named by report role and visual role, not by id.", "",
             "| Template | Source report | Role of the source visual | Tokens |", "|---|---|---|---|"]
    problems = []
    for name, spec in SPECS.items():
        rep, prefix = spec["src"]
        vis = find_visual(roots[rep], prefix)
        vis.pop("$schema", None)
        scrub(vis)
        # operate on the visual part only, then rebuild
        body = vis["visual"]
        body_ops = [o for o in spec["ops"]]
        apply_ops(vis, [("sub", "", "SalesMeasures", "@@ent@@")] if False else [])
        apply_ops(vis, body_ops)
        vis = json.loads(json.dumps(vis, ensure_ascii=False).replace("SalesMeasures", "@@ent@@"))   # any left-over measures-table name           # ops see the whole visual.json (filterConfig, container objects, ...)
        vis.pop("filterConfig", None)      # live filters carry model values and ids; the generators add their own
        tokenise_position(vis)
        # the extension schema marker, ids and altText of live items must not survive
        text = json.dumps(vis, ensure_ascii=False)
        toks = sorted(set(re.findall(r"@@([a-z_]+)@@", text)) - {"x", "y", "z", "w", "h", "name"})
        left = sorted({str(v)[:60] for _, v in leaves(vis) if isinstance(v, str) and LIVE_VOCAB.search(TOKEN_RE.sub("", v))})
        if left:
            problems.append((name, left))
        out = HERE / f"{name}.json"
        out.write_text(json.dumps({"_template": name, "_params": toks, **vis}, indent=1, ensure_ascii=False), encoding="utf-8")
        index.append(f"| `{name}.json` | live {rep} report | {spec['role']} | {', '.join(toks) or '-'} |")
    (HERE / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    for n, left in problems:
        print("LIVE VALUES LEFT in", n, left)
    print(f"{len(SPECS)} templates written to {HERE}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
