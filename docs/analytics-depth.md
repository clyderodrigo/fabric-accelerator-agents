# Analytics depth

`analyticsDepth` in `BUILD-CONFIG/CONFIG.json` (set in `FABRIC-BUILDER.html`) is one selector, `standard` (default) or `extended`, that scales the catalogue, report and agent together:

```json
"analyticsDepth": "standard"
```

The numbers below are minimums. This is guidance for the profiler and report builder; not machine-checked. A legacy `{catalogue, report, agent}` object is still read per area.

| Area | Standard | Extended |
|---|---|---|
| **Catalogue** stages | as they occur naturally for the process (no fixed number) | same |
| Questions per stage | at least 4 | at least 6 |
| KPIs in total | at least 25 | at least 40 |
| Cut-by attributes per question (average) | at least 5 | at least 8 |
| KPI mix | headline, diagnostic, trend, variance, ratio and benchmark KPIs; industry/process-specialised KPIs arise naturally (no fixed number) | same |
| **Report** detail pages per stage | at least 5 | at least 8 |
| Visuals per page (average) | at least 8: scorecard, KPI cards, trend, breakdown, top-N, tables, slicers per stage | at least 8 |
| Extras | Scorecard page, page navigator | adds drill-through and tooltip pages and bookmarks for the main cut-bys |
| **Agent** examples per catalogue question (`- Example: ...` lines) | at least 10 | at least 20 |
| Answer depth (both levels) | value, trend, comparison, visual suggestion, drivers (decomposition by cut-by), outliers and follow-up analysis as appropriate | same |

Rules for every level:
- Every KPI and cut-by must still be computable from the M3 tables in `references/m3-reference`. Never invent tables or columns to reach a count; add questions on other relevant tables instead.
- Every KPI carries `specialisation` (`generic`, `industry`, `process`, `industry-process`) and, when not generic, `whySpecialised`.
