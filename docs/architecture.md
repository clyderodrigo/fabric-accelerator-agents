# Architecture

```
BUILD-CONFIG/CONFIG.json ─► [workspace-discoverer] ─► requirement-profiler ─(approval)─► m3-replica-builder
            ─► data-engineer ─► semantic-modeller ─► report-builder ─► data-agent-builder
```

## Artefacts (multi-workspace; single mode puts them in one workspace as numbered top-level folders `01 Data Engineering`, `02 Analytics Platform`, `03 {process} Analytics`)
- `{environment} Data Engineering`: Master Orchestrator, ControlLibrary, Bronze lakehouse, folders 00 Sample Source (M3Replica), 01 Bronze Stage (Bronze-Ingest), 02 Silver Stage (Silver-Curate-Cleanse), 03 Gold Stage (Gold-Facts-Dimensions).
- `{environment} Analytics Platform`: Silver and Gold lakehouses, `{process} Analytics` semantic model.
- `{environment}{process} Analytics` workspace: `{process} Scorecard x Performance` report, `{process} Agent`.

(When `environment` is empty the prefix and its space are dropped, e.g. `Data Engineering`.)

## Setup matrix
| dataEngineeringSetup | Flow | Built |
|---|---|---|
| express | Source → Model | model only |
| lite | Source → Gold → Model | Gold |
| medallion | Source → Bronze → Silver → Gold → Model | Bronze, Silver, Gold |

## Existing workspaces
The configurator collects the exact names of the existing stores the setup uses (`existingStores`: `m3Replica` SQL database, `bronze`/`silver`/`gold` lakehouses). The build looks each one up by that exact name (`workspace-discoverer`), uses it as given and matches or validates nothing else; a missing name stops the build. Load new data into schema `{source}_{process}` (e.g. `m3_{process}`); every lakehouse is schema-enabled and every table, in the source database and Bronze/Silver/Gold, lives in that schema.

## Future (no action)
Multiple source connectors, ControlDB, Control App, Monitor App, fact/dim dependency pipeline.
