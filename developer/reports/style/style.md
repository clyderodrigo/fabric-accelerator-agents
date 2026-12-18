# Report style

Files: `theme.json` (shared theme: register it as a custom theme in each report; it already carries the typography standard),
`typography.md` (text roles, sizes, colours and the one-size-per-role rule), `icons.md` and `icons\` (the outline icon set and the page-to-icon map)
and `images\` (page background, frosted header, insight card, logo). Sizes are for the page size named; scale for others. Render every page after any
style change.

## Colours
| Use | Value |
|---|---|
| Navy (main) / orange (second) | `#113F79` / `#E8833A` |
| Text / grey text | `#1B1D2E` / `#5A5F73` |
| Status on report and model pages | On track `#113F79`, Watch `#E8833A`, Off track `#C00000` |
| Status on hybrid overview (text on tint) | `#15803D` on `#DCFCE7`, `#B45309` on `#FEF3C7`, `#B91C1C` on `#FEE2E2` |
| Industry highlight | `#C9E2F5` (see `industry_highlight.md`) |
| Fonts | Segoe UI / Segoe UI Semibold (sizes and roles: `typography.md`) |

## Frosted-glass header
- Detail pages: `images\header_frosted_dark.png`, fit `Stretch`, padding 0, at 0,0, full page width, about 90 high;
  layered above the page background and below the title and slicers.
- Scorecard pages (1280×720): one background picture drawn in code: navy `(10,40,80)` at the top → blue
  `(31,92,153)` at y 66 → pale sky below y 104, two soft glows, and a glass panel at x 8..1272, y 6..70, radius 12,
  white fill at about 12% with a white outline at about 43%.
- Title: Segoe UI Semibold 20 pt, white, on the header. Slicers on the header with white text (unreadable on a light
  background). On glass pages slicer items use background `#3F6F9A`, outline `#A9C6E0`.
- Page background pictures stretch to the page: make one per page size and header height.

## Glass cards
- White background at 70% transparency, white border radius 12.
- Shadow: custom, outer, `#0B2A55`, transparency 82, blur 14, distance 4, angle 90.
- Industry KPI card: fill `#8CC3F2` at 50% transparency, plus the badge `⬢ <Industry>` (8 pt navy on white at 25%
  transparency, border `#8FC1EC`, radius 10).
- Card layout order: title → value → change vs prior year → sparkline.
- Delta text slightly darker on glass for contrast. When recolouring, change only value literals, never the ones
  inside a `Condition`.

## Logo
- Top-left on every page: 25×34 at x 16, vertically centred in the header band; the page title starts at x 53.
- One logo per page. Check that nothing overlaps it; move header slicers left if needed.
- Logo file: a blue mark for light backgrounds and a white one for dark headers (`reportStyle.logoFile`; the placeholders are `logo_placeholder.png` and `logo_placeholder_white.png`).
- Put the logo file in the report's StaticResources and list it in `report.json`.

## Status pills
- Only where a status exists. A card without a status gets a 2 px grey `#9AA5B1` top edge instead.
- Draw the pill as the card's own rounded fill (`fillCustom`, `rectangleRoundedByPixel`), 8 pt, about 76×20 at the
  top right of its tile. Container background, border and shadow off; blank text shown as a space. A blank status
  then draws nothing.
- A conditional container border draws a black outline in the service: do not use one for pills.

## Sparklines
- Thin line (1 px), a dot on the latest point (visual calculation
  `IF(ISBLANK(NEXT([name])), [name])`).
- **Area fill on the main series only**, in the line's own colour at 80% transparency. No fill on target,
  prior-year, promised or other reference lines.
- A dashed target line only where the model has a target.

## "ⓘ Notes" tooltip
For long footnotes: a hidden page of type `Tooltip` (480 wide, height about 56 + 40 per note, one bullet per note)
and a small card showing `ⓘ Notes` (a report-level text measure) in the bottom-right corner, with its visual tooltip
set to type `Canvas` pointing at that page. Keep a short footnote on the page where a sentence must always show.

## Typography and icons
- One text standard for every report: the role table, the fit rule and the theme defaults are in `typography.md`. Apply it
  with one script over all reports, then render every page; where the standard does not fit a box keep the old size and list it.
- One outline icon set (23 icons, navy and white, plus `_pill` files with the label gap built in) for navigator buttons,
  overview column headings and insight lines: see `icons.md`. Never mix it with other icon styles on one page.

## No white boxes
- Text boxes: background and border off, padding 0.
- Slicers: no background or border.
- Card overlays (pill, "vs prior" line): own fill at 100% transparency or off.
- Images used as accents: padding 0, visual header off.

## Page size and navigator (all report kinds)
- Every visible page is **1280x720** (the standard grid), including the hybrid Overview. Only the Notes tooltip page has its own size.
- **Bottom navigator** at y 676 (36 px high, one font size per page) on every visible page of a multi-page report; detail pages of the
  hybrid / combined kinds also carry a **Back to overview / Back to scorecard** button at the right end. The footnote sits above it.

## Scorecard grid
- One flat grid of glass tiles, **5 columns, one fixed tile width** (246 px), wrapping row by row in catalogue order; the stage is a
  small caption on each tile instead of a section row. Few rows: tiles get taller (bigger sparkline), never wider. The last row may be short.
- Tile: stage caption, title (role `scorecard tile title`, 11pt), value (`card value`, 22pt), status pill + vs PY line, Target (◆ when assumed), sparkline.

## vs PY colour
- Green / red / grey comes from the hidden measure `<KPI> vs PY Dir` (Better / Worse / Flat): the direction of the change against PY and
  the KPI's betterWhen only. It never follows the status pill (a KPI can be On track and worse than last year).

## Visual choice by KPI type
- Share / concentration KPIs (`kpiType: "share"`, or a name like "Top 10 Share %") are drawn as a trend over Month. They are never broken down
  by a non-calendar dimension; the breakdown (top 15 bar) is drawn for the page's value KPIs. Checked by `checks/list_bindings.py`.
- Value and rate KPIs: top-15 bar per non-calendar cut-by, trend per calendar cut-by.

## Industry badge
- Text is the **singular** of the industry: "⬢ Chemical" (catalogue "Chemicals"). Override with `reportStyle.industryBadge`.

## Hybrid layout (scorecard front page + detail pages)
- 1280x720. Overview: page `#F3F6FB`; slicers top right.
- Themed columns as panels (`#E8EEF5`) with the stage heading; KPI tiles (one height on every panel) with title, pill, value,
  vs PY line or "No prior comparison". Tiles without a status: grey top edge, no pill.
- Under each column: full-width **"Open <stage> ›"** buttons (white, bold `#1F4E8B`).

## Report rules
- Show names, not codes. Every page has a short explainer subtitle and definitions/caveats.
- Label assumed targets and fabricated data on the page.
- No donuts with many categories, no truncated axes, no scrollbars, no "(Blank)" in slicers.

## Two size-specific roles
- `scorecard tile title` 11pt: titles on the 246 px scorecard tiles (the 12pt `card/tile title` is for overview and detail tiles).
- `detail card value` 19.5pt: the KPI row on detail pages, whose cards are narrower than scorecard tiles (22pt `card value`).
