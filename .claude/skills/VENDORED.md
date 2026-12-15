# Vendored skills

Copied unchanged from https://github.com/microsoft/skills-for-fabric (MIT, see LICENSE-skills-for-fabric), **v0.3.25**, commit 8f482d7765591d86cdcdd295a55a1de1a4c74710 (2026-12-10).

- 13 skills vendored. Active (auto-discovered) in `.claude/skills/`: sqldb-cli, spark-cli, variable-library-cli, semantic-model-authoring, powerbi-report-cli, context-authoring-cli. Reference-only in `.claude/skills-extra/` (not auto-loaded, to keep a small model focused): sqldw-cli, fabriciq, search-consumption-cli, e2e-medallion-architecture, pipeline-migration, git-integration-operations-cli, deployment-pipelines-authoring-cli. Full list: sqldb-cli, sqldw-cli, spark-cli, variable-library-cli, search-consumption-cli, semantic-model-authoring, powerbi-report-cli, fabriciq, e2e-medallion-architecture, pipeline-migration, git-integration-operations-cli, deployment-pipelines-authoring-cli, context-authoring-cli (Data Agent context; ships upstream only in the `fabric-iq` plugin).
- `.claude/common/`: shared references the skills link to with `../../common/`.
- Read by Claude Code and opencode (both scan `.claude/skills`).
- Not vendored on purpose (out of scope): eventhouse, eventstream, eventschemaset, activator, azmon, dataflows, ontology, onelake-catalog, databasehub, fabric-policies, plan, project-osmos, the databricks/hdinsight/synapse migration skills, cost estimation, and upstream agents (this repo has its own in `.claude/agents/`).
- MCP: the project uses the hosted servers (see AGENTS.md), including hosted `powerbi-authoring`. The local `powerbi-modeling-mcp` is the fallback; never enable both.
- To update: re-clone upstream into a clean folder, re-copy these skills and `common/`, and re-run the `../common/` link check.
