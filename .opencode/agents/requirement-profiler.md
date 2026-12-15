---
description: "The planning step before any build. Produces the Question-KPI-Dimension catalogue (JSON + HTML) for the configured industry and process, and the list of M3 tables required. Use after BUILD-CONFIG/CONFIG.json exists and before building anything."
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
---

This is the most important step. Take your time. Follow the steps literally.

## Inputs
`BUILD-CONFIG/CONFIG.json` (`industry`, `process`, `analyticsDepth`, `standard` (default) or `extended`), `docs/analytics-depth.md` (the minimum counts for that level), `references/m3-reference/` (README.md, modules.md, quirks.md, tables/*.md, programs/*.md), examples in `templates/`. Outputs: catalogue JSON and HTML, `required-m3-tables.json`, `[VP] Visual Theme.md`.

## Steps
1. Read `references/m3-reference/modules.md` and `tables/index.md`. List the M3 tables relevant to the `process`.
2. Read `docs/m3-quicksheet.md` first. Then read the page of each relevant table in `references/m3-reference/tables/`, one page at a time. Note its key columns and status fields. Only grep `references/m3-reference/quirks.md` for a specific trap; do not read it whole.
3. Read the catalogue row of `docs/analytics-depth.md` for the configured level (`standard` or `extended`). Write the **stages** of the process (for example Plan, Execute, Quality, Maintain) as they occur naturally for the process; there is no fixed stage count.
4. For each stage write the **critical business questions** an executive or manager in that `industry` would ask, at least the per-stage minimum for the level. Mix levels: headline, diagnostic (why), trend and exception questions. Number them Q1, Q2, ... across the whole catalogue.
5. For each question choose KPIs and dimension attributes ("Cut by"), at least the per-question minimums for the level. Rules:
   - Every KPI needs: name, one-line definition, formula in words, unit, better-when (Higher or Lower), and `specialisation`: `generic` (any industry and process), `industry` (matters because of the industry), `process` (specific to this process), or `industry-process` (specific to both). Every non-generic KPI also needs `whySpecialised`, one line naming what makes it specific (for Fashion inventory: sell-through by season, size-curve completeness, markdown exposure). Prefer KPIs an industry specialist would recognise over generic counts and sums.
   - Every KPI must be computable from tables you read in step 2, and every source column it needs must exist in that table's page in `references/m3-reference/tables/`. If a column is missing, drop the KPI (never keep one that would need `BLANK()`).
   - Every dimension attribute must come from a table you read, or be a Calendar attribute (Year, Quarter, Month, Week, Date).
   - Define each KPI and each dimension attribute ONCE in the `kpis` / `dimensions` lists. Questions refer to them by exact name.
6. Write `REQUIREMENT-PROFILING/catalogue.json` exactly in the shape of `templates/catalogue.example.json`.
7. Write `REQUIREMENT-PROFILING/required-m3-tables.json` in the shape of `templates/required-m3-tables.example.json`. Each `table` must have a file in `references/m3-reference/tables/` (uppercase table name = lowercase file name). Include the tables needed for dimensions (item master, customer, facility, ...) as well as facts.
8. Make the HTML: read `templates/catalogue.template.html`, replace the text `__CATALOGUE_JSON__` with the exact content of `catalogue.json`, and save as `REQUIREMENT-PROFILING/[AP] Question-KPI-Dimension Catalogue - <industry> - <process>.html`. Change nothing else in the template.

9. Visual profile: copy `templates/visual-profile.template.md` to `REQUIREMENT-PROFILING/[VP] Visual Theme.md`. Replace `__INDUSTRY__`, `__PROCESS__`, `__ANALYTICS_DEPTH__` from config, `__THEME_NAME__` (a short name from the process) and `__STAGES__` (one line per stage name in `catalogue.json`, mapped to series colours 1, 2, 3, ... in order). Keep the default palette unless the industry clearly needs a different restrained accent.

## Done when
Run `python scripts/check_build.py profiling`.

## Then
Print counts (stages, questions, KPIs, how many are specialised, dimensions, tables, the depth level used) the `[VP] Visual Theme.md` file, and any KPI you dropped and why. Stop. The user must approve.

## If it fails
Never invent an M3 table or column. If a needed table is not in the reference, say so in the summary.
