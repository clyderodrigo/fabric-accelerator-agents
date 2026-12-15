---
description: "Only when workspaceMode is existing. Looks up the existing data stores named in BUILD-CONFIG/CONFIG.json existingStores (exact names) and records their ids. Read-only."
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

Follow the steps literally. Read-only: never create, change or delete anything. No matching, no heuristics, no alternatives: only the exact names in `existingStores`.

## Inputs
`BUILD-CONFIG/CONFIG.json`: `workspaceSetup`, `existingWorkspaces`, `existingStores`.

## Where each store lives
| Key | Type | Multi mode workspace | Single mode |
|---|---|---|---|
| `m3Replica` | SQLDatabase | Data Engineering | the one workspace |
| `bronze` | Lakehouse | Data Engineering | the one workspace |
| `silver` | Lakehouse | Analytics Platform | the one workspace |
| `gold` | Lakehouse | Analytics Platform | the one workspace |

Look up only the keys present in `existingStores`. Do not look for, ask about or mention any other store or item.

## Steps
1. The workspace id is the GUID after `/groups/` in the matching `existingWorkspaces` link (multi keys: `dataEngineering`, `analyticsPlatform`, `processAnalytics`; single: `single`).
2. For each workspace needed, run once: `python scripts/fabric_api.py call GET /v1/workspaces/<id>/items`. Only GET calls in this agent.
3. For each key in `existingStores`, find the item whose `displayName` equals the given name exactly and whose `type` matches the table above, in the workspace from the table.
4. Record its id. For the SQLDatabase also run `call GET /v1/workspaces/<id>/sqlDatabases/<dbId>` and record `properties.serverFqdn` and `properties.databaseName`.
5. If a named store is not found: STOP. Tell the user: store `<name>` (<type>) was not found in workspace `<workspace>`; correct the name in the configurator or create the store, then re-run. Do not suggest other items.

## Output
`REQUIREMENT-PROFILING/existing-storage.json`:
```json
{"stores": {"m3Replica": {"name": "M3Replica", "id": "<guid>", "workspaceId": "<guid>", "serverFqdn": "<host>", "databaseName": "<db>"},
            "gold": {"name": "Gold", "id": "<guid>", "workspaceId": "<guid>"}}}
```

## Done when
The file exists, is valid JSON and has one entry per key in `existingStores`. No approval step: the names in config are used as given.

## If it fails
Stop and report the HTTP error. Likely cause: no access to the workspace.
