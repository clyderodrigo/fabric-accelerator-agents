# Typography standard

One table of text roles, applied to every report in a suite by one script (the first rollout covered 21 reports).
Fonts are Segoe UI (regular) and Segoe UI Semibold (never "bold" on top of Semibold). Set a font fallback list
only where the text has room: a longer fallback string such as `'Segoe UI Semibold', wf_segoe-ui_semibold, helvetica,
arial, sans-serif` renders wider than plain "Segoe UI", so keep the original font on a caption that only just fits.

## Roles
Colours: navy `#113F79`, ink `#1B1D2E`, muted grey `#5A5F73`. "As designed" means the role keeps the colour its design
gives it (white on a dark header, the status colour on a delta). A bulk recolour touches only ordinary text colours,
never legend squares, status marks or the values inside a `Condition`.

| Role | Font | Size (pt) | Colour |
|---|---|---|---|
| page title | Segoe UI Semibold | 20 | as designed |
| page subtitle | Segoe UI | 10 | as designed |
| section heading | Segoe UI Semibold | 14 | #113F79 |
| card/tile title | Segoe UI Semibold | 12 | #113F79 |
| chart title | Segoe UI Semibold | 12 | #113F79 |
| card value | Segoe UI Semibold | 22 | #113F79 |
| scorecard tile title | Segoe UI Semibold | 11 | #113F79 |
| detail card value | Segoe UI Semibold | 19.5 | #113F79 |
| card label | Segoe UI | 10 | #5A5F73 |
| caption | Segoe UI | 10 | #5A5F73 |
| subtitle | Segoe UI | 10 | #5A5F73 |
| delta | Segoe UI Semibold | 10.5 | as designed |
| delta caption | Segoe UI | 10.5 | #5A5F73 |
| status pill | Segoe UI Semibold | 10 | as designed |
| chemical badge | Segoe UI Semibold | 8 | #113F79 |
| axis | Segoe UI | 10.5 | #5A5F73 |
| data | Segoe UI | 10.5 | as designed |
| legend | Segoe UI | 10.5 | #1B1D2E |
| table header | Segoe UI Semibold | 10.5 | #113F79 |
| table body | Segoe UI | 10.5 | #1B1D2E |
| slicer header | Segoe UI Semibold | 12 | as designed |
| slicer items | Segoe UI | 10.5 | as designed |
| insight text | Segoe UI | 11 | #113F79 |
| footnote | Segoe UI | 9 | #5A5F73 |
| navigator pill | Segoe UI Semibold | 12 | #113F79 |
| link | Segoe UI Semibold | 11 | #113F79 |

## The "one size per role per page" rule
- On one page, every element of one role has the **same** size: the largest size, up to the standard, at which
  **every** element of that role still fits its box. One long card title that needs 10.5 pt pulls all card titles on
  that page down to 10.5 pt, so the page never shows two title sizes side by side.
- Status pills are the exception to "per page": one size per role **per report**, so a pill reads the same on every page.
- Only growth can fail. A role that is already at or below the standard is left alone.
- Fit check per element: estimated text width (characters x size x 1.333 x 0.5) against the box width minus 10 px, and
  line height (size x 1.333 x 1.33 + 3 px) against the box height. Titles must stay on one line. Slicer headers never go
  below 9.5 pt. A one-line insight strip is never grown. Step down in 0.5 pt steps, never below the old size.
- Write every case where the page could not take the standard into a list (role, text that limits it, size used,
  standard) and give it to the report owner. Nothing is resized or moved to make text fit.
- A card's role comes from its first field only: a multi-field card whose later field is "vs PY" would otherwise get
  the delta size on its main value.

## In the theme (`theme.json`)
- `textClasses`: title 12 Semibold navy, header 12 Semibold navy, label 10.5 regular ink, callout 22 Semibold navy.
- Every visual: title 12 Semibold navy, subtitle 10 muted, axis labels 10.5 muted, axis titles **8 pt** muted (changing
  `textClasses.title` also restyles axis titles, so set the axis title size on the axes), data labels 10.5, legend 10.5.
- Slicers: header 12 Semibold white, items 10.5 white (on the glass header). Tables and matrices: header 10.5 Semibold navy.
- Buttons: text 11 Semibold navy.
- Do not set a data-label colour in the theme or a visual: it also paints labels inside bars (dark on navy). Leave it
  unset so Power BI picks white inside and dark outside.
- The theme's 16 px padding clips text boxes and some card visuals: set text-box padding to 0 in the theme and set
  padding on tiles, trend cards and insight cards in the report.

## After any bulk text change
1. Render every page and zoom on small captions, new icons and cut-off text. A local preview missed three defects that a
   service export showed.
2. Export the first report after a bulk deploy and compare it with the last export before doing the rest.
3. Check unregistered files before a deploy: an update can drop image resources that are not listed in
   `report.json` `resourcePackages`.
