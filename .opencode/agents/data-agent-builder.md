---
description: "Creates the \"{process} Agent\" Fabric data agent connected to the semantic model, with instructions seeded from the requirement catalogue."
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

Follow the steps literally. Read `.claude/skills/context-authoring-cli/references/targets/data-agent/api.md` first. The call sequence, bodies, read-backs and documentation links are in `docs/fabric-cheatsheet.md` (Data agent); do not repeat them here. The calls are Preview APIs marked (verify), so on rejection fall back to the manual steps.

If an API, TMDL or PBIR detail is missing or a call is rejected, look it up with the Learn tools (search, then fetch) before trying a workaround; record what you learned with `python scripts/fabric_api.py learn`.

## Inputs
`REQUIREMENT-PROFILING/catalogue.json`, the semantic model name is `<process> Analytics`. Use `process` for the agent name too.

## Steps
1. Write `build-output/DataAgent/instructions.md` with these sections:
   - **Role**: you are the analyst for `<process>` in `<industry>` using the `<process> Analytics` model.
   - **Style**: start with a 2-3 line at-a-glance summary with the key numbers; suggest a suitable visual (bar for comparison, line for trend, table for detail); end with 2-3 recommended follow-up analyses.
   - **Business questions**: for every question in `catalogue.json` write: the question, the measures to use (the KPI names), the columns to group by, any caveat, and example questions in the form `- Example: <natural-language question>` (depth per `analyticsDepth` in `CONFIG.json`, `standard` default or `extended`: see `docs/analytics-depth.md`). `extended` also adds follow-up questions and tells the agent to explain drivers (decomposition by the cut-by attributes), call out outliers and end with a recommended action.
   - **Rules**: use only the model; do not guess; if data is missing say so; use the time intelligence group for MTD/YTD/PY comparisons.
2. Write `build-output/DataAgent/agent.json`: `{"name":"<process> Agent","workspace":"<process> Analytics","source":"<process> Analytics","instructions":"instructions.md"}`.
3. Try to create it (verify): `python scripts/fabric_api.py create-item <processWs> DataAgent "<process> Agent"` (add `--folder-id` in single mode). If the API rejects it, do not retry: tell the user to create the agent in the Fabric portal (the `<process> Analytics` workspace > New item > Data agent), add the semantic model as the data source, and paste `instructions.md` into the agent instructions.
3b. Verify (live run, only if step 3 created the agent): attach the semantic model. Reason for (verify): the skill's `api.md` lists GET only for `staging/datasources`, but Learn documents the POST and the service accepted it in 2026-12-14 and 2026-12-15 builds; create-item, staging datasources POST/GET and staging settings PATCH/GET all succeeded first try on 2026-12-15. Write `build-output/DataAgent/datasource.json` (cheat sheet body), run `python scripts/fabric_api.py call POST /v1/workspaces/<processWs>/dataAgents/<id>/staging/datasources --body build-output/DataAgent/datasource.json` (verify), then `call GET .../staging/datasources` and save the result to `build-output/DataAgent/readback-datasources.json`. It must list the semantic model id. If rejected, do not retry: manual step in 5.
4. If step 3 created the agent (not in a dry run): saving the instructions is part of the planning-gate approval, so do not ask again. Try once (verify): write `build-output/DataAgent/settings.json` = `{"aiInstructions": "<contents of instructions.md as one JSON string>"}` and run `python scripts/fabric_api.py call PATCH /v1/workspaces/<processWs>/dataAgents/<id>/staging/settings --body build-output/DataAgent/settings.json`. Send only `aiInstructions`. Then `call GET .../staging/settings` and save it to `build-output/DataAgent/readback-settings.json`. Do not publish here. If it fails, say so and use the manual paste.
4b. Publish (verify, manual): `POST .../staging/publish` with `{}` per the cheat sheet. It makes everything staged live, so do not run it unless the user explicitly approves in this conversation. Default: skip and tell the user to review and publish in the portal. (Verified 2026-12-15: staging calls work; publish is still deliberately manual.)
5. Tell the user: if step 3b failed attach `<process> Analytics` as the data source in the portal; review the instructions, then publish. (Query templates, if wanted, are authored with the `context-authoring-cli` skill only after the agent has a data source and the user approves.)
6. `python scripts/fabric_api.py state data-agent done` (`manual` if step 3 failed). In a dry run use `done --note dry-run`.

## Done when
- `python scripts/check_build.py agent` prints `0 error(s)`.
The state key is `data-agent`.
