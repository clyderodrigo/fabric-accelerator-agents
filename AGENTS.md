# Fabric Accelerator Agents

Works with Claude Code and opencode. This file is the canonical instructions (`CLAUDE.md` imports it).

Agentic framework that builds an analytics platform on Microsoft Fabric. Spec: `requirement.md`. Design: `docs/architecture.md`.

## Launcher (entry point)
When the user's message is just "go", "start", "begin", "launch", "menu", "hi" or similar, with no specific task: run `python scripts/launcher.py`, then copy its complete output (banner, ready state, numbered actions) into your reply inside a fenced code block. Tool output is collapsed in the terminal, so the user cannot see it unless you paste it; never summarise it or reply only "pick an action". Then stop and wait for the user to pick an action. Do not start any build or read other files first. Menu numbers shift with state, so map the chosen action by its label, not its number: "Configure build" → run `python scripts/launcher.py --configure` (opens `FABRIC-BUILDER.html`), "Discover existing workspace" → `workspace-discoverer`, "New build" → run `python scripts/runlog.py start --new` (archives the current build output and catalogue into `RUN-ARCHIVE.zip`), then `requirement-profiler`, then stop at the planning gate; "Run requirement profiling" → `requirement-profiler`, "Review catalogue" → open the catalogue HTML, "Approve catalogue and build" / "Resume build" → `orchestrator`, "Finish run" → one operation: orchestrator step 7 (absorb learnings: propose edits, wait for approval; skipped when the queue is empty or a stage failed), then `python scripts/runlog.py finish --archive`; the rest per "Run order". Approving the catalogue is the planning gate.

## Inputs
`BUILD-CONFIG/CONFIG.json` (exported by `FABRIC-BUILDER.html` in the project root; open it in a browser). Never hardcode business, industry, process or environment: read them from config.

| Key | Values |
|---|---|
| `business` | letters, digits, `_`, `-` |
| `industry`, `process` | listed option or free text |
| `environment` | `[DEV]`, `[TST]`, the business name (production), or `""` (none: no prefix) |
| `dataEngineeringSetup` | `express` (Source→Model), `lite` (Source→Gold→Model), `medallion` (Source→Bronze→Silver→Gold→Model) |
| `workspaceSetup` | `multi` (3 workspaces) or `single` (1 workspace, 3 numbered top-level folders: 01 Data Engineering, 02 Analytics Platform, 03 `<process>` Analytics) |
| `workspaceMode` | `create` or `existing` |
| `existingWorkspaces` | only when `existing`: `{single}` or `{dataEngineering, analyticsPlatform, processAnalytics}` Fabric workspace URLs |
| `existingStores` | only when `existing`: exact names of the existing data stores the setup uses. `express` `{m3Replica}`; `lite` `{m3Replica, gold}`; `medallion` `{m3Replica, bronze, silver, gold}`. Defaults `M3Replica`, `Bronze`, `Silver`, `Gold`, user-editable. `m3Replica` is a SQL database, the others lakehouses. Multi mode: `m3Replica` and `bronze` in Data Engineering, `silver` and `gold` in Analytics Platform; single mode: all in the one workspace |
| `sampleSource` | `{source, years, volume}`: `source` is `m3` (only option for now; it prefixes the schema name), `years` and `volume` size the simulated M3Replica data |
| `analyticsDepth` | one value, `standard` (default) or `extended`, applied to catalogue, report and agent: scales questions/KPIs/cut-bys, report pages and visuals, agent examples. Minimums in `docs/analytics-depth.md` (a legacy `{catalogue, report, agent}` object is still read per area) |

Preserve unknown keys when editing CONFIG.json.

## Runs (per configuration, timestamped)
Each build configuration is its own run: id `<business>_<industry>_<process>_<setup>-<workspaceSetup>_<YYYYMMDD-HHMMSS>`. `python scripts/runlog.py start` (orchestrator step 3) resumes the current run while `BUILD-CONFIG/CONFIG.json` is unchanged; a changed config or `--new` archives `build-output/` and the generated `REQUIREMENT-PROFILING/` files into the single root-level `RUN-ARCHIVE.zip` (entries `<id>/build-output/...`, `<id>/REQUIREMENT-PROFILING/...`) and starts a fresh run, so stale state is never reused. `runlog.py finish` writes the run summary (with `--archive` it also moves the live output and catalogue into the zip); `runlog.py list` shows past runs. The archive is a backup only: agents never open it or search it for context. `runlog.py migrate` converts an old `runs/` folder into the zip. Live run files: `build-output/run.json`, `run.log`, `config.snapshot.json`.

## Run order (orchestrator drives this; use the `orchestrator` agent)
1. `workspace-discoverer` (only if `workspaceMode=existing`) → `REQUIREMENT-PROFILING/existing-storage.json`
2. `requirement-profiler` → catalogue HTML + `required-m3-tables.json` + `[VP] Visual Theme.md` (visual profile for the report theme). **Planning gate: user must approve before any build.**
3. `m3-replica-builder` → M3Replica SQL database (structures from `references/m3-reference`, simulated data)
4. `data-engineer` → ControlLibrary, Bronze/Silver/Gold, pipelines, notebooks
5. `semantic-modeller` → `{process} Analytics`
6. `report-builder` → `{process} Scorecard x Performance`
7. `data-agent-builder` → `{process} Agent`

## Context rules (keep your context small)
- Read only the files your agent file names. Never list or read whole skill folders; open one reference file at a time and only the part you need (grep first).
- Read `docs/m3-quicksheet.md`, not the whole `quirks.md`. Read table pages one at a time.
- Start from the templates in `templates/` (semantic-model, report, pipelines, notebooks, m3replica, catalogue). Copy, then change only the placeholders. Do not write TMDL, PBIR or pipeline JSON from scratch.
- Write big outputs to files; do not print them. Keep your replies short.
- After each stage run `python scripts/check_build.py <stage>` and fix every ERROR before continuing.
- Stage by stage runs are fine: state lives in `build-output/state.json`. See `docs/RUNNING.md`.

## Naming (use exactly)
- `prefix` = `environment` + one space, or nothing if `environment` is empty.
- Multi mode: workspaces `<prefix>Data Engineering`, `<prefix>Analytics Platform`, `<prefix><process> Analytics` (the third workspace is named after the process).
- Names never contain & / \ : * ? " < > | # % (the configurator enforces it; `fabric_api.py` create-folder/create-item refuse them). Process names use 'and', e.g. 'Inventory and Warehouse'. When composing the single-mode `03 <process> Analytics` folder, sanitise `&` to `and` (e.g. process 'Inventory & Warehouse' becomes `03 Inventory and Warehouse Analytics`).
- Single mode: one workspace `<prefix><business>` with top-level folders `01 Data Engineering`, `02 Analytics Platform`, `03 <process> Analytics` (for example `03 Inventory and Warehouse Analytics`). Item locations below are inside those folders instead of separate workspaces ("the `<process> Analytics` workspace" below means that third folder).
- Data Engineering holds: `ControlLibrary`, `Master Orchestrator`, Bronze lakehouse `Bronze`, and folders `00 Sample Source` (`M3Replica`), `01 Bronze Stage` (`Bronze-Ingest`), `02 Silver Stage` (`Silver-Curate-Cleanse`), `03 Gold Stage` (`Gold-Facts-Dimensions`). Only what the `dataEngineeringSetup` needs is created: `express` only `00 Sample Source`; `lite` also `03 Gold Stage`; `medallion` all. In `existing` mode the stores come from `existingStores` by exact name (ids in `REQUIREMENT-PROFILING/existing-storage.json`) and nothing else is matched; stores the setup does not use are not asked for or touched.
- Analytics Platform holds lakehouses `Silver`, `Gold` and semantic model `<process> Analytics`. The semantic model's measures live in one table, named `<process> Measures` (never plain `Measures`: reserved by Fabric; do not confuse it with the model `<process> Analytics`), grouped by display folder per stage.
- The `<process> Analytics` workspace (multi) or folder (single) holds report `<process> Scorecard x Performance` and agent `<process> Agent`.
- State keys written by the orchestrator: `ws.dataEngineering|analyticsPlatform|processAnalytics`, `folder.dataEngineering|analyticsPlatform|processAnalytics` (single mode only), `folder.sample|bronze|silver|gold`. Read ids from `build-output/state.json` (`python -c` or Read). In single mode every `create-item` needs `--folder-id`.
- Schema for all data, in the source database and in every lakehouse (Bronze, Silver, Gold): `{source}_{process}` = `sampleSource.source` + `_` + process lowercased, every run of non-letters/digits replaced by `_`, ends trimmed. "Production and Maintenance" with source `m3` gives `m3_production_and_maintenance`. Nothing is loaded outside a schema (no `dbo`, no unschemaed lakehouse tables). Lakehouses are always created schema-enabled (`enableSchemas: true`).

## State keys (the only valid keys for `fabric_api.py state <key> <status>`)
`workspace-discoverer`, `requirement-profiler`, `m3replica`, `m3replica-extend`, `data-engineer`, `semantic-model`, `report`, `data-agent`; patterns `ws.*`, `folder.*`, `lakehouse.*`, `decisions.*`. Status: `pending|running|done|failed|skipped|manual`. Agent files use only these canonical keys (stage names are not accepted as keys); anything else is rejected. `fabric_api.py verify <key>` checks that a stored `ws.*`/`folder.*` id still exists (marks it `failed` if not). User decisions (planning-gate approval, capacity) are stored as `decisions.<name>` and read back on resume; never ask the same question twice.

## Rules for the agents (small-model safe)
- Follow your agent file's steps literally, in order, one step at a time. Do not skip or merge steps. Do not rename anything.
- Before any Fabric call read `docs/fabric-cheatsheet.md`. Use `scripts/fabric_api.py` for calls, folders, items, jobs and SQL (`fabric_api.py sql --db <state-key|name> (-Q "..." | -i file)` wraps sqlcmd); never hand-write HTTP or sqlcmd calls.
- Write files to `build-output/` first (inspect-able), then deploy. Record progress with `python scripts/fabric_api.py state <step> <done|failed> [id]` (file `build-output/state.json`); on a re-run skip `done` steps.
- Dry run: `FABRIC_DRY_RUN=1` or `--dry-run` writes requests to `build-output/dry-run/` and sends nothing.
- M3 facts come only from `references/m3-reference` (read `quirks.md`). Never invent M3 tables or columns.
- Never delete items. In existing workspaces the names in `existingStores` are used as given: no matching and no validation of the stores; a missing named store stops the build.
- Stop at the first error, show it, record state `failed`. Do not guess fixes.
- Learnings: on every error, retry or workaround run `python scripts/fabric_api.py learn <stage> <error|rootcause|learning> "<summary>" [--evidence ..] [--fix ..] [--target <framework file>]`. This fills `learnings/queue.jsonl`; on a successful build the orchestrator proposes framework edits from it, you approve, and `python scripts/learnings.py absorb` logs them in `learnings/absorbed.md` and empties the queue.
- Items marked "(verify)" in the cheat sheet or agent files are undocumented: try once, and if rejected tell the user the manual step.
- Future (no action): multiple source connectors, ControlDB, Control App, Monitor App, fact/dim dependency pipeline.

## Tooling shipped in the repo
- **Skills (active, auto-discovered)**: `.claude/skills/` = sqldb-cli, spark-cli, variable-library-cli, semantic-model-authoring, powerbi-report-cli, context-authoring-cli, plus `.claude/common/`. Vendored from microsoft/skills-for-fabric v0.3.25, see `.claude/skills/VENDORED.md`. **Reference-only skills** live in `.claude/skills-extra/` (sqldw-cli, fabriciq, search-consumption-cli, e2e-medallion-architecture, pipeline-migration, git-integration-operations-cli, deployment-pipelines-authoring-cli); they are not auto-loaded. Read one only when an agent file or you need it; to re-enable one, move its folder into `.claude/skills/`.
- **Subagents**: sources in `.claude/agents/`. For opencode run `node scripts/sync-agents.mjs` to regenerate `.opencode/agents/` after editing them.
- **MCP servers (all remote/hosted, nothing to install)**: see https://learn.microsoft.com/en-us/rest/api/fabric/articles/mcp-servers/fabric-mcp-servers-list

| Server | Endpoint | Use |
|---|---|---|
| `fabric-core` | `https://api.fabric.microsoft.com/v1/mcp/core` | workspaces, folders, items and definitions, capacities, shortcuts, `get_knowledge` (no run-job tool) |
| `fabric-sqlendpoint` | `https://api.fabric.microsoft.com/v1/mcp/dataPlane/sqlEndpoint` | `execute_query` on warehouses / lakehouse SQL endpoints |
| `FabricIQ` | `https://fabriciq.svc.cloud.microsoft/v1/mcp/fabriciq` | DAX questions over published models |
| `microsoft-learn` | `https://learn.microsoft.com/api/mcp` (no auth) | Microsoft docs and code sample lookup: use when an API, TMDL or PBIR detail is not in the cheat sheet or skills. Tools `microsoft_docs_search`, `microsoft_docs_fetch`, `microsoft_code_sample_search`. |
| `fabric-docs` | local stdio (`npx --no-install fabmcp server start --namespace docs --mode all --read-only`) | offline docs toolset of `@microsoft/fabric-mcp`: item-definition formats, API specs. Pinned in `package.json`, no auth |
| `powerbi-authoring` | `https://api.fabric.microsoft.com/v1/mcp/powerbi/authoring` | semantic model authoring (preview). Needs the tenant setting "Users can use the Power BI Model Context Protocol server endpoint". |

  Claude Code: `.mcp.json` (tokens via `az`; `microsoft-learn` needs no token). opencode: `opencode.json` (`microsoft-learn` needs no token); first run `export FABRIC_TOKEN=$(scripts/fabric-token.sh)` (PowerShell: `$env:FABRIC_TOKEN = ./scripts/fabric-token.ps1`); tokens last about an hour, so re-run. Core needs the delegated scopes Workspace.ReadWrite.All, Item.ReadWrite.All, Capacity.Read.All, Catalog.Read.All, OneLake.ReadWrite.All.
- Jobs and pipelines have no remote MCP tool: use `scripts/fabric_api.py run-job`. For builds prefer the script (dry run, state, idempotent create-item); the MCP tools are an equal alternative for one-off lookups and edits.
- The local Fabric MCP docs toolset (`fabric-docs`) is pinned through `package.json` (`npm install`). The local `powerbi-modeling-mcp` and the DataFactory MCP stay out. Never enable the hosted and the local Power BI authoring server together.

## Prerequisites
Azure CLI signed in (`az login`), Microsoft Fabric CLI `fab` (`pip install -r requirements.txt`, pinned; then `npm install` for the pinned npm tools; versions and rationale in `docs/TOOLING.md`), Python 3.10+, `sqlcmd`, the Power BI report validator `powerbi-report-author` (installed per project: run `npm install` in the project folder, which reads `package.json`; needs Node.js 20+; run it with `npx --no-install powerbi-report-author`; without it report validation is `check_build.py report` only), and optionally Node.js (also used by `scripts/sync-agents.mjs`). Run `scripts/doctor.sh` or `scripts/doctor.ps1` to check; nothing is installed automatically.
