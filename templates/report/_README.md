# Report template (PBIR)

Scaffolded with `powerbi-report-author scaffold --offline` (valid, pinned schemas). Do not edit the schema URLs.

Copy this folder to `build-output/Report/`, then:
1. Replace `__REPORT_NAME__` (.platform), `__SEMANTIC_MODEL_ID__` (definition.pbir).
2. One page = one folder `definition/pages/<pageId>/` (20 hex chars, new id per page) with `page.json` (set `name` = folder name, `displayName`). List every page id in `definition/pages/pages.json` `pageOrder`; set `activePageName` to the first.
3. A visual = `definition/pages/<pageId>/visuals/<visualId>/visual.json`, made by copying a file from `_visual-templates/` (card, table, bar, page-navigator). Set `name` = the folder name (20 hex chars). Replace `__MEASURES_TABLE__` (= `<process> Measures`), `__MEASURE__`, `__DIM_TABLE__`, `__COLUMN__` everywhere they appear (inside `SourceRef.Entity`, `Property`, `queryRef` and `nativeQueryRef`). Add a pillar label with `_visual-templates/text.json` (replace `__LABEL__`). Change only `position` x/y/width/height otherwise (all styling lives in the report theme, which comes from `[VP] Visual Theme.md`).
4. Delete `PAGE_ID` and `_visual-templates` and this file from `build-output/Report/` before uploading. Never upload `.pbip`.
5. Check: `powerbi-report-author validate build-output/Report` (if installed) and `python scripts/check_build.py`.
