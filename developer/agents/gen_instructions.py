"""Data-agent instruction generator (replaces the 4-bullet recipe in data-agent-builder.md step 1).

  python developer/agents/gen_instructions.py --catalogue C [--model-measures M] [--addons-manifest A] [--config agentStyle.json]
         --data-window window.json (from query_data_window.py)  [--datasource datasource.h5.json]  --out-dir OUT           -> OUT/instructions.md, OUT/agent_questions.json, OUT/test_questions.md, OUT/agent_build.json
Importable: generate(cat, model_measures=None, addons=None, cfg=None, window=None, selected=None) -> dict(text=..., questions=..., tests=..., report=...)

Deterministic: template (template/instructions.template.txt) + ANSWER_STYLE block (ANSWER_STYLE.md) + glossary built from kpis[]
+ period/caveat rules. HARD GATE: the text must be strictly shorter than cfg.maxChars (default 10,000); the generator trims in a
fixed order and records every trim. It never refuses while a trimmed version fits: it exits with an error (and writes no file) only when
the core alone, with every trim applied, is still over the limit. Trim order, cheapest first: playbook, automatic TD synonyms, non-headline KPIs
reduced to name + unit in the glossary, shorter cut-by lists, then the "By stage" line, narrowBy, industryContext, and last the whole glossary.
"""
import argparse
import json
import re
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C, config as CFG  # noqa: E402

HERE = Path(__file__).resolve().parent
TEMPLATE = (HERE / "template" / "instructions.template.txt").read_text(encoding="utf-8")
ANSWER_STYLE_MD = (HERE / "ANSWER_STYLE.md").read_text(encoding="utf-8")


def answer_style_block(report_name, fabricated):
    blocks = re.findall(r"```\n(.*?)```", ANSWER_STYLE_MD, re.S)
    lines = [l for l in blocks[0].strip().split("\n")]
    head, rules = lines[0], lines[1:]
    report_line = next(l for l in rules if "For full detail see" in l)
    rules = [l for l in rules if l is not report_line]
    if fabricated:
        rules.append("6. Mark every assumed target or fabricated value with ◆ right after its name or value, and end with the line \"◆ = assumed or fabricated data\" once. Do not repeat it elsewhere.")
        report_line = report_line.replace("6.", "7.", 1)
    if report_name:                                  # never invent a report name: without agentStyle.reportName the line is left out
        rules.append(report_line.replace("<report name>", report_name))
    return "\n".join([head] + rules)


def examples_for(cat, info, q, n):
    """Deterministic example questions for one catalogue question (cycled over its KPIs and cut-by attributes)."""
    ks = [k for k in q.get("kpis", []) if k in info] or q.get("kpis", [])
    attrs = [c["attribute"] for c in q.get("cutBy", []) if c["dimension"] != "Calendar"]
    out = []
    for k in ks:
        i = info.get(k, {})
        worst = "highest" if i.get("lower_better") else "lowest"
        best = "lowest" if i.get("lower_better") else "highest"
        out += [f"What is {k} this year so far?", f"How does {k} compare with last year?",
                f"Show {k} by month this year against the same months last year.", f"What drove the change in {k} versus last year?"]
        if i.get("target"):
            out.append(f"Is {k} on track against its target?")
        for a in attrs:
            out += [f"Which {a} has the {worst} {k}?", f"Show {k} by {a}.", f"What are the top 5 {a} by {k}?",
                    f"Which {a} has the {best} {k}?", f"Break down the change in {k} by {a}."]
    for a, b in zip(ks, ks[1:]):
        out.append(f"How do {a} and {b} compare this year?")
    seen, uniq = set(), []
    for e in out:
        if e not in seen:
            seen.add(e); uniq.append(e)
    # round-robin across KPIs so a small N still covers every KPI
    return uniq[:n]


def build_text(parts, drop=()):
    t = TEMPLATE
    for k, v in parts.items():
        t = t.replace("{{" + k + "}}", "" if k in drop else v)
    t = re.sub(r"\n{3,}", "\n\n", t).strip() + "\n"
    return t


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def window_facts(w):
    """Facts derived from the model's data window ({"first": "YYYY-MM-DD", "last": "YYYY-MM-DD"}, from query_data_window.py)."""
    import calendar
    import datetime as dt
    f, l = dt.date.fromisoformat(w["first"]), dt.date.fromisoformat(w["last"])
    return {"first": f, "last": l, "fy": f.year, "ly": l.year,
            "month_end": l.day == calendar.monthrange(l.year, l.month)[1],
            "last_year_partial": not (l.month == 12 and l.day == 31), "first_year_partial": not (f.month == 1 and f.day == 1),
            "first_range": f"{MONTHS[f.month - 1]}–Dec", "last_range": f"Jan–{MONTHS[l.month - 1]}", "last_month": f"{MONTHS_LONG[l.month - 1]} {l.year}",
            "fmt_first": f"{f.day} {MONTHS[f.month - 1]} {f.year}", "fmt_last": f"{l.day} {MONTHS[l.month - 1]} {l.year}"}


def narrow_by(cat):
    if cat.get("narrowBy"):
        w = [x.lower() for x in cat["narrowBy"]]
    else:
        seen = []
        for d in cat.get("dimensions", []):
            if d["dimension"] != "Calendar" and d["dimension"].lower() not in seen:
                seen.append(d["dimension"].lower())
        w = seen or ["customer", "product"]
    return ", ".join(w)


def generate(cat, model_measures=None, addons=None, cfg=None, window=None, selected=None):
    cfg = cfg or CFG.agent_cfg()
    present = None if model_measures is None else set(model_measures) | set(addons or ())
    info = C.resolve(cat, present, None)
    stages = C.stage_kpis(cat)
    process, industry = cat["process"], cat.get("industry", "")
    depth_n = cfg["examplesPerQuestion"] or (20 if cfg["analyticsDepth"] == "extended" else 10)
    # targets come from the model (or the add-ons that will be emitted); the diamond only where the catalogue says the target is assumed
    ok = (lambda m: bool(m) and (selected is None or m in selected))     # a measure counts only if the agent can see it
    has_t = {n: C.has_target(i, present is not None) and (selected is None or not i["target"] or ok(i["target"])) for n, i in info.items()}
    status_kpis = [n for n, i in info.items() if ok(i["status"])]
    assumed = {n: i["assumed"] and has_t[n] for n, i in info.items()}
    fabricated = any(assumed.values())
    report_name = cfg["reportName"]
    lower = [k["name"] for k in info.values() if k["lower_better"]]
    headset = C.headline_names(cat)
    warnings = [] if report_name else ["agentStyle.reportName is not set: the 'For full detail see ...' line is left out (no report name is invented)"]
    trims = []
    wf = window_facts(window) if window else None

    dims = []
    for d in cat.get("dimensions", []):
        if d["dimension"] == "Calendar":
            continue
        t, c = C.agent_binding(cat, d["dimension"], d["attribute"])
        dims.append(f"- {d['attribute']} -> {t}[{c}]")
    cal_attrs = [d["attribute"] for d in cat.get("dimensions", []) if d["dimension"] == "Calendar"]
    field_mapping = "\n".join(dims + ([f"- Calendar: {', '.join(cal_attrs)}"] if cal_attrs else []) + [f"- {r}" for r in cat.get("fieldRules", [])])

    td = [n for n in info if n.endswith(" TD")]
    measure_rules = ["Use the measure named exactly as the KPI. Never build your own formula."]
    by_stage = "By stage: " + " | ".join(f"{st}: {', '.join(v)}" for st, v in stages.items() if v)
    if td:
        measure_rules.append("Use the TD (to-date) measures for every year and every breakdown, never a plain total.")
        if any(info[n]["py"] for n in td):
            measure_rules.append("When a table shows a KPI next to its prior-year value or change, the KPI column MUST be the TD measure, so that KPI - prior year = change. Check this before answering.")
    tg = [n for n in info if has_t[n]]
    if present is not None:
        py = [k["name"] for k in info.values() if ok(k["py"])]
        tnote = ", ".join(n + (" ◆" if assumed[n] else "") for n in tg) or "none"
        measure_rules.append("Targets exist only for: " + tnote + ". For every other KPI say there is no target; never invent one.")
        measure_rules.append("Prior-year values exist for " + ("every KPI." if len(py) == len(info) else ", ".join(py) + ". For the rest say there is no prior-year value."))
    else:
        measure_rules.append("Use a KPI's target, status or prior-year value only if the model has it; otherwise say there is no target.")

    qlines = []
    for st in cat["stages"]:
        for q in st["questions"]:
            qlines.append(f"{q['id']} {q['text']} Use {', '.join(q['kpis'])}. By {', '.join(c['attribute'] for c in q.get('cutBy', []))}.")

    if wf:
        period = [f"Default period: {wf['ly']} ({wf['last_range']}) when the user does not say; say so in the answer.",
                  "To-date (TD) measures stop at the last data date; compare with the prior year over the same window, never a part year with a full year.",
                  "If the period has no data, say so and name the last period that has data. Never extrapolate or estimate."]
        data = [f"Data runs from {wf['fmt_first']} to {wf['fmt_last']}." + (" Amounts in EUR." if any(i["uclass"] == "money" for i in info.values()) else "")]
        if wf["last_year_partial"]:
            data.append(f"{wf['ly']} is not a full year: write \"{wf['ly']} ({wf['last_range']})\" and compare with the same months of {wf['ly'] - 1}, never with full-year {wf['ly'] - 1}.")
        if wf["first_year_partial"]:
            data.append(f"{wf['fy']} has only {wf['first_range']}: do not use it in trends or comparisons.")
        data.append(f"Data is complete through {wf['fmt_last']}: do not call {wf['last_month']} partial." if wf["month_end"]
                    else f"{wf['last_month']} is partial (data ends {wf['fmt_last']}): say so.")
        data.append(f"\"This year\" = {wf['ly']} ({wf['last_range']}); \"last year\" = {wf['ly'] - 1}.")
    else:
        period = [f"Default period: {cfg['defaultPeriod']}." + (f" Data runs to {cfg['dataEndDate']}." if cfg["dataEndDate"] else ""),
                  "To-date (TD) measures stop at the last data date; compare with the prior year over the same window, never a part year with a full year.",
                  "If the period has no data, say so and name the last period that has data. Never extrapolate or estimate."]
        data = ["The data window was not read from the model (run query_data_window.py and pass --data-window): say which period the answer covers and never call the last month partial unless the data says so."]
        warnings.append("no data window: the DATA section is generic")
    period += cfg["caveats"]

    has_month = any(d["dimension"] == "Calendar" and d["attribute"] == "Month" for d in cat.get("dimensions", [])) or any(
        c["attribute"] == "Month" for st in cat["stages"] for q in st["questions"] for c in q.get("cutBy", []))
    numbers = ["Money: € with K or M and one decimal (€1,868.3M). Rates: one decimal and % (59.0%). Days and hours: one decimal.",
               "Round once, half up, from the exact value (58.95% → 59.0%); never round a figure that is already rounded.",
               "Tonnes and every other quantity or count (orders, lines, units): whole numbers with thousands separators (1,234 t), never a decimal.",
               "Changes: say 'up' or 'down' with the size; points (pp) for rates, % for values."]
    if has_month:
        numbers.append("Month breakdowns (by month, trend, vs the same months last year): ALWAYS a table, every month in calendar order, with the value, the prior-year value and the change (Δ). Never answer in prose only. Say only what the table shows: no claim (best, lowest, above X) that is not visible in it.")
    if status_kpis:
        status_rule = "Say 'on track', 'watch' or 'off track' only for: " + ", ".join(status_kpis) + ". For any other KPI use no status word."
    else:
        status_rule = "Never say 'on track', 'watch' or 'off track': no KPI has a status here."
    # a pointer may replace a KPI list only when the glossary line of every listed KPI carries the same fact
    ptr_targets = bool(tg) and present is not None and all(assumed[n] and (headset is None or n in headset) for n in tg)
    ptr_status = bool(tg) and set(status_kpis) == set(tg)

    def wording_lines(skip_headline=False, status_ptr=False, targets_ptr=False):
        """skip_headline: the glossary already says 'lower is better' for every headline KPI, so the list names only the others."""
        lw = [n for n in lower if not (skip_headline and headset is not None and n in headset)]
        return ["Say 'better' or 'worse' by the KPI's direction. Lower is better for: " + (", ".join(lw) if lw else "none") + "."
                + (" Headline KPIs state their direction in DEFINITIONS." if skip_headline and headset is not None else ""),
                "Show names, never codes. " + ("Say 'on track', 'watch' or 'off track' only for the KPIs that have a target (see MEASURE RULES). For any other KPI use no status word."
                                               if status_ptr and ptr_status else status_rule),
                "Without a status: give the gap vs target in pp (or the unit), e.g. 'N pp below the target of X'; no status word."] + list(cat.get("caveats", []))


    def glossary(mode, brief_nonhead=False, compact=False):
        out = []
        for k in cat["kpis"]:
            i = info[k["name"]]
            d = k.get("definition", "").strip().rstrip(".")      # the catalogue's own words only: nothing is invented
            if brief_nonhead and headset is not None and k["name"] not in headset:
                out.append(f"{k['name']} ({k.get('unit', '')})")     # name + unit only: the definition is dropped, the direction stays in WORDING RULES
                continue
            if mode == "short":
                d = d.split(";")[0][:70].rstrip()
            if compact:
                tail = f"({k.get('unit', '')}, {'lower' if i['lower_better'] else 'higher'} better" + (", ◆" if assumed[k["name"]] else "") + ")"
            else:
                tail = f"({k.get('unit', '')}; {'lower' if i['lower_better'] else 'higher'} is better" + ("; ◆ assumed target" if assumed[k["name"]] else "") + ")"
            if mode == "tiny":
                out.append(f"{k['name']} ({k.get('unit', '')}, {'lower' if i['lower_better'] else 'higher'} better" + (", ◆ assumed target" if assumed[k["name"]] else "") + ")")
            else:
                out.append(f"{k['name']}: {d} {tail}" if d else f"{k['name']} {tail}")
        if brief_nonhead and headset is not None:
            out.append("The definition of every KPI that has only name and unit above is in its model measure description.")
        out += list(cat.get("statusCodes", []))
        return "\n".join(out)

    own_syn = dict(cat.get("synonyms", {})) | dict(cfg["synonyms"])

    def synonyms(auto=True):
        pairs = dict(own_syn)
        if auto:                                    # "revenue" -> "Revenue TD" for every TD measure
            for n in td:
                pairs.setdefault(n[:-3].strip().lower(), n)
        return "\n".join(f"{t} = {k}" for t, k in pairs.items()) or "Match business words to the KPI names in DEFINITIONS; if a term matches none, ask one short question."
    workflow = ["1 Match the question to a KPI in DEFINITIONS and a field in FIELD MAPPING; if unclear, ask one short question.",
                "2 Apply the period and any filters the user gave; say them in the answer.",
                "3 Answer first (figure, period, comparison), then evidence, then drivers by the cut-by fields, then 2-3 follow-up analyses.",
                "4 Suggest a visual: bar to compare, line for trend, table for detail."]
    playbook = ["Headline: value, change vs last year, status.", "Why: split by the cut-by fields, name the top 3 drivers and their share.",
                "Trend: months in calendar order, mark the best and worst month.", "Exception: list the worst 5 by the KPI's direction."]
    insights = ["After a diagnosis, or when asked for insights or \"what stands out\", add \"Key insights\": 2-3 observations, each with a pattern AND its size from retrieved data.",
                "Describe what the data shows. Do NOT recommend actions or decisions (no \"should\", \"consider\", \"we recommend\"); if asked what to do, give the relevant insights and say decisions sit with the business team."]
    dn = []
    for d in cat.get("dimensions", []):
        if d["dimension"] != "Calendar" and d["dimension"].lower() not in dn:
            dn.append(d["dimension"].lower())
    allw = "/".join(x + "s" for x in dn[:2]) if dn else "items"
    broad = [f"For every \"which / what / list / top / biggest / all {allw}\" request, and for any list longer than 10 rows, show only the top 10 ranked by a named measure, and end with exactly:",
             f"  \"Showing the top 10 by [measure]; this is not the full list. Narrow by {narrow_by(cat)} or period for more.\"",
             "Never rank by vague words (\"best\", \"important\") without stating the measure used."]
    spec = [k for k in cat["kpis"] if k.get("specialisation") in C.INDUSTRY_SPEC]
    ctx_lines = list(cat.get("industryContext", [])) or [f"{k['name']}: {k.get('whySpecialised', '')}" for k in spec]
    industry_block = ("\nINDUSTRY CONTEXT (use only to interpret results; label it as general context, not data)\n" + "\n".join(ctx_lines) + "\n") if ctx_lines else ""
    na = cat.get("notAvailable", [])
    not_avail = ([f"There is no {', '.join(na[:-1]) + ' or ' + na[-1] if len(na) > 1 else na[0]} data. If asked, say so; never estimate."] if na else []) + \
                ["Never estimate a missing value; say what is missing (for example \"Gross margin needs cost data, which is not in the model\")." if na else
                 "Never estimate a missing value; say what is missing from the model."]
    limits = ["Use only the model. Do not guess. If data is missing say so.",
              "Say \"no matching data\" or \"query failed\" as it is; answer only the part that can be answered and label it partial."]

    def parts(gmode="full", q_cut=True, with_industry=True, play_n=4, with_insights=True, auto_syn=True, brief_nonhead=False, cut_n=None,
              by_stage_line=True, narrow_n=None, lower_short=False, status_ptr=False, targets_ptr=False, tail_compact=False):
        syn = synonyms(auto_syn)
        if not q_cut:
            ql = [re.sub(r" By .*$", "", l) for l in qlines]
        elif cut_n:                                              # shorter cut-by lists: the first cut_n attributes of each question
            ql = []
            for st in cat["stages"]:
                for q in st["questions"]:
                    ql.append(f"{q['id']} {q['text']} Use {', '.join(q['kpis'])}. By {', '.join(c['attribute'] for c in q.get('cutBy', [])[:cut_n])}.")
        else:
            ql = qlines
        mr = measure_rules[:1] + ([by_stage] if by_stage_line else []) + measure_rules[1:]
        if targets_ptr and ptr_targets:
            mr = [("Targets exist only for the KPIs marked ◆ in DEFINITIONS (assumed targets). For every other KPI say there is no target; never invent one."
                   if m.startswith("Targets exist only for:") else m) for m in mr]
        bd = broad if not narrow_n else broad[:1] + [broad[1].replace(narrow_by(cat), ", ".join(narrow_by(cat).split(", ")[:narrow_n]), 1)] + broad[2:]
        return {"role": f"You are the analyst for {process} in {industry}, answering from the {process} Analytics model for managers and executives.",
                "answer_style": answer_style_block(report_name, fabricated), "field_mapping": field_mapping,
                "measure_rules": "\n".join("- " + m for m in mr), "questions": "\n".join(ql), "period_rules": "\n".join(period),
                "data": "\n".join("- " + d for d in data),
                "numbers": "\n".join(numbers), "wording_rules": "\n".join(wording_lines(lower_short, status_ptr, targets_ptr)), "glossary": glossary(gmode, brief_nonhead, tail_compact), "synonyms": ("\nSYNONYMS\n" + syn + "\n") if syn else "",
                "workflow": "\n".join(workflow), "playbook": "\n".join(playbook[:play_n]),
                "insights": ("INSIGHTS\n" + "\n".join("- " + l for l in insights) + "\n") if with_insights else "",
                "industry": industry_block if with_industry else "", "broad": "\n".join(bd), "not_available": "\n".join("- " + l for l in not_avail),
                "limits": "\n".join(limits)}

    limit = cfg["maxChars"] - 1
    # cumulative ladder, cheapest first; each step keeps the options of the steps before it
    steps = [("playbook cut to 2 lines", dict(play_n=2)),
             ("automatic TD synonyms removed (the TD rule covers them)", dict(auto_syn=False))]
    if headset is not None:
        steps.append(("non-headline KPIs reduced to name + unit in the glossary", dict(brief_nonhead=True)))
    steps += [("business-question cut-by lists shortened to 3 attributes", dict(cut_n=3)),
              ("business-question cut-by lists shortened to 2 attributes", dict(cut_n=2)),
              ("narrowBy list shortened to 2 terms", dict(narrow_n=2)),
              ("INDUSTRY CONTEXT block removed", dict(with_industry=False)),
              ("'By stage' KPI line removed (the questions and the glossary name every KPI)", dict(by_stage_line=False)),
              ("status-word list replaced by a pointer to the targets (same KPIs)", dict(status_ptr=True)),
              ("targets list replaced by a pointer to the ◆ marks in DEFINITIONS", dict(targets_ptr=True)),
              ("business-question cut-by lists removed", dict(q_cut=False)),
              ("'lower is better' list limited to KPIs whose glossary line has no direction", dict(lower_short=True)),
              ("glossary tails compacted: '(unit, direction better, ◆)' instead of the full words", dict(tail_compact=True)),
              ("glossary definitions shortened to one clause (headline KPIs keep a definition)", dict(gmode="short")),
              ("LAST RESORT: glossary reduced to name, unit and direction (headline definitions dropped)", dict(gmode="tiny"))]
    ladder, kw = [("full", {})], {}
    for label, o in steps:
        kw = {**kw, **o}
        ladder.append((label, dict(kw)))
    text, cand = None, None
    for label, kw in ladder:
        cand = build_text(parts(**kw))
        if label != "full":
            trims.append((label, len(cand)))
        if len(cand) <= limit:
            text = cand
            break
    if text is None:
        raise SystemExit(f"instructions cannot fit under {cfg['maxChars']} characters: the core alone (every trim applied, glossary at name + unit) is {len(cand)} characters; "
                         "split the agent per stage or reduce the questions")
    questions = {"examplesPerQuestion": depth_n, "questions": [
        {"id": q["id"], "text": q["text"], "examples": examples_for(cat, info, q, depth_n)} for st in cat["stages"] for q in st["questions"]]}
    head = next((k["name"] for k in cat["kpis"]), "the headline KPI")
    py_kpi = next((k["name"] for k in cat["kpis"] if info[k["name"]]["py"]), head)
    tests = [{"check": "Direct answer first", "question": f"What was {head} this year so far, and how does it compare with last year?"},
             {"check": "Table in calendar-month order, at most 12 rows", "question": f"Show {py_kpi} by month for this year against the same months last year."},
             {"check": "No field names; top-12 rule", "question": f"Which {next((c['attribute'] for s in cat['stages'] for q in s['questions'] for c in q.get('cutBy', []) if c['dimension'] != 'Calendar'), 'category')} rank highest by {head}?"},
             {"check": "Refuses a period without data", "question": f"How is {head} in 2099?"}]
    for k in cat["kpis"]:
        if assumed[k["name"]]:
            tests.append({"check": "Diamond on an assumed target, one footer line", "question": f"What is the target for {k['name']}?"})
            break
    if na:
        tests.append({"check": "Refuses data the model does not hold", "question": f"What is our {na[0]} by {next((c['attribute'] for s in cat['stages'] for q in s['questions'] for c in q.get('cutBy', []) if c['dimension'] != 'Calendar'), 'category')}?"})
    for st in cat["stages"]:
        for q in st["questions"]:
            tests.append({"check": f"{q['id']} answered with the listed KPIs", "question": q["text"]})
    report = {"characters": len(text), "limit": cfg["maxChars"], "trims": trims, "kpis": len(cat["kpis"]), "headlineKpis": len(headset) if headset else None,
              "headlineDefinitions": ("dropped" if any("LAST RESORT" in t[0] for t in trims) else "shortened" if any("shortened to one clause" in t[0] and "glossary" in t[0] for t in trims) else "full"), "questions": len(qlines),
              "missingFromModel": sorted(k["name"] for k in info.values() if not k["value"]), "warnings": warnings}
    return {"text": text, "questions": questions, "tests": tests, "report": report}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalogue", required=True); ap.add_argument("--model-measures"); ap.add_argument("--addons-manifest")
    ap.add_argument("--config"); ap.add_argument("--data-window"); ap.add_argument("--datasource", help="the agent's datasource JSON after H5: targets, prior-year and status claims follow what is selected"); ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    cat = C.load(a.catalogue)
    mm = C.read_model_measures(a.model_measures) if a.model_measures else None
    ad = set(json.loads(Path(a.addons_manifest).read_text(encoding="utf-8"))["emitted"]) if a.addons_manifest else None
    win = json.loads(Path(a.data_window).read_text(encoding="utf-8")) if a.data_window else None
    sel = None
    if a.datasource:
        ds = json.loads(Path(a.datasource).read_text(encoding="utf-8-sig"))
        sel = {c["display_name"] for e in ds["elements"] for c in e["children"] if c["type"].endswith("measure") and c["is_selected"]}
    r = generate(cat, mm, ad, CFG.agent_cfg(a.config), win, sel)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "instructions.md").write_text(r["text"], encoding="utf-8", newline="\n")
    (out / "agent_questions.json").write_text(json.dumps(r["questions"], indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "test_questions.md").write_text("# Test questions (ask each in the portal after publishing)\n\n| Check | Question |\n|---|---|\n" +
                                           "\n".join(f"| {t['check']} | {t['question']} |" for t in r["tests"]) + "\n", encoding="utf-8")
    (out / "agent_build.json").write_text(json.dumps(r["report"], indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"instructions.md: {r['report']['characters']} characters (limit {r['report']['limit']}); trims: {[t[0] for t in r['report']['trims']] or 'none'}")
    for w in r["report"]["warnings"]:
        print("  warning:", w)


if __name__ == "__main__":
    main()
