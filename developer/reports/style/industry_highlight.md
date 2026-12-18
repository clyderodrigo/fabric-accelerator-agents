# Industry-specific KPI highlighting

Show readers which visuals say something particular to <Industry>.

## Rule
A visual is `<INDUSTRY>-SPECIFIC` only when **its own measure** reflects <Industry> economics (for example the
industry's own unit of quantity, price per that unit, price vs volume effect, yield, shelf life, regulated or
blocked stock). A generic measure split by an industry category is `GENERIC`, and so is a slicer.

## Method
1. Classify every data visual in a table: id, title, type, measure, class, one-line reason, highlight yes/no.
2. List borderline cases separately with the question and a recommendation. Default No until approved.
3. Check units first: highlight a quantity only when its unit of measure is consistent. A measure called "Volume"
   may add litres, kg and each-counts.
4. Render, then remove any highlight that cuts through nearby text.
5. Formatting only: no visual moved, resized or rebound; no model change.

## Style
| Element | Style |
|---|---|
| Charts | container background `#C9E2F5`, transparency 0 |
| KPI cards with rounded borders | container background on in `#C9E2F5` |
| KPI cards with square containers | card's own fill (`fillCustom`) `#C9E2F5`, container background off |
| Insight cards | container background `#C9E2F5`, transparency 60%, card fill off, so the image shows |
| Glass pages | see `style.md`: `#8CC3F2` at 50% plus the `⬢ <Industry>` badge |
| Sparklines | not highlighted on their own; highlight the parent card |
| Legend note | `■ Light-blue visuals = <Industry>-industry KPI` (■ `#C9E2F5`, text `#113F79`), only on pages with a highlight |

Card borders differ between reports: render before reusing a style. A card's own white fill can cover its container
background, so a fill change that passes every JSON check may still render as a thin rim.

## Verify
- Compare the build with the live copy: only the intended files and properties changed.
- Compare before and after PDF exports with the edited visuals masked (4 px margin): no other pixel changes.
