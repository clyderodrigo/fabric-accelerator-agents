#!/usr/bin/env python3
"""Tiny Fabric REST helper for the build agents. Python 3.10+, stdlib only, token from `az`.

Dry run: set env FABRIC_DRY_RUN=1 (or put --dry-run BEFORE the command) to write each request to build-output/dry-run/ instead of calling Fabric.

  python scripts/fabric_api.py call METHOD PATH [--body file.json]
  python scripts/fabric_api.py create-folder WORKSPACE_ID "Folder Name" [--parent FOLDER_ID]      # prints folder id
  python scripts/fabric_api.py create-item WORKSPACE_ID TYPE "Display Name" [--dir DEFINITION_DIR] [--format FMT] [--creation-payload file.json] [--folder-id ID]
  python scripts/fabric_api.py run-job WORKSPACE_ID ITEM_ID JOBTYPE [--body file.json]
  python scripts/fabric_api.py state STEP STATUS [ITEM_ID] [--note TEXT]   # records progress in build-output/state.json (STEP must be a canonical key, see progress.KEYS; STATUS: pending|running|done|failed|skipped|manual)
  python scripts/fabric_api.py verify STATE_KEY [--ws KEY_OR_ID]   # GET the stored id; if it no longer exists mark the key failed
  python scripts/fabric_api.py sql --db STATE_KEY_OR_NAME (-Q "T-SQL" | -i file.sql) [--ws KEY_OR_ID]   # sqlcmd -S <serverFqdn> -d <db> -G, server and db resolved from the SQL database item
  python scripts/fabric_api.py learn STAGE KIND "summary" [--evidence TEXT] [--fix TEXT] [--target FILE]   # queue a learning in learnings/queue.jsonl (KIND: error|rootcause|learning)
  python scripts/fabric_api.py bind-sql-credentials WORKSPACE_ID MODEL_ID   # (verify) take over the model and set OAuth2 credentials on its SQL data source
"""
import argparse, base64, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

API = "https://api.fabric.microsoft.com"
OUT = Path("build-output")
DRY = os.environ.get("FABRIC_DRY_RUN") == "1"
_n = 0


def token(resource="https://api.fabric.microsoft.com"):
    r = subprocess.run(f"az account get-access-token --resource {resource} --query accessToken -o tsv",
                       shell=True, capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        sys.exit("No Azure token. Run: az login\n" + r.stderr)
    return r.stdout.strip()


def call(method, path, body=None):
    """One Fabric call. Follows long-running operations. Returns parsed JSON (or {})."""
    global _n
    m = re.search(r"/v1(\.0)?/", path)
    if m and m.start() > 0:  # Git Bash rewrites "/v1/..." (or "/v1.0/...") to "C:/Program Files/Git/v1/...": strip the prefix
        path = path[m.start():]
    extra = {"x-ms-fabric-skill": "context-authoring-cli"} if "/dataAgents/" in path else {}  # data-agent api.md: required on every data agent call
    if DRY:
        d = OUT / "dry-run"; d.mkdir(parents=True, exist_ok=True)
        _n = len(list(d.glob("*.json"))) + 1  # unique across runs, so ids and files never collide
        slug = re.sub(r"[^A-Za-z0-9]+", "-", path).strip("-")[:60]
        (d / f"{_n:03d}-{method}-{slug}.json").write_text(json.dumps({"method": method, "path": path, "body": body, **({"headers": extra} if extra else {})}, indent=2))
        print(f"[dry-run] {method} {path}", file=sys.stderr)
        return {"id": f"dry-run-id-{_n}", "dryRun": True}
    data = json.dumps(body).encode() if body is not None else None
    hdr = {"Authorization": "Bearer " + token(), "Content-Type": "application/json"}
    hdr.update(extra)
    req = urllib.request.Request(API + path, data=data, method=method, headers=hdr)
    try:
        resp = urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} {method} {path}\n{e.read().decode(errors='replace')}")
    text = resp.read().decode()
    if resp.status == 202:  # long-running operation: poll until it finishes
        op = resp.headers.get("x-ms-operation-id")
        wait = int(resp.headers.get("Retry-After", "5"))
        while op:
            time.sleep(wait)
            st = call("GET", f"/v1/operations/{op}")
            if st.get("status") == "Succeeded":
                try:
                    return call("GET", f"/v1/operations/{op}/result")
                except SystemExit:
                    return st
            if st.get("status") == "Failed":
                sys.exit(f"Operation failed: {json.dumps(st)}")
            wait = 5
        return {"location": resp.headers.get("Location")}
    return json.loads(text) if text.strip() else {}


def parts_from_dir(d):
    """Every file under d becomes a definition part (path relative to d, base64 payload)."""
    d = Path(d)
    return [{"path": p.relative_to(d).as_posix(), "payload": base64.b64encode(p.read_bytes()).decode(), "payloadType": "InlineBase64"}
            for p in sorted(d.rglob("*")) if p.is_file()]


def find_item(ws, typ, name):
    items = call("GET", f"/v1/workspaces/{ws}/items?type={typ}").get("value", [])
    return next((i for i in items if i["displayName"] == name), None)


BAD_CHARS = r'&/\:*?"<>|#%'


def check_name(name):
    if any(c in str(name) for c in BAD_CHARS):
        sys.exit(f"name '{name}' contains a character Fabric rejects: & / \\ : * ? \" < > | # %; fix it in the configurator")
    return name


def create_folder(ws, name, parent=None):
    """Create a workspace folder, or return the existing one with that name and parent."""
    check_name(name)
    if not DRY:
        for f in call("GET", f"/v1/workspaces/{ws}/folders").get("value", []):
            if f["displayName"] == name and f.get("parentFolderId") == parent:
                return f["id"]
    body = {"displayName": name, **({"parentFolderId": parent} if parent else {})}
    return call("POST", f"/v1/workspaces/{ws}/folders", body).get("id")


def create_item(ws, typ, name, def_dir=None, fmt=None, creation_payload=None, folder_id=None):
    """Create the item, or update its definition if it already exists (safe to re-run)."""
    check_name(name)
    definition = None
    if def_dir:
        definition = {"parts": parts_from_dir(def_dir)}
        if fmt:
            definition["format"] = fmt
    existing = None if DRY else find_item(ws, typ, name)
    if existing:
        if definition:
            call("POST", f"/v1/workspaces/{ws}/items/{existing['id']}/updateDefinition", {"definition": definition})
        print(f"reused {typ} '{name}' {existing['id']}", file=sys.stderr)
        return existing["id"]
    body = {"displayName": name, "type": typ}
    if definition:
        body["definition"] = definition
    if creation_payload:
        body["creationPayload"] = creation_payload
    if folder_id:
        body["folderId"] = folder_id
    item = call("POST", f"/v1/workspaces/{ws}/items", body)
    print(f"created {typ} '{name}' {item.get('id')}", file=sys.stderr)
    return item.get("id")


def run_job(ws, item, job_type, body=None):
    """Start a job and wait. Job states end in Completed / Failed / Cancelled (NOT 'Succeeded')."""
    if DRY:
        return call("POST", f"/v1/workspaces/{ws}/items/{item}/jobs/instances?jobType={job_type}", body)
    req = urllib.request.Request(f"{API}/v1/workspaces/{ws}/items/{item}/jobs/instances?jobType={job_type}",
                                 data=json.dumps(body or {}).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        resp = urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} starting job\n{e.read().decode(errors='replace')}")
    job_id = resp.headers["Location"].rstrip("/").split("/")[-1]
    while True:
        time.sleep(15)
        st = call("GET", f"/v1/workspaces/{ws}/items/{item}/jobs/instances/{job_id}")
        print("job", job_id, st.get("status"), file=sys.stderr)
        if st.get("status") in ("Completed", "Failed", "Cancelled", "Deduped"):
            if st["status"] != "Completed":
                sys.exit(f"Job {st['status']}: {json.dumps(st.get('failureReason'))}")
            return st


STATUSES = ("pending", "running", "done", "failed", "skipped", "manual")
PATTERNS = ("ws.", "folder.", "lakehouse.", "decisions.")


def canonical_step(step):
    """Reject unknown state keys. The canonical list lives in progress.KEYS."""
    import progress
    keys = list(progress.KEYS.values()) + ["m3replica-extend"]
    if step in keys or (step.startswith(PATTERNS) and len(step.split(".", 1)[1]) > 0):
        return step
    sys.exit(f"unknown state key '{step}'. Allowed: {', '.join(keys)}, ws.*, folder.*, lakehouse.*, decisions.*")


def set_state(step, status, item_id=None, note=None):
    step = canonical_step(step)
    if status not in STATUSES:
        sys.exit(f"status must be one of {', '.join(STATUSES)}")
    OUT.mkdir(exist_ok=True)
    f = OUT / "state.json"
    s = json.loads(f.read_text()) if f.exists() else {}
    s[step] = {"status": status, **({"id": item_id} if item_id else {}), **({"note": note} if note else {})}
    f.write_text(json.dumps(s, indent=2))
    with (OUT / "run.log").open("a", encoding="utf-8") as lg:   # every state change is logged with a timestamp
        lg.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} | {step} | {status} | {note or ''}\n")
    print(f"state: {step} = {status}", file=sys.stderr)


LEARN = Path("learnings") / "queue.jsonl"


def learn(stage, kind, summary, evidence=None, fix=None, target=None):
    """Queue one learning. Absorbed into the framework and emptied by scripts/learnings.py on a successful build."""
    if kind not in ("error", "rootcause", "learning"):
        sys.exit("kind must be error, rootcause or learning")
    LEARN.parent.mkdir(exist_ok=True)
    try:
        run_id = json.loads((OUT / "run.json").read_text(encoding="utf-8")).get("id")
    except Exception:
        run_id = None
    entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "stage": stage, "kind": kind, "summary": summary,
             **({"runId": run_id} if run_id else {}),
             **({"evidence": evidence} if evidence else {}), **({"proposedFix": fix} if fix else {}),
             **({"target": target} if target else {}), "status": "open"}
    with LEARN.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"learning queued: [{stage}/{kind}] {summary}", file=sys.stderr)


def _state():
    f = OUT / "state.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _sid(s, key):
    v = s.get(key)
    return v.get("id") if isinstance(v, dict) else None


def _ws_id(s, ws):
    """A workspace given as a state key (ws.x) or an id; default is the first recorded workspace."""
    if ws:
        return _sid(s, ws) or ws
    return next((_sid(s, k) for k in ("ws.dataEngineering", "ws.analyticsPlatform", "ws.processAnalytics") if _sid(s, k)), None)


def _exists(path):
    """True if GET path succeeds, False on 404. Other errors stop the script."""
    if DRY:
        call("GET", path)
        return True
    try:
        urllib.request.urlopen(urllib.request.Request(API + path, headers={"Authorization": "Bearer " + token()}))
        return True
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        sys.exit(f"HTTP {e.code} GET {path}\n{e.read().decode(errors='replace')}")


def verify(key, ws=None):
    """Check that the id stored under key still exists; if it is gone mark the key failed."""
    key = canonical_step(key)
    s = _state()
    sid = _sid(s, key)
    if not sid:
        sys.exit(f"state key '{key}' has no stored id")
    w = _ws_id(s, ws)
    if key.startswith("ws."): path = f"/v1/workspaces/{sid}"
    elif key.startswith("folder."): path = f"/v1/workspaces/{w}/folders/{sid}"
    else: path = f"/v1/workspaces/{w}/items/{sid}"
    if _exists(path):
        print(f"ok {key} {sid}")
        return sid
    set_state(key, "failed", sid, f"stored id {sid} no longer exists in Fabric")
    sys.exit(f"{key}: stored id {sid} not found in Fabric. Re-create it (create-folder/create-item find by name).")


def sql(db, query=None, infile=None, ws=None):
    """Run T-SQL on a Fabric SQL database with sqlcmd -G; server and database come from the SQL database item."""
    s = _state()
    w = _ws_id(s, ws)
    sid = _sid(s, db)
    if not sid and not DRY:
        sid = next((i["id"] for i in call("GET", f"/v1/workspaces/{w}/sqlDatabases").get("value", []) if i.get("displayName") == db), None)
        if not sid:
            sys.exit(f"no SQL database '{db}' (not a state key with an id, not a name in the workspace)")
    props = {"serverFqdn": "__SERVER_FQDN__", "databaseName": "__DATABASE_NAME__"} if DRY else call("GET", f"/v1/workspaces/{w}/sqlDatabases/{sid}").get("properties", {})
    server = re.sub(r"^tcp:", "", props.get("serverFqdn", "")).split(",")[0]
    cmd = ["sqlcmd", "-S", server, "-d", props.get("databaseName", ""), "-G", "-b"] + (["-i", infile] if infile else ["-Q", query])
    if DRY:
        d = OUT / "dry-run"; d.mkdir(parents=True, exist_ok=True)
        (d / f"{len(list(d.glob('*.json'))) + 1:03d}-sqlcmd.json").write_text(json.dumps({"command": cmd}, indent=2))
        print("[dry-run] " + " ".join(cmd), file=sys.stderr)
        return
    rc = subprocess.run(cmd).returncode
    if rc:
        sys.exit(rc)


MANUAL_CREDS = ("Set the credentials by hand: open the semantic model in Fabric > Settings > Data source credentials > Edit credentials > "
                "Authentication method OAuth2 > Sign in, then Refresh now.")


def bind_sql_credentials(ws, model):
    """(verify) Take over the model, then set OAuth2 credentials on its SQL data source using the signed-in user's token."""
    base = f"/v1.0/myorg/groups/{ws}/datasets/{model}"
    try:
        call("POST", base + "/Default.TakeOver", {})
        sources = call("GET", base + "/datasources").get("value", [])
        sql = [s for s in sources if str(s.get("datasourceType", "")).lower() == "sql"] or sources
        if not sql:
            sys.exit("no data source found on the model")
        sql_token = token("https://database.windows.net/")
        for s in sql:
            call("PATCH", f"/v1.0/myorg/gateways/{s['gatewayId']}/datasources/{s['datasourceId']}", {"credentialDetails": {
                "credentialType": "OAuth2", "credentials": json.dumps({"credentialData": [{"name": "accessToken", "value": sql_token}]}),
                "encryptedConnection": "Encrypted", "encryptionAlgorithm": "None", "privacyLevel": "Organizational"}})
        print(f"credentials set on {len(sql)} data source(s)", file=sys.stderr)
    except SystemExit as e:
        learn("semantic-model", "error", "bind-sql-credentials was rejected", evidence=str(e)[:500], target="docs/fabric-cheatsheet.md")
        sys.exit(f"{e}\nCould not set credentials automatically. {MANUAL_CREDS}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("call"); c.add_argument("method"); c.add_argument("path"); c.add_argument("--body")
    ci = sub.add_parser("create-item"); ci.add_argument("ws"); ci.add_argument("type"); ci.add_argument("name")
    ci.add_argument("--dir"); ci.add_argument("--format"); ci.add_argument("--creation-payload"); ci.add_argument("--folder-id")
    cf = sub.add_parser("create-folder"); cf.add_argument("ws"); cf.add_argument("name"); cf.add_argument("--parent")
    rj = sub.add_parser("run-job"); rj.add_argument("ws"); rj.add_argument("item"); rj.add_argument("job_type"); rj.add_argument("--body")
    st = sub.add_parser("state"); st.add_argument("step"); st.add_argument("status"); st.add_argument("item_id", nargs="?"); st.add_argument("--note")
    ln = sub.add_parser("learn"); ln.add_argument("stage"); ln.add_argument("kind"); ln.add_argument("summary")
    ln.add_argument("--evidence"); ln.add_argument("--fix"); ln.add_argument("--target")
    bs = sub.add_parser("bind-sql-credentials"); bs.add_argument("ws"); bs.add_argument("model")
    vf = sub.add_parser("verify"); vf.add_argument("key"); vf.add_argument("--ws")
    sq = sub.add_parser("sql"); sq.add_argument("--db", required=True); sq.add_argument("--ws")
    g = sq.add_mutually_exclusive_group(required=True); g.add_argument("-Q", dest="query"); g.add_argument("-i", dest="infile")
    a = ap.parse_args()
    global DRY
    DRY = DRY or a.dry_run
    load = lambda f: json.loads(Path(f).read_text(encoding="utf-8-sig")) if f else None
    if a.cmd == "call":
        print(json.dumps(call(a.method.upper(), a.path, load(a.body)), indent=2))
    elif a.cmd == "create-item":
        print(create_item(a.ws, a.type, a.name, a.dir, a.format, load(a.creation_payload), a.folder_id))
    elif a.cmd == "create-folder":
        print(create_folder(a.ws, a.name, a.parent))
    elif a.cmd == "run-job":
        print(json.dumps(run_job(a.ws, a.item, a.job_type, load(a.body)), indent=2))
    elif a.cmd == "state":
        set_state(a.step, a.status, a.item_id, a.note)
    elif a.cmd == "learn":
        learn(a.stage, a.kind, a.summary, a.evidence, a.fix, a.target)
    elif a.cmd == "verify":
        verify(a.key, a.ws)
    elif a.cmd == "sql":
        sql(a.db, a.query, a.infile, a.ws)
    elif a.cmd == "bind-sql-credentials":
        bind_sql_credentials(a.ws, a.model)


if __name__ == "__main__":
    main()
