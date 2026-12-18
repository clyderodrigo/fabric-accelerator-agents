"""TMDL text check for generated model files (offline; the service is the real parser, this catches the known failures first).

  python developer/checks/check_tmdl.py <model folder or .tmdl file> ...

Rules (each was a real import failure, 'Unexpected line type: Empty'):
  1. A '///' description line must be followed directly by the line it describes: a blank line after it is an ERROR.
  2. A '///' line at column 0 may only describe a top-level object (table, expression, relationship, ref, database, model, culture, role).
     Header comments of generated snippets must not be written into a table file.
"""
import re
import sys
from pathlib import Path

TOP = re.compile(r"^(table|expression|relationship|ref|database|model|culture|role|perspective|function|annotation)\b")


def check_text(text, name="tmdl"):
    res = []
    lines = text.replace("\r\n", "\n").split("\n")
    for i, l in enumerate(lines):
        s = l.strip()
        if not s.startswith("///"):
            continue
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if nxt.strip() == "":
            res.append(("ERROR", f"{name} line {i + 1}: '///' description is followed by an empty line (the service rejects this: Unexpected line type: Empty)"))
        elif l.startswith("///") and not TOP.match(nxt.lstrip("\t").lstrip()) :
            res.append(("ERROR", f"{name} line {i + 1}: column-0 '///' line does not describe a top-level object (next line: '{nxt.strip()[:40]}')"))
        elif l.startswith("///") and nxt.startswith("\t"):
            res.append(("ERROR", f"{name} line {i + 1}: column-0 '///' line sits above an indented object"))
    return res


def check(path):
    p = Path(path)
    files = [p] if p.is_file() else sorted(p.rglob("*.tmdl"))
    res = []
    for f in files:
        res += check_text(f.read_text(encoding="utf-8"), f.name)
    return res


if __name__ == "__main__":
    out = []
    for a in sys.argv[1:]:
        out += check(a)
    for lvl, m in out:
        print(f"{lvl:5} {m}")
    print(f"{sum(l == 'ERROR' for l, _ in out)} error(s)")
    sys.exit(1 if any(l == "ERROR" for l, _ in out) else 0)
