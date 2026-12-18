"""Builds the proposed patches (unified diffs) for the builder's agent files. READ-ONLY on the builder repo: it reads the files, applies the edits in
memory and writes <name>.diff next to this script. Nothing is applied. To apply later (after review), from the repo root:
    git apply developer/integration/<name>.diff
Re-run this script if the builder's files change; it fails loudly if an anchor text is no longer unique.
"""
import difflib
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]

REPORT_4C = """4c. Developer generators (hooks H1, H2, H3, H6; only when `developer/` exists, otherwise do steps 2 and 4b by hand as written). They replace the hand placement of steps 2 and 4b; steps 1, 3, 4a, 5 and 6 stay. (1) The semantic-modeller has already run `developer/model_addons/gen_measures.py` (its step 5b2); read `build-output/ModelAddons/addons_manifest.json` (measures emitted or skipped). (2) Run `python developer/reports/build_report.py --catalogue REQUIREMENT-PROFILING/catalogue.json --kind combined --out-dir build-output/ReportGen --model-measures build-output/SemanticModel/definition/tables --addons-manifest build-output/ModelAddons/addons_manifest.json --model-id <semantic-model id from state.json> --config BUILD-CONFIG/CONFIG.json`. `--kind` is scorecard, performance, hybrid, combined or all (`hybrid` = overview page with Open buttons and navigator, report `<process> Hybrid`; `all` writes every kind); `--config` reads the optional `reportStyle` keys of CONFIG.json (see `developer/integration/config_keys.md`). It writes one folder per report under `build-output/ReportGen/` (never overwrites: use a new `--out-dir` for a re-run) with the theme registered, glass scorecard, detail pages and Notes tooltip, plus `<report>.meta/` (resolved KPIs, warnings; never uploaded). Print the warnings to the user. Use the report folder as `--dir` in step 5. (3) Optional layout preview, not a Power BI render: `python developer/reports/render_mock.py "build-output/ReportGen/<report>" build-output/ReportGen/mock`. (4) Checks: `python developer/checks/run_all.py --catalogue REQUIREMENT-PROFILING/catalogue.json --model-measures <model measure list or tables folder> --reports build-output/ReportGen --validator` and fix every ERROR (bindings, text fit, sparkline size, table width, typography, KPI-type rules).
"""

REPORT_5B = """5b. (hook H6, live run only, after step 5) Real render check: `python developer/checks/export_render.py --workspace <processWs> --report <report id from step 5> --page <page folder name under definition/pages/> --out build-output/ReportGen/renders/<page>.png [--filter "Date/Year eq <year>"] [--compare <png of the same page of an existing report>]`. It only creates an export job (read-only for the report), tries PNG, falls back to PDF converted with PyMuPDF, and never overwrites `--out`. Look at the image: clipped text, overlaps and empty tiles show here, not in the mock. Show the image paths to the user.
"""

AGENT_1 = """1. (hook H4) Generate the instructions. 1a (live run, only after the semantic model refresh succeeded; otherwise skip and the DATA section stays generic): read the data window with one read-only DAX query, `python developer/agents/query_data_window.py --workspace <apWs> --model <semantic-model id> --table <fact table> --column <fact date column> --out build-output/DataAgent/data_window.json` (ids are arguments and are not written to the file). 1b: the report line of the ANSWER STYLE comes from `agentStyle.reportName` only; if CONFIG.json has none, write `build-output/DataAgent/agent_style.json` = CONFIG's `agentStyle` plus `"reportName": "<process> Scorecard x Performance"` and pass it as `--config`. 1c: `python developer/agents/gen_instructions.py --catalogue REQUIREMENT-PROFILING/catalogue.json --model-measures build-output/SemanticModel/definition/tables --addons-manifest build-output/ModelAddons/addons_manifest.json --config BUILD-CONFIG/CONFIG.json [--data-window build-output/DataAgent/data_window.json] --out-dir build-output/DataAgent`. It writes `instructions.md` (hard limit: fewer than 10,000 characters; ANSWER STYLE block, FIELD MAPPING, MEASURE RULES, DATA, glossary from `kpis[]` only, SYNONYMS, INSIGHTS, BROAD REQUESTS, NOT AVAILABLE), `agent_questions.json` (examples per question, count per `analyticsDepth`), `test_questions.md` and `agent_build.json` (characters, every trim, warnings). Targets, PY and status words follow the model; the optional catalogue fields (`synonyms`, `fieldRules`, `statusCodes`, `caveats`, `notAvailable`, `industryContext`, `narrowBy`, `excludeColumns`, `includeColumns`, `dimensions[].agentColumn`) are listed in `developer/integration/config_keys.md`. 1d: `python developer/checks/check_agent.py build-output/DataAgent/instructions.md --catalogue REQUIREMENT-PROFILING/catalogue.json --model-measures build-output/SemanticModel/definition/tables`. Only if `developer/` is missing, write `build-output/DataAgent/instructions.md` by hand with these sections:"""

AGENT_3C = """3c. (hook H5, live run only, after 3b) Column and measure selection, in the draft only. (i) `python scripts/fabric_api.py call POST /v1/workspaces/<processWs>/items/<agent id>/getDefinition`, decode every returned part to `build-output/DataAgent/definition-before/<path>` (this is the backup) and copy that folder to `definition-after/`. If `Files/Config/draft/<semantic-model-folder>/datasource.json` has no `elements` (the pipeline's step 3b output is untested here), build the datasource from the model instead: `python developer/agents/select_datasource.py --catalogue REQUIREMENT-PROFILING/catalogue.json --from-tmdl build-output/SemanticModel/definition/tables --model-id <semantic-model id> --workspace-id <apWs> --model-name "<process> Analytics" --out build-output/DataAgent/datasource.from_tmdl.json` (every visible table, column and measure, all ticked; hidden fields left out) and use that file as the `--datasource` of step (ii). Measures cannot be ticked in the portal for a semantic-model source, so there is no portal fallback. (ii) `python developer/agents/select_datasource.py --catalogue REQUIREMENT-PROFILING/catalogue.json --datasource "build-output/DataAgent/definition-before/Files/Config/draft/<semantic-model-folder>/datasource.json" --out build-output/DataAgent/datasource.selected.json --model-measures build-output/SemanticModel/definition/tables --addons-manifest build-output/ModelAddons/addons_manifest.json --config BUILD-CONFIG/CONFIG.json --report build-output/DataAgent/datasource.selection.md`. It changes only `is_selected`, maps business names to model fields with the same rule as the reports (`dimensions[].table/column`, `agentColumn`), ticks the Date table, honours `excludeColumns`, and lists what is hidden or missing in the model. (iii) Show the selection report and the line diff to the user and WAIT for the OK. (iv) Copy `datasource.selected.json` over the draft `datasource.json` in `definition-after/` (every other part byte-identical, check with SHA256; never touch `published/`) and send it with `python scripts/fabric_api.py create-item <processWs> DataAgent "<process> Agent" --dir build-output/DataAgent/definition-after` (an existing item gets `updateDefinition` with all parts). Read the definition back after EVERY attempt, including a 400 (it can still have been applied), and compare the parsed JSON with what was sent. If it is rejected, do not retry: show the error and `datasource.selection.md` to the user and stop (the generated element ids and best-guess measure data types of a `--from-tmdl` file are untested with the service).
3d. (hook H4, after 3c) Regenerate once with the selection: repeat 1c with `--datasource build-output/DataAgent/datasource.selected.json` so that targets, prior-year values and status words only claim what the agent can see, then `python developer/checks/run_all.py --catalogue REQUIREMENT-PROFILING/catalogue.json --model-measures build-output/SemanticModel/definition/tables --instructions build-output/DataAgent/instructions.md --datasource build-output/DataAgent/datasource.selected.json` (it fails if the text names a table, column or measure that is not ticked). Step 4 sends this final text.
"""

MODELLER_5B2 = """5b2. (hook H8, optional, only when `developer/` exists) Target / PY / Status / vs PY measures for the report generators: `python developer/model_addons/gen_measures.py --catalogue REQUIREMENT-PROFILING/catalogue.json --model-measures build-output/SemanticModel/definition/tables --out-dir build-output/ModelAddons --merge-into "build-output/SemanticModel/definition/tables/<process> Measures.tmdl"`. It never edits the model: it writes `addons_manifest.json`, `ASSUMPTIONS.md`, a `*.addons.tmdl` snippet and the merged file; the step copies the merged file over the measures table (it only adds measures, in each KPI's stage display folder; run it before step 7). A Target is emitted only from the catalogue fields `targetValue` / `targetExpression`; a PY only from `pyExpression`, or from SAMEPERIODLASTYEAR when the KPI has `"autoPY": true` (default off: wrong for to-date and snapshot measures); Status uses the fixed rule On track / Watch (within 2%) / Off track. Nothing is invented. Read `ASSUMPTIONS.md` to the user.
"""


def edit(text, edits):
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    for old, new in edits:
        if t.count(old) != 1:
            raise SystemExit(f"anchor not unique/found ({t.count(old)}x): {old[:70]!r}")
        t = t.replace(old, new)
    return t.replace("\n", nl)


EDITS = {
    "report-builder.md": [
        ("5. Create: `python scripts/fabric_api.py create-item <processWs> Report", REPORT_4C + "5. Create: `python scripts/fabric_api.py create-item <processWs> Report"),
        ("6. `python scripts/fabric_api.py state report done <id>`.", REPORT_5B + "6. `python scripts/fabric_api.py state report done <id>`."),
        ("- `python scripts/check_build.py report` prints `0 error(s)`.",
         "- `python scripts/check_build.py report` prints `0 error(s)`.\n- (with `developer/`) `python developer/checks/run_all.py ...` from step 4c prints `TOTAL: 0 error(s)`."),
    ],
    "data-agent-builder.md": [
        ("1. Write `build-output/DataAgent/instructions.md` with these sections:", AGENT_1),
        ("4. If step 3 created the agent (not in a dry run): saving", AGENT_3C + "4. If step 3 created the agent (not in a dry run): saving"),
        ("- `python scripts/check_build.py agent` prints `0 error(s)`.",
         "- `python scripts/check_build.py agent` prints `0 error(s)`.\n- (with `developer/`) `python developer/checks/check_agent.py ...` from step 1d prints `0 error(s)` and, after 3c, the `run_all.py ... --datasource` check from step 3d prints `TOTAL: 0 error(s)`."),
    ],
    "semantic-modeller.md": [
        ("5c. TMDL rule:", MODELLER_5B2 + "5c. TMDL rule:"),
    ],
}


def main():
    n = 0
    for folder, tag in ((".claude/agents", "claude"), (".opencode/agents", "opencode")):
        for fname, edits in EDITS.items():
            p = REPO / folder / fname
            old = p.read_bytes().decode("utf-8")
            new = edit(old, edits)
            rel = f"{folder}/{fname}"
            diff = difflib.unified_diff(old.replace("\r\n", "\n").splitlines(True), new.replace("\r\n", "\n").splitlines(True), f"a/{rel}", f"b/{rel}", n=2)
            out = HERE / f"{fname.replace('.md', '')}.{tag}.diff"
            out.write_text("".join(diff), encoding="utf-8", newline="\n")
            n += 1
            print("wrote", out.name)
    print(n, "diff files; nothing applied")


if __name__ == "__main__":
    main()
