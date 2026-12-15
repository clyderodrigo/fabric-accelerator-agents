# Absorbed learnings

Learnings recorded during builds and folded into the framework (newest last). The open queue is `learnings/queue.jsonl`; `python scripts/learnings.py absorb` appends here and empties it.

- 2026-12-14 [semantic-model/rootcause] TMDL `sourceColumn: 'Expiry Date'` keeps the quotes as part of the name, so refresh fails with "column does not exist in the rowset" -> scripts/check_build.py (ERROR on quoted sourceColumn), docs/fabric-cheatsheet.md
- 2026-12-14 [semantic-model/error] A table named `Measures` is rejected by Fabric (reserved) -> measures table is now `{process} Analytics` with display folders per stage; check_build.py, semantic-modeller.md, report-builder.md, template renamed
- 2026-12-14 [semantic-model/learning] check_build.py hardcoded the process name for the measures table -> reads the process from config
- 2026-12-14 [discovery/error] The discoverer proposed Gold and a DW for an express build -> workspace-discoverer.md now filters stores by dataEngineeringSetup
- 2026-12-14 [semantic-model/learning] SQL data source credentials were not set during the build -> `fabric_api.py bind-sql-credentials` plus a Manual steps block in the orchestrator summary
- 2026-12-14 [tooling/learning] The SQL analytics endpoint of a SQL database lags behind the database; check contents with sqlcmd against the database itself -> docs/fabric-cheatsheet.md
- 2026-12-14 [tooling/learning] Git Bash rewrites a leading `/v1.0/...` path and `--body` must be a Windows path to a JSON file -> fabric_api.py strips the prefix for /v1.0/ too; docs/fabric-cheatsheet.md
- 2026-12-14 [tooling/learning] Data agent state key was `data-agent-builder` in practice and `data-agent` in the docs -> standardised on `data-agent`
- 2026-12-14 [m3-replica/learning] Simulated data was generic ("Item N", random codes) -> m3-replica-builder.md builds an industry profile first
- 2026-12-14 [catalogue/learning] Output was sparse -> analyticsDepth (standard | extended) in config, targets in docs/analytics-depth.md
- 2026-12-15 [bootstrap/error] Creating folder '03 Inventory & Warehouse Analytics' failed: Fabric rejects '&' in folder display names -> n/a
- 2026-12-15 [bootstrap/rootcause] AGENTS.md naming example uses '&' in the single-mode third folder name; Fabric folder names cannot contain '&' -> AGENTS.md
- 2026-12-15 [bootstrap/learning] Folder name with '&' rejected by Fabric; created '03 Inventory and Warehouse Analytics' with 'and' on user approval -> AGENTS.md
- 2026-12-15 [model/error] M3Replica_Fashion has no m3_inventory_warehouse schema; its tables are in m3_dbo and MITLOC, MILOMA, MITFAC, MITALO, CFACIL are missing (required-m3-tables.json) -> m3-replica-builder
- 2026-12-15 [semantic-model/error] create-item rejected database.tmdl: TMDL Unexpected line type for 'database Inventory and Warehouse Analytics' (name with spaces must be quoted) -> docs/fabric-cheatsheet.md
- 2026-12-15 [model/rootcause] database name with spaces is not quoted in TMDL database.tmdl -> templates/semantic-model
- 2026-12-15 [report/error] create-item Report returned 404 FolderNotFound for folder 69a12eec-0d1a-457c-b308-5b770ae8750e in workspace 66ca1b79-d790-49d4-b843-d949a50949e9 -> n/a
- 2026-12-15 [report/error] create-item Report failed: 404 FolderNotFound for folder 69a12eec-0d1a-457c-b308-5b770ae8750e in workspace 66ca1b79-d790-49d4-b843-d949a50949e9 -> n/a
- 2026-12-15 [bootstrap/error] folder.sample stored id 26e7984c-09f5-41eb-93bd-e327d965edce not found in Fabric at verify (pre-step B) -> n/a
- 2026-12-15 [m3-replica/error] SQL database lookup failed: capacity not active (step B, before seeding) -> n/a
- 2026-12-15 [m3-replica/rootcause] Workspace capacity devintedlapfbr02 (F4, e816ab1f) is paused/Inactive; Fabric rejects SQL database calls with CapacityNotActive -> docs/fabric-cheatsheet.md
- 2026-12-15 [bootstrap/error] call POST --body failed: PowerShell Set-Content -Encoding utf8 wrote a BOM and the script decoded with plain utf-8 -> n/a
- 2026-12-15 [bootstrap/rootcause] Windows PowerShell 5.1 Set-Content -Encoding utf8 emits a BOM; fabric_api.py load() reads bodies with utf-8 -> scripts/fabric_api.py
- 2026-12-15 [m3replica/error] SQL step blocked: sqlcmd is not installed / not on PATH, so fabric_api.py sql (which shells out to sqlcmd -G) cannot run -> n/a
- 2026-12-15 [m3replica/rootcause] Prerequisite missing on this machine: no sqlcmd.exe anywhere on PATH or in the default SQL Server tool paths; no pyodbc/pymssql either, so there is no TDS fallback -> docs/TOOLING.md
- 2026-12-15 [m3-replica/learning] sqlcmd 1.10.0 installed via winget but not on PATH in fresh shells; prepend 'C:\Program Files\SqlCmd' to PATH -> docs/TOOLING.md
- 2026-12-15 [semantic-model/error] verify failed transiently with DNS getaddrinfo error 11001 for ws.processAnalytics before semantic model stage; retried ok -> n/a
- 2026-12-15 [semantic-model/learning] COUNTROWS over an empty FILTER table returns BLANK so share measures returned BLANK instead of 0 percent; wrap numerator COUNTROWS in COALESCE 0 -> templates/semantic-model
- 2026-12-15 [semantic-model/learning] Time-Intelligence template has typo calculationItem YoY I instead of YoY Delta; corrected in generated model -> templates/semantic-model/definition/tables/Time-Intelligence.tmdl
- 2026-12-15 [semantic-model/learning] Express Import from M3Replica worked with hidden M composite InvoiceKey ORNO|DLIX|TEPY on ODHEAD/ODLINE and M merge of OOHEAD order date into ODHEAD; bind-sql-credentials and refresh succeeded first try -> .claude/agents/semantic-modeller.md
- 2026-12-15 [report/error] Theme validation failed with 8 errors: root border property unsupported by reportThemeSchema and base.json cardVisual border.radius/spacing.customizeSpacing/padding.* flagged unknown -> n/a
- 2026-12-15 [report/rootcause] base.json cardVisual overrides and an added top-level border key conflict with the validated theme schema; theme root border does not exist and cardVisual must keep only known props -> .claude/skills/powerbi-report-cli/references/design/assets/base.json
- 2026-12-15 [data-agent/learning] DataAgent create-item, staging datasources POST/GET, and staging settings PATCH/GET all succeeded first try; publish left manual -> .claude/agents/data-agent-builder.md
