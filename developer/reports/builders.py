"""Scorecard, performance and hybrid report builders. Input: the profiler's catalogue.json + model measure names.
Output: PBIR folders the pipeline's create-item step can deploy (+ <folder>.meta/ with roles and warnings, not uploaded)."""
import json
import math
import sys
import tempfile
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C, fmt as F, config as CFG  # noqa: E402
from common.pbir import Report, hid, vco, FONT, FONT_SB, CARD_INSET  # noqa: E402
from reports.glass import glass_bg  # noqa: E402
from reports import extensions as EXT  # noqa: E402

REPORTS = DEV / "reports"
TYPO = json.loads((REPORTS / "typography" / "typography.json").read_text(encoding="utf-8"))
ICON_MAP = json.loads((REPORTS / "icons" / "icon_map.json").read_text(encoding="utf-8"))
MUTED, NAVY, INK, GREY_EDGE = "#5A5F73", "#113F79", "#1B1D2E", "#9AA5B1"


def role(name, fs=1.0):
    r = TYPO["roles"][name]
    return r["font"], round(r["size"] * fs, 2), r["colour"]


class Ctx:
    def __init__(self, cat, cfg, model_measures, addons, repo, tmp):
        self.cat, self.cfg, self.repo = cat, cfg, Path(repo)
        self.M = C.measures_table(cat)
        self.model = None if model_measures is None else set(model_measures)
        self.info = C.resolve(cat, self.model, addons)
        self.industry = cfg.get("industryLabel") or cat.get("industry", "")
        self.badge = C.badge_label(self.industry, cfg.get("industryBadge"))   # singular, e.g. "Chemical"
        self.cal = cfg["calendar"]
        self.tmp = Path(tmp)
        self.files = {p.name: p for p in (REPORTS / "icons").glob("*.svg")}
        self.files.update({p.name: p for p in (REPORTS / "assets" / "logo").glob("*.*")})
        self.files.update({p.name: p for p in (REPORTS / "assets" / "live").glob("*.*")})      # tiny generic images the live templates reference
        self.warnings = []
        self.nav_size = 12
        self.addons = set(addons or ())
        for i in self.info.values():
            for n in i["notes"]:
                self.warn(f"KPI '{i['name']}': {n}")

    def has_measure(self, name):
        return self.model is None or name in self.model or name in self.addons

    def bg(self, w, h):
        name = f"glass_bg_{w}x{h}.png"
        if name not in self.files:
            self.files[name] = Path(glass_bg(w, h, self.tmp / name))
        return name

    def assets(self):
        return {"theme": REPORTS / "theme" / "theme.json", "files": self.files}

    def warn(self, msg):
        if msg not in self.warnings:
            self.warnings.append(msg)


def icon_for(label, active):
    low = label.lower()
    name = next((v for k, v in ICON_MAP["keywords"].items() if k in low), ICON_MAP["default"])
    return f"ic2_{name}_{'ffffff' if active else '113f79'}_pill.svg"


def common_size(ctx, texts, width, start, minimum, semibold=True, label=""):
    """One size per role per page: the largest size at which EVERY text fits (step 0.5, never below minimum)."""
    size = start
    for t in texts:
        f = F.fit_size(t, width, start, minimum, semibold)
        if f is None:
            ctx.warn(f"{label}: '{t}' does not fit {round(width)}px even at {minimum}pt; shown at {minimum}pt (may clip)")
            f = minimum
        size = min(size, f)
    return size


def header(ctx, R, page, title, slicers=(), s=1.0, fs=1.0, year=True, fallback=None):
    W = page.w
    page.bg_image = ctx.bg(W, page.h)
    R.use_image(page.bg_image)
    page.logo("logo", 16 * s, 19 * s, 25 * s, 34 * s, ctx.cfg["logoFile"])
    x = W - 24 * s
    cal = ctx.cal
    items = []
    if year:
        items.append(("year", cal["table"], cal["year"], "Year", 150 * s, ctx.cfg["defaultYear"]))
    for i, (dim, attr) in enumerate(slicers):
        tbl, col = C.bind_dimension(ctx.cat, dim, attr)
        items.append((f"sl{i}", tbl, col, attr, 190 * s, None))
    for seed, tbl, col, head, w, default in items:
        x -= w
        page.slicer(seed, tbl, col, x, 0, w, 76 * s, head, default)
        x -= 8 * s
    avail = x - 53 * s - 8
    margin = 6                                           # the check allows the box minus 2 px: keep a margin so a title never sits on the edge
    size = F.fit_size(title, avail - margin, 20 * fs, 14 * fs, True)
    if size is None:                                     # too long even at the minimum: show the short form (the page keeps its full display name)
        short = fallback or title
        title, how = C.short_title({"name": short}, lambda t: F.fit_size(t, avail - margin, 20 * fs, 14 * fs, True) is not None)
        size = F.fit_size(title, avail - margin, 20 * fs, 14 * fs, True) or 14 * fs
        ctx.warn(f"page title on '{page.display}' shown as '{title}' ({how}): the full title does not fit {round(avail)}px at 14pt")
    font, _, _ = role("page title")
    page.label("title", 53 * s, 16 * s, avail, 40 * s, title, size, "#FFFFFF", font=font, role="page title")


def notes_list(ctx):
    n = ["Status compares the value with its target in the favourable direction: On track is at or better than target, "
         f"Watch is up to {int(ctx.cfg['statusRule']['watchBand'] * 100)}% worse, Off track is worse than that.",
         "PY is the same window one year earlier. 'vs PY' is the change from it (points for rates, % for values); its colour shows only whether the "
         "change is favourable (green), unfavourable (red) or flat for that KPI (using its Higher/Lower-is-better direction), not the status.",
         "Amounts show as K / M / bn with one decimal; counts under 100K in full; prices as per-unit amounts; percentages with one decimal."]
    ks = list(ctx.info.values())
    if any(k["assumed"] for k in ks):
        n.append("◆ = the target is assumed, not taken from the source data.")
    if any(k["industry"] for k in ks):
        n.append(f"⬢ {ctx.badge} = a KPI specific to the {ctx.industry.lower()} industry.")
    if any(not k["status"] and not k["target"] for k in ks):
        n.append("A grey top edge means the KPI has no target, so no status.")
    n += list(ctx.cfg.get("notes") or [])
    return n


def notes_page(ctx, R):
    notes = notes_list(ctx)
    h = 56 + 40 * len(notes)
    page = R.page("notes", "Notes", w=480, h=h, tooltip=True, hidden=True, bg_color="#FFFFFF")
    paras = [{"textRuns": [{"value": "• " + t, "textStyle": {"fontFamily": FONT, "fontSize": "10pt", "color": INK}}]} for t in notes]
    v = {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]},
         "visualContainerObjects": vco(), "drillFilterOtherVisuals": True}
    page.add("notes", v, 12, 12, 456, h - 24, role="caption", size=10, text=" ".join(notes))
    return page


def footnote(ctx, R, page, y, w_total, s=1.0, fs=1.0, notes_page_obj=None):
    ks = list(ctx.info.values())
    bits = []
    if any(k["assumed"] for k in ks):
        bits.append("◆ = assumed target")
    if any(k["industry"] for k in ks):
        bits.append(f"⬢ {ctx.badge} = industry KPI")
    if any(not k["status"] and not k["target"] for k in ks):
        bits.append("grey top edge = no status")
    text = "   |   ".join(bits) or "Status = favourable variance vs target"
    font, size, col = role("footnote", fs)
    avail = w_total - 120 * s
    size = F.fit_size(text, avail, size, size - 1, False) or size - 1
    page.label("footnote", 24 * s, y, avail, 16 * s, text, size, col, font=font, role="footnote")
    if notes_page_obj:
        font, sz, col = role("link", fs)
        page.notes_card("notes", w_total - 24 * s - 92 * s, y - 3, 92 * s, 22 * s, ctx.X.notes, notes_page_obj.name, sz)


W_, H_ = 1280, 720
NAV_Y, NAV_H, NAV_RESERVE = 676, 36, 52     # bottom navigator band; pages that carry a navigator keep it free
TH, GAPX, GAPY = 134, 12, 6                 # scorecard tile minimum height and gaps
TOP = 84                                     # first content row under the header band


def pill_w(ps):
    """Pill wide enough for 'Off track' at the RENDERED size: text + the card's inner inset + margin (the service clipped it at 76 px at 10 pt)."""
    return max(76, int(F.text_w("Off track", ps, True)) + CARD_INSET + 10)


class Titles:
    """Result of fit_titles: one size for the page, the text shown per KPI name, and the number of lines (2 when a tile title wraps)."""
    def __init__(self, size, shown, lines):
        self.size, self.shown, self.lines = size, shown, lines


def fit_titles(ctx, ks, width, start, minimum, label, ind=0, stat=0, wrap=False, quiet=False):
    """One title size per page: the largest at which every KPI title fits beside what shares its line (ind px for the industry badge,
    stat px for a status pill on the title line). A kpis[].shortName is used as written. A name that does not fit on one line at the minimum
    size wraps to two lines when wrap=True (scorecard tiles have the room); otherwise, or when two lines are not enough, it is abbreviated
    (catalogue.short_title) and the page says so in the warnings."""
    size, shown, lines = start, {}, 1
    for k in ks:
        w = width - (ind if k["industry"] else 0) - (stat if (k["status"] or k["target"]) else 0)       # a target without a status measure still gets a generated status pill
        raw = k["raw"]
        txt = raw.get("shortName") or k["name"]
        f = F.fit_size(txt, w, start, minimum, True)
        if f is None and wrap:
            # the title box keeps the pill's width free on EVERY line (right padding), so two lines hold WRAP_FACTOR x w; a shortName may wrap too
            f2 = F.fit_size(txt, WRAP_FACTOR * w, start, minimum, True)
            if f2 is not None:
                lines, f = 2, f2
        if f is None:
            txt, how = C.short_title(raw, lambda t: F.fit_size(t, w, start, minimum, True) is not None)
            f = F.fit_size(txt, w, start, minimum, True)
            if not quiet:
                ctx.warn(f"{label}: '{k['name']}' does not fit {round(w)}px at {minimum}pt; shown as '{txt}' ({how}); set kpis[].shortName to choose the text")
            if f is None:
                f = minimum
        shown[k["name"]] = txt
        size = min(size, f)
    return Titles(size, shown, lines)


WRAP_FACTOR = 1.8   # a two-line title fits when its one-line width is at most 1.8 x the box (check_report uses the same rule)


def badge_w(ctx):
    return max(86, int(F.text_w(f"⬢ {ctx.badge}", 8, True)) + 14)      # the live badge is 86 px wide


def tile_fill(k):
    return ("#8CC3F2", 50) if k["industry"] else ("#FFFFFF", 70)


# ---------------------------------------------------------------------------------------------------------------
# Scorecard (1280x720): one flat grid of fixed-width glass tiles, 5 columns, wraps to the next row; tiles fill the page height evenly
# ---------------------------------------------------------------------------------------------------------------
MONTH_W = 1.8         # width of a month chart relative to the other charts in a one-row page
ONE_PAGE_MAX = 15      # up to 15 headline KPIs go on ONE scorecard page: 5 columns x 3 rows
HEAD, TH_MIN, SPARK_MIN = 30, 150, 45   # stage heading band, smallest tile height (leaves a 45 px sparkline), smallest sparkline
SC_TEXT_INSET = 16                       # scorecard tile title box: 10 px left padding + 6 px right padding (a tile with a status pill adds the pill width: pill_w + 8)
WRAP_DY = 18                             # extra tile height when a title wraps to two lines (the content under the title moves down by this)


def scorecard_names(ctx):
    """{stage: [kpi names]} of the tiles on the scorecard: headline KPIs (all when none is marked), without contribution KPIs."""
    return {st: [n for n in ks if ctx.info[n]["kind"] != "contribution"] for st, ks in C.stage_kpis(ctx.cat, headline_only=True).items()}


def natural_cols(ctx):
    cols = ctx.cfg.get("tileColumns")
    if not cols:                                    # as many columns as the largest stage has KPIs (like the live scorecard), 3..6
        cols = max(3, min(6, max((len(v) for v in scorecard_names(ctx).values()), default=5)))
    return int(cols)


def tile_geometry(ctx):
    cols = getattr(ctx, "sc_cols", None) or natural_cols(ctx)      # ctx.sc_cols is set by layout_scorecard (5 in the compact one-page grid)
    tw = int((1232 - (cols - 1) * GAPX) / cols)
    return cols, tw, TH


def scorecard_wrap_dy(ctx, cols):
    """WRAP_DY when at least one headline tile title needs two lines at the tile width of `cols` columns, else 0. Known before the pages are
    laid out, so the row height (TH_MIN + WRAP_DY) and the pagination already count for the second title line."""
    tw = int((1232 - (cols - 1) * GAPX) / cols)
    ks = [ctx.info[n] for ns in scorecard_names(ctx).values() for n in ns]
    ps = role("status pill")[1]
    return WRAP_DY if fit_titles(ctx, ks, tw - SC_TEXT_INSET, 11, 10.5, "probe", stat=pill_w(ps) + 8, wrap=True, quiet=True).lines == 2 else 0


def stage_pages(ctx, cols, nav=False):
    """The stage-grouped layout: a heading per stage, a stage with more KPIs than columns continues on the next row; paginated by height."""
    rows = []
    for stage, names in scorecard_names(ctx).items():
        for i in range(0, len(names), cols):
            rows.append((stage if i == 0 else None, names[i:i + cols]))
    limit = 696 - (NAV_RESERVE if nav else 0)
    wrap_dy = scorecard_wrap_dy(ctx, cols)
    pages, cur, used = [], [], 0
    for r in rows:
        need = TH_MIN + wrap_dy + GAPY + (HEAD if r[0] else 0)
        if cur and used + need > limit - TOP + GAPY:
            pages.append(cur); cur, used = [], 0
        cur.append(r); used += need
    if cur:
        pages.append(cur)
    return pages or [[]]


def layout_scorecard(ctx, nav=False):
    """Pages of rows: page = [(stage or None, [kpi names])]. A stage starts a new row group with its heading (like the live scorecard); a stage
    with more KPIs than columns continues on the next row. KPIs that are 100% at total (contribution) get no tile.
    When that layout needs more than one page but there are at most ONE_PAGE_MAX (15) KPIs, the tiles go into one flat grid of 5 columns x up to
    3 rows on ONE page (in stage order, without stage headings: the headings are what made it overflow). Above 15 KPIs: a second page."""
    cols = natural_cols(ctx)
    pages = stage_pages(ctx, cols, nav)
    names = [n for ns in scorecard_names(ctx).values() for n in ns]
    if len(pages) > 1 and len(names) <= ONE_PAGE_MAX and not ctx.cfg.get("tileColumns"):
        ctx.sc_cols = 5
        return [[(None, names[i:i + 5]) for i in range(0, len(names), 5)]]
    ctx.sc_cols = cols
    return pages


def sc_tile(ctx, R, page, k, x, y, tw, th, sizes):
    n, X = k["name"], ctx.X
    dy = WRAP_DY if sizes["lines"] == 2 else 0             # a wrapped title takes a second line: every tile on the page shifts its content down
    ext = X.build(k)
    fill, tr = tile_fill(k)
    bw = badge_w(ctx) if k["industry"] else 0
    ps = role("status pill")[1]
    page.tile(f"t:{n}", x, y, tw, th, sizes["shown"][n], sizes["title"], fill=fill, fill_transp=tr,
              pad=(8, 4, 10, (pill_w(ps) + 14) if "status" in ext else 6), kpi=n, lines=sizes["lines"])      # the pill's width stays free on every title line
    page.edge(f"e:{n}", x + 12, y, tw - 24, ext["edge"])
    if "status" in ext:                                   # pill on the title line, top right (as in the live scorecard)
        page.pill(f"p:{n}", x + tw - 8 - pill_w(ps), y + 7, pill_w(ps), 22, ext["status"], ext["pill_color"], ps)
    ix, iw = x + 10, tw - 20                              # one left edge for title, value, vs line, target
    if k["value"]:
        page.value(f"v:{n}", ix, y + 28 + dy, iw, 36, ext["value"], sizes["value"], NAVY, F.worst_case_text(k))
    else:
        page.label(f"nv:{n}", ix, y + 32 + dy, iw, 22, "value measure missing", 10, MUTED, role="caption")
    cy = y + 66 + dy
    if "label" in ext:                                    # no PY measure -> no vs PY line; the space goes to the sparkline
        page.delta(f"d:{n}", ix, cy, iw, 20, ext["label"], ext["delta_color"], role("delta")[1], "▼ −99.9 pp vs PY")
        cy += 22
    if "target" in ext:
        page.note(f"tg:{n}", ix, cy, iw, 18, ext["target"], 10, MUTED, "Target ◆ €9,999.9M")
        cy += 20
    badge_band = 26 + 8 if bw else 0                       # the badge (26 px) sits bottom right; the sparkline stops above it, never under it
    room = th - (cy - y) - 6 - badge_band
    if k["trend"] and k["kind"] != "share" and room >= SPARK_MIN:      # below 45 px the service draws a placeholder icon: skip it instead
        page.spark(f"s:{n}", x + 6, cy, tw - 12, room, k["trend"], ctx.cal["table"], ctx.cal["month"])
    if bw:                                                # industry badge: bottom right of the tile (never on the title line: titles need that width)
        bf, bs, bcol = role("industry badge")
        page.badge(f"b:{n}", x + tw - 8 - bw, y + th - 26 - 8, bw, 26, f"⬢ {ctx.badge}", bs, bcol)


def scorecard_pages(ctx, R, notes_obj=None, title=None, key="scorecard", nav=False, group_nav=False):
    out = []
    plan = layout_scorecard(ctx, nav)                       # sets ctx.sc_cols (5 in the compact one-page grid): geometry comes after it
    cols, tw, th = tile_geometry(ctx)
    for pi, rows in enumerate(plan, 1):
        name = f"{title or ctx.cat['process'] + ' Scorecard'}" + (f" {pi}" if len(plan) > 1 else "")
        page = R.page(f"{key}{pi}", name, w=W_, h=H_)
        page.nav_label, page.nav_kind = ("Scorecard" if (len(plan) == 1 or group_nav) else f"Scorecard {pi}"), "scorecard"
        ly = bool(ctx.cal.get("latestYear"))          # scorecard: latest year with data via a page filter (no Year slicer here); detail pages keep the slicer
        if ly:
            page.latest_year_filter()
        header(ctx, R, page, name, year=not ly)
        inner = tw - SC_TEXT_INSET
        ks = [ctx.info[n] for _, names in rows for n in names]
        ps = role("status pill")[1]
        tt = fit_titles(ctx, ks, inner, 11, 10.5, f"{name} tile title", stat=pill_w(ps) + 8, wrap=True)
        sizes = {"title": tt.size, "shown": tt.shown, "lines": tt.lines,
                 "value": common_size(ctx, [F.worst_case_text(k) for k in ks], tw - 20, 22, 16, True, f"{name} card value")}
        limit = 696 - (NAV_RESERVE if nav else 0)
        heads = sum(1 for st, _ in rows if st)
        thp = int((limit - TOP - heads * HEAD - (len(rows) - 1) * GAPY) / max(1, len(rows)))     # tiles share the whole height evenly
        y = TOP
        hf, hs, hcol = role("section heading")
        for st, names in rows:
            if st:
                page.label(f"sh:{st}:{y}", 24, y, 600, HEAD - 1, st, hs, hcol, font=hf, role="section heading")
                y += HEAD
            for i, n in enumerate(names):
                sc_tile(ctx, R, page, ctx.info[n], 24 + i * (tw + GAPX), y, tw, thp, sizes)
            y += thp + GAPY
        footnote(ctx, R, page, 700 - (NAV_RESERVE if nav else 0), 1280, notes_page_obj=notes_obj)
        out.append(page)
    return out


# ---------------------------------------------------------------------------------------------------------------
# Performance / detail pages (any canvas)
# ---------------------------------------------------------------------------------------------------------------
def is_cal(ctx, dim, attr):
    return dim == ctx.cal["table"] or dim == "Calendar" or (attr in C.CALENDAR_ATTRS and dim in ("Calendar", "Date"))


def page_topic(q, ctx):
    return q["kpis"][0] if q.get("kpis") else q["text"][:28]


def chart_plan(ctx, kp, dims):
    """Visual choice by KPI type (rule enforced by checks/check_report.py):
    - share / concentration KPIs ('Top 10 Share %') have no line chart: a share is flat 100% in a month when the ranking is inside the month.
      They show as a card; the breakdown is drawn for the value KPIs (top-N bar).
    - contribution KPIs (100% at total) are shown only as a breakdown bar, never as a total.
    - value and rate KPIs get a top-N bar per non-calendar cut-by and a month line per calendar cut-by.
    Returns [(kind, kpi info, category table, category column, label)], at most 4."""
    cal = ctx.cal
    plan, seen = [], set()
    month_col = cal.get("monthLabel") or cal["month"]
    quarter_col = cal.get("quarterLabel") or "Quarter"
    if not cal.get("monthLabel"):
        ctx.warn("calendar.monthLabel is not set: month axes would be numeric (1..12). Set reportStyle.calendar.monthLabel to a text column sorted by the month number")
    if not cal.get("quarterLabel"):
        ctx.warn("calendar.quarterLabel is not set: quarter axes would be numeric (1..4). Set reportStyle.calendar.quarterLabel to a text column sorted by the quarter number")

    def add(kind, k, tbl, col, label):
        key = (kind, k["name"], tbl, col)
        if key not in seen:
            seen.add(key); plan.append((kind, k, tbl, col, label))

    vals = [k for k in kp if k["value"] and k["kind"] != "share"]
    j = 0
    for dim, attr in dims:
        if is_cal(ctx, dim, attr):
            pool = [k for k in vals if k["kind"] != "contribution"]
            if pool:
                col = month_col if attr == "Month" else (quarter_col if attr == "Quarter" else (attr if attr in C.CALENDAR_ATTRS else month_col))
                add("line", pool[j % len(pool)], cal["table"], col, attr)
        elif vals:
            tbl, col = C.bind_dimension(ctx.cat, dim, attr)
            add("bar", vals[j % len(vals)], tbl, col, attr)
        else:
            ctx.warn(f"question cut-by {dim}.{attr}: only share/concentration KPIs on the page, so no breakdown is drawn (a share is not broken down by its own dimension)")
        j += 1
    return plan[:4]


def chart_title(k, label, width=None):
    """Every chart is titled '<KPI> by <dimension>' (the title wraps to a second line when it is longer than the chart is wide)."""
    return f"{k['name']} by {label}"


def title_lines(t, width):
    return 1 if F.text_w(t, 12, True) <= width - 28 else 2


def detail_pages(ctx, R, W=1280, H=720, fs=1.0, nav_reserve=NAV_RESERVE, decorate=None, notes_obj=None):
    s = W / 1280.0
    out = []
    X = ctx.X
    used = set()
    for stage in ctx.cat["stages"]:
        for q in stage["questions"]:
            disp = f"{stage['name']} - {page_topic(q, ctx)}"
            if disp in used:
                disp = f"{disp} ({q['id']})"
            used.add(disp)
            key = f"detail:{stage['name']}:{q['id']}"
            page = R.page(key, disp, w=W, h=H)
            page.stage = stage["name"]
            page.nav_label, page.nav_kind = stage_label(stage), "detail"
            dims = [(c["dimension"], c["attribute"]) for c in q.get("cutBy", [])]
            non_cal = [d for d in dims if not is_cal(ctx, *d)]
            seen, sl = set(), []
            for d in non_cal:
                if d not in seen and len(sl) < 2:
                    seen.add(d); sl.append(d)
            header(ctx, R, page, disp, slicers=sl, s=s, fs=fs, fallback=str(page_topic(q, ctx)))
            kp = [ctx.info[k] for k in q.get("kpis", []) if k in ctx.info][:6]
            cards = [k for k in kp if k["kind"] != "contribution"]           # contribution KPIs: no total card
            m, g = 24 * s, 12 * s
            ch, ky = 80 * s, TOP * s
            cols_k = max(4, min(6, len(cards)))
            while cols_k > 4 and any(F.fit_size(k["name"], (W - 2 * m - (cols_k - 1) * g) / cols_k - 20 * s, 12 * fs, 10.5 * fs, True) is None for k in cards):
                cols_k -= 1
            cw = (W - 2 * m - (cols_k - 1) * g) / cols_k
            tt = fit_titles(ctx, cards, cw - 20 * s, 12 * fs, 10.5 * fs, f"{disp} tile title", stat=pill_w(role("status pill", fs)[1]) + 8)
            tsize = tt.size
            vsize = common_size(ctx, [F.worst_case_text(k) for k in cards], cw - 20 * s, 19.5 * fs, 16 * fs, True, f"{disp} card value")
            for i, k in enumerate(cards):
                x, ext = m + i * (cw + g), X.build(k)
                fill, tr = tile_fill(k)
                pws = pill_w(role("status pill", fs)[1]) if "status" in ext else 0
                if pws and F.text_w(tt.shown[k["name"]], tsize, True) > cw - 6 - 10 - (pws + 14):
                    pws, low_pill = 0, True                    # a narrow tile: the pill goes bottom right (below the value), the title keeps its full width
                else:
                    low_pill = False
                page.tile(f"kt{i}", x, ky, cw, ch, tt.shown[k["name"]], tsize, fill=fill, fill_transp=tr, pad=(6, 2, 10, (pws + 14) if pws else 6), role="card/tile title", kpi=k["name"])
                page.edge(f"ke{i}", x + 12, ky, cw - 24, ext["edge"])
                if k["value"]:
                    page.value(f"kv{i}", x + 10, ky + 24, cw - 20, 32, ext["value"], vsize, NAVY, F.worst_case_text(k), role="detail card value")
                if "status" in ext:
                    ps = role("status pill", fs)[1]
                    if low_pill:
                        page.pill(f"kp{i}", x + cw - 8 - pill_w(ps), ky + ch - 22, pill_w(ps), 20, ext["status"], ext["pill_color"], ps)
                    else:
                        page.pill(f"kp{i}", x + cw - 8 - pill_w(ps), ky + 5, pill_w(ps), 22, ext["status"], ext["pill_color"], ps)     # same place as on the scorecard: title row, top right
            cy0 = ky + ch + 12 * s
            bottom = H - nav_reserve - 40 * s
            plan = chart_plan(ctx, kp, dims)
            tbl_kpis = [k for k in kp if k["value"] and k["kind"] != "share"][:4]
            tbl_h = 216 * s
            have_table = bool(non_cal) and bool(tbl_kpis)
            ch_bottom = bottom - (tbl_h + 12 * s if have_table else 0)
            ncharts = len(plan)                                            # all charts are drawn (up to 4); with a table they share one row
            rows_n = 1 if (ncharts <= 2 or have_table) else 2
            cols_n = 1 if ncharts == 1 else (ncharts if have_table else 2)
            cell_w = (W - 2 * m - (cols_n - 1) * g) / max(1, cols_n)
            cell_h = (ch_bottom - cy0 - (rows_n - 1) * g) / max(1, rows_n)
            cal_ = ctx.cal
            month_cols = {c for c in (cal_.get("monthLabel"), cal_.get("month")) if c}
            wts = [MONTH_W if (kk == "line" and cc in month_cols and tt == cal_["table"]) else 1.0 for kk, _, tt, cc, _ in plan]
            row_cells = None
            if rows_n == 1 and ncharts > 1 and any(w_ != 1.0 for w_ in wts):          # one row of charts: a month chart gets a wider cell (twelve labels need ~410 px)
                tot = (W - 2 * m - (ncharts - 1) * g)
                ws_ = [tot * w_ / sum(wts) for w_ in wts]
                xs_ = [m + sum(ws_[:j]) + j * g for j in range(ncharts)]
                row_cells = list(zip(xs_, ws_))
            for i, (kind_, k, tbl, col, label) in enumerate(plan):
                x, y = m + (i % cols_n) * (cell_w + g), cy0 + (i // cols_n) * (cell_h + g)
                cell_w_i = cell_w
                if row_cells:
                    x, cell_w_i = row_cells[i]
                disp_u, prec, fmt = EXT.label_formats(k)
                if kind_ == "bar":
                    ttl = chart_title(k, label)
                    top = max(3, min(8, int((cell_h - 80 - 20 * (title_lines(ttl, cell_w_i) - 1)) // 30)))          # as many bars as fit without a scrollbar (title + axis ~80 px, +20 for a second title line)
                    page.bar(f"c{i}", x, y, cell_w_i, cell_h, tbl, col, k["value"], ttl, disp_u, prec, fmt, top)
                else:
                    page.line(f"c{i}", x, y, cell_w_i, cell_h, tbl, col, k["value"], chart_title(k, label), fmt)
            if have_table:
                dim, attr = non_cal[0]
                tcols = [("col", *C.bind_dimension(ctx.cat, dim, attr), attr)]
                for k in tbl_kpis:
                    f_, du, pr, suf = EXT.table_formats(k)
                    tcols.append(("m", k["value"], k["name"] + suf, f_, du, pr))
                page.table("tbl", m, bottom - tbl_h, W - 2 * m, tbl_h, f"{attr} detail", tcols)
            if len(page.visuals) < 8:
                ctx.warn(f"page '{disp}' has {len(page.visuals)} visuals (the configured analyticsDepth asks for 8+ on average): the catalogue question has too few KPIs/cut-bys")
            footnote(ctx, R, page, H - nav_reserve - 22 * s, W, s=s, fs=fs, notes_page_obj=notes_obj)
            if decorate:
                decorate(page, stage["name"])
            out.append(page)
    return out


# ---------------------------------------------------------------------------------------------------------------
# Hybrid (1280x720 overview + detail pages) and the bottom navigator (every page)
# ---------------------------------------------------------------------------------------------------------------
def stage_first_page_key(ctx, stage):
    st = next(s for s in ctx.cat["stages"] if s["name"] == stage)
    return f"detail:{stage}:{st['questions'][0]['id']}"


BACK_W = 190


NAV_PAD = 48     # a navigator button spends 48 px of its width on the icon and the padding: the label gets the rest


def stage_label(st):
    """Navigator label of a stage: stages[].shortName when the catalogue has one, else the stage name."""
    return st.get("shortName") or st["name"]


def nav_labels(ctx, kind, n_scorecard=1):
    """Button labels of the bottom navigator: stages only (one button per stage), plus Overview (hybrid) or Scorecard (combined).
    Never one button per detail page. A scorecard-only report has no stages: one button per scorecard page."""
    stages = [stage_label(st) for st in ctx.cat["stages"] if st["questions"]]
    if kind == "hybrid":
        return ["Overview"] + stages
    if kind == "combined":
        return ["Scorecard"] + stages
    if kind == "scorecard":
        return ["Scorecard"] if n_scorecard == 1 else [f"Scorecard {i}" for i in range(1, n_scorecard + 1)]
    return stages


def nav_widths(labels, size, avail):
    """Button widths of one page: each button is as wide as its label needs (text + NAV_PAD, at least 100, at most 240); the space that is left is
    shared equally (a button never gets wider than 240). None when the labels do not fit the row at this size."""
    need = [max(100, math.ceil(F.text_w(lb, size, True)) + NAV_PAD) for lb in labels]
    gaps = (len(labels) - 1) * 8
    if sum(need) + gaps > avail:
        return None
    extra = (avail - gaps - sum(need)) / max(1, len(labels))
    return [min(240, int(n + extra)) for n in need]


def nav_size(ctx, kind, n_scorecard=1):
    """ONE navigator font size for the whole report (typography: one size per role): the largest size (12 down to 10.5) at which every label gets a
    button wide enough on the narrowest row (the row that also holds the back button), and the back button and the overview's
    'Open <stage>' buttons fit. If the labels do not fit even at 10.5, the size stays 10.5 and the check reports the clipping (set stages[].shortName)."""
    labels = nav_labels(ctx, kind, n_scorecard)
    has_back = kind in ("hybrid", "combined")
    avail = 1232 - ((BACK_W + 8) if has_back else 0)
    size = 12
    while size > 10.5 and nav_widths(labels, size, avail) is None:
        size = round(size - 0.5, 2)
    if nav_widths(labels, size, avail) is None:
        ctx.warn("navigator: the stage labels do not fit one row at 10.5pt; set stages[].shortName: " + ", ".join(labels))
    if has_back:
        size = min(size, common_size(ctx, ["‹ Back to overview" if kind == "hybrid" else "‹ Back to scorecard"], BACK_W - 28, 12, 10.5, True, "back button"))
    if kind == "hybrid":
        stages = [st["name"] for st in ctx.cat["stages"] if st["questions"]]
        pw = (W_ - 48 - (len(stages) - 1) * 12) / max(1, len(stages))
        size = min(size, common_size(ctx, [f"Open {st} ›" for st in stages], pw - 28, 12, 10.5, True, "open buttons"))
    return size


def add_navigation(ctx, R, kind):
    """Bottom navigator at y=676 on every visible page; a 'Back' button on detail pages of hybrid / combined. Runs after all pages exist.
    One button per stage (+ Overview / Scorecard), one font size everywhere, each button as wide as its label needs."""
    vis = [p for p in R.pages if not p.tooltip]
    entries, back = [], None
    if kind == "hybrid":
        entries.append(("Overview", "overview")); back = ("‹ Back to overview", "overview")
    elif kind == "combined":
        first = next(p for p in vis if getattr(p, "nav_kind", "") == "scorecard")
        entries.append(("Scorecard", first.key)); back = ("‹ Back to scorecard", first.key)
    elif kind == "scorecard":
        entries = [(p.nav_label, p.key) for p in vis]
    if kind != "scorecard":
        entries += [(stage_label(st), stage_first_page_key(ctx, st["name"])) for st in ctx.cat["stages"] if st["questions"]]
    if len(vis) < 2:
        return
    size = ctx.nav_size
    for p in vis:
        has_back = bool(back) and getattr(p, "nav_kind", "") == "detail"
        avail = 1232 - ((BACK_W + 8) if has_back else 0)
        ws = nav_widths([lb for lb, _ in entries], size, avail)
        if ws is None:                                       # does not fit even at the smallest size: equal widths; the label-fit check reports it
            ws = [int((avail - (len(entries) - 1) * 8) / len(entries))] * len(entries)
        x = 24
        for (label, key), bw in zip(entries, ws):
            active = label == getattr(p, "nav_label", None)
            p.nav_button(f"nav:{label}", x, NAV_Y, bw, NAV_H, label, hid("page:" + key), icon_for(label, active), size, active)
            x += bw + 8
        if has_back:
            p.back_button("back", 1280 - 24 - BACK_W, NAV_Y, BACK_W, NAV_H, back[0], hid("page:" + back[1]), size=size)


def hybrid_pages(ctx, R, notes_obj=None):
    X = ctx.X
    ov = R.page("overview", f"{ctx.cat['process']} Overview", w=W_, h=H_)
    ov.nav_label, ov.nav_kind = "Overview", "overview"
    if ctx.cal.get("latestYear"):
        ov.latest_year_filter()
    header(ctx, R, ov, f"{ctx.cat['process']} Overview", year=not ctx.cal.get("latestYear"))
    ov.bg_color = "#F3F6FB"
    kp_stage = C.stage_kpis(ctx.cat, headline_only=True)
    stages = [(st["name"], [n for n in kp_stage[st["name"]] if ctx.info[n]["kind"] != "contribution"]) for st in ctx.cat["stages"] if st["questions"]]
    n = len(stages)
    gap, margin, top, bottom = 12, 24, TOP, 590
    pw = (W_ - 2 * margin - (n - 1) * gap) / n
    avail = bottom - top
    head = 36
    most_all = max(1, max(len(ks) for _, ks in stages))
    cap = max(most_all, 1)                                   # every KPI is shown: the tile height shrinks to fit (never dropped silently)
    most = most_all
    th = min(104, (avail - head - 8 - (most - 1) * GAPY) / most)      # one tile height on every panel; tiles stay inside the panel
    if th < 60:
        ctx.warn(f"overview: {most} KPIs in one stage leave tiles of {round(th)} px: too small to read; consider fewer KPIs per stage")
    compact = th < 92                                        # compact tile: value on the left, vs PY on the right of the same row
    ps = role("status pill")[1]
    dsz = role("delta")[1]
    dw = int(F.text_w("▼ −99.9 pp vs PY", dsz, True)) + 10
    bw0 = badge_w(ctx)
    shown_all = [ctx.info[k] for _, ks in stages for k in ks]
    iw = pw - 20
    tt = fit_titles(ctx, shown_all, iw - 20, 12, 10.5, "overview tile title", ind=(bw0 + 6) if compact else 0, stat=pill_w(ps) + 8)
    tsize = tt.size
    vw = iw - 20 - (dw + 10 if compact else 0)
    vsize = common_size(ctx, [F.worst_case_text(k) for k in shown_all], vw, 22, 16, True, "overview card value")
    for si, (stage, names) in enumerate(stages):
        px = margin + si * (pw + gap)
        ov.panel(f"panel{si}", px, top, pw, avail)
        f, sz, col = role("section heading")
        ov.label(f"ph{si}", px + 14, top + 6, pw - 28, 24, stage, sz, col, font=f, role="section heading")
        for ki, kn in enumerate(names):
            k = ctx.info[kn]
            ext = X.build(k)
            x, y = px + 10, top + head + ki * (th + GAPY)
            fill, tr = tile_fill(k)
            bw_ = bw0 if k["industry"] else 0
            pad_r = (pill_w(ps) + 14) if "status" in ext else 6
            ov.tile(f"tt{si}_{ki}", x, y, iw, th, tt.shown[kn], tsize, fill=fill, fill_transp=tr, pad=(6 if compact else 8, 4, 10, pad_r), role="card/tile title", kpi=kn)
            ov.edge(f"te{si}_{ki}", x + 12, y, iw - 24, ext["edge"])
            ty = y + (5 if compact else 7)
            if "status" in ext:
                ov.pill(f"tp{si}_{ki}", x + iw - 8 - pill_w(ps), ty, pill_w(ps), 22, ext["status"], ext["pill_color"], ps)
            if k["value"]:
                ov.value(f"tv{si}_{ki}", x + 10, y + (28 if compact else 28), vw, 36 if compact else 34, ext["value"], vsize, NAVY, F.worst_case_text(k))
            if compact:
                if "label" in ext:
                    ov.delta(f"td{si}_{ki}", x + iw - 10 - dw, y + 31, dw, 22, ext["label"], ext["delta_color"], dsz, "▼ −99.9 pp vs PY")
                if bw_:
                    bx = x + iw - 8 - (pill_w(ps) + 6 if "status" in ext else 2) - bw_
                    bf, bs, bcol = role("industry badge")
                    ov.badge(f"tg{si}_{ki}", bx, y + 2, bw_, 26, f"⬢ {ctx.badge}", bs, bcol)
            else:
                dy = y + th - 26
                if "label" in ext:                            # no PY measure -> no vs PY line
                    ov.delta(f"td{si}_{ki}", x + 10, dy, iw - 20 - bw_ - 4, 20, ext["label"], ext["delta_color"], dsz, "▼ −99.9 pp vs PY")
                if bw_:
                    bf, bs, bcol = role("industry badge")
                    ov.badge(f"tg{si}_{ki}", x + iw - 8 - bw_, y + th - 26 - 6, bw_, 26, f"⬢ {ctx.badge}", bs, bcol)
        ov.open_button(f"open{si}", px, bottom + 6, pw, 36, f"Open {stage} ›", hid("page:" + stage_first_page_key(ctx, stage)), f"Go to {stage}", size=ctx.nav_size)
    footnote(ctx, R, ov, NAV_Y - 26, 1280, notes_page_obj=notes_obj)
    detail_pages(ctx, R, notes_obj=notes_obj)


# ---------------------------------------------------------------------------------------------------------------
def build(kind, cat, out_dir, model_measures=None, addons=None, cfg=None, repo=None, name=None):
    cfg = cfg or CFG.report_cfg()
    repo = repo or CFG.REPO
    tmp = Path(tempfile.mkdtemp(prefix="devgen_"))
    ctx = Ctx(cat, cfg, model_measures, addons, repo, tmp)
    proc = cat["process"]
    default_names = {"scorecard": f"{proc} Scorecard", "performance": f"{proc} Performance", "hybrid": f"{proc} Hybrid",
                     "combined": f"{proc} Scorecard x Performance"}
    rname = name or cfg.get("reportName") or default_names[kind]
    R = Report(rname, cfg, repo, ctx.assets(), measures_table=ctx.M)
    ctx.X = EXT.Measures(R, ctx)
    sc_nav = kind == "combined" or (kind == "scorecard" and len(layout_scorecard(ctx, False)) > 1)
    ctx.nav_size = nav_size(ctx, kind, len(layout_scorecard(ctx, sc_nav)) if kind in ("scorecard", "combined") else 1)
    notes_obj = notes_page(ctx, R)
    if kind == "hybrid":
        hybrid_pages(ctx, R, notes_obj)
    else:
        if kind in ("scorecard", "combined"):
            nav = kind == "combined" or len(layout_scorecard(ctx, False)) > 1
            scorecard_pages(ctx, R, notes_obj, nav=nav, group_nav=(kind == "combined"))
        if kind in ("performance", "combined"):
            detail_pages(ctx, R, notes_obj=notes_obj)
    add_navigation(ctx, R, kind)
    path = R.write(out_dir)
    meta = Path(str(path) + ".meta")
    (meta / "settings.json").write_text(json.dumps({"calendarTable": ctx.cal["table"], "measuresTable": ctx.M}, indent=1), encoding="utf-8")
    (meta / "headline.json").write_text(json.dumps({"marked": sorted(C.headline_names(cat) or []), "allKpis": len(cat["kpis"]), "onScorecardOrOverview": sum(len(v) for v in C.stage_kpis(cat, headline_only=True).values())}, indent=1, ensure_ascii=False), encoding="utf-8")
    (meta / "warnings.json").write_text(json.dumps(ctx.warnings, indent=1, ensure_ascii=False), encoding="utf-8")
    (meta / "resolved_kpis.json").write_text(json.dumps({k: {x: v for x, v in i.items() if x != "raw"} for k, i in ctx.info.items()}, indent=1, ensure_ascii=False), encoding="utf-8")
    return path, ctx
