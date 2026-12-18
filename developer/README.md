# developer/ : report system and agent-instruction generators for the Fabric accelerator

Self-contained add-on. **Nothing outside this folder is modified**; the builder's files are only read (`templates/report/*` is copied from, the rest is
never touched). No script writes to Fabric; `checks/export_render.py` and `agents/query_data_window.py` make read-only calls (page export, DAX query). Python 3.10+ and Pillow; optional: `powerbi-report-author` (offline validator).

Input to everything = the profiler's `REQUIREMENT-PROFILING/catalogue.json` (+ the list of model measure names). Output = files the pipeline's steps can deploy.

| Folder | What it does | Input | Output |
|---|---|---|---|
| `reports/` | Deterministic PBIR generators: **scorecard** (glass tiles), **performance** (detail pages), **hybrid** (overview + Open buttons + navigator + detail), **combined** (= the builder's "Scorecard x Performance"). Theme, typography standard, icon set, frosted-glass backgrounds (drawn in code), logo slot, Notes tooltip, industry highlight. | catalogue.json, model measure names | `<process> <Kind>/` PBIR folder + `.meta/` (roles, warnings, resolved KPIs; never uploaded) |
| `model_addons/` | TMDL for the Target / PY / Status / "vs PY" label measures the tiles use and the model lacks. **Output only.** | catalogue.json, model measure names | `<process> Measures.addons.tmdl`, `addons_manifest.json`, `ASSUMPTIONS.md` (+ optional merged copy) |
| `agents/` | Instruction generator (template, ANSWER_STYLE, glossary from `kpis[]`, period/caveat rules, test questions, hard gate < 10,000 chars) and the datasource selection script (`is_selected`). | catalogue.json (+ model measures, datasource.json) | `instructions.md`, `agent_questions.json`, `test_questions.md`, `agent_build.json`; `datasource.selected.json` |
| `checks/` | Standalone checks: theme required, truncation, typography roles ("one size per role per page"), bindings read from the PBIR (`list_bindings.py`: category axis, data labels, table columns, navigator, 1280x720, share-KPI rule), 10k gate, stronger agent check. `selftest.py` proves each check fails when it should. `scripts/check_build.py` is not edited. | report folder / instructions.md | printed list, exit code 1 on ERROR |
| `integration/` | Proposed patches (NOT applied) for the builder's agent files + `.opencode` mirrors, optional CONFIG keys. | | `*.diff`, `config_keys.md` |
| `examples/` | Worked runs: `builder_example` (the builder's example catalogue, `catalogue.example.json`, byte-identical) and `chemical_sales` (the Sales & Customer KPIs of a reference suite, in the profiler catalogue format). | | `output/` per example |
| `common/` | catalogue loading and KPI resolution, number formats / width estimates, PBIR writer. | | |

All example data is synthetic (generated): customer, product and region names, numbers and dates are not real. Generated PBIR builds and renders are not committed (`.gitignore`); `python developer/examples/run_examples.py` regenerates them.

## How the builder pipeline calls it (hooks)
| Hook | Where in the builder pipeline | Call |
|---|---|---|
| H8 (optional) | `semantic-modeller` new step 5b2 | `python developer/model_addons/gen_measures.py --catalogue REQUIREMENT-PROFILING/catalogue.json --model-measures <tables dir or list.json> --out-dir build-output/ModelAddons [--config CONFIG.json] [--merge-into "<process> Measures.tmdl"]` (Target only from `targetValue`/`targetExpression`; PY only from `pyExpression` or opt-in `autoPY`, default off) |
| H1+H2+H3 | `report-builder` new step 4c (replaces hand steps 2 and 4b) | `python developer/reports/build_report.py --catalogue ... --kind combined\|scorecard\|performance\|hybrid\|all --out-dir build-output/ReportGen --model-measures ... --addons-manifest ... --model-id <id> [--config BUILD-CONFIG/CONFIG.json]`; the pipeline's step 5 `create-item --dir` points at the generated folder; optional `render_mock.py` layout preview |
| H6 | `report-builder` 4c(4) and 5b, `data-agent-builder` 1d and 3d | `python developer/checks/run_all.py --catalogue ... --model-measures ... --reports build-output/ReportGen --instructions build-output/DataAgent/instructions.md [--datasource datasource.selected.json] --validator`; after the report exists, the real render: `python developer/checks/export_render.py --workspace <id> --report <id> --page <page> --out <new png>` |
| H4 | `data-agent-builder` steps 1a-1d and 3d | `python developer/agents/query_data_window.py --workspace ... --model ... --table ... --column ... --out data_window.json` (read-only DAX) -> `python developer/agents/gen_instructions.py --catalogue ... --model-measures ... --addons-manifest ... --config ... [--data-window data_window.json] [--datasource datasource.selected.json] --out-dir build-output/DataAgent` (importable `agents.gen_instructions.generate`) |
| H5 | `data-agent-builder` new step 3c (live run, after OK) | getDefinition (`fabric_api.py call POST .../getDefinition`) -> `python developer/agents/select_datasource.py --catalogue ... --datasource <draft datasource.json> --out ... --report ...` -> show diff, wait for OK -> `create-item --dir` (updateDefinition, all parts, only that draft part changed; never `published/`), read back after every attempt; if the pipeline's attach leaves the datasource without elements: `select_datasource.py --from-tmdl <tables folder> --model-id ... --workspace-id ... --model-name ...` builds it from the model |
| H7 | CONFIG.json and catalogue.json | optional `reportStyle` / `agentStyle` objects and optional catalogue fields: `integration/config_keys.md` |

Exact patch text for report-builder, data-agent-builder (and optionally semantic-modeller) is in `integration/*.diff`
(eight patches: six agent-prompt patches incl. `.opencode` mirrors, plus `check_build.reportextensions.diff` and `requirements.pillow.diff`; `git apply --check` passes on all eight; nothing applied). Regenerate the six agent-prompt patches with `python developer/integration/make_diffs.py` (the other two are maintained by hand).

## Catalogue: optional fields (backward compatible)
`kpis[]` may add `targetMeasure`, `pyMeasure`, `statusMeasure`, `trendMeasure`, `targetIsAssumed` (renders the diamond mark),
and for model_addons `kpiType` (`share`/`rate`/`value`, drives the chart rule), `targetValue`, `targetExpression`, `pyExpression`; for formatting `displayScale` (""/K/M/B), `sampleValue`.
Fallback per KPI: explicit field -> naming convention (`<KPI> Target`, `<KPI> PY`, `<KPI> Status`, only if that measure exists or model_addons
will emit it) -> nothing. With nothing the tile shows the value only with muted "no PY" / "no target" notes; it never fails.
"Lower is better" comes from the catalogue's `betterWhen`. A trend sparkline uses `trendMeasure`, else the value measure itself.
Names match the pipeline's modeller (5b): measures live in one table `'<process> Measures'`, display folder = the KPI's stage, dimension tables
= catalogue `dimension` names, Calendar attributes in the `Calendar` table (configurable under `reportStyle.calendar`).

## Layout rules (all report kinds)
- Every visible page is 1280x720, including the hybrid overview. Bottom navigator on every page of a multi-page report; Back button on detail pages (hybrid, combined).
- Scorecard = one flat grid, 5 columns, one fixed tile width, wraps; the stage is a caption on the tile. The last row can be short.
- `vs PY` colour comes from the hidden measure `<KPI> vs PY Dir` (Better/Worse/Flat: PY direction + betterWhen), never from the status.
- Share / concentration KPIs (`kpiType: "share"` or a name like "Top 10 Share %") get a trend, never a breakdown by a non-calendar dimension. Other ratio KPIs can still get a top-15 bar.
- Industry badge = singular industry ("⬢ Chemical"); `reportStyle.industryBadge` overrides it.
- Mock renders are labelled "Sample data - layout mock". Their status, vs PY text and colours are computed from sample numbers with the same rule as the DAX.

## Status rule (model_addons)
Favourable variance v = (value - target)/|target| (Higher is better) or (target - value)/|target| (Lower). `v >= 0` On track, `v >= -2%` Watch,
else Off track; BLANK when value or target is blank or zero. A target is emitted only from `targetValue` / `targetExpression`; a PY is
`CALCULATE([KPI], SAMEPERIODLASTYEAR(Calendar[Date]))` unless `pyExpression` is given, and is listed in `ASSUMPTIONS.md` (to-date measures may need their own PY).

## Before / after (examples/chemical_sales/output)
- **Agent instructions** (the pipeline's step-1 recipe emulated in `agent/instructions.before_builder_recipe.md`, 1,329 chars; no glossary, no period rules, no ANSWER STYLE, no limit)
  -> `agent/instructions.md` (about 9,600 chars at the last run, 9,602; the gate is 10,000): ANSWER STYLE block with the diamond rule, field mapping, measure rules that name which KPIs have a target,
  business questions, period rules, numbers, glossary of the example's 14 KPIs (every KPI, or headline KPIs with definitions when headline KPIs are marked), workflow, playbook, industry context. Examples per question go to
  `agent_questions.json` (10 per question at standard depth, 20 at extended) because they cannot fit under 10,000 chars next to the rest.
- **Report**: the original scorecard page is one bare card per KPI. The generated scorecard (`renders/scorecard/*.png`, layout mock; regenerated by `examples/run_examples.py`, not committed) has glass tiles with value,
  target, status pill, vs PY, sparkline, industry highlight, diamond for assumed targets, Notes tooltip, logo slot.
- `builder_example/output/as_is`: the unchanged example catalogue (`catalogue.example.json`) with only its two measures: tiles show value + "no PY" / "no target", all checks pass.
  `with_addons`: same catalogue after model_addons.

## Checks
`checks/selftest.py` (157 cases; includes status rule higher/lower-is-better incl. the Volume TD +5.4% case, vs PY direction, share-KPI-by-dimension, data labels off, missing navigator): theme missing, truncation, two sizes of one role on a page, role above standard, unknown measure bound,
instructions over 10,000 chars, `Q1` missing while `Q10` exists (the builder's substring check passes that), KPI missing from glossary, ANSWER STYLE altered.
`checks/check_tmdl.py` (also `run_all.py --model-dir <model folder>`) rejects TMDL text the service refuses to import: a `///` description followed by an empty line, or a column-0 `///` line that does not describe a top-level object. `gen_measures.py` no longer writes header comments into the snippet or the merged table.
`run_all.py --validator` also runs `powerbi-report-author validate` (0 errors on all generated reports; the two warnings left are the expected
API-form connection string and the unreachable schema URL, so JSON-schema validation itself was skipped offline).

## Known limits (be aware before deploying)
- No script writes to Fabric; `checks/export_render.py` and `agents/query_data_window.py` make read-only calls (page export, DAX query). The live tests (reports and the agent, on new `_test` items, ids not kept) were run separately by hand, not through the pipeline's deploy steps. `render_mock.py` is a Pillow drawing of the generated geometry, not a Power BI render.
  Report-level behaviour that only the service shows (tooltip page binding, the pill fills driven by measures, slicer clipping) must still be checked in a service render.
- The validator warns that a dropdown slicer under 76 px tall may clip its header; the generated header slicers are 76 px, set on the 72 px header band.
- The datasource.json shape used by H5 (`elements[].children[].is_selected`) is the shape of an earlier data-agent definition read from a real agent; the sample
  in `examples/*/output/agent/datasource.sample_in.json` is synthetic. The builder pipeline does not read a draft datasource today, so H5 needs one getDefinition first.
- Hybrid overview shows at most 6 KPIs per stage panel (1280x720); the rest stay on the detail pages (generator warns).
- Detail pages use up to 4 charts + 1 table per question from `cutBy`; a question with few KPIs/cut-bys gives fewer than the 8-visual depth target (warning, not error).
- Icons: 23 outline icons by keyword (92 files in `reports/icons/`: each icon in 2 colours, plain and pill) (`reports/icons/icon_map.json`); `reports/assets/logo/` holds neutral placeholder logos (`logo_placeholder*.png`); put a custom file there and set `reportStyle.logoFile`.
- The Chemical example uses example measure names; replace them with the real model's.

## Template-first reports
- `reports/templates/` holds visuals extracted from deployed reference reports (`extract_templates.py --scorecard <folder> --hybrid <folder> [--scrub-words a,b]`; `INDEX.md` lists each template and its source role). `common/tpl.py` copies and fills them; `common/pbir.py` has one factory per template.
- Numbers: no `,,` format strings. `reports/extensions.py` writes report-level measures (`definition/reportExtensions.json`: value text, vs PY line and colour, status, pill/edge colour, target) with FORMAT; charts use display units, tables full values (money in millions with one decimal).
- vs PY uses the model's PY measure; `"autoPY": true` on a KPI opts in to SAMEPERIODLASTYEAR (wrong for to-date and snapshot measures; verify first). `kpiType` may be `share` (no line chart) or `contribution` (no total card, breakdown only).
- `checks/export_render.py` exports a deployed page through the Power BI API (PDF fallback) for comparison with a deployed reference report.
- Text fit is checked at the rendered size: width after the card's inner inset (`CARD_INSET`, 14 px), height per box kind (textbox needs a full line or the service shows a scrollbar tab). Cards take the x of their TEXT, so title, value and vs PY share one left edge. Scorecard rows start with the stage heading; vs PY / target lines are drawn only when the KPI has them.

## Known issues (from the Chemical Sales live test)
Status checked on 18 Dec 2026 against the current generator output; items about the Power BI render could not be re-checked without a service render and are kept as reported.
- Scorecard: the sparkline is skipped where the tile has no room under the badge / vs PY / target lines. In the current Chemical example Avg Price TD now has one; Revenue TD and Volume TD still have none; Top 10 Share % has none by design (share KPIs get no trend line on the tile).
- Line chart (OTIF by Month on Deliver): horizontal scrollbar and vertical month labels.
- Bar charts: axis label truncated ("100…"); tiny bars are unreadable (CRD on Price Effect by Order Type).
- Empty space: the Top 10 Share tile (no sparkline for share KPIs), the Customers row on the scorecard, the Customers and Deliver panels on the overview.
- Tables: a thin grey bar still shows at the table's right edge although all rows are visible.
- MODEL (not changed): Contribution to Growth % changes with the top-N rows because it is relative to the visible rows (Inglewood 32.5% with 5 rows, 35.4% with 4). It needs a share-of-total measure.
- Agent: rates can differ by ±0.1 because the agent's query rounds twice; the reference agent does the same; real fix = a once-rounded rate measure in the model (later).

## Agent catalogue fields (all optional)
`synonyms {term: KPI}`, `fieldRules [..]`, `statusCodes [..]`, `caveats [..]`, `notAvailable [what the model lacks]`, `industryContext [..]`, `narrowBy [..]`,
`includeColumns ["Table[Column]"]`, `excludeColumns ["Table[Column]" | "Column"]` (never ticked in the agent), `dimensions[].agentColumn` (the column the agent uses when the reports bind another).
Config: `agentStyle.reportName` (no name = no "For full detail see" line, never built from the title). Data window: run `agents/query_data_window.py` (read-only DAX; ids are arguments) and pass `--data-window` to `gen_instructions.py`.
Glossary text is the catalogue `definition` only. A target exists only if the model has it (or the catalogue gives one); the diamond marks only `targetIsAssumed` targets.
`select_datasource.py --from-tmdl <model folder>` builds a test input from a real model's TMDL (hidden fields are left out, as the agent cannot see them).

## Agent live test (Chemical Sales, 16 Dec 2026)
Generated instructions + H5 selection on a new test agent, 10 questions to it and to a reference agent over MCP, numbers checked with read-only DAX. Ids are not kept here.

| # | Question | Numbers vs DAX | Generated agent | Reference agent |
|---|---|---|---|---|
| 1 | Revenue 2026 vs 2025 | EUR 1,868.3M, +13.7% | correct | correct |
| 2 | Tonnes and average price | 783,254 t, 2,385.3/t | correct, tonnes with a decimal | correct |
| 3 | Product categories | Solvents 755.4M first | correct | correct |
| 4 | Revenue by region | Benelux 662.8M first | correct | correct |
| 5 | Month vs last year | 10 months | prose only, one false claim | full table |
| 6 | Orders and price vs last year | 10,381 (+357), price +8.0% | correct | correct |
| 7 | OTIF vs target | 59.0% vs assumed 95% | correct, "off track" without a selected status measure | correct, gap in pp |
| 8 | Price or volume | 138.1M vs 87.2M | correct, decimal tonnes | correct |
| 9 | Revenue at risk, growth drivers | 159.9M, Inglewood 17.6% | correct, no top-10 note | correct |
| 10 | Gross margin | not in the model | refuses | refuses |

Gaps found and fixed in the generator (round 2, selftested): month breakdowns always a table; quantities whole numbers; exact top-10 sentence for every "which / list / top" request; status words only for KPIs whose status measure is selected (`--datasource`), otherwise the gap in pp. After the update the test agent was re-asked: Q2 whole tonnes (783,254 t), Q5 a full 10-row table with Δ (all values match DAX), Q7 no status word and the gap in pp (36.1 pp; it wrote 58.9% where 58.95% rounds to 59.0%), Q9 the exact top-10 sentence.

## Dry-run test (F&B Procurement)
Full pipeline dry run (`FABRIC_DRY_RUN=1`, no Fabric write) for Food and Beverage / Procurement and Suppliers, `lite` setup, single workspace, 14 headline KPIs:
- Steps run: profiler catalogue, replica, data engineering, `gen_measures --merge-into` (model), `build_report --kind combined` and `run_all --validator` (report), `gen_instructions`, `select_datasource --from-tmdl`, `check_agent` and `run_all` (agent).
- Result: `check_build.py all` 0 errors, `run_all` TOTAL 0 errors, validator 0 errors; scorecard on one page with 14 KPIs; instructions 9,942 characters with the headline definitions kept; datasource selection 7 of 10 tables, 22 of 35 columns, 67 of 68 measures.
- No step fell back to the pipeline's original steps. Not covered by a dry run: data window, live getDefinition, datasource attach and publish.
