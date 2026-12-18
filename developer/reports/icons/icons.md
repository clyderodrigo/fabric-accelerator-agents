# Outline icon set

23 icons, one outline style: 24 px grid, 1.8 stroke, round caps and joins, no fill. Files are in `icons\`:

- `ic2_<name>_113f79.svg` (navy, for light backgrounds) and `ic2_<name>_ffffff.svg` (white, for dark or active buttons).
- `ic2_<name>_<colour>_pill.svg`: the same icon on a **square canvas with the 8 px gap built in** (viewBox with a
  negative top). Use these on buttons that have a label.
- `icon_sheet.png`: all 23 icons on one sheet, with their names.

The set is drawn in code (one dictionary of SVG paths per icon). To add an icon: add its path data, generate the four
files, register them in the report (below) and add the page or heading to the mapping.

## Placing icons
- Register each SVG in `report.json` `resourcePackages` (RegisteredResources) and copy it to
  `StaticResources\RegisteredResources\`. Copy an existing image item and change its name and path.
- **Navigator buttons**: `actionButton` with a custom icon (`shapeType custom`, the `_pill` file, `placement left`,
  `iconSize 26`, margins 0). Active (blue) button: white icon; other buttons: navy icon. A wide SVG is squeezed into the
  `iconSize` square even with scaling Fit, which is why the gap lives inside the square canvas.
- **Column headings on the overview**: a separate 18 px image at the left of the heading, 6 px in and 5 px down.
- **Insight lines**: a 16 px image replaces a text glyph (↗ ◎ ◷ ✓ ▣); hide the old text box, do not delete it.
- Give every added image a z above every card: a card with a visible fill drawn over it washes the icon out. A
  thumbnail export hides this, so zoom on each new icon.
- Image visuals: padding 0, visual header off.

## Page → icon
The examples are the Chemical suites' page names. Use the same icon for the same idea in the target industry.

| Navigator button / page name | Icon |
|---|---|
| Overview | overview |
| Sales | sales |
| Customers | customers |
| Delivery | delivery |
| Spend | spend |
| Supplier delivery | delivery |
| Exposure | warning |
| Incoming quality | quality |
| Stock health | stock |
| Stock position | wip |
| Warehouse ops | warehouse |
| Chemical storage | flask |
| Batch & incoming | flask |
| Traceability | flow |
| Complaints & NCs | warning |
| Suppliers & audits | action |
| Write-off & blocked | stock |
| Profitability | sales |
| Cost & stock | stock |
| Working capital | spend |
| Assets & cash | finance |
| Production | production |
| Attainment | attainment |
| Order flow | flow |
| WIP | wip |
| Outlook | outlook |
| Downtime | downtime |
| Concentration | concentration |
| Action | action |
| KPI detail | list |
| KPI trends | linechart |

### Overview column headings
| Column heading on the overview | Icon |
|---|---|
| Revenue | sales |
| Sales | sales |
| Customers | customers |
| Delivery | delivery |
| Spend | spend |
| Supplier delivery | delivery |
| Exposure | warning |
| Incoming quality | quality |
| Stock health | stock |
| Stock position | wip |
| Warehouse ops | warehouse |
| Chemical storage | flask |
| Batch quality | flask |
| Traceability | flow |
| Compliance | quality |
| Profitability | sales |
| Costing & capital | finance |
| Working capital | spend |
| Schedule | attainment |
| Downtime | downtime |
| Maintenance | wrench |
| Output | production |
| Production · 2025 | production |
| Supply chain | delivery |
| Finance | finance |
| Quality | quality |

### Insight lines and strip glyphs
| Insight line or text (name in the report) | Icon |
|---|---|
| Insight C1 | sales |
| Insight 3 | sales |
| Insight D1 | delivery |
| Insight D3 | downtime |
| Insight Exposure | warning |
| Insight Spend | spend |
| Insight Quality | quality |
| Insight Health | stock |
| Insight Stock | wip |
| Insight Chemical | flask |
| SC Insight Writeoff | warning |
| SC Insight Nonconformance | quality |
| SC Insight Batch | flask |
| Insight Cash | spend |
| Insight Cost | finance |
| Insight Profit | sales |
| Top 5 Assets Downtime Share % | downtime |
| Top 10 Items Share % | concentration |
| Scrap Rate % | production |
| Insight Gap | attainment |
| Insight Supplier | delivery |
| Finding | warning |
