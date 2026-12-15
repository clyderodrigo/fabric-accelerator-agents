#!/usr/bin/env bash
# Checks prerequisites and prints installed versions. Installs and enforces nothing. See docs/TOOLING.md.
ok(){ echo "  ok   $1${2:+  ($2)}"; }; miss(){ echo "  MISS $1 -> $2"; }
chk(){ if command -v "$1" >/dev/null 2>&1; then ok "$1" "$(eval "$3" 2>&1 | head -1)"; else miss "$1" "$2"; fi; }
pin(){ grep -F "\"$1\"" package.json | head -1 | cut -d'"' -f4; }
chk az "install Azure CLI (2.71+)" "az version --query '\"azure-cli\"' -o tsv"; chk fab "pip install -r requirements.txt" "fab --version"; chk python "install Python 3.10+ (scripts/fabric_api.py)" "python --version"; chk node "needed for the report validator and the fabric-docs MCP (Node 20+)" "node --version"; chk sqlcmd "install sqlcmd (go-sqlcmd)" "sqlcmd --version"
[ -x node_modules/.bin/powerbi-report-author ] && ok "powerbi-report-author (project)" "pinned $(pin @microsoft/powerbi-report-authoring-cli)" || miss "powerbi-report-author" "npm install (in the project folder; needs Node 20+; report validation)"
[ -x node_modules/.bin/fabmcp ] && ok "fabmcp (project)" "pinned $(pin @microsoft/fabric-mcp)" || miss "fabmcp" "npm install (in the project folder; needs Node 20+; fabric-docs MCP)"
az account show >/dev/null 2>&1 && ok "az login" || miss "az login" "az login"
[ -f BUILD-CONFIG/CONFIG.json ] && ok "BUILD-CONFIG/CONFIG.json" || miss "BUILD-CONFIG/CONFIG.json" "run FABRIC-BUILDER.html and export here"
