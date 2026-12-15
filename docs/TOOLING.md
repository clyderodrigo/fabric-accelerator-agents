# Tooling

Install once per machine/project. Versions are pinned where a project file exists; `scripts/doctor.sh` / `doctor.ps1` print what is installed (no enforcement).

## Required tools
| Tool | Version | Install |
|---|---|---|
| Azure CLI (`az`) | 2.71+ | https://aka.ms/installazurecli, then `az login` |
| Python | 3.10+ | system install |
| Node.js | 20+ | system install (report validator, fabric-docs MCP, `sync-agents.mjs`) |
| `ms-fabric-cli` (`fab`) | 1.9.0 | `pip install -r requirements.txt` (venv optional) |
| `@microsoft/powerbi-report-authoring-cli` | 0.5.0 | `npm install` (pinned in `package.json`) |
| `@microsoft/fabric-mcp` | 1.9.0 | `npm install` (pinned in `package.json`, bin `fabmcp`) |
| `sqlcmd` | any (go-sqlcmd) | system install; `winget install Microsoft.Sqlcmd` may put it in `C:\Program Files\SqlCmd` without adding it to PATH, so add that folder to PATH (doctor.ps1 warns when this happens) |

## MCP servers
| Server | Where | Why | Auth |
|---|---|---|---|
| `fabric-core` | hosted | workspaces, folders, items, definitions | `az` token |
| `fabric-sqlendpoint` | hosted | `execute_query` on warehouses / lakehouse SQL endpoints | `az` token |
| `FabricIQ` | hosted | DAX questions over published models | `az` token |
| `powerbi-authoring` | hosted, preview | semantic model authoring | `az` token; tenant setting required |
| `microsoft-learn` | hosted | Learn docs search/fetch | none |
| `fabric-docs` | local, offline | item-definition formats and API specs (docs toolset of `@microsoft/fabric-mcp`, read-only) | none |

Never run the hosted and the local Power BI authoring server together; the project keeps the hosted one.
The data agent MCP endpoint is only for testing a published agent, not for building one.

## Not installed, and why
| Item | Reason |
|---|---|
| Local `powerbi-modeling-mcp` | Cannot run beside the hosted server; user decision |
| DataFactory MCP | Needs .NET 10, no releases yet, overlaps `fabric_api.py run-job` |
| `@azure/mcp` | ARM level, overlaps the Fabric MCPs |
| `fabric-cicd` | Promotion is out of scope; `fab` covers import/export |
| `semantic-link-labs` | Runs inside Fabric notebooks; no pip release for Python 3.14 |
| `microsoft/skills` | Azure SDK skills, context rot |
| Learn plugin skills | Redundant with the MCP tools |
| 16 non-vendored skills-for-fabric skills | Out of scope; `dataflows-cli` only if Dataflow Gen2 comes in |
| skills-for-fabric newer than v0.3.25 | v0.3.25 is the latest tag as of 2026-12-14 |
| fab agent skill | fab agent skill not vendored: `microsoft/fabric-cli` ships `.ai-assets/skills/fabric-cli-core` (MIT, commit 5657e3d) but it is 11 files, about 100 KB, plus a second `fabric-cli-powerbi` skill; too large for small-model context and it overlaps `docs/fabric-cheatsheet.md`, `fabric_api.py` and `powerbi-report-cli`. Revisit if `fab` usage grows |
