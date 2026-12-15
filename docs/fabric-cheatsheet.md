# Fabric cheat sheet (read before any Fabric API call)

Distilled from `.claude/skills/*` and `.claude/common/*`. Use `scripts/fabric_api.py` for calls, folders, item creation and jobs; this sheet tells you what goes *inside* the definitions. Items marked **(verify)** are not documented in the vendored skills.

## Remote MCP equivalents (`fabric-core`; same calls as the script)
| Task | MCP tool (fabric-core) | Script |
|---|---|---|
| Capacities | `list_capacities` | `call GET /v1/capacities` |
| Create workspace | `create_workspace` (`displayName`, `capacityId`) | `call POST /v1/workspaces` |
| Folders | `create_folder`, `list_folders` | `create-folder` |
| Create item (with definition, folder) | `create_item` | `create-item` |
| Read / replace definition | `get_item_definition`, `update_item_definition` | `create-item` (reuses and updates) |
| Find items | `list_items`, `search_catalog` | `call GET /v1/workspaces/<id>/items` |
| Guidance | `get_knowledge` | this sheet |
| Run a notebook or pipeline | none remote | `run-job` |
SQL on a warehouse or lakehouse endpoint: `fabric-sqlendpoint` `execute_query`. Folder APIs are preview.

## Setup
- Sign in: `az login`. Tokens: Fabric API `https://api.fabric.microsoft.com` (script handles it). SQL: `https://database.windows.net` (sqlcmd `-G` handles it).
- Everything is idempotent: `fabric_api.py create-item` reuses an item with the same name and type and only updates its definition.
- Dry run: set env `FABRIC_DRY_RUN=1` (PowerShell `$env:FABRIC_DRY_RUN='1'`; bash `FABRIC_DRY_RUN=1 python ...`). Nothing is sent; each request is saved as a numbered file in `build-output/dry-run/` and ids come back as `dry-run-id-N` (unique).
- Script output: stdout is only the result (for `create-folder` and `create-item` just the id). Progress lines go to stderr, so `ID=$(python scripts/fabric_api.py create-folder ...)` is safe.
- `state` can carry a note: `fabric_api.py state data-engineer done --note skipped`.
- Single mode: add `--folder-id <id from state key folder.<area>>` to every `create-item` (areas: dataEngineering, analyticsPlatform, processAnalytics; then the stage folder for DE items).

## Workspaces and folders
- Create workspace: `POST /v1/workspaces {"displayName": "...", "capacityId": "<id>"}`. List capacities: `GET /v1/capacities`. After assigning, wait until the workspace shows `capacityAssignmentProgress == "Completed"`. Before any SQL database call, confirm the capacity is active: a paused/Inactive capacity returns `CapacityNotActive`; resume it in the Azure portal (Fabric capacity > Resume), then rerun the stage.
- Single mode folders: `01 Data Engineering`, `02 Analytics Platform`, `03 <process> Analytics` (the third is named after `process`, e.g. `03 Inventory and Warehouse Analytics`).
- Fabric name rules: display names must not contain `& / \ : * ? " < > | # %` (the configurator enforces it; `fabric_api.py` create-folder/create-item refuse them). Process names use "and".
- Folders: `fabric_api.py create-folder WS "01 Data Engineering"` (API `POST /v1/workspaces/{ws}/folders`, preview; also MCP `create_folder`). Items go in a folder via `--folder-id`.
- Find a workspace id from a link: the GUID after `/groups/`.

## Definition envelope
`{"definition": {"format": "<fmt>", "parts": [{"path": "...", "payload": "<base64>", "payloadType": "InlineBase64"}]}}`
Put the files in a folder and let the script encode them: `fabric_api.py create-item WS Type "Name" --dir folder [--format fmt]`.

| Item type | `--format` | Files in the folder |
|---|---|---|
| `Notebook` | `fabricGitSource` | `notebook-content.py` (see Notebooks) |
| `DataPipeline` | none | `pipeline-content.json` = `{"properties":{"activities":[...],"libraryVariables":{...}}}` |
| `VariableLibrary` | **none (omit)** | `variables.json`, `settings.json`, `valueSets/<name>.json` |
| `SemanticModel` | `TMDL` | `definition.pbism`, `definition/database.tmdl`, `definition/model.tmdl`, `definition/tables/<t>.tmdl` |
| `Report` | `PBIR` | `definition.pbir`, `definition/report.json`, `definition/version.json`, `definition/pages/...` |
| `Lakehouse` | none | create with `--creation-payload` file containing `{"enableSchemas": true}` |
| `SQLDatabase` | none | create with `--creation-payload` file `{"creationMode": "new"}` |

## Notebooks (`.py` Fabric format)
```
# Fabric notebook source

# METADATA ********************
# META {
# META   "kernel_info": {"name": "synapse_pyspark"},
# META   "dependencies": {"lakehouse": {"default_lakehouse": "<id>", "default_lakehouse_name": "Gold", "default_lakehouse_workspace_id": "<ws>"}}
# META }

# CELL ********************

spark.sql("SELECT 1").show()

# METADATA ********************
# META {"language": "python", "language_group": "synapse_pyspark"}
```
Read variables: `lib = notebookutils.variableLibrary.getLibrary("ControlLibrary"); lib.gold_tables`. Booleans: `str(v).lower() == "true"`, never `bool(v)`.

## Variable Library
- `variables.json`: `{"variables":[{"name":"gold_tables","type":"String","value":"..."}]}` (use `value`, not `defaultValue`). Types: String, Integer, Boolean, ItemReference. Store JSON metadata as a **String** containing JSON text.
- `settings.json`: `{"valueSetsOrder": []}`. Optional `valueSets/<name>.json`: `{"name":"...","variableOverrides":[{"name":"x","value":...}]}`; native JSON types only.
- Pipeline use: in `properties.libraryVariables` add `"gold_tables": {"libraryName":"ControlLibrary","libraryId":"<id>","variableName":"gold_tables","type":"String"}`; reference with `{"value":"@pipeline().libraryVariables.gold_tables","type":"Expression"}`. Pipelines have no Number type.

## Pipeline activity (run a notebook)
`{"name":"Silver","type":"TridentNotebook","typeProperties":{"notebookId":"<id>","workspaceId":"<ws>","parameters":{}},"dependsOn":[{"activity":"Bronze","dependencyConditions":["Succeeded"]}]}`

## Running things
- `fabric_api.py run-job WS ITEM RunNotebook` (also `Pipeline`). Job states end `Completed` / `Failed` / `Cancelled`. **Never** wait for `Succeeded` on a job (that word is only for long-running operations). Never use `jobType=DefaultJob`. Do not retry a job POST after a timeout: list recent runs first.
- Pipeline parameters: body `{"executionData":{"parameters":{...}}}`.
- Notebook default lakehouse in a job body needs both `id` and `name`.

## SQL
- SQL database: `GET /v1/workspaces/{ws}/sqlDatabases/{id}` → `properties.serverFqdn`, `properties.databaseName`. Run: `sqlcmd -S <serverFqdn> -d "<databaseName>" -G -i file.sql` (use `-Q "..."` for one-liners).
- Lakehouse SQL endpoint (read only): `GET .../lakehouses/{id}` → `properties.sqlEndpointProperties.connectionString`; wait for `provisioningStatus == "Success"`; `-d` is the lakehouse name. After writing Delta tables, refresh: `POST /v1/workspaces/{ws}/sqlEndpoints/{id}/refreshMetadata`.
- Ports 1433 and 11000-11999 must be open. Only Entra auth.

## Semantic model (TMDL, Direct Lake on Gold)
- `definition.pbism`: `{"version":"4.2"}`; `database.tmdl`: `database '<name>'` (always single-quoted; unquoted names with spaces fail with `Workload_FailedToParseFile`, and a non-quoted database line fails with `Unexpected line type for 'database ...'`) + `compatibilityLevel: 1702`. Quote every table, `ref table`, partition and relationship table name the same way.
- Direct Lake: shared expression in `definition/expressions.tmdl`:
  `expression 'DirectLake - Gold' =` newline `let Source = AzureStorage.DataLake("https://onelake.dfs.fabric.microsoft.com/<workspaceId>/<lakehouseId>", [HierarchicalNavigation=true]) in Source` (tab-indented). Each table ends with
  `partition '<Name>' = entity` / `mode: directLake` / `source` / `entityName: <delta table>` / `schemaName: <source>_<process>` / `expressionSource: 'DirectLake - Gold'`. Columns need `sourceColumn`. Full example: `.claude/skills/semantic-model-authoring/references/kb/tmdl.md`. Table URL with a custom schema is `.../Tables/<schema>/<table>`. Alternative: create the model with `creationPayload.oneLakeTables` (see `kb/service-apis.md`).
- Calculation group: a table with `calculationGroup` items Current, MTD, QTD, YTD, PY, PY YTD, YoY Δ, YoY %.
- `updateDefinition` replaces **all** parts: always resend everything. Do not send `.platform`.

## Report (PBIR)
`definition.pbir` must be `{"version":"4.0","datasetReference":{"byConnection":{"connectionString":"semanticmodelid=<semantic model id>"}}}`. `byPath` is rejected. See `.claude/skills/powerbi-report-cli`.

## Data agent
Single source for the call sequence. Save each body in `build-output/DataAgent/` and read back what was stored. Every `/dataAgents/` call sent by `fabric_api.py` carries the header `x-ms-fabric-skill: context-authoring-cli` (required by the skill's `api.md`). Configuration (staging) APIs are in Preview. Checked on learn.microsoft.com 2026-12-14.

| Step | Call | Documented? |
|---|---|---|
| Create | `fabric_api.py create-item <ws> DataAgent "<name>"` (`POST /v1/workspaces/<ws>/dataAgents`) | Yes: [Create Data Agent](https://learn.microsoft.com/en-us/rest/api/fabric/dataagent/items/create-data-agent) |
| Attach semantic model | `POST .../dataAgents/<id>/staging/datasources`, body `{"type":"FabricItem","itemReference":{"referenceType":"ById","itemId":"<model id>","workspaceId":"<ws>"}}`; read back `GET .../staging/datasources` into `readback-datasources.json` | Yes: [Create Datasource](https://learn.microsoft.com/en-us/rest/api/fabric/dataagent/staging/create-datasource) (Learn lists SemanticModel as a FabricItem type). The skill's `api.md` lists GET only (incomplete); accepted in the 2026-12-14 build. Keep "(verify)". |
| Instructions | `PATCH .../staging/settings` `{"aiInstructions":"..."}`; read back `GET .../staging/settings` into `readback-settings.json` | Yes: [Update Settings](https://learn.microsoft.com/en-us/rest/api/fabric/dataagent/staging/update-settings), [Get Settings](https://learn.microsoft.com/en-us/rest/api/fabric/dataagent/staging/get-settings) |
| Publish | `POST .../staging/publish` with `{}`, then `GET .../settings` | Yes: [Publish Data Agent](https://learn.microsoft.com/en-us/rest/api/fabric/dataagent/items/publish-data-agent). Publishes everything staged, so it stays manual unless the user approves (see `.claude/skills/context-authoring-cli/references/targets/data-agent/publish.md`). |

If a call is rejected, give the user the portal steps.

## Top gotchas
1. Jobs end `Completed`, operations end `Succeeded`.
2. Variable Library: omit `format`; `value` not `defaultValue`; `variableOverrides` not `values`; folder `valueSets/`.
3. Lakehouse schemas (`enableSchemas`) can only be set at creation, so every Lakehouse is created with `enableSchemas: true` and all tables are written into the `<source>_<process>` schema.
4. `updateDefinition` replaces everything; send all parts.
5. Notebook ipynb needs `outputs: []`; prefer the `.py` format above.
6. PBIR needs `byConnection`.
7. SQL endpoint tables lag: refreshMetadata after writes.
8. Filter workspaces by `displayName`.
9. Write request bodies to a file, never inline JSON in the shell.
10. SQL database is case-insensitive; the lakehouse SQL endpoint is case-sensitive.
11. Creating items needs capacity on the workspace first.
12. Never delete items; create-item is idempotent by name.
13. TMDL `sourceColumn:` is plain text and never quoted, even with spaces (`sourceColumn: Expiry Date`). Quotes become part of the name and refresh fails with "The '<name>' column does not exist in the rowset". Object names (`column 'Expiry Date'`) are quoted as usual.
14. `Measures` is a reserved table name (import fails with "cannot be the reserved string 'Measures'"). The measures table is `<process> Measures` (the model stays `<process> Analytics`).
15. The SQL analytics endpoint of a Fabric SQL database lags behind the database (it can show old tables or none). Verify contents with `sqlcmd -S <server> -d "<db>" -G` against the database itself.
16. Git Bash on Windows rewrites a leading `/v1...` path argument. `fabric_api.py call` strips the prefix for `/v1/` and `/v1.0/`; for other tools set `MSYS_NO_PATHCONV=1`. `--body` is a path to a JSON file, and from Python on Windows it must be a Windows-style path (`C:/...`), not `/c/...`.
17. Model refresh result and error: `call GET /v1.0/myorg/groups/<ws>/datasets/<model>/refreshes?$top=1` (the error text is in `serviceExceptionJson`). Refresh one table: `call POST /v1.0/myorg/groups/<ws>/datasets/<model>/refreshes --body <file>` with `{"type":"full","commitMode":"transactional","objects":[{"table":"<name>"}]}`.
18. SQL data source credentials of an Import model are not set by deployment. `fabric_api.py bind-sql-credentials <ws> <model>` **(verify)** takes the model over and sets OAuth2 with the signed-in token; if rejected, manual: model > Settings > Data source credentials > Edit credentials > OAuth2 > Sign in > Refresh now.
19. `create-item` with a stale `--folder-id` returns `404 FolderNotFound` (and `verify` reports the stored folder id missing). Re-run `verify folder.<area>` and re-create/relook-up the folder instead of reusing old ids.
20. Record every failure, retry or workaround with `fabric_api.py learn`; successful builds absorb the queue into the framework.
