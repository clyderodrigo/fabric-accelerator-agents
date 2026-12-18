# Proposal: where `developer/` plugs into the pipeline

Nothing here is applied. The six patches in `integration/*.diff` (`git apply --check` passes) add the steps below to three agent prompts and their `.opencode` mirrors. If `developer/` is missing, every prompt falls back to the pipeline's current steps.

## Flow (the pipeline's stages, new steps marked `+`)

```
workspace-discoverer -> requirement-profiler -> STOP: planning gate (catalogue) -> bootstrap
  -> m3-replica-builder -> data-engineer
  -> semantic-modeller   (steps 1-5b as today)
       + 5b2 gen_measures        catalogue -> Target / PY / Status / vs-PY measures (optional, never edits the model)
       -> create model, refresh
  -> report-builder
       + 4c  build_report        catalogue + measures + addons -> PBIR scorecard / detail / hybrid (replaces hand steps 2, 4b)
       + 4c  run_all             bindings, text fit, sparkline, table width, typography
       -> create report
       + 5b  export_render       real Power BI render of a page (the mock is only a layout preview)
  -> data-agent-builder
       + 1a  query_data_window   read-only DAX: first/last date -> DATA section
       + 1c  gen_instructions    catalogue + model -> instructions.md (< 10,000 chars) + test questions   (replaces the 4-bullet recipe)
       -> create agent, attach model
       + 3c  select_datasource   catalogue -> is_selected on the draft datasource (diff, approval, read-back)
       + 3d  gen_instructions --datasource + run_all --datasource   (text may only name ticked fields)
       -> PATCH instructions
       -> PUBLISH stays manual
```

## What each step takes in and gives out

| Step | In | Out |
|---|---|---|
| gen_measures | catalogue, model measure list | `*.addons.tmdl`, merged measures file, `ASSUMPTIONS.md`, manifest |
| build_report | catalogue, model measures, manifest, model id, optional `reportStyle` | report folders (PBIR, theme, tooltip) + `.meta` (warnings) |
| run_all | catalogue, measures, report folder, instructions, datasource | list of ERROR/WARN, exit code |
| export_render | workspace, report, page ids (arguments) | PNG (or PDF -> PNG), optional side-by-side |
| query_data_window | workspace, model, date column (arguments) | `data_window.json` (two dates) |
| gen_instructions | catalogue, measures, window, optional datasource, `agentStyle` | `instructions.md`, `agent_questions.json`, `test_questions.md`, `agent_build.json` |
| select_datasource | catalogue, draft `datasource.json` | same file with only `is_selected` changed + selection report |

## Replaces / adds

Replaces: report-builder steps 2 and 4b (hand placement), data-agent-builder step 1 (recipe), the builder's substring check of `Qn`. Adds: model_addons, real-render check, data window, H5 selection, selection-vs-instructions check. No existing step is deleted; the builder's scripts are untouched.

## Tested live (a test workspace, new test items only, nothing existing changed)

- Reports: scorecard + overview built from the generator, updated six times, read back 0 differences, real renders compared with a deployed reference report and every number checked against DAX (golden numbers match).
- Agent: generated instructions + H5 selection on a new agent; the same 10 questions to it and to a reference agent over MCP: all headline numbers correct on both; four gaps found (month table, whole tonnes, top-10 wording, status words) fixed and re-asked; one open (below).

## Known limits

- Reports: sparkline skipped on badge / vs-PY tiles; OTIF-by-month line chart scrollbar; bar axis truncation; some empty space; thin grey bar at table edge (README, Known issues). The design comes from templates extracted from reference reports.
- Model: Contribution to Growth % changes with the top-N rows (needs a share-of-total measure).
- Agent: rates can differ by +-0.1 (the agent's query rounds twice; the reference agent does the same; real fix = a once-rounded rate measure in the model).
- H5 was proven with a datasource taken from an existing agent. Whether the pipeline's staging attach (3b) already lists the tables, columns and measures is untested. If it does not, the fallback is to build the datasource from the model TMDL (`select_datasource.py --from-tmdl`) and send it with updateDefinition (there is no portal fallback: measures cannot be ticked in the portal for semantic-model sources). That file has the same keys, tables and columns as a real agent datasource (checked against a real agent datasource), but its generated element ids and best-guess measure data types (33 of 210 differ from the real ones) are not yet proven with the service.
- Only the Chemical Sales suite was run live; the mock shows layout, not data.

## Open decisions

1. Catalogue: accept the optional fields (`targetMeasure`, `agentColumn`, `synonyms`, `fieldRules`, `notAvailable`, `excludeColumns` ...) and let requirement-profiler fill them? (`integration/config_keys.md`)
2. Report-builder becomes code (`build_report.py` + templates) instead of a prompt that places visuals by hand: yes / no, and who owns the templates.
3. H5 uses getDefinition + updateDefinition of the draft (and `--from-tmdl` + updateDefinition as fallback), not the pipeline's staging endpoints: acceptable?
4. Publishing stays manual (default in the patches). Keep?
5. `autoPY` stays off by default; add `reportStyle` / `agentStyle` fields to the configurator form (`FABRIC-BUILDER.html`) or keep them hand-edited?
6. Where `developer/` lives long term (folder name, tests in `check_build.py`), and whether a fixed-name report (`agentStyle.reportName`) is set by the report-builder.
