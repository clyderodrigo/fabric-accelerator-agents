"""H5: set the data agent's table / column / measure selection (is_selected) from the catalogue. LOCAL TRANSFORM ONLY.

The builder pipeline today attaches the semantic model and leaves the selection to the portal. The draft datasource definition of a data agent
(`Files/Config/draft/semantic-model-<name>/datasource.json`, from getDefinition) is a list of elements (tables, the measures table) with
children (columns, measures), each with `is_selected`. This script reads such a file and writes a copy where ONLY is_selected values
changed:
  measures table : selected; measures selected = every catalogue KPI's value measure (the model's own name, `valueMeasure`) plus its
                   target / PY / status / trend / vs-PY measures when the model has them
  dimension tables: business names are mapped to the model with the SAME rule as the reports (common.catalogue.bind_dimension; the optional
                   dimensions[].agentColumn wins for the agent). Selected = every column a question's cutBy or dimensions[] binds, the
                   descriptive columns of those tables (names, labels, categories, regions, groups, types, countries, segments, descriptions),
                   and the calendar table's columns (not its keys)
  includeColumns : catalogue list "Table[Column]", always selected
  excludeColumns : catalogue list ("Table[Column]", "Table.Column" or a bare "Column" for every table), never selected, so the agent
                   cannot use forbidden fields (e.g. Division, Facility)
  everything else : not selected
Applying the result is Fabric work: the pipeline's fabric_api.py getDefinition -> this script -> updateDefinition (draft part only, never
published/). That call sequence is in README.md; this script makes no network call.

  python developer/agents/select_datasource.py --catalogue C --datasource in.json --out out.json [--model-measures M] [--config CONFIG.json] [--report report.md]
  python developer/agents/select_datasource.py --catalogue C --from-tmdl <model tables folder> --model-id <id> --workspace-id <id> --model-name "<name>" --out in.json
        (builds a complete draft datasource.json from the model's TMDL: the fallback when the agent's own datasource lists no tables; then run it again with --datasource in.json)
  python developer/agents/select_datasource.py --catalogue C --make-sample sample_datasource.json --model-measures M   (synthetic input for tests)
"""
import argparse
import json
import re
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C, config as CFG  # noqa: E402

KEY_LIKE = re.compile(r"(ID|Id|Key|Code|Number|Suffix)$")
CAL_KEY_LIKE = re.compile(r"(ID|Id|Key)$")      # a calendar's month number stays: the agent needs it to sort months
DESCRIPTIVE = re.compile(r"(Name|Label|Category|Region|Group|Type|Country|Segment|Description|Class)$")
ZERO = "00000000-0000-0000-0000-000000000000"


def _split(ref):
    """'Table[Column]' / 'Table.Column' -> ('Table', 'Column'); 'Column' -> (None, 'Column')."""
    m = re.match(r"^(.+?)\[(.+)\]$", ref) or re.match(r"^([^.\[\]]+)\.(.+)$", ref)
    return (m.group(1), m.group(2)) if m else (None, ref)


def measure_names(cat, model_measures=None, addons=None):
    """Every measure the agent needs: each KPI's value measure and its target / PY / status / trend / vs-PY measures (when the model has them)."""
    info = C.resolve(cat, model_measures, addons)
    names = set()
    for i in info.values():
        for f in ("value", "target", "py", "status", "trend", "vs_label", "vs_dir"):
            if i[f]:
                names.add(i[f])
        if model_measures is None:
            names.add(i["name"])
    return names


def wanted(cat, model_measures=None, addons=None, cal=None):
    """{table: set(explicit columns)}, set(measures), calendar table. Business names -> model names with the reports' own binding rule."""
    cal = cal or CFG.REPORT_DEFAULTS["calendar"]
    cols = {}
    attrs = []
    for s in cat["stages"]:
        for q in s["questions"]:
            attrs += [(c["dimension"], c["attribute"]) for c in q.get("cutBy", [])]
    attrs += [(d["dimension"], d["attribute"]) for d in cat.get("dimensions", [])]
    for dim, attr in attrs:
        if C.is_calendar(cal["table"], dim, attr):
            cols.setdefault(cal["table"], set())
            continue
        t, c = C.agent_binding(cat, dim, attr)
        cols.setdefault(t, set()).add(c)
        t2, c2 = C.bind_dimension(cat, dim, attr)           # the column the reports use is selected too
        cols.setdefault(t2, set()).add(c2)
    for ref in cat.get("includeColumns", []):
        t, c = _split(ref)
        if t:
            cols.setdefault(t, set()).add(c)
    return cols, measure_names(cat, model_measures, addons), cal["table"]


def _excluded(cat, table, col):
    for ref in cat.get("excludeColumns", []):
        t, c = _split(ref)
        if c == col and (t is None or t == table):
            return True
    return False


def apply(doc, cat, model_measures=None, addons=None, cal=None):
    cols, meas, cal_table = wanted(cat, model_measures, addons, cal)
    mt = C.measures_table(cat)
    changed, report, missing = 0, [], {"tables": [], "columns": [], "measures": []}

    def put(node, v):
        nonlocal changed
        changed += bool(node["is_selected"]) != v
        node["is_selected"] = v

    seen_tables = set()
    for e in doc["elements"]:
        name = e["display_name"]
        seen_tables.add(name)
        is_meas = name in (mt, "_Measures") or any(c["type"].endswith("measure") for c in e["children"])
        want_table = is_meas or name in cols
        sel = 0
        for c in e["children"]:
            n = c["display_name"]
            if c["type"].endswith("measure"):
                v = n in meas
            elif not want_table or is_meas:
                v = False
            elif name == cal_table:
                v = not CAL_KEY_LIKE.search(n)
            else:
                v = n in cols[name] or (bool(DESCRIPTIVE.search(n)) and not KEY_LIKE.search(n))
            if v and not c["type"].endswith("measure") and _excluded(cat, name, n):
                v = False
            put(c, v)
            sel += v
        want_table = want_table and (is_meas or sel > 0)
        put(e, want_table)
        report.append((name, want_table, sel, len(e["children"])))
    have = {e["display_name"]: {c["display_name"] for c in e["children"]} for e in doc["elements"]}
    for t, attrs in cols.items():
        if t not in seen_tables:
            missing["tables"].append(t)
        else:
            missing["columns"] += [f"{t}[{a}]" for a in sorted(attrs - have[t])]
    have_m = {c["display_name"] for e in doc["elements"] for c in e["children"] if c["type"].endswith("measure")}
    missing["measures"] = sorted({m for m in meas if m not in have_m})
    return changed, report, missing


SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/dataAgent/definition/dataSource/1.0.0/schema.json"
TYPES = {"int64": "Int64", "string": "String", "double": "Double", "decimal": "Decimal", "datetime": "DateTime", "boolean": "Boolean"}


def _measure_type(block, name=""):
    """A TMDL measure has no data type: best effort from its format string (% -> Double, whole numbers -> Int64, else Decimal)."""
    if re.search(r"(Label|Colour|Color|Status|Note|Period|Text|Title)\b", name):
        return "String"
    m = re.search(r"formatString:\s*(.+)", block)
    f = m.group(1).strip().strip('"') if m else ""
    return "Double" if "%" in f else ("Int64" if f and "." not in f and "0" in f else "Decimal")


def from_tmdl(folder, model_id=ZERO, workspace_id=ZERO, model_name="Semantic model"):
    """A complete draft datasource.json (same keys as one an agent returns) built from a model's TMDL: every visible table, column and
    measure, all ticked, ready for apply(). Hidden objects are left out (an agent cannot use them). Ids are arguments and live only in the
    output file. Element ids are generated (uuid5 of model + names, so a re-run gives the same file); data types come from the TMDL
    dataType (measures: best effort from the format string). NOT yet proven: whether the service accepts a datasource built this way."""
    import uuid
    try:
        ns = uuid.UUID(model_id) if model_id != ZERO else uuid.NAMESPACE_DNS
    except ValueError:                       # a non-GUID id (a dry-run id such as dry-run-id-12): kept as it is in artifactId; element ids derive from it
        ns = uuid.uuid5(uuid.NAMESPACE_DNS, model_id)
    els = []
    root = Path(folder)
    files = sorted(root.glob("*.tmdl")) if (root.name == "tables" or not (root / "tables").exists() and not list(root.rglob("tables/*.tmdl"))) else sorted(root.rglob("tables/*.tmdl"))   # the tables folder itself, or a model / definition folder
    for f in files:
        txt = f.read_text(encoding="utf-8-sig")
        m = re.search(r"^table\s+('((?:[^']|'')+)'|(\S+))", txt, re.M)
        if not m:
            continue
        name = (m.group(2) or m.group(3)).replace("''", "'")
        ch = []
        blocks = re.split(r"(?m)^\t(?=(?:column|measure|partition|hierarchy)\b)", txt)
        for b in blocks[1:]:
            h = re.match(r"(column|measure)\s+('((?:[^']|'')+)'|([^\s=]+))", b)
            if not h or re.search(r"^\t\tisHidden\s*$", b, re.M):
                continue
            n = (h.group(3) or h.group(4)).replace("''", "'")
            dt = _measure_type(b, n) if h.group(1) == "measure" else TYPES.get((re.search(r"dataType:\s*(\w+)", b) or [0, "string"])[1].lower(), "String")
            ch.append({"id": str(uuid.uuid5(ns, f"{name}.{n}")), "is_selected": True, "display_name": n, "type": f"semantic_model.{h.group(1)}",
                       "data_type": dt, "description": None, "children": []})
        els.append({"id": str(uuid.uuid5(ns, name)), "is_selected": True, "display_name": name, "type": "semantic_model.table", "description": None, "children": ch})
    return {"$schema": SCHEMA, "artifactId": model_id, "workspaceId": workspace_id, "dataSourceInstructions": None, "displayName": model_name,
            "type": "semantic_model", "userDescription": None, "metadata": None, "elements": els}


def make_sample(cat, model_measures):
    cols, _, cal_table = wanted(cat, None)
    mt = C.measures_table(cat)
    els = [{"display_name": mt, "type": "semantic_model.table", "is_selected": True,
            "children": [{"display_name": m, "type": "semantic_model.measure", "is_selected": True} for m in sorted(model_measures)]}]
    cal = CFG.REPORT_DEFAULTS["calendar"]
    cols.setdefault(cal_table, set()).update({cal["date"], cal["year"], cal["month"]})
    for t, a in sorted(cols.items()):
        extra = {f"{x} Key" for x in a} | {"Internal Id"}
        els.append({"display_name": t, "type": "semantic_model.table", "is_selected": True,
                    "children": [{"display_name": c, "type": "semantic_model.column", "is_selected": True} for c in sorted(a | extra)]})
    els.append({"display_name": "Unused Staging", "type": "semantic_model.table", "is_selected": True,
                "children": [{"display_name": "Raw Code", "type": "semantic_model.column", "is_selected": True}]})
    return {"artifactId": ZERO, "workspaceId": ZERO, "elements": els}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalogue", required=True); ap.add_argument("--datasource"); ap.add_argument("--out"); ap.add_argument("--model-measures")
    ap.add_argument("--addons-manifest"); ap.add_argument("--config")
    ap.add_argument("--report"); ap.add_argument("--make-sample"); ap.add_argument("--from-tmdl")
    ap.add_argument("--model-id", default=ZERO); ap.add_argument("--workspace-id", default=ZERO); ap.add_argument("--model-name", default="Semantic model")
    a = ap.parse_args(argv)
    cat = C.load(a.catalogue)
    mm = C.read_model_measures(a.model_measures) if a.model_measures else None
    ad = set(json.loads(Path(a.addons_manifest).read_text(encoding="utf-8"))["emitted"]) if a.addons_manifest else None
    cal = CFG.report_cfg(a.config)["calendar"]
    if a.make_sample:
        Path(a.make_sample).write_text(json.dumps(make_sample(cat, mm or {k["name"] for k in cat["kpis"]}), indent=2, ensure_ascii=False), encoding="utf-8")
        print("sample written:", a.make_sample)
        return 0
    if a.from_tmdl:
        Path(a.out).write_text(json.dumps(from_tmdl(a.from_tmdl, a.model_id, a.workspace_id, a.model_name), indent=2, ensure_ascii=False), encoding="utf-8")
        print("datasource definition written:", a.out)
        return 0
    src = Path(a.datasource)
    raw = src.read_bytes()
    bom = raw[:3] == b"\xef\xbb\xbf"
    doc = json.loads(raw.decode("utf-8-sig"))
    changed, rep, missing = apply(doc, cat, mm, ad, cal)
    text = json.dumps(doc, indent=2, ensure_ascii=False)
    Path(a.out).write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))
    lines = [f"# Datasource selection ({changed} is_selected values changed)", "", "| Element | Selected | Children selected |", "|---|---|---|"]
    lines += [f"| {n} | {t} | {s} of {c} |" for n, t, s, c in rep]
    for k, v in missing.items():
        if v:
            lines += ["", f"Not in the datasource ({k}; hidden in the model or missing, so the agent cannot use them): " + ", ".join(v)]
    txt = "\n".join(lines) + "\n"
    if a.report:
        Path(a.report).write_text(txt, encoding="utf-8")
    print(txt)
    return 1 if any(missing.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
