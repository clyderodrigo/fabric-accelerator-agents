"""Per-build runs: each build configuration gets its own timestamped run. Stdlib only.

  python scripts/runlog.py start [--new]   # resume the current run if BUILD-CONFIG/CONFIG.json is unchanged; else (or with --new) archive it to RUN-ARCHIVE.zip and start a new one
  python scripts/runlog.py finish [--archive]   # write build-output/summary.md; --archive also zips build-output and the catalogue into RUN-ARCHIVE.zip and removes the live copies
  python scripts/runlog.py list            # archived runs, newest first
  python scripts/runlog.py status          # no-run | ok <id> | changed <id> <keys>
  python scripts/runlog.py migrate         # one-off: zip every runs/<id>/ into RUN-ARCHIVE.zip, verify, then remove runs/
Run id: <business>_<industry>_<process>_<setup>-<workspaceSetup>_<YYYYMMDD-HHMMSS>
Live files: build-output/run.json (id, start, fingerprint), build-output/run.log (timestamped state changes), build-output/config.snapshot.json.
Archive: RUN-ARCHIVE.zip at the project root (kept out of agent context on purpose), entries <id>/build-output/... and <id>/REQUIREMENT-PROFILING/...
Restore one run: mkdir restore && tar -xf RUN-ARCHIVE.zip -C restore "<id>/*"
"""
import hashlib, json, os, re, shutil, sys, time, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "scripts"))
OUT, RUNS, PROF = Path("build-output"), Path("runs"), Path("REQUIREMENT-PROFILING")
ARCH = Path("RUN-ARCHIVE.zip")
CFG = Path("BUILD-CONFIG/CONFIG.json")
GENERATED = ("catalogue.json", "required-m3-tables.json", "existing-storage.json", "*.html")
VISUAL_PROFILE = PROF / "[VP] Visual Theme.md"   # a direct path: glob would read [VP] as a character class


def read(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_")


# Config keys that change what gets built. Anything else (and key order) is ignored.
BUILD_KEYS = ("business", "industry", "process", "dataEngineeringSetup", "workspaceSetup", "workspaceMode",
              "existingWorkspaces", "existingStores", "sampleSource", "analyticsDepth")


def fingerprint(cfg, env=True):
    """Hash of the build-relevant keys. env=False leaves out `environment` (what the profiling files depend on)."""
    keys = BUILD_KEYS + (("environment",) if env else ())
    return hashlib.sha1(json.dumps({k: cfg.get(k) for k in keys}, sort_keys=True).encode()).hexdigest()[:12]


def changed_keys(old, new):
    return [k for k in BUILD_KEYS + ("environment",) if (old or {}).get(k) != (new or {}).get(k)]


def run_changes(cfg, run):
    """Keys changed since this run started, from its config snapshot (falls back to the stored fingerprint)."""
    snap = read(OUT / "config.snapshot.json")
    if snap:
        return changed_keys(snap, cfg)
    return ["(unknown)"] if run and run.get("fingerprint") != fingerprint(cfg) else []


def new_id(cfg):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return f"{cfg.get('business', 'build')}_{slug(cfg.get('industry', ''))}_{slug(cfg.get('process', ''))}_{cfg.get('dataEngineeringSetup', '')}-{cfg.get('workspaceSetup', '')}_{stamp}"


def log(msg):
    OUT.mkdir(exist_ok=True)
    with (OUT / "run.log").open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} | run | {msg} |\n")


def _free_id(run_id):
    """run_id, or run_id-2, -3 ... when that top-level folder already exists in the archive."""
    used = set()
    if ARCH.exists():
        with zipfile.ZipFile(ARCH) as z:
            used = {n.split("/")[0] for n in z.namelist()}
    new, n = run_id, 1
    while new in used:
        n += 1
        new = f"{run_id}-{n}"
    return new


def _generated():
    files = [f for pat in GENERATED for f in PROF.glob(pat)] if PROF.exists() else []
    return files + ([VISUAL_PROFILE] if VISUAL_PROFILE.exists() else [])


def archive(run_id):
    """Zip the live build-output and the generated profiling files into RUN-ARCHIVE.zip as <id>/..., then remove the live copies."""
    run_id = _free_id(run_id)
    gen = _generated()
    with zipfile.ZipFile(ARCH, "a", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(OUT.rglob("*")) if OUT.exists() else []:
            if f.is_file(): z.write(f, f"{run_id}/build-output/{f.relative_to(OUT).as_posix()}")
        for f in gen:
            z.write(f, f"{run_id}/REQUIREMENT-PROFILING/{f.name}")
    if OUT.exists(): shutil.rmtree(OUT)
    for f in gen: f.unlink()
    return f"{ARCH} as {run_id}"


def has_work():
    return OUT.exists() and any(OUT.iterdir())


def start(force_new=False):
    cfg = read(CFG)
    if not cfg:
        sys.exit("BUILD-CONFIG/CONFIG.json is missing or invalid. Run: python scripts/launcher.py --configure")
    fp, run = fingerprint(cfg), read(OUT / "run.json")
    if run and not run_changes(cfg, run) and not force_new:
        print(f"resume run {run['id']}")
        return run["id"]
    if run or has_work():
        old = run["id"] if run else "legacy-" + time.strftime("%Y%m%d-%H%M%S")
        print(f"archived previous run to {archive(old)}")
    OUT.mkdir(exist_ok=True)
    run = {"id": new_id(cfg), "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "fingerprint": fp, "profilingFingerprint": fingerprint(cfg, env=False)}
    (OUT / "run.json").write_text(json.dumps(run, indent=2))
    shutil.copy(CFG, OUT / "config.snapshot.json")
    log(f"started {run['id']}")
    print(f"new run {run['id']}")
    return run["id"]


def _durations():
    """{step: (first_ts, last_ts, last_status)} from run.log."""
    steps, f = {}, OUT / "run.log"
    if f.exists():
        for ln in f.read_text(encoding="utf-8").splitlines():
            p = [x.strip() for x in ln.split("|")]
            if len(p) >= 3 and p[1] != "run":
                a = steps.get(p[1], (p[0], p[0], p[2]))
                steps[p[1]] = (a[0], p[0], p[2])
    return steps


def _secs(a, b):
    f = "%Y-%m-%dT%H:%M:%S"
    return int(time.mktime(time.strptime(b, f)) - time.mktime(time.strptime(a, f)))


def finish(archive_run=False):
    import progress
    run = read(OUT / "run.json")
    if not run:
        sys.exit("no run: run `python scripts/runlog.py start` first")
    cfg = read(OUT / "config.snapshot.json") or read(CFG) or {}
    q = Path("learnings/queue.jsonl")
    open_l = len([x for x in q.read_text(encoding="utf-8").splitlines() if x.strip()]) if q.exists() else 0
    rows = [f"| {s} | {st} | {a} | {_secs(a, b)}s |" for s, (a, b, st) in _durations().items()]
    ms = progress.marks(cfg, read(OUT / "state.json") or {})
    text = "\n".join([
        f"# Run {run['id']}", "",
        f"- Started: {run.get('started')}   Finished: {time.strftime('%Y-%m-%dT%H:%M:%S')}",
        f"- Pipeline: {progress.line(cfg, read(OUT / 'state.json') or {}, False)}",
        f"- Setup: {cfg.get('dataEngineeringSetup')} / {cfg.get('workspaceSetup')} / {cfg.get('workspaceMode')}   Depth: {cfg.get('analyticsDepth', 'standard (default)')}",
        f"- Business: {cfg.get('business')}   Industry: {cfg.get('industry')}   Process: {cfg.get('process')}",
        f"- Open learnings in learnings/queue.jsonl: {open_l}", "",
        "| Step | Last status | First seen | Span |", "|---|---|---|---|", *rows, ""])
    (OUT / "summary.md").write_text(text, encoding="utf-8")
    log("finished")
    print(text)
    if archive_run:
        print(f"archived run to {archive(run['id'])}; the next build starts a new run")


def status():
    cfg, run = read(CFG), read(OUT / "run.json")
    if not run:
        print("no-run")
    elif cfg and run_changes(cfg, run):
        print(f"changed {run['id']} {','.join(run_changes(cfg, run))}")
    else:
        print(f"ok {run['id']}")


def _zjson(z, names, *paths):
    for p in paths:
        if p in names:
            try: return json.loads(z.read(p).decode("utf-8"))
            except Exception: return None
    return None


def list_runs():
    import progress
    if ARCH.exists():
        with zipfile.ZipFile(ARCH) as z:
            names = set(z.namelist())
            for rid in sorted({n.split("/")[0] for n in names}, reverse=True):
                st = _zjson(z, names, f"{rid}/build-output/state.json", f"{rid}/state.json")
                cfg = _zjson(z, names, f"{rid}/build-output/config.snapshot.json", f"{rid}/config.snapshot.json")
                print(rid, "  ", progress.line(cfg or {}, st or {}, False) if st is not None else "(no state)")
    cur = read(OUT / "run.json")
    if cur:
        print("current:", cur["id"])


def migrate():
    """One-off: zip every runs/<id>/** into RUN-ARCHIVE.zip with the same <id>/ prefixes, verify, then remove runs/."""
    if not RUNS.exists():
        sys.exit("no runs/ folder: nothing to migrate")
    want = {}
    for d in sorted(p for p in RUNS.iterdir() if p.is_dir()):
        rid = _free_id(d.name)
        for f in d.rglob("*"):
            if f.is_file(): want[f"{rid}/{f.relative_to(d).as_posix()}"] = f
    with zipfile.ZipFile(ARCH, "a", zipfile.ZIP_DEFLATED) as z:
        for arc, f in want.items(): z.write(f, arc)
    with zipfile.ZipFile(ARCH) as z:
        bad, names = z.testzip(), set(z.namelist())
    missing = [a for a in want if a not in names]
    if bad or missing:
        sys.exit(f"migration NOT verified (bad entry: {bad}, missing: {len(missing)}); runs/ was kept")
    shutil.rmtree(RUNS)
    print(f"migrated {len(want)} files into {ARCH} (verified); runs/ removed")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else ""
    if cmd == "start":
        start("--new" in a)
    elif cmd == "finish":
        finish("--archive" in a)
    elif cmd == "list":
        list_runs()
    elif cmd == "status":
        status()
    elif cmd == "migrate":
        migrate()
    else:
        sys.exit(__doc__)
