"""Standalone report checks (scripts/check_build.py is NOT touched; call this next to it).

  python developer/checks/check_report.py <report folder> [--catalogue C] [--model-measures M] [--validator]
Checks: byConnection, custom theme registered + file + name match (a missing theme is an ERROR here, only a warning in the builder's check),
no placeholders / template leftovers, every bound measure exists in the model, truncation (estimated text width vs box width for
every value card and every single-line text), minimum visuals per page (warning), optional powerbi-report-author validate.
Exit code 1 on any ERROR.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C, fmt as F  # noqa: E402


def check(report, model_measures=None, catalogue=None, run_validator=False):
    rep = Path(report)
    out = []
    err = lambda m: out.append(("ERROR", m))
    warn = lambda m: out.append(("WARN", m))
    ok = lambda m: out.append(("OK", m))
    pbir = json.loads((rep / "definition.pbir").read_text(encoding="utf-8"))
    if "byConnection" not in pbir.get("datasetReference", {}):
        err("definition.pbir must use byConnection")
    rj = json.loads((rep / "definition" / "report.json").read_text(encoding="utf-8"))
    ct = rj.get("themeCollection", {}).get("customTheme")
    if not ct:
        err("theme required: report.json has no themeCollection.customTheme")
    else:
        tf = rep / "StaticResources" / "RegisteredResources" / ct["name"]
        if not tf.exists():
            err(f"custom theme file missing: {ct['name']}")
        elif json.loads(tf.read_text(encoding="utf-8")).get("name") != ct["name"]:
            err(f"theme file 'name' must equal the name report.json references ({ct['name']})")
        else:
            ok(f"custom theme registered: {ct['name']}")
    for junk in ("definition/pages/PAGE_ID", "_visual-templates", "_README.md"):
        if (rep / junk).exists():
            err(f"template leftover: {junk}")
    for f in list(rep.rglob("*.json")) + list(rep.glob(".platform")):
        if re.search(r"__[A-Z][A-Z_]+__", f.read_text(encoding="utf-8")):
            err(f"placeholder left in {f.relative_to(rep)}")
    # bound fields
    bound, pages = set(), 0
    for vj in (rep / "definition" / "pages").glob("*/visuals/*/visual.json"):
        txt = vj.read_text(encoding="utf-8")
        for m in re.finditer(r'"Measure": \{\s*"Expression": \{\s*"SourceRef": \{\s*"Entity": "([^"]+)"\s*\}\s*\},\s*"Property": "([^"]+)"', txt):
            bound.add((m.group(1), m.group(2)))
    if model_measures is not None:
        missing = sorted({p for _, p in bound if p not in model_measures and p != "Latest"})
        for p in missing:
            err(f"measure '{p}' is bound by a visual but is not in the model (run model_addons or fix the catalogue)")
        if not missing:
            ok(f"{len(bound)} measure bindings exist in the model")
    if catalogue:
        ents = {e for e, _ in bound}
        want = C.measures_table(catalogue)
        if ents - {want}:
            err(f"measures must live in '{want}', found entities {sorted(ents - {want})}")
    # truncation
    meta = Path(str(rep) + ".meta") / "roles.json"
    if meta.exists():
        roles = json.loads(meta.read_text(encoding="utf-8"))["roles"]
        bad = 0
        for r in roles:
            if not r.get("text") or not r.get("size"):
                continue
            semi = "Semibold" in (r.get("font") or "") or r["role"] in ("card value", "status pill", "page title", "card/tile title", "section heading")
            need = F.text_w(r["text"], r["size"], semi)
            if r["role"] == "caption" and len(r["text"]) > 60:
                continue                                  # multi-line tooltip text
            if r["role"] == "chart title":
                need = need / 2 + 20                           # chart titles wrap to a second line (titleWrap on)
            if r.get("lines", 1) == 2:
                need = need / 1.8                              # a tile title that wraps to two lines (the builder fits it at 1.8 x the box width)
            if need > r["w"] - 2:
                bad += 1
                err(f"truncation risk on page '{r['page']}': {r['role']} '{r['text'][:40]}' needs ~{round(need)}px, box is {r['w']}px (usable, after the container's inner inset)")
            # height at the RENDERED size: a textbox shorter than its line shows a scrollbar tab; a card or button clips the glyphs
            box = r.get("box")
            if box and r["role"] not in ("scorecard tile title", "card/tile title") and not (r["role"] == "caption" and len(r["text"]) > 60):
                need_h = F.line_h(r["size"]) if box == "textbox" else (r["size"] * 1.333 * 1.1 + 2 if box == "card" else r["size"] * 1.333 * 1.2 + 12)
                if need_h > r["h"] + 1:
                    bad += 1
                    err(f"clipping risk on page '{r['page']}': {r['role']} '{r['text'][:40]}' at {r['size']}pt needs {round(need_h)}px height, {box} is {r['h']}px")
        if not bad:
            ok(f"no truncation or clipping risk in {len(roles)} text items (width and height at the rendered size)")
    else:
        warn("no .meta/roles.json next to the report: truncation and typography were not checked")
    # scorecard tile titles: the whole page uses ONE mode (all one-line or all two-line), so the tiles line up
    if meta.exists():
        modes = {}
        for r in roles:
            if r["role"] == "scorecard tile title":
                modes.setdefault(r["page"], set()).add(r.get("lines", 1))
        for pg_, m_ in modes.items():
            if len(m_) > 1:
                err(f"scorecard page '{pg_}' mixes one-line and two-line tile titles ({sorted(m_)}): use one mode per page")
    # navigator label fit: a nav button spends 48 px on its icon and padding, the label needs text + 48 (stages[].shortName shortens a label)
    if meta.exists():
        clipped = [r for r in roles if r["role"] == "navigator pill" and r.get("template") == "nav_button" and r.get("text")
                   and F.text_w(r["text"], r["size"], True) + 48 > r["w"] + 1]
        seen_nav = set()
        for r in clipped:
            if (r["text"], r["w"]) not in seen_nav:
                seen_nav.add((r["text"], r["w"]))
                err(f"navigator label '{r['text']}' needs ~{round(F.text_w(r['text'], r['size'], True) + 48)}px (text + 48px for icon and padding), the button is {r['w']}px wide on page '{r['page']}': set stages[].shortName")
        if not clipped and any(r["role"] == "navigator pill" and r.get("template") == "nav_button" for r in roles):
            ok("navigator labels fit their buttons")
    # short labels must not be textboxes (a textbox shows a grey scrollbar tab when its text does not fit); sparklines need >= 45 px;
    # table columns must fit the table; no auto subtitles; every catalogue KPI is on the scorecard / overview
    if meta.exists():
        for r in roles:
            if r.get("box") == "textbox" and r.get("text") and len(r["text"]) <= 24 and r["role"] in ("status pill", "navigator pill", "notes link", "open button"):
                err(f"short label '{r['text']}' ({r['role']}) on page '{r['page']}' is a textbox: use a button or card visual, a textbox can show a scrollbar tab")
    pages = {}
    for pj in (rep / "definition" / "pages").glob("*/page.json"):
        pages[pj.parent.name] = json.loads(pj.read_text(encoding="utf-8")).get("displayName", "")
    n_spark = n_tbl = n_chart_v = 0
    for vj in (rep / "definition" / "pages").glob("*/visuals/*/visual.json"):
        v = json.loads(vj.read_text(encoding="utf-8"))
        vt, pos, pg = v.get("visual", {}).get("visualType"), v.get("position", {}), pages.get(vj.parts[-4], "")
        if vt == "lineChart" and pos.get("height", 999) <= 90 and pos.get("width", 0) <= 400:
            n_spark += 1
            if pos["height"] < 45:
                err(f"sparkline on page '{pg}' is {round(pos['height'])}px high: under 45px the service draws a placeholder icon (skip it or make the tile taller)")
        elif vt in ("lineChart", "clusteredBarChart", "clusteredColumnChart", "tableEx", "waterfallChart", "barChart"):
            n_chart_v += 1
            sub = (v["visual"].get("visualContainerObjects", {}).get("subTitle") or [{}])[0].get("properties", {}).get("show", {}).get("expr", {}).get("Literal", {}).get("Value")
            if sub != "false":
                err(f"{vt} on page '{pg}' has no 'subTitle show=false': the service adds an auto subtitle ('<measure> by <column>')")
        if vt == "tableEx":
            n_tbl += 1
            cw = [o["properties"]["value"]["expr"]["Literal"]["Value"] for o in v["visual"].get("objects", {}).get("columnWidth", []) if "value" in o.get("properties", {})]
            tot = sum(float(x.rstrip("DL")) for x in cw)
            if cw and tot > pos.get("width", 0) - 20:
                err(f"table on page '{pg}': column widths add up to {round(tot)}px, more than the table width {round(pos['width'])}px minus the scrollbar (20px): a horizontal scrollbar and a cut-off last column")
    # chart titles: every chart is '<KPI> by <dimension>' and the titles on a page are unique; the industry badge never overlaps another visual
    for pdir in (rep / "definition" / "pages").glob("*/"):
        seen_t, rects, bad_names = {}, [], set()
        for vj in (pdir / "visuals").glob("*/visual.json"):
            v = json.loads(vj.read_text(encoding="utf-8"))
            vis, pos = v.get("visual", {}), v.get("position", {})
            rects.append((v["name"], vis.get("visualType"), pos))
            if vis.get("visualType") in ("lineChart", "clusteredBarChart", "clusteredColumnChart", "waterfallChart", "barChart") and pos.get("height", 0) > 90:
                tt = ((vis.get("visualContainerObjects", {}).get("title") or [{}])[0].get("properties", {}).get("text", {}).get("expr", {}).get("Literal", {}).get("Value") or "").strip("'")
                if not tt:
                    continue                                   # untitled chart (a tall sparkline)
                if " by " not in tt:
                    err(f"chart title '{tt}' on page '{pages.get(pdir.name, '')}' must read '<KPI> by <dimension>'")
                if tt in seen_t:
                    err(f"duplicate chart title '{tt}' on page '{pages.get(pdir.name, '')}': titles must be unique")
                seen_t[tt] = 1
        if meta.exists():
            for r in roles:
                if r["role"] == "industry badge" and any(vn == r["visual"] for vn, _, _ in rects):
                    b = next(p_ for vn, _, p_ in rects if vn == r["visual"])
                    for vn, vt, p_ in rects:
                        if vn != r["visual"] and vt in ("lineChart", "cardVisual") and p_["x"] < b["x"] + b["width"] and b["x"] < p_["x"] + p_["width"] \
                                and p_["y"] < b["y"] + b["height"] and b["y"] < p_["y"] + p_["height"]:
                            err(f"industry badge '{r['text']}' on page '{pages.get(pdir.name, '')}' overlaps a {vt} (x {round(p_['x'])}, y {round(p_['y'])}): it must sit in free space")
    if n_spark or n_tbl or n_chart_v:
        ok(f"{n_spark} sparkline(s) >= 45px, {n_tbl} table(s) fit their width, no auto subtitle on {n_chart_v} chart/table visual(s)" if not any("sparkline on page" in m or "column widths" in m or "subTitle" in m for l, m in out if l == "ERROR") else "see errors above")
    if catalogue and meta.exists():
        head = C.headline_names(catalogue)             # scorecard and overview carry the headline KPIs (every KPI when none is marked)
        want = [k["name"] for k in catalogue["kpis"] if C.kpi_kind(k) != "contribution" and (head is None or k["name"] in head)]
        sc = {r.get("kpi") or r["text"] for r in roles if r["role"] == "scorecard tile title"}
        ovt = {r.get("kpi") or r["text"] for r in roles if r["role"] == "card/tile title" and r["page"] == "overview"}
        extra = [n for n in sc if head is not None and n not in head]
        if extra:
            err(f"headline rule: non-headline KPI(s) on the scorecard: {', '.join(sorted(extra))}")
        for label, have in (("scorecard", sc), ("overview", ovt)):
            if have:
                miss = [n for n in want if n not in have]
                if miss:
                    err(f"KPI coverage: {len(miss)} catalogue KPI(s) missing from the {label}: {', '.join(miss)} (a KPI must never be dropped silently)")
                else:
                    ok(f"KPI coverage: all {len(want)} {'headline ' if head is not None else ''}KPIs are on the {label}")
    counts = {}
    for pj in (rep / "definition" / "pages").glob("*/page.json"):
        pg = json.loads(pj.read_text(encoding="utf-8"))
        counts[pg["displayName"]] = (pg.get("type") == "Tooltip", len(list((pj.parent / "visuals").glob("*/visual.json"))))
    for name, (tip, n) in counts.items():
        if not tip and n < 8:
            warn(f"page '{name}' has {n} visuals (the configured analyticsDepth asks for 8+ on average)")
    if run_validator:
        exe = shutil.which("powerbi-report-author") or shutil.which("powerbi-report-author.cmd")
        if not exe:
            warn("powerbi-report-author not found: validator skipped")
        else:
            r = subprocess.run([exe, "validate", str(rep)], capture_output=True, text=True, encoding="utf-8")
            try:
                d = json.loads(r.stdout[r.stdout.index("{"):r.stdout.rindex("}") + 1])["data"]
                lvl = "ERROR" if d["errorCount"] else "OK"
                out.append((lvl, f"powerbi-report-author validate: {d['result']}, {d['errorCount']} error(s), {d['warningCount']} warning(s)"))
            except Exception:
                warn("could not parse validator output")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report"); ap.add_argument("--catalogue"); ap.add_argument("--model-measures"); ap.add_argument("--validator", action="store_true")
    a = ap.parse_args(argv)
    res = check(a.report, C.read_model_measures(a.model_measures) if a.model_measures else None, C.load(a.catalogue) if a.catalogue else None, a.validator)
    for lvl, m in res:
        print(f"{lvl:5} {m}")
    n = sum(1 for l, _ in res if l == "ERROR")
    print(f"{n} error(s)")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
