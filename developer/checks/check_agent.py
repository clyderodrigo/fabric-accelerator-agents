"""Stronger agent-instruction check (the builder's check_agent only tests that 'Qn' appears as a substring, so Q1 passes when only Q10 exists).

  python developer/checks/check_agent.py <instructions.md> --catalogue C [--model-measures M] [--max-chars 10000]
ERROR: length >= max-chars (hard gate); a missing section; the ANSWER STYLE block missing or altered; any catalogue question id missing
(whole-word match) or its KPIs missing; any KPI missing from the glossary; unresolved placeholders; an assumed target without the
diamond rule; a KPI not in the model. WARN: a cut-by attribute never named.
"""
import argparse
import re
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C  # noqa: E402

SECTIONS = ["ROLE", "ANSWER STYLE", "FIELD MAPPING", "MEASURE RULES", "BUSINESS QUESTIONS", "PERIOD RULES", "DATA", "NUMBERS", "WORDING RULES",
            "DEFINITIONS", "SYNONYMS", "WORKFLOW", "INSIGHTS", "BROAD REQUESTS", "NOT AVAILABLE", "LIMITS AND ERRORS"]
STYLE_MD = (DEV / "agents" / "ANSWER_STYLE.md").read_text(encoding="utf-8")


def configured_report_name(config=None):
    """agentStyle.reportName from a config file (CONFIG.json or an agentStyle JSON); without --config: build-output/DataAgent/agent_style.json,
    then BUILD-CONFIG/CONFIG.json of the repo. None when no name is configured."""
    from common import config as CFG
    for p in ([Path(config)] if config else [DEV.parent / "build-output" / "DataAgent" / "agent_style.json", DEV.parent / "BUILD-CONFIG" / "CONFIG.json"]):
        if p.exists():
            return CFG.agent_cfg(p)["reportName"]
    return None


def check(text, cat, model_measures=None, max_chars=10000, report_name=None):
    """report_name = agentStyle.reportName: the one report name the text may quote. A '<report name>' placeholder is always an error, and so is a
    name built from the catalogue title ('<process> Scorecard x Performance') unless that IS the configured name."""
    out = []
    err = lambda m: out.append(("ERROR", m))
    n = len(text)
    if n >= max_chars:
        err(f"{n} characters: must be fewer than {max_chars}")
    else:
        out.append(("OK", f"{n} characters (< {max_chars})"))
    for s in SECTIONS:
        if not re.search(rf"^{re.escape(s)}\b", text, re.M):
            err(f"missing section {s}")
    rules = re.findall(r"```\n(.*?)```", STYLE_MD, re.S)[0].strip().split("\n")
    for r in rules[1:6]:
        if r not in text:
            err(f"ANSWER STYLE rule altered or missing: {r[:60]}")
    if re.search(r"\{\{|\}\}|__[A-Z_]+__|<report name>", text):
        err("unresolved placeholder in the instructions")
    miss_q = [q["id"] for s in cat["stages"] for q in s["questions"] if not re.search(rf"\b{re.escape(q['id'])}\b", text)]
    if miss_q:
        err("no entry for question(s): " + ", ".join(miss_q))
    defs = text.split("DEFINITIONS", 1)[1] if "DEFINITIONS" in text else ""
    miss_k = [k["name"] for k in cat["kpis"] if k["name"] + ":" not in defs and k["name"] + " (" not in defs]
    if miss_k:
        err("KPI not in the glossary: " + ", ".join(miss_k))
    for s in cat["stages"]:
        for q in s["questions"]:
            lines = [l for l in text.split("\n") if re.match(rf"{re.escape(q['id'])}\b", l)]
            for k in q["kpis"]:
                if lines and k not in lines[0]:
                    err(f"{q['id']} does not name its KPI '{k}'")
    info = C.resolve(cat, model_measures, None)
    assumed = [n for n, i in info.items() if i["assumed"] and C.has_target(i, model_measures is not None)]
    if assumed and "◆" not in text:
        err("a KPI has an assumed target but the diamond (◆) rule is missing")
    if not assumed and "◆" in text:
        err("the text uses the diamond (◆) but no KPI has an assumed target that exists in the model")
    # the glossary says only what the catalogue says: every definition is the catalogue's own words (or a leading clause of them), never invented
    for k in cat["kpis"]:
        line = next((l for l in defs.split("\n") if l.startswith(k["name"] + ":") or l.startswith(k["name"] + " (")), "")
        body = line[len(k["name"]) + 1:].strip() if line.startswith(k["name"] + ":") else ""
        body = re.sub(r"\s*\([^()]*(higher|lower) (?:is )?better[^()]*\)$", "", body).strip()
        d = k.get("definition", "").strip().rstrip(".")
        if body and not d.startswith(body.rstrip(".")):
            err(f"glossary text for '{k['name']}' is not the catalogue definition: '{body[:60]}'")
        if not d and body:
            err(f"glossary invents a definition for '{k['name']}' (the catalogue has none)")
    built = f"{cat.get('process', '')} Scorecard x Performance"
    rest = text.replace(report_name, "") if report_name else text      # what is left once the configured report name is taken out
    if "<report name>" in text:
        err("the report name is still the placeholder '<report name>': it must come from agentStyle.reportName")
    elif "Scorecard x Performance" in rest or built in rest:
        err("the report name is built from the catalogue title: it must come from agentStyle.reportName"
            + (f" (configured: '{report_name}')" if report_name else " (none configured)"))
    if model_measures is not None:
        for k in cat["kpis"]:
            if (info[k["name"]]["value"] or k["name"]) not in model_measures:
                err(f"KPI '{k['name']}' is not a measure in the model (looked for '{info[k['name']]['value'] or k['name']}')")
    attrs = {d["attribute"] for d in cat.get("dimensions", [])}
    for a in sorted(attrs):
        if a not in text:
            out.append(("WARN", f"cut-by attribute '{a}' is never named"))
    if not any(l == "ERROR" for l, _ in out):
        out.append(("OK", "sections, ANSWER STYLE, questions, glossary and model names checked"))
    return out


def check_selection(text, cat, ds_doc, model_measures=None):
    """Every field the instructions name must be selected in the agent's datasource (the H5 result). Returns [(level, message)].
    Checked: each Table[Column] in the text (table and column ticked), and each KPI's measure (value / target / PY) that the text names."""
    sel = {}
    for e in ds_doc["elements"]:
        if e["is_selected"]:
            sel[e["display_name"]] = {c["display_name"] for c in e["children"] if c["is_selected"]}
    allm = {c["display_name"] for e in ds_doc["elements"] for c in e["children"] if c["type"].endswith("measure")}
    out = []
    for t, c in sorted(set(re.findall(r"\b([A-Za-z_][A-Za-z0-9_ ]*)\[([^\]\n]+)\]", text))):
        t = t.strip()
        if c == "measure":                      # the "[measure]" placeholder in the BROAD REQUESTS wording
            continue
        if t not in sel:
            out.append(("ERROR", f"the instructions name {t}[{c}] but table '{t}' is not selected in the datasource"))
        elif c not in sel[t] and c not in allm:
            out.append(("ERROR", f"the instructions name {t}[{c}] but the column is not selected in the datasource"))
    info = C.resolve(cat, model_measures, None)
    for n, i in info.items():
        if n in text:
            for f in ("value", "target", "py"):
                m = i[f]
                if m and m in allm and not any(m in v for v in sel.values()):
                    out.append(("ERROR", f"KPI '{n}': measure '{m}' ({f}) is not selected in the datasource"))
    if not any(l == "ERROR" for l, _ in out):
        out.append(("OK", "every table, column and measure the instructions name is selected in the datasource"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("instructions"); ap.add_argument("--catalogue", required=True); ap.add_argument("--model-measures"); ap.add_argument("--max-chars", type=int, default=10000)
    ap.add_argument("--config", help="CONFIG.json or agentStyle JSON holding agentStyle.reportName (default: build-output/DataAgent/agent_style.json, then BUILD-CONFIG/CONFIG.json)")
    a = ap.parse_args(argv)
    res = check(Path(a.instructions).read_text(encoding="utf-8"), C.load(a.catalogue), C.read_model_measures(a.model_measures) if a.model_measures else None, a.max_chars,
                configured_report_name(a.config))
    for lvl, m in res:
        print(f"{lvl:5} {m}")
    n = sum(1 for l, _ in res if l == "ERROR")
    print(f"{n} error(s)")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
