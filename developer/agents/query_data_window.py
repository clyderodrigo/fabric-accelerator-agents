"""Read the model's data window with ONE read-only DAX query and write it to a small JSON file for gen_instructions.py.

  python developer/agents/query_data_window.py --workspace <id> --model <id> --table OrderLines --column OrderDate --out data_window.json

The query is EVALUATE ROW("first", MIN(T[C]), "last", MAX(T[C])) through the Power BI executeQueries endpoint (read-only; it changes nothing).
The ids are arguments and are NOT written to the output; the file holds only the two dates and the column they came from.
Token: `az account get-access-token --resource https://analysis.windows.net/powerbi/api` (you must be signed in with az).
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path


def token():
    r = subprocess.run("az account get-access-token --resource https://analysis.windows.net/powerbi/api --query accessToken -o tsv",
                       shell=True, capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        sys.exit("az token failed: sign in first (az login)")
    return r.stdout.strip()


def query(workspace, model, table, column):
    dax = f"EVALUATE ROW(\"first\", MIN('{table}'[{column}]), \"last\", MAX('{table}'[{column}]))"
    body = json.dumps({"queries": [{"query": dax}], "serializerSettings": {"includeNulls": True}}).encode("utf-8")
    req = urllib.request.Request(f"https://api.powerbi.com/v1.0/myorg/groups/{workspace}/datasets/{model}/executeQueries", data=body,
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        d = json.loads(r.read().decode("utf-8-sig"))
    row = d["results"][0]["tables"][0]["rows"][0]
    out = {}
    for k, v in row.items():
        key = re.sub(r".*\[|\]", "", k)
        out[key] = str(v)[:10]
    return {"first": out["first"], "last": out["last"], "source": f"{table}[{column}]"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", required=True); ap.add_argument("--model", required=True)
    ap.add_argument("--table", required=True); ap.add_argument("--column", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} exists: not overwriting")
    w = query(a.workspace, a.model, a.table, a.column)
    out.write_text(json.dumps(w, indent=1), encoding="utf-8")
    print(f"data window: {w['first']} to {w['last']} ({w['source']}) -> {out}")


if __name__ == "__main__":
    main()
