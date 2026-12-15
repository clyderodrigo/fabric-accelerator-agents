"""Learnings queue: errors, root causes and learnings recorded during a build (learnings/queue.jsonl).

  python scripts/learnings.py list               # open entries grouped by target file, ready to turn into framework edits
  python scripts/learnings.py count              # number of open entries (used by the launcher)
  python scripts/learnings.py absorb [--note X]  # after the framework edits are applied and approved: log them to learnings/absorbed.md and empty the queue

Entries are added with: python scripts/fabric_api.py learn STAGE KIND "summary" [--evidence ..] [--fix ..] [--target FILE]
"""
import argparse, json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
QUEUE = Path("learnings") / "queue.jsonl"
DONE = Path("learnings") / "absorbed.md"


def entries():
    if not QUEUE.exists():
        return []
    out = []
    for line in QUEUE.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return [e for e in out if e.get("status", "open") == "open"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "count", "absorb"])
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    es = entries()
    if a.cmd == "count":
        print(len(es))
    elif a.cmd == "list":
        if not es:
            print("no open learnings")
        groups = {}
        for e in es:
            groups.setdefault(e.get("target") or "(no target: decide where it belongs)", []).append(e)
        for target, items in groups.items():
            print(f"\n## {target}")
            for e in items:
                print(f"- [{e['stage']}/{e['kind']}] {e['summary']}")
                for k in ("evidence", "proposedFix"):
                    if e.get(k):
                        print(f"    {k}: {e[k]}")
    else:
        if not es:
            sys.exit("nothing to absorb")
        DONE.parent.mkdir(exist_ok=True)
        day = time.strftime("%Y-%m-%d")
        with DONE.open("a", encoding="utf-8") as f:
            for e in es:
                f.write(f"- {day} [{e['stage']}/{e['kind']}] {e['summary']} -> {e.get('target') or 'n/a'}{(' (' + a.note + ')') if a.note else ''}\n")
        QUEUE.write_text("", encoding="utf-8")
        print(f"absorbed {len(es)} learning(s) into {DONE}; queue emptied")


if __name__ == "__main__":
    main()
