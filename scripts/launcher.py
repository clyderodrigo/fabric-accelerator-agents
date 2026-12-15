"""Fabric Accelerator Agents launcher: banner, ready state, action menu. Read-only, except --configure which opens FABRIC-BUILDER.html.

  python scripts/launcher.py              # print the banner and menu
  python scripts/launcher.py --configure  # open the configurator (FABRIC-BUILDER.html) in the default browser
"""
import glob, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

if "--configure" in sys.argv:
    page = os.path.join(ROOT, "FABRIC-BUILDER.html")
    if sys.platform == "win32":
        os.startfile(page)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", page])
    print("Opened FABRIC-BUILDER.html. Choose your options, export CONFIG.json into BUILD-CONFIG/, then run the launcher again.")
    sys.exit(0)

BANNER = r"""
  _____ _    ____  ____  ___ ____
 |  ___/ \  | __ )|  _ \|_ _/ ___|
 | |_ / _ \ |  _ \| |_) || | |
 |  _/ ___ \| |_) |  _ < | | |___
 |_|/_/   \_\____/|_| \_\___\____|
    A C C E L E R A T O R   A G E N T S
  Microsoft Fabric analytics platform builder
"""


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def mark(ok):
    return "[x]" if ok else "[ ]"


cfg = load("BUILD-CONFIG/CONFIG.json")
state = load("build-output/state.json") or {}
catalogue = os.path.exists("REQUIREMENT-PROFILING/catalogue.json")
tables = os.path.exists("REQUIREMENT-PROFILING/required-m3-tables.json")
existing = os.path.exists("REQUIREMENT-PROFILING/existing-storage.json")

print(BANNER)
if not cfg:
    print("  STATE: NOT CONFIGURED")
    print("  BUILD-CONFIG/CONFIG.json missing. Open FABRIC-BUILDER.html in a browser and export it.\n")
    print("  [1] Configure build (python scripts/launcher.py --configure)   [2] Run doctor (scripts/doctor.ps1 | doctor.sh)")
    sys.exit(0)

pre = cfg.get("environment", "")
print(f"  Business    : {cfg.get('business')}")
print(f"  Industry    : {cfg.get('industry')}   Process: {cfg.get('process')}")
print(f"  Setup       : {cfg.get('dataEngineeringSetup')} / {cfg.get('workspaceSetup')} / {cfg.get('workspaceMode')}   Env: {pre or '(none)'}")
print()
import progress, runlog
print("  Pipeline  " + progress.line(cfg, state, with_run=False))

if not state:
    ready = "READY: profile done, awaiting approval to build" if catalogue and tables else "READY: start with profiling"
else:
    ready = "IN PROGRESS: resume from build-output/state.json"
print(f"\n  STATE: {ready}")
run = runlog.read(runlog.OUT / "run.json")
if run:
    print(f"  RUN  : {run['id']}")
    changes = runlog.run_changes(cfg, run)
    if changes:
        print(f"  WARNING: config changed since this run started ({', '.join(changes)}). Build/Resume will archive it to RUN-ARCHIVE.zip and start a new run.")
print()

try:
    r = subprocess.run([sys.executable, "scripts/learnings.py", "count"], capture_output=True, text=True)
    open_learnings = int(r.stdout.strip() or 0)
except Exception:
    open_learnings = 0
if open_learnings:
    print(f"  LEARNINGS: {open_learnings} open in learnings/queue.jsonl, absorbed into the framework when a build completes\n")

print("  Actions (reply with a number or name)")
# (key, label). The number printed is only a position (it shifts with state), so AGENTS.md maps an action by its label, never by number.
menu = [("configure", "Configure build (opens FABRIC-BUILDER.html)")]
if cfg.get("workspaceMode") == "existing" and not existing:
    menu.append(("discover", "Discover existing workspace (workspace-discoverer)"))
menu.append(("new", "New build (create a new catalogue and build)"))
if catalogue and tables:
    menu.append(("review", "Review catalogue (REQUIREMENT-PROFILING/*.html)"))
    menu.append(("resume", "Approve catalogue and build (orchestrator)" if not state else "Resume build (orchestrator)"))
menu += [("stage", "Run a single stage (m3 / de / model / report / agent)"),
         ("check", "Check a stage"), ("doctor", "Run doctor (prerequisites)")]
if run:
    menu.append(("finish", "Finish run (archive build output and catalogue)"))
for i, (_, m) in enumerate(menu, 1):
    print(f"   [{i}] {m}")
print()
