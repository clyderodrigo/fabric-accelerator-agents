#!/usr/bin/env python3
"""Cheap self-check for the build agents. Python 3.10+, stdlib only.

  python scripts/check_build.py [profiling|replica|engineering|model|report|agent|all]

Pilot-level checks only: placeholders, required files, naming, schema, TMDL quoting, bindings, empty tables.
Prints OK / WARN / ERROR lines and exits 1 if any ERROR. Fix the errors it names, then run it again.
"""
import json, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(".")
PROF = ROOT / "REQUIREMENT-PROFILING"
OUT = ROOT / "build-output"
errors, oks, warns = [], [], []
DRY = os.environ.get("FABRIC_DRY_RUN") == "1"
PLACEHOLDER = re.compile(r"__[A-Za-z][A-Za-z0-9_]*__")
DRY_OK = {"__SERVER_FQDN__", "__DATABASE_NAME__", "__CONNECTION_ID__"}


def err(m): errors.append(m)
def ok(m): oks.append(m)
def warn(m): warns.append(m)


def load(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        err(f"missing file: {p}")
    except json.JSONDecodeError as e:
        err(f"invalid JSON in {p}: {e}")
    return None


def placeholders(folder):
    """Any leftover __PLACEHOLDER__ in text files under folder (skips _README.md)."""
    bad = []
    for p in Path(folder).rglob("*"):
        if p.is_file() and p.name != "_README.md" and p.suffix in (".json", ".tmdl", ".py", ".sql", ".md", ".pbir", ".pbism", ".platform", ""):
            try:
                t = p.read_text(encoding="utf-8")
            except Exception:
                continue
            for m in set(PLACEHOLDER.findall(t)):
                if not (DRY and m in DRY_OK):
                    bad.append(f"{p}: {m}")
    return bad


cfg = load("BUILD-CONFIG/CONFIG.json") or {}
SETUP = cfg.get("dataEngineeringSetup", "lite")
catalogue = None


def check_profiling():
    global catalogue
    catalogue = load(PROF / "catalogue.json")
    tables = load(PROF / "required-m3-tables.json")
    if catalogue:
        kpis = {k["name"] for k in catalogue.get("kpis", [])}
        nq = 0
        for s in catalogue.get("stages", []):
            for q in s.get("questions", []):
                nq += 1
                for k in q.get("kpis", []):
                    if k not in kpis: err(f"{q['id']}: KPI '{k}' is not defined in kpis")
        if nq == 0: err("catalogue has no questions")
        ok(f"catalogue: {len(catalogue.get('stages', []))} stages, {nq} questions, {len(kpis)} KPIs")
    if tables:
        for t in tables:
            if not (ROOT / "references/m3-reference/tables" / (t["table"].lower() + ".md")).exists():
                err(f"required table {t['table']} has no reference page in references/m3-reference/tables/")
        ok(f"required tables: {len(tables)}")
    html = list(PROF.glob("[[]AP[]] Question-KPI-Dimension Catalogue*.html"))
    if not html:
        err("catalogue HTML missing: REQUIREMENT-PROFILING/[AP] Question-KPI-Dimension Catalogue - <industry> - <process>.html")
    else:
        t = html[0].read_text(encoding="utf-8")
        if "__CATALOGUE_JSON__" in t: err("catalogue HTML still contains __CATALOGUE_JSON__")
    if not (PROF / "[VP] Visual Theme.md").exists(): err("visual profile missing: REQUIREMENT-PROFILING/[VP] Visual Theme.md")


def required_tables():
    t = load(PROF / "required-m3-tables.json") or []
    return [x["table"].upper() for x in t]


def check_replica():
    for t in required_tables():
        for kind in ("ddl", "data"):
            p = OUT / "m3replica" / kind / f"{t}.sql"
            if not p.exists() or p.stat().st_size == 0: err(f"missing or empty {p}")
    ok("replica files checked")


def check_engineering():
    if SETUP == "express":
        ok("express: no data engineering items expected")
        return
    lib = OUT / "ControlLibrary"
    v = load(lib / "variables.json")
    load(lib / "settings.json")
    if v:
        vars_ = {x["name"]: x for x in v.get("variables", [])}
        need = ["schema_name", "source_mode", "source_tables", "gold_tables", "ws_ap_id", "gold_lh_id"]
        if SETUP == "medallion": need += ["bronze_tables", "silver_tables", "ws_de_id", "bronze_lh_id", "silver_lh_id"]
        if SETUP == "lite": need += ["source_server", "source_db"]
        for n in need:
            if n not in vars_: err(f"ControlLibrary variable '{n}' missing")
        for n in ("source_tables", "gold_tables", "bronze_tables", "silver_tables"):
            if n in vars_:
                try: json.loads(vars_[n]["value"])
                except Exception as e: err(f"ControlLibrary {n}.value is not valid JSON text: {e}")
        if "gold_tables" in vars_:
            try:
                for x in json.loads(vars_["gold_tables"]["value"]):
                    if not x.get("sql", "").strip(): err(f"gold table {x['name']} has no sql")
            except Exception:
                pass
    need_nb = ["Gold-Facts-Dimensions"] + (["Silver-Curate-Cleanse"] if SETUP == "medallion" else [])
    for n in need_nb:
        if not (OUT / "notebooks" / n / "notebook-content.py").exists(): err(f"missing notebook build-output/notebooks/{n}/notebook-content.py")
    pipes = ["Master Orchestrator"] + (["Bronze-Ingest"] if SETUP == "medallion" else [])
    for n in pipes:
        d = load(OUT / "pipelines" / n / "pipeline-content.json")
        if d and not d.get("properties", {}).get("activities"): err(f"pipeline {n} has no activities")
    for b in placeholders(OUT / "ControlLibrary") + placeholders(OUT / "notebooks") + placeholders(OUT / "pipelines"):
        err(f"placeholder left: {b}")
    ok("engineering files checked")


def kpi_names():
    c = catalogue or load(PROF / "catalogue.json") or {}
    return [k["name"] for k in c.get("kpis", [])]


def schema_slug():
    """{source}_{process}: source + '_' + process lowercased, runs of non-alphanumerics -> '_', ends trimmed (AGENTS.md)."""
    ss = cfg.get("sampleSource")
    src = ss.get("source", "m3") if isinstance(ss, dict) else "m3"
    return re.sub(r"[^a-z0-9]+", "_", f"{src}_{cfg.get('process', '')}".lower()).strip("_")


def tmdl_tables(sm):
    tables = {}
    for p in (sm / "definition" / "tables").glob("*.tmdl"):
        t = p.read_text(encoding="utf-8")
        m = re.search(r"^table\s+('([^']+)'|(\S.*?))\s*$", t, re.M)
        if m: tables[m.group(2) or m.group(3)] = t
    return tables


def tmdl_fields(text):
    """Names of columns, measures and hierarchies declared in one table file."""
    return {m.group(2) or m.group(3) for m in re.finditer(r"^\s*(?:column|measure|hierarchy)\s+('([^']+)'|([^\s=]+))", text, re.M)}


def blank_measures():
    """(blank measure names, tables with 0 rows) from build-output/SemanticModel/measure-check.json, or None if no file.
    Shape written by semantic-modeller: {"tables": {name: rows}, "measures": {name: "ok|blank|error"}}.
    The measures part may also be a list of {name, status|value}."""
    p = OUT / "SemanticModel" / "measure-check.json"
    if not p.exists(): return None
    try: d = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        warn(f"measure-check.json is not valid JSON: {e}")
        return set(), set()
    ms = d.get("measures", d if "tables" not in d else {})
    if isinstance(ms, list): ms = {x.get("name"): x.get("status", x.get("value")) for x in ms if isinstance(x, dict)}
    blank = {n for n, v in ms.items() if isinstance(n, str) and (v is None or str(v).strip().lower() in ("", "blank", "none", "null"))}
    empty = {n for n, v in (d.get("tables") or {}).items() if v in (0, "0")}
    return blank, empty


def check_model_quoting(sm):
    """TMDL names containing a space must be single-quoted (an unquoted one fails with Workload_FailedToParseFile)."""
    pats = [(r"^database\s+([^'\n].*?)\s*$", "database"), (r"^table\s+([^'\n].*?)\s*$", "table"), (r"^ref table\s+([^'\n].*?)\s*$", "ref table"),
            (r"^\s*partition\s+([^'=\n][^=\n]*?)\s*=", "partition"), (r"^relationship\s+([^'\n].*?)\s*$", "relationship"),
            (r"^\s*(?:from|to)Column:\s*([^'.\s][^'.\n]*\s[^'.\n]*)\.", "relationship column ref")]
    for p in (sm / "definition").rglob("*.tmdl"):
        t = p.read_text(encoding="utf-8")
        for pat, what in pats:
            for m in re.finditer(pat, t, re.M):
                if re.search(r"\s", m.group(1)): err(f"{p.name}: unquoted {what} name '{m.group(1)}' contains a space: write it in single quotes")


def check_model_schema(sm):
    slug = schema_slug()
    for p in (sm / "definition").rglob("*.tmdl"):
        t = p.read_text(encoding="utf-8")
        for v in re.findall(r'Schema\s*=\s*"([^"]*)"', t) + re.findall(r"schemaName:\s*['\"]?([^'\"\s]+)", t):
            if v != slug: err(f"{p.name}: schema '{v}' must be '{slug}' ({{source}}_{{process}})")


def check_model():
    sm = OUT / "SemanticModel"
    for f in ("definition.pbism", "definition/database.tmdl", "definition/model.tmdl", "definition/relationships.tmdl", "definition/expressions.tmdl"):
        if not (sm / f).exists(): err(f"missing build-output/SemanticModel/{f}")
    tables = tmdl_tables(sm)
    for p in (sm / "definition" / "tables").glob("*.tmdl"):
        if "." in p.stem: err(f"{p.name}: a table file still has a variant suffix (.directlake / .import): rename or delete it")
    model = sm / "definition" / "model.tmdl"
    if model.exists():
        for m in re.finditer(r"^ref table\s+('([^']+)'|(\S+))", model.read_text(encoding="utf-8"), re.M):
            n = m.group(2) or m.group(3)
            if n not in tables: err(f"model.tmdl refs table '{n}' but no tables/*.tmdl declares it")
    modelname = cfg.get("process", "") + " Analytics"
    mname = cfg.get("process", "") + " Measures"
    db = sm / "definition" / "database.tmdl"
    if db.exists():
        m = re.search(r"^database\s+('([^']+)'|(.+?))\s*$", db.read_text(encoding="utf-8"), re.M)
        dn = (m.group(2) or m.group(3)) if m else None
        if dn != modelname: err(f"database.tmdl name '{dn}' must equal '{modelname}'")
    check_model_quoting(sm)
    check_model_schema(sm)
    mc = blank_measures()
    if mc:
        if mc[0]: warn(f"{len(mc[0])} measure(s) are BLANK in measure-check.json: " + ", ".join(sorted(mc[0])))
        for t in sorted(mc[1]): err(f"table '{t}' has 0 rows in measure-check.json")
    if "Measures" in tables: err("a table named 'Measures' is reserved by Fabric: the measures table must be named '<process> Measures'")
    if mname not in tables: err(f"measures table '{mname}' ('<process> Measures') is missing")
    measures = tables.get(mname, "")
    for k in (kpi_names() if mname in tables else []):
        if not re.search(r"measure\s+('" + re.escape(k) + r"'|" + re.escape(k) + r")\s*=", measures): err(f"no measure for KPI '{k}' in the measures table file")
    for tn, tt in tables.items():
        for m in re.finditer(r"^\s*sourceColumn:\s*(['\"].*)$", tt, re.M):
            err(f"{tn}: sourceColumn {m.group(1)} is quoted; TMDL keeps the quotes as part of the name, so write it unquoted")
    for b in placeholders(sm): err(f"placeholder left: {b}")
    ok("semantic model files checked")


def refs(node, out):
    """Every (Entity, Property) pair in a visual.json: a dict with Property whose Expression.SourceRef.Entity is set."""
    if isinstance(node, dict):
        ex = node.get("Expression")
        e = ((ex.get("SourceRef") or {}).get("Entity")) if isinstance(ex, dict) else None
        if e and isinstance(node.get("Property"), str): out.append((e, node["Property"]))
        for v in node.values(): refs(v, out)
    elif isinstance(node, list):
        for v in node: refs(v, out)


def check_report_bindings(r):
    """Every field a visual uses must exist in the TMDL (table, and column or measure). Warn on BLANK measures."""
    tables = tmdl_tables(OUT / "SemanticModel")
    if not tables:
        warn("no semantic model tables found: report field bindings not checked")
        return
    fields = {t: tmdl_fields(x) for t, x in tables.items()}
    bl, n = (blank_measures() or (set(), set()))[0], 0
    for vf in sorted((r / "definition" / "pages").rglob("visual.json")):
        found, where = [], f"{vf.parent.parent.parent.name}/{vf.parent.name}"
        refs(load(vf) or {}, found)
        for e, p in sorted(set(found)):
            n += 1
            if e not in tables: err(f"{where}: unknown table '{e}'")
            elif p not in fields[e]: err(f"{where}: '{e}'[{p}] is not a column or measure in the model")
            elif p in bl: warn(f"{where}: bound to BLANK measure '{p}'")
    ok(f"report field bindings checked ({n} references)")


def check_report():
    r = OUT / "Report"
    pbir = load(r / "definition.pbir")
    if pbir and "byConnection" not in pbir.get("datasetReference", {}): err("definition.pbir must use byConnection")
    pages = load(r / "definition" / "pages" / "pages.json")
    if pages and len(pages.get("pageOrder", [])) < 2: err("report needs a Scorecard page and at least one detail page")
    rj = load(r / "definition" / "report.json") or {}
    if not (rj.get("themeCollection") or {}).get("customTheme"): warn("report.json has no themeCollection.customTheme (see [VP] Visual Theme.md)")
    if (r / "definition" / "pages").exists(): check_report_bindings(r)
    for junk in ("definition/pages/PAGE_ID", "_visual-templates", "_README.md"):
        if (r / junk).exists(): err(f"delete {junk} from build-output/Report before upload")
    for p in r.rglob("*.pbip"): err(f"remove {p}")
    for b in placeholders(r): err(f"placeholder left: {b}")
    ok("report files checked")


def check_agent_readback():
    """When the read-back file exists, the model must be listed as a data source."""
    rd = OUT / "DataAgent" / "readback-datasources.json"
    if not rd.exists(): return
    try: st = json.loads((OUT / "state.json").read_text(encoding="utf-8"))
    except Exception: st = {}
    sm = st.get("semantic-model")
    mid = sm.get("id") if isinstance(sm, dict) else None
    if not mid: warn("no semantic-model id in build-output/state.json: cannot check readback-datasources.json")
    elif mid.lower() not in rd.read_text(encoding="utf-8").lower(): err(f"readback-datasources.json does not list the semantic model {mid}: the data source was not attached")


def check_agent():
    p = OUT / "DataAgent" / "instructions.md"
    if not p.exists():
        err("missing build-output/DataAgent/instructions.md")
        return
    t = p.read_text(encoding="utf-8")
    c = catalogue or load(PROF / "catalogue.json") or {}
    for s in c.get("stages", []):
        for q in s["questions"]:
            if q["text"][:30] not in t and q["id"] not in t: err(f"instructions.md has no entry for {q['id']}")
    check_agent_readback()
    ok("data agent instructions checked")


STAGES = {"profiling": check_profiling, "replica": check_replica, "engineering": check_engineering,
          "model": check_model, "report": check_report, "agent": check_agent}


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which != "all" and which not in STAGES:
        sys.exit("usage: check_build.py [" + "|".join(STAGES) + "|all]")
    if which == "all" or which == "profiling":
        check_profiling()
    for name, fn in STAGES.items():
        if name != "profiling" and which in ("all", name): fn()
    for m in oks: print("OK    ", m)
    for m in warns: print("WARN  ", m)
    for m in errors: print("ERROR ", m)
    print(f"{len(errors)} error(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
