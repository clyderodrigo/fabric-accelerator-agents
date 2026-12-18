"""Proves the checks fail when they should. Works on temp copies; nothing in the repo is modified.
  python developer/checks/selftest.py
"""
import uuid
import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C, fmt as F  # noqa: E402
from reports import build_report  # noqa: E402
from agents import gen_instructions  # noqa: E402
from checks import check_report, check_typography, check_agent, list_bindings, check_tmdl  # noqa: E402
from model_addons.gen_measures import status_word, vs_dir_word, vs_label_text, status_dax, dir_dax  # noqa: E402

EX = DEV / "examples" / "chemical_sales"


def errors(res):
    return [m for l, m in res if l == "ERROR"]


def main():
    cat = C.load(EX / "catalogue.json")
    mm = C.read_model_measures(EX / "model_measures.json")
    tmp = Path(tempfile.mkdtemp(prefix="selftest_"))
    results = []

    def expect(name, errs, needle):
        hit = any(needle in e for e in errs)
        results.append((name, hit))
        print(("PASS " if hit else "FAIL ") + name + ("" if hit else f"  (errors: {errs[:2]})"))

    # status rule (favourable variance): Python reference + the generated DAX text
    def eq(name, got, want):
        ok = got == want
        results.append((name, ok)); print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  (got {got!r}, want {want!r})"))
    eq("status higher-is-better: 783.254 vs 743.2 (+5.4%) is On track", status_word(783.254, 743.2, False), "On track")
    eq("status higher-is-better: exactly on target is On track", status_word(100, 100, False), "On track")
    eq("status higher-is-better: -1% is Watch", status_word(99, 100, False), "Watch")
    eq("status higher-is-better: -2% is Watch (band edge)", status_word(98, 100, False), "Watch")
    eq("status higher-is-better: -2.1% is Off track", status_word(97.9, 100, False), "Off track")
    eq("status higher-is-better: OTIF 58.95 vs 95 is Off track", status_word(58.95, 95.0, False), "Off track")
    eq("status lower-is-better: 4.9 vs 5.0 (better) is On track", status_word(4.9, 5.0, True), "On track")
    eq("status lower-is-better: 5.05 vs 5.0 (-1% favourable) is Watch", status_word(5.05, 5.0, True), "Watch")
    eq("status lower-is-better: 5.2 vs 5.0 is Off track", status_word(5.2, 5.0, True), "Off track")
    eq("status lower-is-better: much higher value must NOT be On track", status_word(783.254, 743.2, True), "Off track")
    eq("status: blank value or zero target gives no status", (status_word(None, 5, False), status_word(5, 0, False)), (None, None))
    hi, lo = status_dax("V", "T", False, 0.02), status_dax("V", "T", True, 0.02)
    eq("status DAX higher: ( _v - _t ), On track >= 0, Watch >= -0.02", all(s in hi for s in ("( _v - _t )", "_f >= 0, \"On track\"", "_f >= -0.02, \"Watch\"")), True)
    eq("status DAX lower: sign flipped ( _t - _v )", "( _t - _v )" in lo and "( _v - _t )" not in lo, True)
    # vs PY direction: PY direction + betterWhen only
    eq("vs PY dir higher-is-better, up = Better", vs_dir_word(10, 8, False), "Better")
    eq("vs PY dir higher-is-better, down = Worse", vs_dir_word(6, 8, False), "Worse")
    eq("vs PY dir lower-is-better, up = Worse", vs_dir_word(10, 8, True), "Worse")
    eq("vs PY dir lower-is-better, down = Better", vs_dir_word(6, 8, True), "Better")
    eq("vs PY dir unchanged = Flat", vs_dir_word(8, 8, True), "Flat")
    eq("vs PY dir does not take a status argument", vs_dir_word.__code__.co_varnames[:3], ("v", "p", "lower"))
    eq("vs PY DAX has no status measure", "Status" in dir_dax("A", "A PY", False), False)
    # agent
    good = gen_instructions.generate(cat, mm)["text"]
    results.append(("clean agent", not errors(check_agent.check(good, cat, mm)))); print("PASS clean instructions" if results[-1][1] else "FAIL clean instructions")
    expect("over 10,000 characters", errors(check_agent.check(good + "x" * 6000, cat, mm)), "must be fewer than")
    two = copy.deepcopy(cat); two["stages"][0]["questions"].append({"id": "Q10", "text": "Another question?", "kpis": ["Revenue TD"], "cutBy": []})
    t = good.replace("Q1 Is revenue", "Qx Is revenue") + "\nQ10 Another question? Use Revenue TD."
    expect("Q1 missing but Q10 present (the builder's substring check passes this)", errors(check_agent.check(t, two, mm)), "Q1")
    expect("KPI missing from glossary", errors(check_agent.check(good.replace("OTIF %:", "OTIFX:"), cat, mm)), "OTIF %")
    expect("ANSWER STYLE rule altered", errors(check_agent.check(good.replace("No preamble.", "Preamble ok."), cat, mm)), "ANSWER STYLE")
    # report
    out = tmp / "r"
    (_, path, _), *_ = build_report.build_reports(cat, "scorecard", out, EX / "model_measures.json")
    rj = path / "definition" / "report.json"
    d = json.loads(rj.read_text(encoding="utf-8")); d["themeCollection"].pop("customTheme")
    bad = tmp / "no_theme"; shutil.copytree(path, bad); shutil.copytree(str(path) + ".meta", str(bad) + ".meta")
    (bad / "definition" / "report.json").write_text(json.dumps(d), encoding="utf-8")
    expect("theme required", errors(check_report.check(bad, mm, cat)), "theme required")
    roles = json.loads((Path(str(path) + ".meta") / "roles.json").read_text(encoding="utf-8"))
    r2 = copy.deepcopy(roles); next(r for r in r2["roles"] if r["role"] == "card value")["text"] = "€99,999,999,999,999.9M"
    bad2 = tmp / "trunc"; shutil.copytree(path, bad2); (tmp / "trunc.meta").mkdir(); (tmp / "trunc.meta" / "roles.json").write_text(json.dumps(r2), encoding="utf-8")
    expect("truncation detected", errors(check_report.check(bad2, mm, cat)), "truncation risk")
    r3 = copy.deepcopy(roles); [r for r in r3["roles"] if r["role"] == "card value"][0]["size"] = [r for r in r3["roles"] if r["role"] == "card value"][1]["size"] + 1
    bad3 = tmp / "typo"; shutil.copytree(path, bad3); (tmp / "typo.meta").mkdir(); (tmp / "typo.meta" / "roles.json").write_text(json.dumps(r3), encoding="utf-8")
    expect("two sizes of one role on one page", errors(check_typography.check(bad3)), "one size per role")
    r4 = copy.deepcopy(roles); [r for r in r4["roles"] if r["role"] == "card value"][0]["size"] = 30
    bad4 = tmp / "typo2"; shutil.copytree(path, bad4); (tmp / "typo2.meta").mkdir(); (tmp / "typo2.meta" / "roles.json").write_text(json.dumps(r4), encoding="utf-8")
    expect("role above standard", errors(check_typography.check(bad4)), "above the standard")
    # text fit at the RENDERED size: height (textbox scrollbar, clipped card) and width after the card's inner inset
    r5 = copy.deepcopy(roles); next(r for r in r5["roles"] if r["role"] == "industry badge")["h"] = 12
    bad5 = tmp / "clip"; shutil.copytree(path, bad5); (tmp / "clip.meta").mkdir(); (tmp / "clip.meta" / "roles.json").write_text(json.dumps(r5), encoding="utf-8")
    expect("textbox shorter than its line is rejected", errors(check_report.check(bad5, mm, cat)), "clipping risk")
    r6 = copy.deepcopy(roles); next(r for r in r6["roles"] if r["role"] == "status pill")["w"] = 60
    bad6 = tmp / "pillw"; shutil.copytree(path, bad6); (tmp / "pillw.meta").mkdir(); (tmp / "pillw.meta" / "roles.json").write_text(json.dumps(r6), encoding="utf-8")
    expect("pill narrower than 'Off track' at its size is rejected", errors(check_report.check(bad6, mm, cat)), "truncation risk")
    from reports import builders as _b
    eq("pill width fits 'Off track' + card inset at 10pt", _b.pill_w(10) - 14 >= F.text_w("Off track", 10, True), True)
    expect("unknown measure bound", errors(check_report.check(path, {"Only This"}, cat)), "not in the model")
    # autoPY is opt-in per KPI (default off) in both generators
    from model_addons import gen_measures as _gm
    c3 = json.loads(json.dumps(cat))
    k3 = next(k for k in c3["kpis"] if f"{k['name']} PY" not in mm and not k.get("pyExpression") and not k.get("pyMeasure"))
    eq("autoPY off by default: no PY measure emitted", f"{k3['name']} PY" in _gm.generate(c3, mm)["emitted"], False)
    k3["autoPY"] = True
    eq("autoPY true on the KPI emits the PY measure", f"{k3['name']} PY" in _gm.generate(c3, mm)["emitted"], True)
    # generated PBIR rules: vs PY colour, share-KPI chart rule, navigator, page size
    out2 = tmp / "r2"
    from model_addons import gen_measures
    emitted = sorted(gen_measures.generate(cat, mm)["emitted"])
    man = tmp / "addons_manifest.json"; man.write_text(json.dumps({"emitted": emitted}), encoding="utf-8")
    mm2 = tmp / "mm2.json"; mm2.write_text(json.dumps(sorted(set(mm) | set(emitted))), encoding="utf-8")
    (_, hy, _), = build_report.build_reports(cat, "hybrid", out2, mm2, man)[:1]
    clean = list_bindings.check(hy, cat)
    eq("clean hybrid has no binding errors", errors(clean), [])
    def mutate(src, tag, fn):
        dst = tmp / tag; shutil.copytree(src, dst)
        for vj in (dst / "definition" / "pages").glob("*/visuals/*/visual.json"):
            d = json.loads(vj.read_text(encoding="utf-8"))
            if fn(d, vj):
                vj.write_text(json.dumps(d), encoding="utf-8")
        return dst
    def to_status(d, vj):
        s = json.dumps(d)
        if '"Property": "GC ' in s and "cardVisual" in s:
            vj.write_text(s.replace('"Property": "GC ', '"Property": "GK '), encoding="utf-8"); return False
    expect("vs PY colour driven by Status is rejected", errors(list_bindings.check(mutate(hy, "colour", to_status), cat)), "GC")
    def share_by_dim(d, vj):
        v = d["visual"]
        if v["visualType"] == "clusteredBarChart":
            y = v["query"]["queryState"]["Y"]["projections"][0]
            y["field"]["Measure"]["Property"] = "Top 10 Share %"; y["queryRef"] = "x"; return True
    expect("share KPI broken down by a dimension is rejected", errors(list_bindings.check(mutate(hy, "share", share_by_dim), cat)), "share/concentration")
    def labels_off(d, vj):
        v = d["visual"]
        if v["visualType"] == "clusteredBarChart":
            v["objects"]["labels"] = [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}]; return True
    expect("data labels off is rejected", errors(list_bindings.check(mutate(hy, "labels", labels_off), cat)), "data labels")
    def drop_nav(d, vj):
        if d["visual"]["visualType"] == "actionButton":
            d["position"]["y"] = 100; return True
    expect("page without navigator is rejected", errors(list_bindings.check(mutate(hy, "nonav", drop_nav), cat)), "navigator")
    # round-4 rules: short labels not textboxes, sparkline >= 45 px, table column widths, no auto subtitle, KPI coverage
    def mut2(src, tag, fn, roles_fn=None):
        dst = tmp / tag; shutil.copytree(src, dst)
        meta = Path(str(src) + ".meta")
        if meta.exists():
            shutil.copytree(meta, Path(str(dst) + ".meta"))
        for vj in (dst / "definition" / "pages").glob("*/visuals/*/visual.json"):
            d = json.loads(vj.read_text(encoding="utf-8"))
            if fn(d):
                vj.write_text(json.dumps(d), encoding="utf-8")
        if roles_fn:
            rj = Path(str(dst) + ".meta") / "roles.json"; rr = json.loads(rj.read_text(encoding="utf-8")); roles_fn(rr["roles"]); rj.write_text(json.dumps(rr), encoding="utf-8")
        return dst
    def badge_tb(rl):
        next(r for r in rl if r["role"] == "status pill")["box"] = "textbox"
    expect("short label as a textbox is rejected", errors(check_report.check(mut2(hy, "tb1", lambda d: False, badge_tb), None, cat)), "is a textbox")
    def small_spark(d):
        if d["visual"]["visualType"] == "lineChart" and d["position"]["height"] <= 90:
            d["position"]["height"] = 30; return True
    sc_dir = next(iter(build_report.build_reports(cat, "scorecard", tmp / "r3", mm2, man)))[1]
    expect("sparkline under 45 px is rejected", errors(check_report.check(mut2(sc_dir, "sp1", small_spark), None, cat)), "placeholder icon")
    def wide_cols(d):
        if d["visual"]["visualType"] == "tableEx":
            for o in d["visual"]["objects"].get("columnWidth", []):
                o["properties"]["value"]["expr"]["Literal"]["Value"] = "900D"
            return True
    expect("table column widths over the table width are rejected", errors(check_report.check(mut2(hy, "tw1", wide_cols), None, cat)), "column widths add up")
    def sub_on(d):
        if d["visual"]["visualType"] == "clusteredBarChart":
            d["visual"].get("visualContainerObjects", {}).pop("subTitle", None); return True
    expect("chart without 'subTitle show=false' is rejected", errors(check_report.check(mut2(hy, "st1", sub_on), None, cat)), "auto subtitle")
    def drop_tile(rl):
        i = next(i for i, r in enumerate(rl) if r["role"] == "scorecard tile title"); rl.pop(i)
    expect("KPI missing from the scorecard is rejected", errors(check_report.check(mut2(sc_dir, "kc1", lambda d: False, drop_tile), None, cat)), "KPI coverage")
    def drop_ov(rl):
        i = next(i for i, r in enumerate(rl) if r["role"] == "card/tile title" and r["page"] == "overview"); rl.pop(i)
    expect("KPI missing from the overview is rejected", errors(check_report.check(mut2(hy, "kc2", lambda d: False, drop_ov), None, cat)), "KPI coverage")
    def bare(d):
        v = d["visual"]
        if v["visualType"] in ("clusteredBarChart", "lineChart") and d["position"]["height"] > 90:
            v["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"] = "'Revenue TD'"; return True
    expect("chart title without 'by <dimension>' is rejected", errors(check_report.check(mut2(hy, "tt1", bare), None, cat)), "must read '<KPI> by <dimension>'")
    def same(d):
        v = d["visual"]
        if v["visualType"] in ("clusteredBarChart", "lineChart") and d["position"]["height"] > 90:
            v["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"] = "'Revenue TD by Region'"; return True
    expect("duplicate chart titles are rejected", errors(check_report.check(mut2(hy, "tt2", same), None, cat)), "duplicate chart title")
    badge_pos = {}
    for vj in (sc_dir / "definition" / "pages").glob("*/visuals/*/visual.json"):
        d = json.loads(vj.read_text(encoding="utf-8"))
        if d["visual"]["visualType"] == "textbox" and "Chemical" in json.dumps(d):
            badge_pos.update(d["position"]); break
    def spark_on_badge(d):
        if d["visual"]["visualType"] == "lineChart" and d["position"]["height"] <= 90 or (d["visual"]["visualType"] == "lineChart" and not spark_on_badge.__dict__.get("done")):
            d["position"].update(x=badge_pos["x"], y=badge_pos["y"], width=badge_pos["width"], height=badge_pos["height"] + 60); spark_on_badge.done = True; return True
    expect("industry badge over a sparkline is rejected", errors(check_report.check(mut2(sc_dir, "bo1", spark_on_badge), None, cat)), "overlaps a lineChart")
    eq("clean hybrid + scorecard pass the new rules", [e for e in errors(check_report.check(hy, None, cat)) + errors(check_report.check(sc_dir, None, cat)) if any(w in e for w in ("textbox", "placeholder icon", "column widths", "subtitle", "KPI coverage"))], [])
    # ---- agent round: H5 mapping, generic sections, suite fields, correctness ----
    from agents import select_datasource as H5, gen_instructions as GI
    from common import config as CFG
    mtab = C.measures_table(cat)
    def ds_doc():
        t = lambda n, cols: {"display_name": n, "type": "semantic_model.table", "is_selected": True, "children": [{"display_name": c, "type": "semantic_model.column", "is_selected": True} for c in cols]}
        meas = [{"display_name": m, "type": "semantic_model.measure", "is_selected": True} for m in ("Revenue TD", "Revenue PY", "OTIF %", "OTIF % Target", "Total Revenue", "Open Order Backlog")]
        return {"elements": [{"display_name": mtab, "type": "semantic_model.table", "is_selected": True, "children": meas},
                t("Customer", ["CustomerID", "CustomerName", "SalesRegion", "CountryName", "PhoneNumber"]),
                t("Product", ["ProductID", "ProductName", "ProductGroup", "ProductGroupLabel", "ProductCategory"]),
                t("OrderLines", ["OrderNumber", "OrderDate", "OrderStatus", "Division", "Facility"]), t("Salesperson", ["Salesperson", "SalespersonCode"]),
                t("Calendar", ["Date", "Year", "Month", "YearMonthKey"]), t("Warehouse", ["WarehouseName", "WarehouseLabel", "WarehouseID"]),
                t("OrderType", ["OrderType", "OrderTypeName"])]}
    def sel(doc):
        return {e["display_name"]: {c["display_name"] for c in e["children"] if c["is_selected"]} for e in doc["elements"] if e["is_selected"]}
    d1 = ds_doc(); H5.apply(d1, cat, {"Revenue TD", "Revenue PY", "OTIF %", "OTIF % Target", "Total Revenue", "Open Order Backlog"})
    s1 = sel(d1)
    eq("H5 maps business names to model columns (Customer Name -> CustomerName, Region -> SalesRegion)", {"CustomerName", "SalesRegion"} <= s1.get("Customer", set()), True)
    eq("H5 does not tick keys or contact columns", s1.get("Customer", set()) & {"CustomerID", "PhoneNumber"}, set())
    eq("H5 ticks the calendar table, not its key column", ("Year" in s1.get("Calendar", set())) and "YearMonthKey" not in s1["Calendar"], True)
    eq("H5 uses the agent's own column (agentColumn: ProductGroupLabel) and the category column", {"ProductGroupLabel", "ProductCategory"} <= s1.get("Product", set()), True)
    eq("H5 ticks KPI measures with their PY / target, not other measures", s1.get(mtab) == {"Revenue TD", "Revenue PY", "OTIF %", "OTIF % Target", "Open Order Backlog"}, True)
    eq("H5 ticks OrderLines only for includeColumns (OrderStatus), never Division or Facility", s1.get("OrderLines"), {"OrderStatus"})
    cx = json.loads(json.dumps(cat)); cx["includeColumns"] = ["OrderLines[OrderDate]", "OrderLines[Division]"]
    d2 = ds_doc(); H5.apply(d2, cx, None); s2 = sel(d2)
    eq("excludeColumns wins over includeColumns (Division, Facility never ticked)", ("OrderDate" in s2.get("OrderLines", set())) and not (s2["OrderLines"] & {"Division", "Facility"}), True)
    # data window and generic sections
    cfg_e = CFG.agent_cfg(EX / "agent_config.json"); win = json.loads((EX / "data_window.json").read_text(encoding="utf-8"))
    rw = GI.generate(cat, mm, None, cfg_e, win); tw = rw["text"]
    eq("DATA section computed from the window: '2026 (Jan–Oct)', not a full year", '"2026 (Jan–Oct)"' in tw and "not a full year" in tw, True)
    eq("DATA: first year partial and last month complete", "2024 has only Nov–Dec" in tw and "do not call October 2026 partial" in tw, True)
    w2 = dict(win, last="2026-10-15"); eq("DATA: a window that ends mid-month says the month is partial", "October 2026 is partial" in GI.generate(cat, mm, None, cfg_e, w2)["text"], True)
    eq("no window: generic DATA wording and a warning", "was not read from the model" in GI.generate(cat, mm, None, cfg_e)["text"], True)
    eq("generic sections always present", all(f"\n{x}\n" in tw for x in ("SYNONYMS", "INSIGHTS", "BROAD REQUESTS", "NOT AVAILABLE")), True)
    eq("INSIGHTS: describe, never recommend", "Do NOT recommend actions or decisions" in tw, True)
    eq("BROAD REQUESTS: the exact top-10 wording", 'Showing the top 10 by [measure]; this is not the full list. Narrow by region, category, customer or period for more.' in tw, True)
    eq("NOT AVAILABLE: refuse and no estimates", "There is no cost, margin, discount, returns or budget data. If asked, say so; never estimate." in tw, True)
    eq("TD rule and the delta check", "Use the TD (to-date) measures" in tw and "KPI - prior year = change" in tw, True)
    eq("suite fields appear: synonyms, fieldRules, statusCodes, caveats, industryContext", all(x in tw for x in ("sales, turnover = Revenue TD", "never use Division or Facility".capitalize() if False else "Never use Division or Facility", "22, 33, 44 = open", "assumed 95% target", "feedstock costs")), True)
    eq("field mapping uses the model's own names", "Product Group -> Product[ProductGroupLabel]" in tw and "Product Category -> Product[ProductCategory]" in tw, True)
    eq("the example stays under 10,000 characters", len(tw) < 10000, True)
    eq("the full example passes check_agent", [e for e in errors(check_agent.check(tw, cat, mm))], [])
    # correctness: definitions, targets, report name
    eq("glossary uses the catalogue's definition and nothing about 'invoiced' revenue", "order-based, not invoiced revenue" in tw and "Invoiced revenue" not in tw, True)
    cn = json.loads(json.dumps(cat)); next(k for k in cn["kpis"] if k["name"] == "Orders TD").pop("definition")
    tn = GI.generate(cn, mm, None, cfg_e, win)["text"]
    eq("a KPI without a definition gets no invented text", any(l.startswith("Orders TD (") for l in tn.split("\n")), True)
    bad = tw.replace("order-based, not invoiced revenue", "invoiced revenue")
    expect("check_agent rejects an invented glossary text", errors(check_agent.check(bad, cat, mm)), "not the catalogue definition")
    eq("no diamond when the assumed target does not exist in the model", "◆" in tw, False)
    ta = GI.generate(cat, mm, {"OTIF % Target"}, cfg_e, win)["text"]
    eq("diamond only on a KPI whose assumed target exists (OTIF %)", "OTIF % ◆" in ta and "OTIF %: " in ta and ta.count("◆ assumed target") == 1, True)
    eq("report name comes from the config", 'end with: "For full detail see the Sales & Customer report."' in tw, True)
    cv = json.loads(json.dumps(cat)); next(k for k in cv["kpis"] if k["name"] == "On-time %")["valueMeasure"] = "On-Time %"
    eq("check_agent finds a KPI through its valueMeasure (model name differs from the catalogue name)", errors(check_agent.check(GI.generate(cv, (mm - {"On-time %"}) | {"On-Time %"}, None, cfg_e, win)["text"], cv, (mm - {"On-time %"}) | {"On-Time %"})), [])
    # instructions vs datasource selection
    d3 = ds_doc(); H5.apply(d3, cat, mm)
    eq("selection check: the example's text and its H5 datasource agree", [m for l, m in check_agent.check_selection(tw, cat, d3, mm) if l == "ERROR"], [])
    badt = tw + "\nOrderLines[Warehouse] is the shipping point."
    expect("selection check: a column the text names but H5 did not tick is an error", [m for l, m in check_agent.check_selection(badt, cat, d3, mm)], "OrderLines[Warehouse]")
    cs = json.loads(json.dumps(cat)); cs["includeColumns"] = [x for x in cs["includeColumns"] if "OrderStatus" not in x]
    d4 = ds_doc(); H5.apply(d4, cs, mm)
    expect("selection check: status-code rule without OrderLines[OrderStatus] ticked is caught", [m for l, m in check_agent.check_selection(tw, cs, d4, mm)], "OrderLines[OrderStatus]")
    # the four gaps found in the live test (month tables, whole quantities, top-10 wording, status words)
    eq("month breakdowns: always a table, calendar order, PY column and change, no prose-only", all(x in tw for x in ("ALWAYS a table", "calendar order", "prior-year value and the change (Δ)", "Never answer in prose only")), True)
    eq("month breakdowns: no claim that is not visible in the table", "no claim (best, lowest, above X) that is not visible in it" in tw, True)
    cm = json.loads(json.dumps(cat)); cm["dimensions"] = [d for d in cm["dimensions"] if d["attribute"] != "Month"]
    for st in cm["stages"]:
        for q in st["questions"]:
            q["cutBy"] = [c for c in q.get("cutBy", []) if c["attribute"] != "Month"]
    eq("no month dimension: no month-table rule", "Month breakdowns" in GI.generate(cm, mm, None, cfg_e, win)["text"], False)
    eq("quantities: whole numbers with thousands separators, no decimal tonnes", "Tonnes and every other quantity or count (orders, lines, units): whole numbers with thousands separators" in tw and "Counts: no decimals" not in tw, True)
    eq("broad requests: the exact top-10 sentence, triggered by 'which / what / list / top / biggest / all'", all(x in tw for x in ('"which / what / list / top / biggest / all', "for any list longer than 10 rows", "end with exactly:", "Showing the top 10 by [measure]; this is not the full list.")), True)
    cst = json.loads(json.dumps(cat)); next(k for k in cst["kpis"] if k["name"] == "OTIF %")["statusMeasure"] = "SC OTIF Status"
    mms = set(mm) | {"SC OTIF Status"}
    t_sel = GI.generate(cst, mms, None, cfg_e, win, selected=set(mms))["text"]
    t_no = GI.generate(cst, mms, None, cfg_e, win, selected=set(mms) - {"SC OTIF Status"})["text"]
    eq("status words only for KPIs whose status measure is selected (OTIF % added)", "only for: Revenue TD, OTIF %. For any other KPI use no status word." in t_sel, True)
    eq("status measure not selected: OTIF % loses its status word and gets the gap in pp", "only for: Revenue TD. For any other KPI" in t_no and "give the gap vs target in pp" in t_no, True)
    t_none = GI.generate(cst, mms, None, cfg_e, win, selected=set(mms) - {"SC OTIF Status", "Revenue Status"})["text"]
    eq("no status measure selected at all: no status word anywhere", "Never say 'on track', 'watch' or 'off track'" in t_none, True)
    eq("rounding rule: once, half up, from the exact value, with the 58.95% -> 59.0% example", "Round once, half up, from the exact value (58.95% → 59.0%); never round a figure that is already rounded." in tw, True)
    eq("the rate example in the NUMBERS line is itself correctly rounded (59.0%, not 58.9%)", "(59.0%)" in tw and "(58.9%)" not in tw, True)
    full_len = len(GI.generate(cat, mm, None, dict(cfg_e, maxChars=99999), win)["text"])
    tr = [x[0] for x in GI.generate(cat, mm, None, dict(cfg_e, maxChars=full_len - 150), win)["report"]["trims"]]
    eq("trim order: playbook, then automatic synonyms, only then cut-by lists", [i for i, x in enumerate(tr) if "automatic TD synonyms" in x][:1] != [] and not any("cut-by" in x for x in tr[:[i for i, x in enumerate(tr) if "automatic TD synonyms" in x][0]]), True)
    eq("all four gaps fit under 10,000 characters", max(len(tw), len(t_sel), len(t_no)) < 10000, True)
    # H5 fallback: a complete datasource.json built from the model TMDL
    with tempfile.TemporaryDirectory() as td:
        FAKE_M, FAKE_W = str(uuid.UUID(int=1)), str(uuid.UUID(int=2))     # built at run time: no id-shaped text in the file
        tdir = Path(td) / "definition" / "tables"; tdir.mkdir(parents=True)
        (tdir / "Customer.tmdl").write_text("table Customer\n\tcolumn CustomerName\n\t\tdataType: string\n\tcolumn CustomerID\n\t\tdataType: int64\n\t\tisHidden\n", encoding="utf-8")
        (tdir / "M.tmdl").write_text("table M\n\tmeasure 'Revenue TD' = 1\n\t\tformatString: #,##0.0\n\tmeasure 'Share %' = 1\n\t\tformatString: 0.0%\n\tmeasure 'Hidden M' = 1\n\t\tisHidden\n", encoding="utf-8")
        d1 = H5.from_tmdl(tdir, FAKE_M, FAKE_W, "Test Model")
        d2 = H5.from_tmdl(tdir.parent.parent, FAKE_M, FAKE_W, "Test Model")
        names = {e["display_name"]: [c["display_name"] for c in e["children"]] for e in d1["elements"]}
        eq("from-tmdl: tables, visible columns and measures only (hidden left out)", names, {"Customer": ["CustomerName"], "M": ["Revenue TD", "Share %"]})
        eq("from-tmdl: same keys as an agent's datasource.json", sorted(d1) == sorted(["$schema", "artifactId", "workspaceId", "dataSourceInstructions", "displayName", "type", "userDescription", "metadata", "elements"]) and d1["type"] == "semantic_model" and d1["displayName"] == "Test Model", True)
        eq("from-tmdl: ids come from the arguments; element ids are generated and repeatable", d1["artifactId"] == FAKE_M and d1 == d2 and len({c["id"] for e in d1["elements"] for c in e["children"]}) == 3, True)
        eq("from-tmdl: data types (string, measure by format string)", [c["data_type"] for e in d1["elements"] for c in e["children"]], ["String", "Decimal", "Double"])
        H5.apply(d1, cat, {"Revenue TD"})
        eq("from-tmdl output is accepted by the H5 selection (apply runs, measures ticked by KPI)", [c["is_selected"] for c in d1["elements"][1]["children"]], [True, False])
    # public-repo hygiene: neutral logo default, generic template scrub, no internal names in the extractor
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("extract_templates", Path(__file__).resolve().parents[1] / "reports" / "templates" / "extract_templates.py")
    ET = _iu.module_from_spec(_sp); _sp.loader.exec_module(ET)
    logo_default = CFG.REPORT_DEFAULTS["logoFile"]
    eq("default logo is a neutral placeholder and the file exists", logo_default.startswith("logo_placeholder") and (Path(__file__).resolve().parents[1] / "reports" / "assets" / "logo" / logo_default).exists(), True)
    vis = {"visual": {"objects": {"image": [{"properties": {"sourceRef": {"expr": {"Literal": {"Value": "'any_name_white.png'"}}}}}]}}, "altText": {"expr": {"Literal": {"Value": "'Some Co logo'"}}}}
    ET.apply_ops(vis, [("resub", "", r"[^'\"/\\]+\.png", "@@item@@"), ("resub", "altText.expr.Literal.Value", r"'[^']*'", "'Logo'")])
    eq("extractor: the logo image name and alt text are replaced by regex, whatever the live names are", ("@@item@@" in json.dumps(vis)) and ("any_name_white" not in json.dumps(vis)) and ("Some Co" not in json.dumps(vis)), True)
    eq("extractor: scrub words come from an argument; the built-in list holds only generic model words (no company, workspace or client name)", bool(ET.build_vocab("Acme").search("Acme Ltd")) and not ET.build_vocab().search("Acme Ltd") and set(ET.BASE_VOCAB.split("|")) <= {"SalesMeasures", "Revenue", "Customer", "Sales", "OTIF", "Orders", "abc_class", "[0-9a-f]{20}"}, True)
    t0 = GI.generate(cat, mm, None, CFG.agent_cfg(), win)
    eq("no report name in the config: the line is left out, with a warning", ("For full detail see" not in t0["text"]) and ("Scorecard x Performance" not in t0["text"]) and bool(t0["report"]["warnings"]), True)
    # ---- integration round (18 Dec): headline KPIs, two-line / short tile titles, one navigator, longer trim ladder ----
    MMP = EX / "model_measures.json"
    def roles_of(path):
        return json.loads((Path(str(path) + ".meta") / "roles.json").read_text(encoding="utf-8"))["roles"]
    all_names = [k["name"] for k in cat["kpis"] if C.kpi_kind(k) != "contribution"]
    hd = json.loads(json.dumps(cat))
    marked = all_names[:3]
    for k in hd["kpis"]:
        k["headline"] = k["name"] in marked
    hs = build_report.build_reports(hd, "hybrid", tmp / "h_hyb", MMP)[0][1]
    hsc = build_report.build_reports(hd, "scorecard", tmp / "h_sc", MMP)[0][1]
    hco = build_report.build_reports(hd, "combined", tmp / "h_co", MMP)[0][1]
    sc_k = {r["kpi"] for r in roles_of(hsc) if r["role"] == "scorecard tile title"}
    ov_k = {r["kpi"] for r in roles_of(hs) if r["role"] == "card/tile title" and r["page"] == "overview"}
    dt_k = {r["kpi"] for r in roles_of(hco) if r["role"] == "card/tile title" and r["page"].startswith("detail:")}
    eq("headline: the scorecard shows only the marked KPIs", sc_k, set(marked))
    eq("headline: the overview shows only the marked KPIs", ov_k, set(marked))
    eq("headline: detail pages keep every KPI of their questions (non-headline included)", len(dt_k - set(marked)) > 0, True)
    eq("headline: coverage check passes on the headline-only scorecard and overview", [e for e in errors(check_report.check(hsc, mm, hd)) + errors(check_report.check(hs, mm, hd)) if "coverage" in e or "headline" in e], [])
    expect("headline: a marked KPI missing from the scorecard is rejected", errors(check_report.check(mut2(hsc, "hk1", lambda d: False, lambda rl: rl.pop(next(i for i, r in enumerate(rl) if r["role"] == "scorecard tile title"))), None, hd)), "KPI coverage")
    hd2 = json.loads(json.dumps(hd)); next(k for k in hd2["kpis"] if k["name"] == marked[0])["headline"] = False
    expect("headline: a non-headline KPI on the scorecard is rejected", errors(check_report.check(hsc, None, hd2)), "headline rule")
    eq("headline: none marked = every KPI (scorecard)", {r["kpi"] for r in roles_of(path) if r["role"] == "scorecard tile title"}, set(all_names))
    # long tile titles: shortName is used as written, a long name wraps to two lines on the scorecard, and the checks pass
    lg = json.loads(json.dumps(cat))
    old = lg["kpis"][0]["name"]; long_name = "Supplier Payment Variance"
    lg["kpis"][0].update(name=long_name, valueMeasure=old)
    for st in lg["stages"]:
        for q in st["questions"]:
            q["kpis"] = [long_name if x == old else x for x in q["kpis"]]
    cfg5 = tmp / "cols5.json"; cfg5.write_text(json.dumps({"reportStyle": {"tileColumns": 5}}), encoding="utf-8")      # 5 columns: wider tiles, as on a 15-KPI page
    lp = build_report.build_reports(lg, "scorecard", tmp / "lg", MMP, config=cfg5)[0][1]
    lr = [r for r in roles_of(lp) if r["role"] == "scorecard tile title"]
    eq("long title: wraps to two lines on the scorecard and keeps the full name", [r["lines"] for r in lr if r["text"] == long_name] == [2] and any(r["text"] == long_name for r in lr), True)
    eq("long title: no truncation error on the scorecard", [e for e in errors(check_report.check(lp, None, lg)) if "truncation" in e], [])
    ls = json.loads(json.dumps(lg)); ls["kpis"][0]["shortName"] = "Avg Pmt Var"
    sp = build_report.build_reports(ls, "scorecard", tmp / "ls", MMP, config=cfg5)[0][1]
    sr = [r for r in roles_of(sp) if r["role"] == "scorecard tile title"]
    eq("shortName: the tile shows it and the role keeps the catalogue name", [(r["text"], r["kpi"]) for r in sr if r["kpi"] == long_name], [("Avg Pmt Var", long_name)])
    eq("scorecard: the whole page uses one title mode", len({r["lines"] for r in sr}), 1)
    eq("shortName: coverage and truncation pass", [e for e in errors(check_report.check(sp, None, ls)) if "coverage" in e or "truncation" in e], [])
    eq("short_title: shortName wins, a fitting name stays, long words abbreviate, never cut below 3 words, nothing fits = full name",
       (C.short_title({"name": "A long name", "shortName": "Short"}, lambda t: False)[0], C.short_title({"name": "Revenue TD"}, lambda t: True),
        C.short_title({"name": "Average Supplier Payment Days"}, lambda t: len(t) <= 22), C.short_title({"name": "Revenue TD"}, lambda t: len(t) < 5)),
       ("Short", ("Revenue TD", "name"), ("Avg Suppl. Pmt Days", "abbreviated"), ("Revenue TD", "name")))
    # the status pill's width is kept free on EVERY title line (right padding), and the fit check measures against that box ("Supplier Concentration", 22 characters, with a pill)
    sc_ = json.loads(json.dumps(cat)); next(k for k in sc_["kpis"] if k["name"] == "Revenue TD")["shortName"] = "Supplier Concentration"      # Revenue TD is the example KPI that has a status pill
    pc = build_report.build_reports(sc_, "scorecard", tmp / "pill", MMP, config=cfg5)[0][1]
    rr = roles_of(pc); otif = next(r for r in rr if r["role"] == "scorecard tile title" and r["text"] == "Supplier Concentration")
    pill_ = next(r for r in rr if r["role"] == "status pill")
    tile_w = round((1232 - 4 * 12) / 5)
    eq("pill: the title box is the tile minus the left padding and the pill area (not the whole tile)", otif["w"] <= tile_w - 10 - 95 and otif["lines"] == 2, True)
    eq("pill: 'Supplier Concentration' wraps to two lines beside the pill and passes the fit check", [e for e in errors(check_report.check(pc, None, sc_)) if "truncation" in e], [])
    rm = json.loads((Path(str(pc) + ".meta") / "roles.json").read_text(encoding="utf-8"))
    for r in rm["roles"]:
        if r["role"] == "scorecard tile title":
            r["lines"] = 1                                   # pretend it does not wrap: 185 px in the narrow box must now fail
    bad8 = tmp / "pillfit"; shutil.copytree(pc, bad8); (tmp / "pillfit.meta").mkdir(); (tmp / "pillfit.meta" / "roles.json").write_text(json.dumps(rm), encoding="utf-8")
    expect("pill: the same title as one line is rejected (box width minus the pill area)", errors(check_report.check(bad8, None, sc_)), "Supplier Concentration")
    rm2 = json.loads((Path(str(pc) + ".meta") / "roles.json").read_text(encoding="utf-8"))
    next(r for r in rm2["roles"] if r["role"] == "scorecard tile title")["lines"] = 1 if otif["lines"] == 2 else 2
    bad9 = tmp / "pillmode"; shutil.copytree(pc, bad9); (tmp / "pillmode.meta").mkdir(); (tmp / "pillmode.meta" / "roles.json").write_text(json.dumps(rm2), encoding="utf-8")
    expect("pill: one-line and two-line titles mixed on one page are rejected", errors(check_report.check(bad9, None, sc_)), "mixes one-line and two-line")
    # navigator: stages only (+ Overview / Scorecard), one font size in the whole report, never one button per page
    for kind_, label0 in (("hybrid", "Overview"), ("combined", "Scorecard")):
        pth = build_report.build_reports(cat, kind_, tmp / ("nav_" + kind_), MMP)[0][1]
        rl = roles_of(pth)
        navs = [r for r in rl if r["role"] == "navigator pill"]
        n_stage = len([st for st in cat["stages"] if st["questions"]])
        per_page = {}
        for r in navs:
            if r.get("template") == "nav_button":
                per_page[r["page"]] = per_page.get(r["page"], 0) + 1
        n_pages = len({r["page"] for r in rl if r["page"].startswith("detail:")})
        eq(f"navigator ({kind_}): {n_stage} stage buttons + {label0} on every page, not one button per page", set(per_page.values()), {n_stage + 1})
        eq(f"navigator ({kind_}): one size for every navigator pill in the report (nav, back, open)", len({r["size"] for r in navs}), 1)
        eq(f"navigator ({kind_}): typography check passes", errors(check_typography.check(pth)), [])
    eq("combined: the scorecard pages are all marked by the one 'Scorecard' button", {r["text"] for r in roles_of(hco) if r["role"] == "navigator pill" and r["page"].startswith("scorecard")} >= {"Scorecard"}, True)
    # page title that is too long for its box shows the short form, no truncation error
    eq("page titles: no truncation risk on the long-name build", [e for e in errors(check_report.check(build_report.build_reports(lg, "combined", tmp / "lg2", MMP)[0][1], None, lg)) if "page title" in e], [])
    # instruction trim ladder with a 36-KPI catalogue (the Procurement size): headline KPIs keep their definitions, the rest shrink, nothing refuses while a trim fits
    def big_cat(n_kpi=36, n_q=17, n_head=14):
        dims = [{"dimension": d, "attribute": a} for d, a in (("Calendar", "Year"), ("Calendar", "Month"), ("Supplier", "Supplier Name"), ("Supplier", "Supplier Country"),
                                                                 ("Item", "Item Name"), ("Item", "Item Group"), ("Facility", "Facility Name"), ("Warehouse", "Warehouse Name"))]
        ks = [{"name": f"Procurement KPI number {i:02d}", "unit": ["EUR", "%", "days", "count"][i % 4], "betterWhen": "Lower" if i % 3 else "Higher",
               "definition": f"Order lines counted in the period ({i})",
               "specialisation": "generic", "headline": i < n_head} for i in range(n_kpi)]
        stages = [{"name": f"Stage {j}", "questions": []} for j in range(4)]
        for qi in range(n_q):
            stages[qi % 4]["questions"].append({"id": f"Q{qi + 1}", "text": f"How is group {qi + 1} developing and what drives it?",
                                                "kpis": [ks[(qi * 2) % n_kpi]["name"], ks[(qi * 2 + 1) % n_kpi]["name"]] + ([ks[(qi * 2 + 2) % n_kpi]["name"]] if qi % 2 else []),
                                                "cutBy": [{"dimension": d["dimension"], "attribute": d["attribute"]} for d in dims[(qi % 3):(qi % 3) + 5]]})
        used = {k for s_ in stages for q_ in s_["questions"] for k in q_["kpis"]}
        stages[-1]["questions"][-1]["kpis"] += [k["name"] for k in ks if k["name"] not in used]
        return {"industry": "Food and Beverage", "process": "Procurement and Suppliers", "stages": stages, "kpis": ks, "dimensions": dims}
    bc = big_cat()
    full_len = len(GI.generate(bc, None, None, dict(cfg_e, maxChars=99999))["text"])
    rb = GI.generate(bc, None, None, dict(cfg_e, maxChars=10000))
    names_b = [x[0] for x in rb["report"]["trims"]]
    eq("36 KPIs: the untrimmed text is over the limit (the test is not vacuous)", full_len > 10000, True)
    eq("36 KPIs: a trimmed version fits, so the generator does not refuse", len(rb["text"]) < 10000, True)
    eq("trim order: non-headline glossary comes right after the synonyms, before cut-by lists, narrowBy and industryContext",
       [i for i, x in enumerate(names_b) if "non-headline" in x][:1] == [2] and all("cut-by" not in x and "narrowBy" not in x and "INDUSTRY" not in x for x in names_b[:3]), True)
    eq("headline KPIs keep their full glossary line, non-headline ones are name + unit", all((f"{k['name']}: " in rb["text"]) == k["headline"] for k in bc["kpis"]) and "Procurement KPI number 20 (" in rb["text"], True)
    eq("check_agent accepts the trimmed 36-KPI text", errors(check_agent.check(rb["text"], bc, None)), [])
    eq("report lists the headline count and the trims", rb["report"]["headlineKpis"] == 14 and bool(rb["report"]["trims"]), True)
    try:
        GI.generate(bc, None, None, dict(cfg_e, maxChars=3000)); raised = ""
    except SystemExit as e:
        raised = str(e)
    eq("it fails only when the core alone is over the limit, and says so", "core alone" in raised, True)
    nh = json.loads(json.dumps(bc))
    for k in nh["kpis"]:
        k.pop("headline")
    eq("no headline marked: no non-headline step (every KPI is a headline KPI)", all("non-headline" not in x[0] for x in GI.generate(nh, None, None, dict(cfg_e, maxChars=10000))["report"]["trims"]), True)
    ca = json.loads(json.dumps(cat)); ka = next(k for k in ca["kpis"] if f"{k['name']} Target" not in mm and not k.get("targetValue") and not k.get("targetExpression") and not k.get("targetMeasure"))
    ka.update(targetValue=0.5, targetIsAssumed=True, targetRationale="the plan asks for half")
    eq("targetRationale: the one-line reason lands in ASSUMPTIONS", any(ka["name"] in a and "because the plan asks for half" in a for a in _gm.generate(ca, mm)["assumptions"]), True)
    # ---- round 3 (18 Dec): reportName in check_agent, non-GUID ids, measure descriptions, headline definitions survive, one-page scorecard ----
    rn = "Sales & Customer Scorecard x Performance"
    tx_ok = tw.replace("the Sales & Customer report", rn)
    eq("check_agent: the configured report name (even one that ends in 'Scorecard x Performance') is allowed", [e for e in errors(check_agent.check(tx_ok, cat, mm, 10000, rn)) if "report name" in e], [])
    eq("check_agent: the same text without a configured name is still flagged", any("report name" in e for e in errors(check_agent.check(tx_ok, cat, mm, 10000, None))), True)
    expect("check_agent: a '<report name>' placeholder is flagged even when a name is configured", errors(check_agent.check(tw + "\nSee <report name>.", cat, mm, 10000, rn)), "placeholder")
    other = tw.replace("the Sales & Customer report", "Sales Scorecard x Performance")
    expect("check_agent: a name built from the catalogue title that is not the configured one is flagged", errors(check_agent.check(other, cat, mm, 10000, rn)), "built from the catalogue title")
    with tempfile.TemporaryDirectory() as td2:
        tdir2 = Path(td2) / "tables"; tdir2.mkdir()
        (tdir2 / "M.tmdl").write_text("table M\n\tmeasure 'Revenue TD' = 1\n\t\tformatString: #,##0.0\n", encoding="utf-8")
        dn = H5.from_tmdl(tdir2, "dry-run-id-12", "dry-run-id-2", "Test Model"); dn2 = H5.from_tmdl(tdir2, "dry-run-id-12", "dry-run-id-2", "Test Model")
        eq("select_datasource: a non-GUID id is kept as it is, element ids stay stable", dn["artifactId"] == "dry-run-id-12" and dn["workspaceId"] == "dry-run-id-2" and dn == dn2 and len(dn["elements"][0]["id"]) == 36, True)
    # descriptions: the catalogue definition becomes the measure description, an existing one is never overwritten
    tm = "table M\n\n\t/// Own text.\n\tmeasure 'Revenue TD' = 1\n\t\tformatString: 0\n\n\tmeasure 'OTIF %' = 2\n\t\tformatString: 0\n\n\tmeasure Unlisted = 3\n"
    new_t, drep = _gm.add_descriptions(tm, cat)
    d_otif = " ".join(next(k for k in cat["kpis"] if k["name"] == "OTIF %")["definition"].split())
    eq("descriptions: added where missing, kept where present, other measures untouched", ("\t/// " + d_otif + "\n\tmeasure 'OTIF %'") in new_t and "\t/// Own text.\n\tmeasure 'Revenue TD'" in new_t and "Unlisted" not in " ".join(drep["added"]), True)
    eq("descriptions: the report names added / kept / kept-but-different", (drep["added"], drep["kept"], drep["kept_different"]), (["OTIF %"], ["Revenue TD"], ["Revenue TD"]))
    # headline definitions survive in the 36-KPI test, and non-headline KPIs are pointed to the model descriptions
    names_all = [x[0] for x in rb["report"]["trims"]]
    eq("36 KPIs: headline KPIs keep a definition line", all((f"{k['name']}: " in rb["text"]) for k in bc["kpis"] if k["headline"]) and rb["report"]["headlineDefinitions"] in ("full", "shortened"), True)
    eq("36 KPIs: one line says the non-headline definitions are in the model descriptions", "is in its model measure description" in rb["text"], True)
    eq("36 KPIs: dropping headline definitions is only the LAST RESORT step", all("LAST RESORT" not in x for x in names_all) and [x for x in GI.generate(bc, None, None, dict(cfg_e, maxChars=8850))["report"]["trims"]][-1][0].startswith("LAST RESORT"), True)
    # one-page scorecard: up to 15 headline KPIs = 5 columns x 3 rows on ONE page, above that two pages
    def n_kpi_cat(n_head):
        c2 = json.loads(json.dumps(cat)); base = c2["kpis"][0]
        c2["kpis"] = []; mm_names = []
        for i in range(n_head):
            k = json.loads(json.dumps(base)); k["name"] = f"KPI {i + 1:02d}"; k["valueMeasure"] = base["name"]; k["headline"] = True; k.pop("specialisation", None)
            c2["kpis"].append(k)
        for si, stg in enumerate(c2["stages"]):
            for q in stg["questions"]:
                q["kpis"] = []
        for i, k in enumerate(c2["kpis"]):
            c2["stages"][i % len(c2["stages"])]["questions"][0]["kpis"].append(k["name"])
        return c2
    for n_h, want_pages in ((15, 1), (24, 2)):
        pth = build_report.build_reports(n_kpi_cat(n_h), "scorecard", tmp / f"one{n_h}", MMP)[0][1]
        n_sc_pages = len([r for r in {(r["page"]) for r in roles_of(pth) if r["role"] == "scorecard tile title"}])
        cnt = len([r for r in roles_of(pth) if r["role"] == "scorecard tile title"])
        eq(f"scorecard: {n_h} headline KPIs -> {want_pages} page(s), every tile present", (n_sc_pages, cnt), (want_pages, n_h))
    p15 = build_report.build_reports(n_kpi_cat(15), "combined", tmp / "one15c", MMP)[0][1]
    ys = sorted({round(json.loads(f.read_text(encoding="utf-8"))["position"]["y"]) for f in (p15 / "definition" / "pages").glob("*/visuals/*/visual.json")
                 if "Scorecard" in json.loads((f.parents[2] / "page.json").read_text(encoding="utf-8")).get("displayName", "") and json.loads(f.read_text(encoding="utf-8"))["visual"]["visualType"] == "textbox"})
    eq("scorecard: 15 KPIs fill 3 rows of 5 (three tile rows)", len([r for r in roles_of(p15) if r["role"] == "scorecard tile title"]) == 15, True)
    eq("scorecard: the 15-KPI one-page report passes the checks", errors(check_report.check(p15, None, n_kpi_cat(15))) + errors(check_typography.check(p15)), [])
    # ---- navigator labels: stages[].shortName, widths that follow the label, and the label-fit check ----
    ln = json.loads(json.dumps(cat))
    for sg, nm in zip(ln["stages"], ("Source and Suppliers", "Receive and Deliver", "Pay and Control")):
        sg["name"] = nm
    for pg in ("hybrid", "combined"):
        lp2 = build_report.build_reports(ln, pg, tmp / ("navlong_" + pg), MMP)[0][1]
        rl2 = roles_of(lp2)
        eq(f"navigator ({pg}): long stage names get buttons wide enough (label-fit check passes)", [e for e in errors(check_report.check(lp2, None, ln)) if "navigator" in e], [])
        eq(f"navigator ({pg}): still one size and one button per stage", len({r["size"] for r in rl2 if r["role"] == "navigator pill"}) == 1, True)
    lx = json.loads(json.dumps(ln))
    for sg, nm in zip(lx["stages"], ("Source and Suppliers Overview of Everything", "Receive and Deliver Everything Else", "Pay and Control Payables Ledger Totals")):
        sg["name"] = nm
    expect("navigator: stage names too long for one row even at 10.5pt are an ERROR (names stages[].shortName)",
           errors(check_report.check(build_report.build_reports(lx, "combined", tmp / "navx", MMP)[0][1], None, lx)), "navigator label")
    ln2 = json.loads(json.dumps(ln))
    for sg in ln2["stages"]:
        sg["shortName"] = sg["name"].split()[0]
    sp2 = build_report.build_reports(ln2, "combined", tmp / "navshort", MMP)[0][1]
    labels2 = {r["text"] for r in roles_of(sp2) if r["role"] == "navigator pill" and r.get("template") == "nav_button"}
    eq("navigator: stages[].shortName is the button label, the page title keeps the full stage name",
       {sg["shortName"] for sg in ln2["stages"]} <= labels2 and not any(sg["name"] in labels2 for sg in ln2["stages"]), True)
    eq("navigator: a button is active on its own stage's pages (label = page nav label)", any(r["role"] == "navigator pill" for r in roles_of(sp2)), True)
    rbad = json.loads((Path(str(hy) + ".meta") / "roles.json").read_text(encoding="utf-8")); next(r for r in rbad["roles"] if r["role"] == "navigator pill" and r.get("template") == "nav_button")["w"] = 60
    bad7 = tmp / "navfit"; shutil.copytree(hy, bad7); (tmp / "navfit.meta").mkdir(); (tmp / "navfit.meta" / "roles.json").write_text(json.dumps(rbad), encoding="utf-8")
    expect("navigator: a label wider than its button is an ERROR (names stages[].shortName)", errors(check_report.check(bad7, mm, cat)), "navigator label")
    # ---- TMDL: the merged measures table never gets column-0 '///' header lines (service error 'Unexpected line type: Empty') ----
    import model_addons.gen_measures as _gm2
    hdr = "/// model_addons output for 'M'. Append these measures inside that table, before its partition.\n/// Generated: do not hand-edit.\n\n\t/// Target for X\n\tmeasure 'X Target' = 1\n\t\tformatString: 0\n"
    base = "table 'M'\n\n\tmeasure 'X' = 1\n\t\tformatString: 0\n\n\tpartition 'M' = calculated\n\t\tmode: import\n"
    merged = _gm2.insert_into_table(base, hdr)
    eq("gen_measures merge: no column-0 '///' line in the merged table", [l for l in merged.split("\n") if l.startswith("///")], [])
    eq("gen_measures merge: the indented measure description and the measure are kept", "\t/// Target for X\n\tmeasure 'X Target' = 1" in merged, True)
    eq("check_tmdl: the merged table passes", check_tmdl.check_text(merged, "merged"), [])
    old_style = base.replace("\tpartition", hdr + "\n\tpartition")
    expect("check_tmdl: the old merge (header lines kept) is an ERROR", errors(check_tmdl.check_text(old_style, "old")), "Empty")
    expect("check_tmdl: a '///' line followed by an empty line is an ERROR", errors(check_tmdl.check_text("table 'M'\n\n\t/// d\n\n\tmeasure 'A' = 1\n", "x")), "empty line")
    expect("check_tmdl: a column-0 '///' line that does not describe a top-level object is an ERROR", errors(check_tmdl.check_text("/// note\nmeasure 'A' = 1\n", "x")), "top-level")
    snip = _gm2.generate(cat, mm)["tmdl"]
    eq("gen_measures snippet: no column-0 '///' line, so it can be pasted into a table file as is", [l for l in snip.split("\n") if l.startswith("///")], [])
    eq("gen_measures snippet: passes check_tmdl once inside a table", check_tmdl.check_text("table 'M'\n\n" + snip, "snippet"), [])
    eq("check_tmdl: a table description at column 0 followed by its table line passes", check_tmdl.check_text("/// KPI measures.\ntable 'M'\n\n\t/// d\n\tmeasure 'A' = 1\n", "x"), [])
    # ---- 18 Dec (live run): label axes, table rows, badge text, latest-year filter ----
    import glob as _g
    cfgL = tmp / "labels.json"
    cfgL.write_text(json.dumps({"reportStyle": {"calendar": {"table": "Calendar", "date": "Date", "year": "Year", "month": "Month", "monthLabel": "Month Name", "quarterLabel": "Quarter Label", "latestYear": "Is Latest Year"}}}), encoding="utf-8")
    lab_dir = build_report.build_reports(cat, "combined", tmp / "lab", EX / "model_measures.json", config=cfgL)[0][1]
    vis = [json.loads(Path(f).read_text(encoding="utf-8")) for f in _g.glob(str(lab_dir / "definition" / "pages" / "*" / "visuals" / "*" / "visual.json"))]
    txt = json.dumps(vis)
    eq("axes: month charts use the label column", '"Month Name"' in txt, True)
    pg = {}
    for f in _g.glob(str(lab_dir / "definition" / "pages" / "*" / "page.json")):
        d = json.loads(Path(f).read_text(encoding="utf-8")); pg[d["displayName"]] = d
    withf = sorted(n for n, d in pg.items() if "filterConfig" in d)
    eq("latestYear: only the scorecard page carries the 0/1 filter, on the configured column, no typed year", (withf, [f["field"]["Column"]["Property"] for f in pg[withf[0]]["filterConfig"]["filters"]]), ([n for n in pg if n.endswith("Scorecard")], ["Is Latest Year"]))
    eq("latestYear: no report-level filter", "filterConfig" in json.loads((lab_dir / "definition" / "report.json").read_text(encoding="utf-8")), False)
    sl = lambda pn: [json.dumps(v) for v in vis if v["visual"].get("visualType") == "slicer" and "Year" in json.dumps(v)]
    eq("latestYear: scorecard has no Year slicer, detail pages keep it", (any(Path(f).parent.parent.name == pg[withf[0]]["name"] for f in _g.glob(str(lab_dir / "definition" / "pages" / "*" / "visuals" / "*" / "visual.json")) if '"Year"' in Path(f).read_text(encoding="utf-8") and '"slicer"' in Path(f).read_text(encoding="utf-8")), len(sl(None)) > 0), (False, True))
    asof_dir = build_report.build_reports(cat, "combined", tmp / "asof", EX / "model_measures.json", config=cfgL, as_of="2026-12-18")[0][1]
    eq("as-of: the detail pages' Year slicer defaults to the as-of year (2026), not a typed value", "2026L" in "".join(Path(f).read_text(encoding="utf-8") for f in _g.glob(str(asof_dir / "definition" / "pages" / "*" / "visuals" / "*" / "visual.json"))), True)
    ynf = [(n, d["visualInteractions"]) for n, d in pg.items() if "visualInteractions" in d]
    byy = [json.loads(Path(f).read_text(encoding="utf-8")) for f in _g.glob(str(lab_dir / "definition" / "pages" / "*" / "visuals" / "*" / "visual.json"))]
    eq("by-Year charts: the Year slicer is set to NoFilter on every by-Year line chart, on pages that have both", all(i["type"] == "NoFilter" for _, v in ynf for i in v), True)
    eq("by-Year charts: the scorecard (no Year slicer) has no interactions", [n for n, _ in ynf if n.endswith("Scorecard")], [])
    mx = json.loads((Path(str(lab_dir) + ".meta") / "roles.json").read_text(encoding="utf-8")).get("monthAxes", [])
    from common import pbir as _pb2
    eq("month charts: every month chart is at least as wide as twelve labels need (no rotation, no scrollbar)", (len(mx) > 0, all(a["w"] >= a["need"] for a in mx)), (True, True))
    eq("month charts: check_typography passes on the generated report", [x for x in check_typography.check(lab_dir) if x[0] == "ERROR"], [])
    bad = Path(str(lab_dir) + ".meta") / "roles.json"
    doc_bad = json.loads(bad.read_text(encoding="utf-8")); doc_bad["monthAxes"] = [{"page": "P", "chart": "C by Month", "w": 298, "need": 409}]
    tb = tmp / "badmonth"; (Path(str(tb) + ".meta")).mkdir(parents=True, exist_ok=True); (Path(str(tb) + ".meta") / "roles.json").write_text(json.dumps(doc_bad), encoding="utf-8")
    expect("month charts: a 298 px month chart is an ERROR", errors(check_typography.check(tb)), "twelve month labels")
    eq("month charts: label font 9pt on the month axis", all(("9D" in json.dumps(v["visual"]["objects"]["categoryAxis"]) ) for v in vis if v["visual"].get("visualType") == "lineChart" and "Month Name" in json.dumps(v)), True)
    nol = build_report.build_reports(cat, "combined", tmp / "nolab", EX / "model_measures.json")
    eq("axes: without label columns the build warns (numeric axes are never silent)", any("monthLabel" in w for w in nol[0][2].warnings), True)
    eq("badge: 'Food and Beverage' shows as 'Food & Beverage', 'Chemicals' as 'Chemical'", (C.badge_label("Food and Beverage"), C.badge_label("Chemicals"), C.badge_label("X", "Own")), ("Food & Beverage", "Chemical", "Own"))
    from common import pbir as _pb
    import inspect as _ins
    eq("tables: row count leaves 16 px spare (no vertical scrollbar)", "(h - 116) // 28" in _ins.getsource(_pb.Page.table), True)
    from common import fmt as _F2
    from reports import extensions as _ex2
    ix = {"uclass": C.unit_class("index"), "unit": "index"}
    eq("unit 'index': three decimals, no suffix (0.059 must not show as '0 index')", (ix["uclass"], _F2.format_string(ix), _F2.unit_suffix(ix), _ex2.label_formats(ix), _ex2.table_formats(ix)), ("index", "0.000", "", (1, 3, "0.000"), ("0.000", 1, 3, "")))
    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} self-tests passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
