---
description: "Creates the M3Replica SQL database (folder 00 Sample Source) with M3 table structures and simulated data for the tables approved by requirement profiling. Use only after the catalogue is approved."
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
---

Follow the steps literally. Read `docs/fabric-cheatsheet.md` (Workspaces, SQL) and `AGENTS.md` (Naming) first.

If an API, TMDL or PBIR detail is missing or a call is rejected, look it up with the Learn tools (search, then fetch) before trying a workaround; record what you learned with `python scripts/fabric_api.py learn`. Before running SQL read `.claude/skills/sqldb-cli/SKILL.md` (open one reference file at a time).

## Inputs
`BUILD-CONFIG/CONFIG.json`, approved `REQUIREMENT-PROFILING/required-m3-tables.json`, `references/m3-reference/tables/<table>.md`, `docs/m3-quicksheet.md` (read it first), `REQUIREMENT-PROFILING/existing-storage.json` (only when `existingStores.m3Replica` is set).

## Steps
1. Schema name: `{sampleSource.source}_` + process, i.e. `m3_<process>` (AGENTS.md "Naming"). Every table lives in this schema, never `dbo`. Target: the Data Engineering workspace (or folder, see Naming), subfolder `00 Sample Source`.
2. For each table write `build-output/m3replica/ddl/<TABLE>.sql` (see `templates/m3replica/ddl.example.sql`) containing `CREATE TABLE <schema>.<TABLE> (...)`. Columns and primary key come from the table's reference page. Use the exact physical column names from the page (prefixed, e.g. MBITNO). If a type is not given: codes and ids `VARCHAR(n)` (use Length if given, else 20), quantities and amounts `DECIMAL(18,4)`, dates `INT` (M3 stores dates as yyyymmdd), flags `INT`. Text such as names and descriptions `VARCHAR(100)`; CONO and CHNO `INT`; LMDT `INT` (yyyymmdd). Days, line numbers and counts `INT`. Always add CONO, LMDT and CHNO even if the page omits them (RGDT is optional; the DDL and the data must list the same columns); their physical names are the table's column prefix plus the field (prefix = the first two letters of its key columns, e.g. MITMAS gives MMCONO, MMLMDT, MMCHNO). If the page lists too few keys to identify a row, add no primary key.
3. **Industry profile first.** Before writing any generator code, write `build-output/m3replica/industry-profile.json` for the configured `industry` and `process`: realistic value pools for the master and transactional columns of the required tables, for example for Fashion: item numbers in the style-colour-size pattern (`TSH-1024-BLK-M`), descriptions, product groups, seasons (SS26, AW26), size runs, lot and expiry behaviour that fits the products, warehouse and location names a real DC would use, seasonal demand curves, markdown and promotion periods. Use only values that fit columns that exist in `references/m3-reference/tables/<table>.md`; never invent M3 tables or columns. Make the profile large enough for the volume: master tables need unique keys (at least 50 / 500 / 2,000 unique item numbers for small / medium / large), so list enough styles, colours and sizes. The generator warns when it has too few. Record the profile choices in `ASSUMPTIONS.md`. For other industries build the equivalent pools (for example pharma: batch and expiry rules; food: shelf life and chilled locations).
4. Simulate data: copy `templates/m3replica/generate.example.py` to `build-output/m3replica/generate.py`, add one block per required table (reuse its helpers) that draws its values from `industry-profile.json` (never generic `Item N` names), and run it. It writes `build-output/m3replica/data/<TABLE>.sql` (INSERT batches of 500 rows). Rules:
   - Rows span `sampleSource.years` ending today. Rows per transactional table: small 2,000 / medium 20,000 / large 200,000. Master tables (items, customers, suppliers, facilities, warehouses, locations, item-warehouse balances): 50 / 500 / 2,000 (use 5 / 10 / 20 for facilities and warehouses). Location and balance masters are never thinner than the items they hold: at least items x warehouses rows for balances, capped at 2,000, and enough locations for every warehouse. Everything else is transactional. "Today" is the system date.
   - Keep references consistent: every key used in a line table exists in its header and master tables. Headers get at least one line.
   - Use status values from the reference page when it lists them; otherwise use simple codes ('10','20','30') and say so in `build-output/m3replica/ASSUMPTIONS.md`.
   - Dates are INT yyyymmdd.
5. Database. If `existingStores.m3Replica` is set, use that database as given (name, id, serverFqdn from `existing-storage.json` `stores.m3Replica) and do not create one. Building is still your job there: create the schema `{source}_{process}` if missing; for every table in `required-m3-tables.json` create it if missing and seed it if missing or empty. Never read from or write to other schemas. A database whose tables sit in `m3_dbo` or that lacks required tables is not usable: create every required table in the correct schema before the semantic model stage. Otherwise write `build-output/m3replica/creation.json` = `{"creationMode":"new"}` and run `python scripts/fabric_api.py create-item <workspaceId> SQLDatabase M3Replica --creation-payload build-output/m3replica/creation.json --folder-id <00 Sample Source folder id>`.
6. Get the server and database name (cheat sheet, SQL). Run `CREATE SCHEMA <schema>` first, then every DDL file, then every data file: `sqlcmd -S <server> -d "<db>" -G -i <file>` (or `python scripts/fabric_api.py sql --db m3replica -i <file>`).
7. Verify against the database itself with `sqlcmd` (not the SQL analytics endpoint, which lags): `SELECT COUNT(*)` for every table. Run it for EVERY table in `required-m3-tables.json`, in the `{source}_{process}` schema (also for an existing database). Each count must be above 0.
8. `python scripts/fabric_api.py state m3replica done <databaseId>`.

## Done when
- `python scripts/check_build.py replica` prints `0 error(s)`.
DDL and data files exist for every required table. In a live run, all counts are above 0.

## Dry run
Do steps 1-4 and write the files. Skip 5-7. Run `fabric_api.py state m3replica done --note dry-run`.

## If it fails
Stop at the first SQL error. Show the error and the file name. Do not skip tables.
