# Semantic model template (TMDL)

Copy to `build-output/SemanticModel/`, then edit. Syntax follows `.claude/skills/semantic-model-authoring/references/kb/tmdl.md` (tabs for indentation, one `table` per file, `///` doc line above objects).

Pick ONE variant per setup, then delete the other variant's files:
- **lite / medallion: Direct Lake.** Keep `*.directlake.tmdl`. Rename `expressions.directlake.tmdl` to `expressions.tmdl`, `Calendar.directlake.tmdl` to `Calendar.tmdl`, and make one copy of `dimension.directlake.tmdl` / `fact.directlake.tmdl` per gold table, named `<Business Table Name>.tmdl`.
- **express: Import from the M3Replica SQL database.** Keep `*.import.tmdl`. Rename `expressions.import.tmdl` to `expressions.tmdl`, `Calendar.import.tmdl` to `Calendar.tmdl`, and make one copy of `table.import.tmdl` per required M3 table.

Rules:
- Replace every `__PLACEHOLDER__` (upper case) and every `__lower_case__` placeholder (source column/table names). `scripts/check_build.py` fails if any `__...__` is left.
- Drop `fact_` / `dim_` prefixes; use business-friendly names. Hide key columns (`isHidden`).
- `__PROCESS__ Measures.tmdl`: the measures table, named `<process> Measures` (never plain `Measures`, reserved by Fabric). Rename the file, replace `__PROCESS__`, one `measure` per KPI named exactly as the KPI, `displayFolder` = the stage name, DAX from the KPI formula. Copy the measure block; keep the `partition`. `sourceColumn:` values are never quoted.
- `model.tmdl`: one `ref table` line per table file (including `Calendar`, `<process> Measures`, `'Time Intelligence'`).
- `database.tmdl`: the database name is ALWAYS single-quoted (`database '<name>'`); an unquoted name with spaces fails with `Workload_FailedToParseFile`.
- Share/ratio measures: `COUNTROWS` over an empty `FILTER` table returns BLANK. Wrap the numerator in `COALESCE ( COUNTROWS ( ... ), 0 )` so the KPI reports 0.0% instead of BLANK.
- `relationships.tmdl`: one pair per fact-to-dimension and fact-to-Calendar. Remove unused ones.
- `Time-Intelligence.tmdl` is used as is. Calculation group syntax is not in the vendored skills: validate it live with the `powerbi-authoring` MCP or a DAX query.
- Files for upload = everything under this folder except `_README.md`.
