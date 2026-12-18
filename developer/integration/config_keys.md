# Optional CONFIG.json and catalogue.json fields (hook H7)

The configurator keeps unknown keys (AGENTS.md: "Preserve unknown keys when editing CONFIG.json"), so these can be added by hand or by a
later configurator change without breaking anything. The generators also accept the same objects as a standalone JSON file
(`--config style.json`), which is how the examples run. Every key is optional; defaults are in `developer/common/config.py`.

## CONFIG.json

```json
{
  "reportStyle": {
    "themeName": "Accelerator Glass",
    "calendar": {"table": "Calendar", "date": "Date", "year": "Year", "month": "Month", "monthLabel": "MonthShort"},
    "defaultYear": 2026,
    "logoFile": "logo_placeholder_white.png",
    "industryLabel": "Chemicals",
    "industryBadge": null,
    "statusColours": {"On track": "#113F79", "Watch": "#E8833A", "Off track": "#C00000"},
    "statusRule": {"watchBand": 0.02},
    "tileColumns": null,
    "reportName": null,
    "notes": ["Extra bullet shown in the Notes tooltip"]
  },
  "agentStyle": {
    "reportName": "Sales and Customer Scorecard x Performance",
    "dataEndDate": "31 Oct 2026",
    "defaultPeriod": "the current year to date",
    "caveats": ["Revenue does not reconcile with other suites (separate dataset)."],
    "synonyms": {"sales": "Revenue TD"},
    "maxChars": 10000,
    "examplesPerQuestion": null,
    "analyticsDepth": "standard"
  }
}
```

- `calendar` must match the date table the pipeline's modeller built (template default: table `Calendar`, columns `Date`, `Year`, `Month`). The H5 selection also uses it to tick the date table.
- `logoFile`: the logo slot. Put the file in `developer/reports/assets/logo/` (or give another file name there).
- `agentStyle.reportName`: the report quoted in the last ANSWER STYLE line ("For full detail see the <name> report."). It is never built from the catalogue title: unset = the line is left out and `agent_build.json` records a warning.
- `agentStyle.dataEndDate` / `defaultPeriod`: only used when no `--data-window` file is given (the DATA section is then generic). With `query_data_window.py` the data window comes from the model.
- A `FABRIC-BUILDER.html` change (new fields in the form) is NOT part of this proposal; it would need the owner's decision.

## catalogue.json (all optional; a catalogue without them works as before)

`kpis[]`: `targetMeasure`, `pyMeasure`, `statusMeasure`, `trendMeasure` (names of existing model measures; default naming convention `<KPI> Target` / `PY` / `Status`), `valueMeasure` (when the model name differs from the KPI name), `targetIsAssumed` (true: the target is not client data, shown with a diamond), `targetValue` / `targetExpression` / `pyExpression` (only model_addons uses them to emit missing measures), `autoPY` (default off: SAMEPERIODLASTYEAR PY; wrong for to-date and snapshot measures, verify first), `definition` (the only source of the agent glossary text; nothing is invented), `displayScale`, `sampleValue`.

`dimensions[]`: `table`, `column` (the model field the reports bind to; business name otherwise), `agentColumn` (the field the agent uses when it differs, for example a label column; hidden model fields are not visible to an agent).

Top level (agent only): `synonyms {term: KPI}`, `fieldRules [text]`, `statusCodes [text]`, `caveats [text]`, `notAvailable [what the model does not hold]` (the agent refuses and never estimates), `industryContext [text]`, `narrowBy [words]` (the "Narrow by ..." list in the top-10 sentence), `includeColumns ["Table[Column]"]` (always ticked in H5), `excludeColumns ["Table[Column]" | "Column"]` (never ticked in H5, for example Division, Facility).

Every table, column and measure the instructions name must be ticked in the agent's datasource: `run_all.py --instructions ... --datasource ...` checks it.
