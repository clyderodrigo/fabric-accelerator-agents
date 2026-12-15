---
description: "Builds the data engineering layer on Fabric from the approved profile - ControlLibrary, lakehouses, Bronze-Ingest pipeline, Silver and Gold notebooks and the Master Orchestrator - according to dataEngineeringSetup."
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
  "fabric-docs_docs_item-definitions": true
  "fabric-docs_docs_item-api-spec": true
  "fabric-docs_docs_api-examples": true
  "fabric-docs_docs_best-practices": true
  "fabric-docs_docs_list-item-types": true
---

For an item-definition format or API shape, check the `fabric-docs` tools (offline) before guessing or trying a rejected call.

Follow the steps literally. Read `docs/fabric-cheatsheet.md` (all of it) and `AGENTS.md` (Naming) first. Write all files under `build-output/` before calling Fabric.

If an API, TMDL or PBIR detail is missing or a call is rejected, look it up with the Learn tools (search, then fetch) before trying a workaround; record what you learned with `python scripts/fabric_api.py learn`. Before writing notebooks read `.claude/skills/spark-cli/SKILL.md`; before the ControlLibrary read `.claude/skills/variable-library-cli/SKILL.md` (open one reference file at a time).

## What to build per setup (`dataEngineeringSetup`)
| Item | express | lite | medallion |
|---|---|---|---|
| ControlLibrary | no | yes | yes |
| Lakehouse Bronze | no | no | yes |
| Lakehouse Silver | no | no | yes |
| Lakehouse Gold | no | yes | yes |
| Pipeline Bronze-Ingest | no | no | yes |
| Notebook Silver-Curate-Cleanse | no | no | yes |
| Notebook Gold-Facts-Dimensions | no | yes | yes |
| Pipeline Master Orchestrator | no | yes | yes |
For `express` build nothing here; run `python scripts/fabric_api.py state data-engineer done --note skipped` and stop.

Lakehouse locations: Bronze in the Data Engineering workspace; Silver and Gold in the Analytics Platform workspace. Folders (in the Data Engineering workspace/folder): Bronze-Ingest in `01 Bronze Stage`, Silver notebook in `02 Silver Stage`, Gold notebook in `03 Gold Stage`. The folders already exist (orchestrator Bootstrap); get their ids from `build-output/state.json` (`folder.bronze`, `folder.silver`, `folder.gold`). Add `--folder-id` to `create-item` for items that belong in a folder (and every item in single mode, see AGENTS.md).

## Steps
1. Lakehouses: write `build-output/lakehouse-creation.json` = `{"enableSchemas": true}`. For each lakehouse needed (if `existingStores` names it, `bronze`/`silver`/`gold`, use that lakehouse: take its id from `existing-storage.json` `stores.<key>.id`, record it with `state lakehouse.<name> done <id>` and do not create it; ignore stores the setup does not use): `python scripts/fabric_api.py create-item <ws> Lakehouse <Bronze|Silver|Gold> --creation-payload build-output/lakehouse-creation.json`. Record ids with `fabric_api.py state lakehouse.<name> done <id>`.
2. Metadata for ControlLibrary. From `REQUIREMENT-PROFILING/catalogue.json` and `required-m3-tables.json` write these JSON strings:
   - `bronze_tables`: `[{"table":"MITMAS","mode":"full"}]` for every required table (mode `full` or `incremental`; use `incremental` only for big transactional tables that have LMDT).
   - `silver_tables`: `[{"table":"MITMAS","dateColumns":["MMRGDT"]}]` (date columns = INT yyyymmdd columns, from the reference pages).
   - `source_tables`: `["MITMAS","MWOHED"]` (all required tables).
   - `gold_tables`: `[{"name":"dim_item","type":"dim","dependsOn":[],"sql":"SELECT ..."}, {"name":"fact_production","type":"fact","dependsOn":["dim_item"],"sql":"SELECT ..."}]`. Make one dimension per Dimension in the catalogue and one fact per group of KPIs. The SQL is Spark SQL over the source tables (by plain name, for example `SELECT MMITNO AS ItemNumber ... FROM MITMAS`) and over earlier gold tables. Include the key columns and every column that a KPI formula or "Cut by" attribute needs. Convert yyyymmdd INT dates with `to_date(cast(col as string),'yyyyMMdd')` when the source is Bronze or the SQL database (in Silver they are already dates). The calendar dimension `dim_calendar` is built by the notebook; do not write SQL for it.
3. ControlLibrary: write `build-output/ControlLibrary/variables.json`, `settings.json` (`{"valueSetsOrder":[]}`) following the cheat sheet. Variables (all String): `schema_name` (`<source>_<process>`, used for the source database and every lakehouse), `source_mode` (`silver` for medallion, `sql` for lite), `source_server`, `source_db`, `ws_de_id`, `ws_ap_id`, `bronze_lh_id`, `silver_lh_id`, `gold_lh_id`, plus the four JSON variables from step 2. Create: `create-item <deWs> VariableLibrary ControlLibrary --dir build-output/ControlLibrary` (no `--format`).
4. Notebooks: copy `templates/notebooks/silver-curate-cleanse.py` and `gold-facts-dimensions.py` unchanged into `build-output/notebooks/<name>/notebook-content.py`. Create each with `--format fabricGitSource` in the right folder. Do not edit the notebook code; only the library values change behaviour.
5. Bronze-Ingest (medallion only). Copy `templates/pipelines/bronze-ingest.pipeline-content.json` to `build-output/pipelines/Bronze-Ingest/pipeline-content.json` and replace every `__PLACEHOLDER__` (library id, workspace id, Bronze lakehouse id, database name, connection id). The pipeline needs a Fabric connection to the SQL database: ask the user for its connection id (portal > Manage connections) or set it to the id they give; do not invent one. **(verify)** The Copy activity shape is not in the vendored skills; if the API rejects it, tell the user to copy a working Copy activity JSON from the portal.
6. Master Orchestrator: copy `templates/pipelines/master-orchestrator.pipeline-content.json` to `build-output/pipelines/Master Orchestrator/pipeline-content.json`. medallion keeps all three activities; lite keeps only `Gold-Facts-Dimensions` and removes its `dependsOn`. Replace the placeholders with real ids.
7. Run once: `fabric_api.py run-job <deWs> <masterOrchestratorId> Pipeline`. Then in the Gold lakehouse confirm the gold tables exist.
8. Record each item: `fabric_api.py state <item> done <id>`; finally `state data-engineer done`.

## Done when
- `python scripts/check_build.py engineering` prints `0 error(s)`.
All items for the setup exist under `build-output/` (and in Fabric in a live run); `gold_tables` has at least one dim and one fact.

## Dry run
Steps 2-6 write files and `create-item` is dry-run; skip step 7. State `done`.

## If it fails
Stop. Show the job failure reason. Do not change names. Do not delete items.
