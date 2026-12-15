# opencode has no header helper. Usage: $env:FABRIC_TOKEN = ./scripts/fabric-token.ps1
az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv
