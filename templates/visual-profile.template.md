---
industry: __INDUSTRY__
process: __PROCESS__
analyticsDepth: __ANALYTICS_DEPTH__
themeName: __THEME_NAME__
---
# Visual profile: __PROCESS__ (__INDUSTRY__)

Source for the report theme JSON. Every token names the theme key it fills. The report builder reads this file only; it does not restyle visuals.

## 1 Palette (hex) -> theme key
| Token | Value | Theme key |
|---|---|---|
| ink | #1B1F24 | `foreground` |
| ink2 | #5B6470 | `foregroundNeutralSecondary` |
| ink3 | #8A929C | `foregroundNeutralTertiary` |
| canvas | #F7F8FA | `background` (page) |
| surface | #FFFFFF | `backgroundLight` (visual) |
| rule | #E3E6EA | `border` / `visualStyles.*.*.border.color` |
| accent | #1F4E79 | `tableAccent` |
| series 1-8 | #1F4E79 #D9822B #2A9D8F #8E5EA2 #C8553D #4C9F70 #B5A642 #5C6BC0 | `dataColors` (in order) |

Series are colour-blind-safe and each is at least 3:1 on surface.

## 2 Status and scale -> theme key
| Token | Value | Theme key |
|---|---|---|
| good | #1E7B4A | `good` |
| neutral | #9AA1AA | `neutral` |
| bad | #B3261E | `bad` |
| sequential min / mid / max | #DCE6F0 / #7FA3C7 / #1F4E79 | `minimum` / `center` / `maximum` |

## 3 Typography -> theme key
Font: Segoe UI; titles and KPI values Segoe UI Semibold. Nothing below 9 pt.
| Use | Size | Theme key |
|---|---|---|
| page title | 20 | `textClasses.largeTitle` |
| visual title | 12 | `textClasses.title` |
| KPI value | 28 bold | `textClasses.callout` |
| header | 11 | `textClasses.header` |
| label | 10 | `textClasses.label` |

## 4 Layout (visual `position` only)
Page 1280x720, 8 px grid, 24 px margins, 16 px gutters, header band 48 px high, page navigator strip at y 656, height 48.

## 5 Container -> theme key
| Setting | Value | Theme key |
|---|---|---|
| radius | 4 | `visualStyles.*.*.border.radius` |
| border | 1 px, rule | `visualStyles.*.*.border` |
| shadow | off | `visualStyles.*.*.dropShadow.show` |
| visual header | off | `visualStyles.*.*.visualHeader.show` |
| padding | 8 | `visualStyles.*.*.padding` |

## 6 KPI card
184x104, six per row. Accent bar in the stage colour (section 8). Value 28 bold, label 10 in ink2.

## 7 Chart rules
- Bars sorted descending, 15 categories or fewer, data labels on.
- Gridlines and value axis off.
- Line charts: 5 series or fewer.
- No pie, gauge or 3D.
- Tables: row banding with canvas (`visualStyles.tableEx.*.grid`).

## 8 Stage accents (stage -> series colour)
__STAGES__

## 9 Density by depth (guidance, see `docs/analytics-depth.md`)
- standard: 5+ pages per stage, 8+ visuals per page.
- extended: 8+ pages per stage, same visuals per page, plus drill-through pages and tooltip pages (320x240).

## 10 Accessibility
Text 4.5:1 against its background, marks (bars, lines, icons) 3:1.
