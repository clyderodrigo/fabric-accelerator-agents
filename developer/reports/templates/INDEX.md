# Templates extracted from live reports

Each file is a live visual.json with its position, name and every model-specific value replaced by `@@tokens@@`. The generators copy a template and
fill it (`common/tpl.py`). The live source is named by report role and visual role, not by id.

| Template | Source report | Role of the source visual | Tokens |
|---|---|---|---|
| `glass_tile.json` | live scorecard report | KPI tile: textbox whose container is the glass card (radius 12, white 70%, shadow); the text is the tile title | color, fill, fill_transp, pad_bottom, pad_left, pad_right, pad_top, radius, size, text |
| `edge_rule.json` | live scorecard report | 2 px top rule of a tile: image whose background colour comes from a report measure (transparent when the tile has a status pill) | ent, m |
| `status_pill.json` | live scorecard report | Status pill: card whose fill colour is a report measure (transparent when blank, so no grey block) | ent, m_color, m_text, size |
| `value_card.json` | live scorecard report | KPI value: card showing a text measure (formatting is done in the measure, no display-unit tricks) | color, ent, m, size |
| `delta_card.json` | live scorecard report | vs PY line: card showing a text measure; font colour comes from a colour measure | ent, m, m_color, size |
| `text_card.json` | live scorecard report | Muted text line (no-prior note, target line): card showing a text measure | color, ent, m, size |
| `sparkline.json` | live scorecard report | Sparkline: line chart with area and a 'Latest' dot (native visual calculation) | cat_col, cat_ent, color, ent, m |
| `slicer.json` | live scorecard report | Header slicer (dropdown, white header text, blue items, 1 px outline) | col, default, ent, header |
| `open_button.json` | live hybrid report | Open <stage> button under an overview panel | link, size, text, tooltip |
| `nav_button.json` | live hybrid report | Bottom navigator pill with icon (active = blue fill) | color, fill, fill_transp, icon, icon_size, link, size, text, tooltip |
| `back_button.json` | live hybrid report | 'Back to overview' button on detail pages | link, size, text, tooltip |
| `panel.json` | live hybrid report | Overview column panel: shape with pixel-based rounding (radius 12), white 55% fill, white outline | fill, fill_transp |
| `bar.json` | live hybrid report | Breakdown bar: clusteredBarChart, glass container, display units on the data labels | cat_col, cat_ent, disp, ent, m, prec, title |
| `line.json` | live hybrid report | Trend line (month names Jan-Dec): lineChart, glass container, one series | cat_col, cat_ent, color, title, y_projection |
| `table.json` | live hybrid report | Detail table: tableEx, navy header, thin grid, glass container | col_fmt, col_w, projections, sort, title |
| `notes_card.json` | live scorecard report | 'ⓘ Notes' link: card showing a text measure, hover opens the Notes tooltip page | ent, m, section |
| `badge.json` | live scorecard report | Industry badge ('⬢ <industry>'): copied exactly from the live scorecard, a textbox with its own bordered, 25% white container (radius 10, border #8FC1EC), 8pt Segoe UI Semibold, centred, 26 px high | color, fill_transp, size, text |
| `title.json` | live scorecard report | Plain text label: page title in the header band, headings, footnotes (no container) | color, font, size, text |
| `logo.json` | live scorecard report | Logo slot (image) | item |
