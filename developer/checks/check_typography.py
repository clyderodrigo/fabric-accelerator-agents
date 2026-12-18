"""Typography checker: roles against typography.json and the "one size per role per page" rule.

  python developer/checks/check_typography.py <report folder>
Reads <report folder>.meta/roles.json written by the generators.
ERROR : a role above its standard size; a size below the minimum; two sizes of one role on one page
        (status pills: two sizes anywhere in the report).
INFO  : roles that could not take the standard (smaller than standard because the text did not fit) are listed for the owner,
        exactly as style/typography.md asks: role, text that limits it, size used, standard.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
TYPO = json.loads((DEV / "reports" / "typography" / "typography.json").read_text(encoding="utf-8"))


def check(report):
    meta = Path(str(report) + ".meta") / "roles.json"
    if not meta.exists():
        return [("ERROR", f"no roles file: {meta}")]
    doc = json.loads(meta.read_text(encoding="utf-8"))
    out, per, below = [], defaultdict(set), []
    for r in doc["roles"]:
        std = TYPO["roles"].get(r["role"])
        if not std or r.get("size") is None:
            if not std:
                out.append(("ERROR", f"unknown role '{r['role']}' on page '{r['page']}'"))
            continue
        fs = r.get("fs", 1.0)
        top = std["size"] * fs
        floor = TYPO["minSize"].get(r["role"], TYPO["minSize"]["default"]) * (fs if r["role"] not in TYPO["minSize"] else 1)
        if r["size"] > top + 0.01:
            out.append(("ERROR", f"{r['role']} {r['size']}pt is above the standard {top}pt (page '{r['page']}')"))
        if r["size"] < floor - 0.01 and r["role"] != "industry badge":
            out.append(("ERROR", f"{r['role']} {r['size']}pt is below the minimum {floor}pt (page '{r['page']}')"))
        per[("report" if r["role"] in TYPO["perReport"] else r["page"], r["role"])].add(r["size"])
        if r["size"] < top - 0.01:
            below.append((r["role"], r["text"][:40], r["size"], top, r["page"]))
    for (scope, role), sizes in per.items():
        if len(sizes) > 1:
            out.append(("ERROR", f"{role}: {sorted(sizes)} on {'the report' if scope == 'report' else 'page ' + repr(scope)} (one size per role)"))
    for ax in doc.get("monthAxes", []):
        if ax["w"] < ax["need"]:
            out.append(("ERROR", f"month chart '{ax['chart']}' on '{ax['page']}' is {ax['w']} px wide; twelve month labels need {ax['need']} px (they would rotate or scroll)"))
    if not any(l == "ERROR" for l, _ in out):
        out.append(("OK", f"{len(doc['roles'])} text items: every role within standard, one size per role per page"))
    seen = set()
    for role, text, size, top, page in below:
        k = (role, size, page)
        if k not in seen:
            seen.add(k)
            out.append(("INFO", f"could not take the standard: {role} '{text}' on '{page}' uses {size}pt (standard {top}pt)"))
    return out


def main(argv=None):
    res = check((argv or sys.argv[1:])[0])
    for lvl, m in res:
        print(f"{lvl:5} {m}")
    n = sum(1 for l, _ in res if l == "ERROR")
    print(f"{n} error(s)")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
