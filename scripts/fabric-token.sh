#!/usr/bin/env bash
# opencode has no header helper. Usage: export FABRIC_TOKEN=$(scripts/fabric-token.sh)
az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv
