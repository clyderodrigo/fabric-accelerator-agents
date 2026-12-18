"""Number formats and text-width estimates. Deterministic; used by generators and by checks/ so both agree.

Width rule (same as style/typography.md): text width px = characters x size(pt) x 1.333 x factor,
factor 0.54 regular / 0.60 semibold (a little generous on purpose: wider is safer than truncated).
"""
CURRENCY = {"eur": "€", "usd": "$", "gbp": "£", "€": "€", "$": "$", "£": "£", "chf": "CHF "}


def currency_symbol(unit):
    u = (unit or "").strip().lower()
    for key, sym in CURRENCY.items():
        if u.startswith(key):
            return sym
    return ""


def scale_for(info):
    s = info.get("scale")
    if s in ("", "K", "M", "B"):
        return s
    return {"money": "M", "qty": "K"}.get(info["uclass"], "")


def format_string(info):
    """Plain Excel-style format for a number that is NOT scaled (no ',,' tricks: those rendered as '€0MM' in a live test).
    Scaling to K/M/bn is done by report measures (reports/extensions.py) or by visual display units."""
    c = info["uclass"]
    sym = currency_symbol(info["unit"]) if c == "money" else ""
    if c == "pct":
        return "0.0%"
    if c == "money" and "/" in (info["unit"] or ""):
        return f'"{sym}"#,0' if sym else "#,0"
    if c == "count":
        return "#,0"
    if c == "index":
        return "0.000"
    return (f'"{sym}"#,0.0' if sym else "#,0.0")


def unit_suffix(info):
    if info["uclass"] in ("money", "pct", "count", "index"):
        return ""
    u = (info["unit"] or "").strip()
    return {"days": " d", "hours": " h"}.get(info["uclass"], f" {u}" if u else "")


def worst_case_text(info):
    """Longest plausible rendering of the report-measure text (reports/extensions.py), used for the fit check. sampleValue wins when given."""
    if info.get("sample"):
        return str(info["sample"])
    c = info["uclass"]
    sym = currency_symbol(info["unit"]) if c == "money" else ""
    if c == "pct":
        return "-100.0%"
    if c == "money" and "/" in (info["unit"] or ""):
        return f"{sym}99,999/{info['unit'].split('/', 1)[1].strip()}"
    if c == "money":
        return f"-{sym}9,999.9M"
    if c == "count":
        return "99,999"
    if c == "index":
        return "0.000"
    return f"999.9M{unit_suffix(info)}" if c == "qty" else f"-999.9{unit_suffix(info)}"


def text_w(text, pt, semibold=False):
    return len(text) * pt * 1.333 * (0.60 if semibold else 0.54)


def line_h(pt):
    return pt * 1.333 * 1.33 + 3


def fit_size(text, width, start, minimum, semibold=False, step=0.5):
    """Largest size <= start (down to minimum) at which text fits width. None if it never fits."""
    s = start
    while s >= minimum - 1e-9:
        if text_w(text, s, semibold) <= width:
            return s
        s -= step
    return None
