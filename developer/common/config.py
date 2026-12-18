"""Style/config defaults. Overridden by a JSON file (or the optional reportStyle / agentStyle keys of CONFIG.json)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV = HERE.parent                      # developer/
REPO = DEV.parent                      # the builder repo root (read-only: only templates/ is read)

REPORT_DEFAULTS = {
    "themeName": "Accelerator Glass",
    "calendar": {"table": "Calendar", "date": "Date", "year": "Year", "month": "Month",
                 "monthLabel": None,       # text column sorted by the month number ("Jan".."Dec"): month axes never use the number
                 "quarterLabel": None,     # text column sorted by the quarter number ("Q1".."Q4")
                 "latestYear": None},      # 0/1 column that is 1 for the latest year with data: report-level default filter (replaces the Year slicer)
    "defaultYear": None,                # e.g. 2026; None = no default year filter
    "logoFile": "logo_placeholder_white.png",   # slot: neutral placeholder; put a custom file in reports/assets/logo/ and set logoFile
    "industryLabel": None,              # None = catalogue industry
    "industryBadge": None,              # None = singular of the industry label ("Chemicals" -> "Chemical")
    "deltaColours": {"Better": "#15803D", "Worse": "#B91C1C", "Flat": "#5A5F73"},   # vs PY line: PY direction + betterWhen only
    "statusColours": {"On track": "#113F79", "Watch": "#E8833A", "Off track": "#C00000"},
    "statusRule": {"watchBand": 0.02},  # favourable variance: >= 0 On track, >= -2% Watch, else Off track
    "tileColumns": None,                # None = as many columns as the largest stage has KPIs (3..6), like the live scorecard
    "modelId": "00000000-0000-0000-0000-000000000000",   # placeholder; the builder pipeline sets it before create-item
    "reportName": None,
    "notes": [],                        # extra bullets for the Notes tooltip
}

AGENT_DEFAULTS = {
    "dataEndDate": None,                # e.g. "31 Oct 2026"; None -> generic wording
    "defaultPeriod": "the latest year with data",
    "reportName": None,                 # name of the performance report quoted in ANSWER STYLE rule 6; None = the line is left out (never built from the title)
    "caveats": [],                      # extra one-line rules
    "synonyms": {},                     # {"term": "KPI name"}
    "maxChars": 10000,                  # hard gate: output must be strictly shorter
    "examplesPerQuestion": None,        # None -> 10 standard / 20 extended (the builder's docs/analytics-depth.md)
    "analyticsDepth": "standard",
}


def _merge(base, over):
    out = json.loads(json.dumps(base))
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load(defaults, path=None, key=None):
    over = {}
    if path:
        d = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        over = d.get(key, d) if key else d
    return _merge(defaults, over)


def report_cfg(path=None):
    return load(REPORT_DEFAULTS, path, "reportStyle")


def agent_cfg(path=None):
    return load(AGENT_DEFAULTS, path, "agentStyle")
