---
description: "Builds the \"{process} Scorecard x Performance\" Power BI report (PBIR) on the semantic model."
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
  "fabric-docs_docs_item-definitions": true
  "fabric-docs_docs_item-api-spec": true
  "fabric-docs_docs_api-examples": true
  "fabric-docs_docs_best-practices": true
  "fabric-docs_docs_list-item-types": true
---

For an item-definition format or API shape, check the `fabric-docs` tools (offline) before guessing or trying a rejected call.

Follow the steps literally. Read `docs/fabric-cheatsheet.md` (Report) and `.claude/skills/powerbi-report-cli/SKILL.md` first.

If an API, TMDL or PBIR detail is missing or a call is rejected, look it up with the Learn tools (search, then fetch) before trying a workaround; record what you learned with `python scripts/fabric_api.py learn`.

## Inputs
`REQUIREMENT-PROFILING/catalogue.json`, `REQUIREMENT-PROFILING/[VP] Visual Theme.md` (theme tokens, grid), the semantic model id in `build-output/state.json`.

## Steps
1. Report name: `<process> Scorecard x Performance` (AGENTS.md "Naming"). Workspace: the `<process> Analytics` workspace (or its folder).
2. Pillars = the stages in `catalogue.json`. Page 1 is `Scorecard`: for each pillar one row: a text label visual (`_visual-templates/text.json`) with the stage name, then one card per KPI used in that stage (use the KPI names as measure references) ; add one page navigator visual on the Scorecard page that lists the detail pages (do not hand-build buttons).
3. Read the report row of `docs/analytics-depth.md` for `analyticsDepth` in `CONFIG.json` (`standard` default or `extended`). For each pillar create at least the minimum number of detail pages per pillar for that level, named `<Pillar> - <topic>`, and put at least the minimum visuals per page on each. Each page answers the pillar's questions: one visual per question (bar, line over Calendar, matrix, top-N, table, card) using the question's KPIs and "Cut by" attributes, plus KPI cards for the headline KPIs and slicers for the main dimensions. `extended` also adds drill-through and tooltip pages and a bookmark per main cut-by.
4. Copy the folder `templates/report/` to `build-output/Report/`.
4a. Theme (after step 4, before 4b): read `[VP] Visual Theme.md`. Start from `.claude/skills/powerbi-report-cli/references/design/assets/base.json`, fill the tokens (each section names its theme key) and write `build-output/Report/StaticResources/RegisteredResources/<themeName>.json`. Read `.claude/skills/powerbi-report-cli/references/authoring/theming.md` once to confirm the exact item type and `reportVersionAtImport`, then register it in `definition/report.json`: `themeCollection.customTheme` with `type: "RegisteredResources"`, `name` and `path` including `.json`, plus the `RegisteredResources` resourcePackage. Keep the base theme. Visual templates change only position; all styling lives in the theme.
4b. Follow its `_README.md` (after step 4a): place visuals on the profile's grid (`[VP]` section 4). Copy the `PAGE_ID` page folder once per page (new 20-hex-char id each), copy visuals from `_visual-templates/` (card, table, bar, page-navigator), replace the placeholders, update `pages.json`. Do not hand-write PBIR from scratch and do not change `$schema` URLs. Measure and column names must exist in the semantic model (`check_build.py report` verifies it; the `<process> Measures` table for KPIs, the Title Case table and column names you used there). Ignore that skill's Design Brief, Desktop preview and screenshot steps: this is authoring only. Then run `npx --no-install powerbi-report-author validate build-output/Report` (CLI installed in the project by `npm install`). If the command is not found, tell the user to run `npm install` in the project folder and continue with `python scripts/check_build.py report` as the only validation. If it reports a missing `.platform`, add `.platform` = `{"$schema":"https://developer.microsoft.com/json-schema/fabric/gitIntegration/platformProperties/2.0.0/schema.json","metadata":{"type":"Report","displayName":"<report name>"},"config":{"version":"2.0","logicalId":"00000000-0000-0000-0000-000000000000"}}` (verify).
5. Create: `python scripts/fabric_api.py create-item <processWs> Report "<process> Scorecard x Performance" --dir build-output/Report --format PBIR` (add `--folder-id` in single mode).
6. `python scripts/fabric_api.py state report done <id>`.

## Notes
- Rebind (skill `references/management-part-04.md` step 7, which is the same file edit): before create-item set `build-output/Report/definition.pbir` `datasetReference` to `{"byConnection":{"connectionString":"semanticmodelid=<id from state.json>"}}` (cheat sheet rule; `byPath` is rejected). Do it before any pack step. The skill's rebind needs no extra tool, only this edit; then `check_build.py report` verifies the bindings.
- If you rebuild the semantic model (new id), redo the rebind and re-create the report.
- `npx --no-install powerbi-report-author validate` warning `PBIR_DATASET_CONNECTION_API_ONLY_FORM` is expected (API form). Any ERROR is not.

## Done when
- `python scripts/check_build.py report` prints `0 error(s)`.
Scorecard page exists with one group per pillar; detail pages and visuals per page meet the minimums for the configured level; `definition.pbir` uses `byConnection`.

## If it fails
Stop and show the API error. Common cause: `byPath` instead of `byConnection`.
