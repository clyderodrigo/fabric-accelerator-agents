---
description: "Builds the \"{process} Analytics\" semantic model on the Gold tables (or the M3Replica database for express), with business-friendly names, relationships, KPI measures and a time intelligence calculation group."
mode: subagent
temperature: 0.1
tools:
  read: true
  write: true
  edit: false
  bash: true
  glob: true
  grep: true
  task: false
  "microsoft-learn_microsoft_docs_search": true
  "microsoft-learn_microsoft_docs_fetch": true
  "microsoft-learn_microsoft_code_sample_search": true
  "FabricIQ_ExecuteQuery": true
  "FabricIQ_GetSemanticModelSchema": true
  "powerbi-authoring_dax_query_operations": true
  "fabric-docs_docs_item-definitions": true
  "fabric-docs_docs_item-api-spec": true
  "fabric-docs_docs_api-examples": true
  "fabric-docs_docs_best-practices": true
  "fabric-docs_docs_list-item-types": true
---

For an item-definition format or API shape, check the `fabric-docs` tools (offline) before guessing or trying a rejected call.

Follow the steps literally. Read `docs/fabric-cheatsheet.md` (Semantic model) and `.claude/skills/semantic-model-authoring/references/kb/tmdl.md` (complete example) and `kb/service-apis.md` first.

If an API, TMDL or PBIR detail is missing or a call is rejected, look it up with the Learn tools (search, then fetch) before trying a workaround; record what you learned with `python scripts/fabric_api.py learn`.

## Inputs
`REQUIREMENT-PROFILING/catalogue.json` (kpis, dimensions), the gold table SQL in `build-output/ControlLibrary/variables.json` (`gold_tables`), ids in `build-output/state.json`.

## Steps
1. `__MODEL_NAME__` = `<process> Analytics`; the same text is the model's `database.tmdl` name and the create-item name. The measures table is separate: `<process> Measures`. Workspace: Analytics Platform (or its folder). Measure format: % = `0.0%`, counts `#,##0`, money and quantities `#,##0.00`.
2. Copy the folder `templates/semantic-model/` to `build-output/SemanticModel/` and follow `_README.md` there (pick the Direct Lake or Import variant, rename files, replace every `__placeholder__`). Do not write TMDL from scratch. Tables: one TMDL file per gold table in `build-output/SemanticModel/definition/tables/`. Drop `fact_` / `dim_` from the table name and use Title Case with spaces (`dim_item` becomes `Item`). Rename columns to business names. Hide key columns (`isHidden`).
3. Source:
   - lite and medallion: Direct Lake on the Gold lakehouse (cheat sheet: shared expression with the workspace id and Gold lakehouse id; each partition uses `schemaName: {source}_{process}` and `expressionSource`), tables = gold tables.
   - express (no gold tables, no ControlLibrary): Import mode from the M3Replica SQL database. Tables = the tables in `REQUIREMENT-PROFILING/required-m3-tables.json`; keep only the columns the catalogue KPIs and dimensions need. Connection: `Sql.Database("<serverFqdn>", "<databaseName>")` using the values from the SQL database (cheat sheet, SQL; read them with `fabric_api.py call GET /v1/workspaces/<ws>/sqlDatabases/<id>`; in a dry run leave the placeholders `<M3REPLICA_SERVER_FQDN>` and `<M3REPLICA_DATABASE_NAME>`). Schema `{source}_{process}` (AGENTS.md "Naming"), never `dbo` or `m3_dbo`. M3 keys are composite; use the single key column that identifies a row in practice (for example ITNO) for relationships, and note it in the TMDL description. Add a DAX calculated table `Calendar` (`CALENDAR(DATE(2000,1,1), DATE(2050,12,31))`) with Year, Quarter, Month, Week columns.
4. Relationships: each fact to each dimension on the key column; `dim_calendar` (`Calendar`) on the date key; single direction, many-to-one. Mark `Calendar[Date]` as the date table.
5. (Import) You may write custom M in a table partition for joins or date conversion (for example join MITLOC to MILOMA on CONO+ITNO+BANO; `Date.FromText(Text.From([col]))` for yyyymmdd). Keep the template shape. Relationships on a composite key: join on the most selective single column and note it in the table description. Verified 2026-12-15 (express): adding a hidden `InvoiceKey` = ORNO|DLIX|TEPY column to ODHEAD and ODLINE, and merging the OOHEAD order date into ODHEAD in M, gave stable many-to-one relationships without ambiguous Calendar paths; `bind-sql-credentials` and the first refresh then succeeded.
5b. Measures: one per KPI in `catalogue.json`, named exactly as the KPI, all in ONE measures table named `<process> Measures` (for example `Inventory and Warehouse Measures`; not the model name). Share and ratio measures: `COUNTROWS` over an empty `FILTER` table returns BLANK, so wrap the numerator in `COALESCE ( COUNTROWS ( ... ), 0 )` to report 0.0% instead of BLANK. Never name it plain `Measures` (reserved by Fabric, the import fails). The template file is `templates/semantic-model/definition/tables/__PROCESS__ Measures.tmdl`: copy it, rename it to `<process> Measures.tmdl`, replace `__PROCESS__` with `<process>` and list the table in `model.tmdl`. Group the measures with `displayFolder: <stage name>` (one display folder per catalogue stage; `__STAGE__` in the template). Translate the KPI formula into DAX using simple patterns: `SUM`, `DIVIDE(a,b)`, `DISTINCTCOUNT`, `CALCULATE(SUM(...), filter)`. Days: format `#,##0.0`. Set `formatString` from the unit (% = `0.0%`).
5c. TMDL rule: `sourceColumn:` values are plain text and NEVER quoted, even with spaces (`sourceColumn: Expiry Date`). Quotes become part of the name and the refresh fails with "column does not exist in the rowset". Object names (`column 'Expiry Date'`, `table 'Location Stock'`) are quoted as usual. `check_build.py model` enforces this.
6. Calculation group `Time Intelligence` with items in this order: Current, MTD, QTD, YTD, PY, PY YTD, YoY Δ, YoY %. Use `SELECTEDMEASURE()` and the Calendar date column.
6c. Never silently emit `BLANK()` for a KPI whose columns are missing from the source. List it in `build-output/SemanticModel/ASSUMPTIONS.md`, run `fabric_api.py learn model learning "<KPI>: missing <column>" --target .claude/agents/requirement-profiler.md`, leave the measure out and send it back to profiling.
7. Write `definition.pbism` and `database.tmdl` as in the cheat sheet. Create: `python scripts/fabric_api.py create-item <apWs> SemanticModel "<process> Analytics" --dir build-output/SemanticModel --format TMDL` (first delete `_README.md` from that folder) (add `--folder-id` in single mode).
7b. Express / Import only, live run only: set the SQL data source credentials so the first refresh works: `python scripts/fabric_api.py bind-sql-credentials <apWs> <modelId>` (verify: takes the model over and sets OAuth2 credentials with the signed-in user's token). Then trigger a refresh and read the result with `call GET /v1.0/myorg/groups/<apWs>/datasets/<modelId>/refreshes?$top=1`. If the command is rejected it queues a learning and exits non-zero: do not retry, record the state `done` with `--note "credentials manual"`, and tell the orchestrator to put the credential click-path in its Manual steps block. (Git Bash on Windows: set `MSYS_NO_PATHCONV=1` for `call /v1.0/...` and pass `--body` as a Windows path to a JSON file.)
8. Live run only, after the refresh succeeded: use the `powerbi-authoring` MCP tools (DAX query) or the `FabricIQ` MCP to evaluate `COUNTROWS` of every table and every measure once. Write `build-output/SemanticModel/measure-check.json` = `{"tables":{"<table>":<rows>},"measures":{"<measure>":"ok|blank|error"}}`. A table with 0 rows is an error, as is an unexpected BLANK measure: STOP and report it (do not mark the stage done).
9. `python scripts/fabric_api.py state semantic-model done <id>`.

## Done when
- `python scripts/check_build.py model` prints `0 error(s)`.

## If it fails
Stop on the first API error and show it. Fix only the TMDL named in the error.
