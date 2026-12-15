"""One-line ASCII pipeline progress, read from build-output/state.json. Stdlib only.

  python scripts/progress.py                  # print the line once

Markers: [x] done  [>] running  [!] failed  [-] skipped  [ ] pending
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

# stage id, label, canonical state key(s) (AGENTS.md "State keys"); the first key is the one fabric_api.py records
STAGES = [
    ("discover", "Discover", ("workspace-discoverer",)),
    ("profile", "Profile", ("requirement-profiler",)),
    ("m3replica", "M3Replica", ("m3replica", "m3replica-extend")),
    ("de", "DataEng", ("data-engineer",)),
    ("model", "Model", ("semantic-model",)),
    ("report", "Report", ("report",)),
    ("agent", "Agent", ("data-agent",)),
]
KEYS = {s[0]: s[2][0] for s in STAGES}   # the one canonical stage list: stage id -> state key (fabric_api.py state validates against it)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _status(v):
    return v.get("status") if isinstance(v, dict) else v


def marks(cfg=None, state=None):
    """[(label, marker)] for Config + every stage."""
    cfg = cfg if cfg is not None else (load("BUILD-CONFIG/CONFIG.json") or {})
    state = state if state is not None else (load("build-output/state.json") or {})
    out = [("Config", "x")]
    for sid, label, keys in STAGES:
        sts = [_status(v) for k, v in state.items() if k in keys]
        if "failed" in sts:
            m = "!"
        elif "running" in sts:
            m = ">"
        elif "done" in sts or "manual" in sts:
            m = "x"
        elif sts and all(s == "skipped" for s in sts):
            m = "-"
        elif sid == "discover":   # state is the source of truth; no state key means skipped unless existing mode
            m = "-" if cfg.get("workspaceMode") != "existing" else " "
        elif sid == "profile":
            m = "x" if os.path.exists("REQUIREMENT-PROFILING/catalogue.json") and os.path.exists("REQUIREMENT-PROFILING/required-m3-tables.json") else " "
        elif sid == "de" and cfg.get("dataEngineeringSetup") == "express":
            m = "-"
        else:
            m = " "
        out.append((label, m))
    return out


def line(cfg=None, state=None, with_run=True):
    ms = marks(cfg, state)
    done = sum(1 for _, m in ms if m in "x-")
    s = " - ".join(f"[{m}]{label}" for label, m in ms) + f"   {done}/{len(ms)}"
    run = (load("build-output/run.json") or {}).get("id")
    return s + (f"   run {run}" if with_run and run else "")


def main():
    if len(sys.argv) == 1:
        print(line())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
