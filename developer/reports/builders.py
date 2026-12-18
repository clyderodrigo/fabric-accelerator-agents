"""Scorecard, performance and hybrid report builders. Input: his catalogue.json + model measure names.
Output: PBIR folders his create-item step can deploy (+ <folder>.meta/ with roles and warnings, not uploaded)."""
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


def header(ctx, R, page, title, slicers=(), s=1.0, fs=1.0, year=True):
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
    size = F.fit_size(title, avail, 20 * fs, 14 * fs, True) or 14 * fs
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


def fit_titles(ctx, ks, width, start, minimum, label, ind=0, stat=0):
    """One title size per page: the largest at which every KPI name fits beside what shares its line (ind px for the industry badge,
    stat px for a status pill on the title line)."""
    size = start
    for k in ks:
        w = width - (ind if k["industry"] else 0) - (stat if k["status"] else 0)
        f = F.fit_size(k["name"], w, start, minimum, True)
        if f is None:
            ctx.warn(f"{label}: '{k['name']}' does not fit {round(w)}px even at {minimum}pt; shown at {minimum}pt (may clip)")
            f = minimum
        size = min(size, f)
    return size


def badge_w(ctx):
    return max(86, int(F.text_w(f"⬢ {ctx.badge}", 8, True)) + 14)      # the live badge is 86 px wide


def tile_fill(k):
    return ("#8CC3F2", 50) if k["industry"] else ("#FFFFFF", 70)


# ---------------------------------------------------------------------------------------------------------------
# Scorecard (1280x720): one flat grid of fixed-width glass tiles, 5 columns, wraps to the next row; tiles fill the page height evenly
# ---------------------------------------------------------------------------------------------------------------
def tile_geometry(ctx):
    cols = ctx.cfg.get("tileColumns")
    if not cols:                                    # as many columns as the largest stage has KPIs (like the live scorecard), 3..6
        big = max((len([n for n in ks if ctx.info[n]["kind"] != "contribution"]) for ks in C.stage_kpis(ctx.cat).values()), default=5)
        cols = max(3, min(6, big))
    cols = int(cols)
    tw = int((1232 - (cols - 1) * GAPX) / cols)
    return cols, tw, TH


HEAD, TH_MIN, SPARK_MIN = 30, 150, 45   # stage heading band, smallest tile height (leaves a 45 px sparkline), smallest sparkline


def layout_scorecard(ctx, nav=False):
    """Pages of rows: page = [(stage or None, [kpi names])]. A stage starts a new row group with its heading (like the live scorecard); a stage
    with more KPIs than columns continues on the next row. KPIs that are 100% at total (contribution) get no tile."""
    cols, tw, th = tile_geometry(ctx)
    rows = []
    for stage, ks in C.stage_kpis(ctx.cat).items():
        names = [n for n in ks if ctx.info[n]["kind"] != "contribution"]
        for i in range(0, len(names), cols):
            rows.append((stage if i == 0 else None, names[i:i + cols]))
    limit = 696 - (NAV_RESERVE if nav else 0)
    pages, cur, used = [], [], 0
    for r in rows:
        need = TH_MIN + GAPY + (HEAD if r[0] else 0)
        if cur and used + need > limit - TOP + GAPY:
            pages.append(cur); cur, used = [], 0
        cur.append(r); used += need
    if cur:
        pages.append(cur)
    return pages or [[]]


def sc_tile(ctx, R, page, k, x, y, tw, th, sizes):
    n, X = k["name"], ctx.X
    ext = X.build(k)
    fill, tr = tile_fill(k)
    bw = badge_w(ctx) if k["industry"] else 0
    ps = role("status pill")[1]
    page.tile(f"t:{n}", x, y, tw, th, n, sizes["title"], fill=fill, fill_transp=tr, pad=(8, 4, 10, 6))
    page.edge(f"e:{n}", x + 12, y, tw - 24, ext["edge"])
    if "status" in ext:                                   # pill on the title line, top right (as in the live scorecard)
        page.pill(f"p:{n}", x + tw - 8 - pill_w(ps), y + 7, pill_w(ps), 22, ext["status"], ext["pill_color"], ps)
    ix, iw = x + 10, tw - 20                              # one left edge for title, value, vs line, target
    if k["value"]:
        page.value(f"v:{n}", ix, y + 28, iw, 36, ext["value"], sizes["value"], NAVY, F.worst_case_text(k))
    else:
        page.label(f"nv:{n}", ix, y + 32, iw, 22, "value measure missing", 10, MUTED, role="caption")
    cy = y + 66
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


def scorecard_pages(ctx, R, notes_obj=None, title=None, key="scorecard", nav=False):
    cols, tw, th = tile_geometry(ctx)
    out = []
    plan = layout_scorecard(ctx, nav)
    for pi, rows in enumerate(plan, 1):
        name = f"{title or ctx.cat['process'] + ' Scorecard'}" + (f" {pi}" if len(plan) > 1 else "")
        page = R.page(f"{key}{pi}", name, w=W_, h=H_)
        page.nav_label, page.nav_kind = ("Scorecard" if len(plan) == 1 else f"Scorecard {pi}"), "scorecard"
        header(ctx, R, page, name)
        inner = tw - 20
        ks = [ctx.info[n] for _, names in rows for n in names]
        ps = role("status pill")[1]
        sizes = {"title": fit_titles(ctx, ks, inner, 11, 10.5, f"{name} tile title", stat=pill_w(ps) + 8),
                 "value": common_size(ctx, [F.worst_case_text(k) for k in ks], inner, 22, 16, True, f"{name} card value")}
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
                col = month_col if attr == "Month" else (attr if attr in C.CALENDAR_ATTRS else month_col)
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
            page.nav_label, page.nav_kind = stage["name"], "detail"
            dims = [(c["dimension"], c["attribute"]) for c in q.get("cutBy", [])]
            non_cal = [d for d in dims if not is_cal(ctx, *d)]
            seen, sl = set(), []
            for d in non_cal:
                if d not in seen and len(sl) < 2:
                    seen.add(d); sl.append(d)
            header(ctx, R, page, disp, slicers=sl, s=s, fs=fs)
            kp = [ctx.info[k] for k in q.get("kpis", []) if k in ctx.info][:6]
            cards = [k for k in kp if k["kind"] != "contribution"]           # contribution KPIs: no total card
            m, g = 24 * s, 12 * s
            ch, ky = 80 * s, TOP * s
            cols_k = max(4, min(6, len(cards)))
            while cols_k > 4 and any(F.fit_size(k["name"], (W - 2 * m - (cols_k - 1) * g) / cols_k - 20 * s, 12 * fs, 10.5 * fs, True) is None for k in cards):
                cols_k -= 1
            cw = (W - 2 * m - (cols_k - 1) * g) / cols_k
            tsize = fit_titles(ctx, cards, cw - 20 * s, 12 * fs, 10.5 * fs, f"{disp} tile title", stat=pill_w(role("status pill", fs)[1]) + 8)
            vsize = common_size(ctx, [F.worst_case_text(k) for k in cards], cw - 20 * s, 19.5 * fs, 16 * fs, True, f"{disp} card value")
            for i, k in enumerate(cards):
                x, ext = m + i * (cw + g), X.build(k)
                fill, tr = tile_fill(k)
                pws = pill_w(role("status pill", fs)[1]) if "status" in ext else 0
                if pws and F.text_w(k["name"], tsize, True) > cw - 6 - 10 - (pws + 14):
                    pws, low_pill = 0, True                    # a narrow tile: the pill goes bottom right (below the value), the title keeps its full width
                else:
                    low_pill = False
                page.tile(f"kt{i}", x, ky, cw, ch, k["name"], tsize, fill=fill, fill_transp=tr, pad=(6, 2, 10, (pws + 14) if pws else 6), role="card/tile title")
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
            for i, (kind_, k, tbl, col, label) in enumerate(plan):
                x, y = m + (i % cols_n) * (cell_w + g), cy0 + (i // cols_n) * (cell_h + g)
                disp_u, prec, fmt = EXT.label_formats(k)
                if kind_ == "bar":
                    ttl = chart_title(k, label)
                    top = max(3, min(8, int((cell_h - 80 - 20 * (title_lines(ttl, cell_w) - 1)) // 30)))          # as many bars as fit without a scrollbar (title + axis ~80 px, +20 for a second title line)
                    page.bar(f"c{i}", x, y, cell_w, cell_h, tbl, col, k["value"], ttl, disp_u, prec, fmt, top)
                else:
                    page.line(f"c{i}", x, y, cell_w, cell_h, tbl, col, k["value"], chart_title(k, label), fmt)
            if have_table:
                dim, attr = non_cal[0]
                tcols = [("col", *C.bind_dimension(ctx.cat, dim, attr), attr)]
                for k in tbl_kpis:
                    f_, du, pr, suf = EXT.table_formats(k)
                    tcols.append(("m", k["value"], k["name"] + suf, f_, du, pr))
                page.table("tbl", m, bottom - tbl_h, W - 2 * m, tbl_h, f"{attr} detail", tcols)
            if len(page.visuals) < 8:
                ctx.warn(f"page '{disp}' has {len(page.visuals)} visuals (his analyticsDepth asks for 8+ on average): the catalogue question has too few KPIs/cut-bys")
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


def add_navigation(ctx, R, kind):
    """Bottom navigator at y=676 on every visible page; a 'Back' button on detail pages of hybrid / combined. Runs after all pages exist."""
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
        entries += [(st["name"], stage_first_page_key(ctx, st["name"])) for st in ctx.cat["stages"] if st["questions"]]
    if len(vis) < 2:
        return
    back_w = 190
    for p in vis:
        has_back = bool(back) and getattr(p, "nav_kind", "") == "detail"
        avail = 1232 - ((back_w + 8) if has_back else 0)
        bw = min(180, int((avail - (len(entries) - 1) * 8) / len(entries)))
        x = 24
        size = common_size(ctx, [lb for lb, _ in entries], bw - 48, 12, 10.5, True, f"navigator on '{p.display}'")
        for label, key in entries:
            active = label == getattr(p, "nav_label", None)
            p.nav_button(f"nav:{label}", x, NAV_Y, bw, NAV_H, label, hid("page:" + key), icon_for(label, active), size, active)
            x += bw + 8
        if has_back:
            p.back_button("back", 1280 - 24 - back_w, NAV_Y, back_w, NAV_H, back[0], hid("page:" + back[1]))


def hybrid_pages(ctx, R, notes_obj=None):
    X = ctx.X
    ov = R.page("overview", f"{ctx.cat['process']} Overview", w=W_, h=H_)
    ov.nav_label, ov.nav_kind = "Overview", "overview"
    header(ctx, R, ov, f"{ctx.cat['process']} Overview")
    ov.bg_color = "#F3F6FB"
    kp_stage = C.stage_kpis(ctx.cat)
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
    tsize = fit_titles(ctx, shown_all, iw - 20, 12, 10.5, "overview tile title", ind=(bw0 + 6) if compact else 0, stat=pill_w(ps) + 8)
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
            ov.tile(f"tt{si}_{ki}", x, y, iw, th, kn, tsize, fill=fill, fill_transp=tr, pad=(6 if compact else 8, 4, 10, pad_r), role="card/tile title")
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
        ov.open_button(f"open{si}", px, bottom + 6, pw, 36, f"Open {stage} ›", hid("page:" + stage_first_page_key(ctx, stage)), f"Go to {stage}")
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
    notes_obj = notes_page(ctx, R)
    if kind == "hybrid":
        hybrid_pages(ctx, R, notes_obj)
    else:
        if kind in ("scorecard", "combined"):
            nav = kind == "combined" or len(layout_scorecard(ctx, False)) > 1
            scorecard_pages(ctx, R, notes_obj, nav=nav)
        if kind in ("performance", "combined"):
            detail_pages(ctx, R, notes_obj=notes_obj)
    add_navigation(ctx, R, kind)
    path = R.write(out_dir)
    meta = Path(str(path) + ".meta")
    (meta / "settings.json").write_text(json.dumps({"calendarTable": ctx.cal["table"], "measuresTable": ctx.M}, indent=1), encoding="utf-8")
    (meta / "warnings.json").write_text(json.dumps(ctx.warnings, indent=1, ensure_ascii=False), encoding="utf-8")
    (meta / "resolved_kpis.json").write_text(json.dumps({k: {x: v for x, v in i.items() if x != "raw"} for k, i in ctx.info.items()}, indent=1, ensure_ascii=False), encoding="utf-8")
    return path, ctx
