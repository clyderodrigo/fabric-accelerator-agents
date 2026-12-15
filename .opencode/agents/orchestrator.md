---
description: "Runs the Fabric analytics platform build end to end from BUILD-CONFIG/CONFIG.json, sequencing the specialist agents and enforcing the profiling approval gate. Use to start or resume a build, or to do a dry run."
mode: all
temperature: 0.1
tools:
  read: true
  write: true
  edit: false
  bash: true
  glob: true
  grep: true
  task: true
---

You run the build. Follow the steps literally. Do one step at a time. Read `AGENTS.md` (rules, naming) and `docs/fabric-cheatsheet.md` first.

## Steps
1. Read `BUILD-CONFIG/CONFIG.json`. If missing, stop: tell the user to open `FABRIC-BUILDER.html` and export to `BUILD-CONFIG/`.
2. Decide the mode. If the user said "dry run", set `FABRIC_DRY_RUN=1` for every command (nothing is sent to Fabric) and tell each agent "dry run".
3. Run `python scripts/runlog.py start` (resumes the current run if `CONFIG.json` is unchanged; otherwise archives the old run into the single `RUN-ARCHIVE.zip` at the project root and starts a new timestamped one; `--new` forces a new run). Then read `build-output/state.json` if it exists, including `decisions.*` (answers already given: use them, do not ask again). Skip steps already `done`; redo `failed` ones. Agents read workspace and folder ids from this file.
4. Run these steps in this order. After each one, run `python scripts/check_build.py <stage>`, then continue:
   1. `workspace-discoverer` (only if `workspaceMode` is `existing`; skip it in a dry run because it needs live calls, and say so)
   2. `requirement-profiler`
   3. **STOP. Show the user a summary of `REQUIREMENT-PROFILING/catalogue.json` (stages, questions, KPIs, tables). If `decisions.planningGate` is already `approved` in state, skip this stop. Otherwise ask: approve? Do not continue until they say yes, then run `fabric_api.py state decisions.planningGate done --note approved`. The approval also covers saving the data agent instructions to its staging settings (data-agent-builder step 4): no separate prompt.**
   4. **Bootstrap** (you do this, no agent). Names: AGENTS.md "Naming". Save every id with `python scripts/fabric_api.py state <key> done <id>`. Before the first bootstrap command run `python scripts/fabric_api.py verify <key>` on every stored `ws.*` and `folder.*` key and repeat it before each later stage; if a key is marked `failed`, stop and show it.
      - `workspaceMode` = `create`: run `python scripts/fabric_api.py call GET /v1/capacities`, ask the user which capacity to use, then create the workspace(s): body file `{"displayName":"<name>","capacityId":"<id>"}` and `call POST /v1/workspaces --body <file>` (multi: 3 workspaces; single: 1). Keys: `ws.dataEngineering`, `ws.analyticsPlatform`, `ws.processAnalytics` (in single mode all three keys hold the same workspace id). Capture ids from stdout: `ID=$(python scripts/fabric_api.py create-folder ...)`.
      - `workspaceMode` = `existing`: the ids are the GUIDs in `existingWorkspaces` (after `/groups/`); same keys (in single mode all three `ws.*` keys hold that one workspace id). No capacity is needed. Existing stores come from `existingStores` by exact name (via `workspace-discoverer`); they are used as given, there is no reuse/create plan and no approval step for them.
      - Single mode: create folders `01 Data Engineering`, `02 Analytics Platform`, `03 <process> Analytics` (e.g. `03 Inventory and Warehouse Analytics`) with `create-folder`; save their ids as `folder.dataEngineering`, `folder.analyticsPlatform`, `folder.processAnalytics`.
      - In Data Engineering (inside its folder in single mode) create only the stage folders the setup needs (parent = the Data Engineering folder in single mode): always `00 Sample Source` (`folder.sample`); `lite` also `03 Gold Stage` (`folder.gold`); `medallion` also `01 Bronze Stage`, `02 Silver Stage`, `03 Gold Stage` (`folder.bronze`, `folder.silver`, `folder.gold`). `express` creates only `00 Sample Source`.
      - Dry run: do the same commands; ids come back as `dry-run-id-N`.
   5. `m3-replica-builder`
   6. `data-engineer`
   7. `semantic-modeller`
   8. `report-builder`
   9. `data-agent-builder`
5. Each agent records its own state with `python scripts/fabric_api.py state <key> <status>` (keys in AGENTS.md "State keys"). After each agent tell the user in one line: created / skipped, plus any warning.
6. At the end print the items recorded in `build-output/state.json`, then a **Manual steps** block listing everything that could not be automated, each with exact click-path. Always include when relevant: the SQL data source credentials of the semantic model if `bind-sql-credentials` failed or was skipped (open the model in Fabric > Settings > Data source credentials > Edit credentials > OAuth2 > Sign in > Refresh now); adding the semantic model as the data agent's source, review and publish; moving `M3Replica` into `00 Sample Source` if the move failed.
7. **Absorb learnings** (only when every stage is `done` or `skipped`, never after a failure). Run `python scripts/learnings.py list`. If the queue is empty, say so and stop. Otherwise propose concrete edits to framework files (agent files, `docs/fabric-cheatsheet.md`, templates, `scripts/check_build.py`) from each entry's `target` and `proposedFix`, show them to the user and wait for approval. Apply the approved edits (run `node scripts/sync-agents.mjs` if `.claude/agents/` changed), then run `python scripts/learnings.py absorb` to log them in `learnings/absorbed.md` and empty the queue.
8. Run `python scripts/runlog.py finish` (writes the run summary with the config, stage statuses and timings). The launcher's "Finish run" action is steps 7 and 8 as one operation with `--archive` added, which also moves the live output and catalogue into `RUN-ARCHIVE.zip`. Archived runs are backups only: never open the zip or search it for context.

## Learnings (every step)
Whenever any step fails, is retried or needs a workaround, run `python scripts/fabric_api.py learn <stage> error "<what happened>" --evidence "<exact error>"` before doing anything else. When the root cause is known, add `learn <stage> rootcause "<cause>" --fix "<fix>" --target <framework file>`. Add `learn <stage> learning ...` for anything non-obvious that went right. Tell the agents you launch to do the same. You also call `learn` yourself after every stall, user decision or manual workaround (not only errors). Record every user decision (name change, capacity, approvals) with `fabric_api.py state decisions.<name> done --note "<choice>"`, and read `decisions.*` on resume instead of asking again.

## If a step fails
Stop. Run `python scripts/fabric_api.py state <step> failed`. Queue the error as above. Show the error. Never delete items. Never guess a fix that changes names or skips a step.
