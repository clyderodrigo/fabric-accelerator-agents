"""Copy-then-fill for the visual templates in reports/templates (extracted from live reports).

  fill("glass_tile", x=.., y=.., w=.., h=.., z=.., name=.., text=.., ...)  ->  a visual.json dict
Tokens are written @@key@@. A string that IS one token takes the parameter's value (number, list, dict); a token inside a longer string is
replaced by str(value). A parameter with value None deletes the key that holds it. A missing parameter is an error (never a silent default).
"""
import copy
import json
import re
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "reports" / "templates"
TOKEN = re.compile(r"@@([a-z_0-9]+)@@")
_cache = {}
_DELETE = object()


def load(name):
    if name not in _cache:
        _cache[name] = json.loads((TEMPLATES / f"{name}.json").read_text(encoding="utf-8"))
    return copy.deepcopy(_cache[name])


def params_of(name):
    return load(name)["_params"]


def _sub(node, p, name):
    if isinstance(node, dict):
        out = {}
        for k, v in node.items():
            r = _sub(v, p, name)
            if r is not _DELETE:
                out[k] = r
        return out
    if isinstance(node, list):
        return [r for r in (_sub(v, p, name) for v in node) if r is not _DELETE]
    if isinstance(node, str) and "@@" in node:
        m = TOKEN.fullmatch(node)
        if m:
            if m.group(1) not in p:
                raise KeyError(f"template {name}: parameter '{m.group(1)}' missing")
            v = p[m.group(1)]
            return _DELETE if v is None else copy.deepcopy(v)

        def rep(mm):
            if mm.group(1) not in p:
                raise KeyError(f"template {name}: parameter '{mm.group(1)}' missing")
            return str(p[mm.group(1)])
        return TOKEN.sub(rep, node)
    return node


def num(v):
    """Positions: whole numbers stay ints."""
    return int(v) if float(v).is_integer() else round(float(v), 2)


def fill(template, **p):
    name = template
    t = load(name)
    t.pop("_template", None)
    t.pop("_params", None)
    for k in ("x", "y", "w", "h", "z"):
        if k in p:
            p[k] = num(p[k])
    out = _sub(t, p, name)
    if TOKEN.search(json.dumps(out)):
        raise ValueError(f"template {name}: unfilled tokens {sorted(set(TOKEN.findall(json.dumps(out))))}")
    return out
