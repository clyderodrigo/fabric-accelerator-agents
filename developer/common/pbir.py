"""PBIR writer, template-first: every visual is a COPY of a template extracted from a live report (reports/templates/*.json, see
reports/templates/INDEX.md) with its @@tokens@@ filled (common/tpl.py). Nothing is built from scratch except the few JSON fragments that are
pure data (query projections, TopN filter, column widths). Deterministic: ids are hashes.

Roles: every text-bearing visual registers a role (typography.json) in report.roles; checks/ reads them from
<report folder>.meta/roles.json (outside the report folder, so create-item never uploads it).
Report-level measures (definition/reportExtensions.json) hold all text formatting, status colours and vs PY lines, so the semantic model
is never changed (the pattern already used by the live hybrids).
"""
import hashlib
import json
import math
import re
import shutil
from pathlib import Path

from . import tpl
from . import fmt as F

VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
EXT_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/reportExtension/1.0.0/schema.json"
FONT, FONT_SB = "Segoe UI", "Segoe UI Semibold"
CARD_INSET = 14        # a cardVisual draws its text this far inside its box (measured in the real render and in the live scorecard, where the cards sit 14 px left of the tile text)
TEXTBOX = {"glass_tile", "badge", "title"}
BUTTON = {"open_button", "nav_button", "back_button"}


def L(v): return {"expr": {"Literal": {"Value": v}}}
def S(x): return L("'" + str(x).replace("'", "''") + "'")
def D(x): return L(f"{x}D")
def N(x): return L(f"{x}L")
def B(x): return L("true" if x else "false")
def COL(hexc): return {"solid": {"color": S(hexc)}}


def hid(seed):
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:20]


def mfield(entity, prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def cfield(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj(field, display=None, fmt=None, active=False):
    kind = "Measure" if "Measure" in field else "Column"
    e, p = field[kind]["Expression"]["SourceRef"]["Entity"], field[kind]["Property"]
    d = {"field": field, "queryRef": f"{e}.{p}", "nativeQueryRef": p}
    if active:
        d["active"] = True
    if display:
        d["displayName"] = display
    if fmt:
        d["format"] = fmt
    return d


def vco(background=None, border=None, shadow=None, title=None, tooltip=None, link=None, padding=(0, 0, 0, 0)):
    """visualContainerObjects for the few visuals not covered by a template (Notes tooltip body). Everything off by default."""
    o = {
        "title": [{"properties": {"show": B(False)}}],
        "subTitle": [{"properties": {"show": B(False)}}],
        "background": [{"properties": {"show": B(False)}}],
        "border": [{"properties": {"show": B(False)}}],
        "dropShadow": [{"properties": {"show": B(False)}}],
        "visualHeader": [{"properties": {"show": B(False)}}],
        "padding": [{"properties": {"top": D(padding[0]), "right": D(padding[1]), "bottom": D(padding[2]), "left": D(padding[3])}}],
    }
    if background:
        o["background"] = [{"properties": {"show": B(True), "color": COL(background[0]), "transparency": D(background[1])}}]
    if tooltip:
        o["visualTooltip"] = [{"properties": {"show": B(True), "type": S("Canvas"), "section": S(tooltip)}}]
    return o


def cond(entity, measure, mapping, default):
    """Conditional expression: text of `measure` -> colour (kept for callers that colour by a status word)."""
    cases = [{"Condition": {"Comparison": {"ComparisonKind": 0, "Left": mfield(entity, measure),
                                           "Right": {"Literal": {"Value": "'" + word + "'"}}}},
              "Value": {"Literal": {"Value": "'" + hexc + "'"}}} for word, hexc in mapping.items()]
    return {"Conditional": {"Cases": cases, "DefaultValue": {"Literal": {"Value": "'" + default + "'"}}}}


class Page:
    def __init__(self, report, key, display, w=1280, h=720, bg_image=None, bg_color="#F3F5F9", tooltip=False, hidden=False):
        self.report, self.key, self.display, self.w, self.h = report, key, display, w, h
        self.bg_image, self.bg_color, self.tooltip, self.hidden = bg_image, bg_color, tooltip, hidden
        self.name = hid("page:" + key)
        self.visuals, self.z, self.n = [], 0, 0
        self.filters = []        # page-level filters (filterConfig in page.json)
        self.year_slicer, self.by_year = None, []     # the Year slicer and the by-Year charts: the slicer must not filter them (visualInteractions)

    # ---- placement -------------------------------------------------------------------------------------------
    def _next(self, seed):
        self.n += 1
        self.z += 1000
        return hid(f"{self.key}:{seed}:{self.n}")

    def add(self, seed, visual, x, y, w, h, role=None, size=None, text=None, hidden=False, **extra):
        """Raw visual body (only for the Notes tooltip text)."""
        name = self._next(seed)
        d = {"$schema": VC, "name": name,
             "position": {"x": round(x), "y": round(y), "z": self.z, "height": round(h), "width": round(w), "tabOrder": self.z},
             "visual": visual}
        if hidden:
            d["isHidden"] = True
        self.visuals.append(d)
        if role:
            self.report.roles.append({"page": self.key, "visual": name, "role": role, "size": size, "text": text or "",
                                      "w": round(w), "h": round(h), **extra})
        return name

    @property
    def ent(self):
        return self.report.ent

    # ---- factories (all template based) ----------------------------------------------------------------------
    def tile(self, seed, x, y, w, h, text, size, color="#113F79", fill="#FFFFFF", fill_transp=70, radius=12, pad=(6, 4, 10, 6), role="scorecard tile title", kpi=None, lines=1):
        """Glass KPI tile: a textbox whose container is the card (live technique). The text is the tile title.
        kpi = the catalogue KPI name when the text is a short form; lines = 2 when the title wraps."""
        return self._tile(seed, x, y, w, h, text, size, color, fill, fill_transp, radius, pad, role, kpi, lines)

    def _tile(self, seed, x, y, w, h, text, size, color, fill, fill_transp, radius, pad, role, kpi=None, lines=1):
        name = self._next(seed)
        v = tpl.fill("glass_tile", name=name, x=x, y=y, w=w, h=h, z=self.z, text=text, size=size, color=color.lower(), fill=fill,
                     fill_transp=fill_transp, radius=radius, pad_top=pad[0], pad_bottom=pad[1], pad_left=pad[2], pad_right=pad[3])
        self.visuals.append({"$schema": VC, **v})
        if role:
            self.report.roles.append({"page": self.key, "visual": name, "role": role, "size": size, "text": text, "w": round(w - pad[2] - pad[3]), "h": round(h),
                                      "template": "glass_tile", "kpi": kpi or text, "lines": lines})
        return v

    def edge(self, seed, x, y, w, m, h=2):
        self.report.use_image("edge_clear.png")
        return self._p("edge_rule", seed, x, y, w, h, None, None, "", dict(ent=self.ent, m=m))

    def pill(self, seed, x, y, w, h, m_text, m_color, size, text="Off track", role="status pill"):
        return self._p("status_pill", seed, x, y, w, h, role, size, text, dict(ent=self.ent, m_text=m_text, m_color=m_color, size=size), w_text=w - CARD_INSET)

    def _p(self, template, seed, x, y, w, h, role, size, text, params, post=None, w_text=None, h_text=None, box=None):
        """Copy a template, fill it, place it. w_text / h_text = the part of the box the text can really use (box minus insets)."""
        name = self._next(seed)
        v = tpl.fill(template, name=name, x=x, y=y, w=w, h=h, z=self.z, **params)
        v = {"$schema": VC, **v}
        if post:
            post(v)
        self.visuals.append(v)
        if role:
            kind = box or ("textbox" if template in TEXTBOX else ("button" if template in BUTTON else "card"))
            self.report.roles.append({"page": self.key, "visual": name, "role": role, "size": size, "text": text or "",
                                      "w": round(w_text if w_text is not None else w), "h": round(h_text if h_text is not None else h),
                                      "template": template, "box": kind})
        return v

    def value(self, seed, x, y, w, h, m, size, color, text, role="card value"):
        """x = where the TEXT starts (the card box is moved left by its inner inset, so title, value and vs line share one edge)."""
        off = CARD_INSET + 2                                   # + the container's own 2 px left padding
        return self._p("value_card", seed, x - off, y, w + off, h, role, size, text, dict(ent=self.ent, m=m, size=size, color=color), w_text=w)

    def delta(self, seed, x, y, w, h, m, m_color, size, text, role="delta"):
        return self._p("delta_card", seed, x - CARD_INSET, y, w + CARD_INSET, h, role, size, text, dict(ent=self.ent, m=m, m_color=m_color, size=size), w_text=w)

    def note(self, seed, x, y, w, h, m, size, color, text, role="caption"):
        return self._p("text_card", seed, x - CARD_INSET, y, w + CARD_INSET, h, role, size, text, dict(ent=self.ent, m=m, size=size, color=color), w_text=w)

    def spark(self, seed, x, y, w, h, m, cal_ent, cal_col, color="#113F79"):
        return self._p("sparkline", seed, x, y, w, h, None, None, "", dict(ent=self.ent, m=m, cat_ent=cal_ent, cat_col=cal_col, color=color))

    def slicer(self, seed, entity, column, x, y, w, h, header, default=None):
        def post(v):
            if default is None:
                o = v["visual"]["objects"]
                o["general"][0]["properties"].pop("filter", None)
                o["selection"] = [{"properties": {"strictSingleSelect": B(False)}}]
        v = self._p("slicer", seed, x, y, w, h, "slicer header", 12, header, dict(ent=entity, col=column, header=header, default=default if default is not None else 0), post)
        cal = self.report.cfg["calendar"]
        if entity == cal["table"] and column == cal["year"]:
            self.year_slicer = v["name"]
        return v

    def open_button(self, seed, x, y, w, h, text, link, tooltip, size=12):
        return self._p("open_button", seed, x, y, w, h, "navigator pill", size, text, dict(text=text, link=link, tooltip=tooltip, size=size), w_text=w - 28)

    def nav_button(self, seed, x, y, w, h, text, link, icon, size, active, tooltip=None):
        self.report.use_icon(icon)
        p = dict(text=text, link=link, icon=icon, size=size, tooltip=tooltip or f"Go to {text}", icon_size=20,
                 color="#FFFFFF" if active else "#113F79", fill="#2563EB" if active else "#FFFFFF", fill_transp=0 if active else 35)
        return self._p("nav_button", seed, x, y, w, h, "navigator pill", size, text, p)

    def back_button(self, seed, x, y, w, h, text, link, size=12):
        return self._p("back_button", seed, x, y, w, h, "navigator pill", size, text, dict(text=text, link=link, size=size, tooltip=text.replace("‹ ", "")))

    def overview_tile(self, seed, x, y, w, h, m, size, color, accent, alt, text):
        return self._p("overview_tile", seed, x, y, w, h, "card value", size, text, dict(ent=self.ent, m=m, size=size, color=color, accent=accent, alt=alt))

    def panel(self, seed, x, y, w, h, fill="#FFFFFF", fill_transp=55):
        return self._p("panel", seed, x, y, w, h, None, None, "", dict(fill=fill, fill_transp=fill_transp))

    def notes_card(self, seed, x, y, w, h, m, section, size, text="ⓘ Notes"):
        return self._p("notes_card", seed, x, y, w, h, "link", size, text, dict(ent=self.ent, m=m, section=section), w_text=w - CARD_INSET - 4)

    def badge(self, seed, x, y, w, h, text, size, color):
        """Industry badge: the live scorecard's own badge (textbox, bordered 25% white container, 8pt, 26 px high). Height floor: one line + 6."""
        w = max(w, 86, math.ceil(F.text_w(text, size, True)) + 14)
        h = max(h, math.ceil(F.line_h(size)) + 6, 26)
        return self._p("badge", seed, x, y, w, h, "industry badge", size, text, dict(text=text, size=size, color=color.lower(), fill_transp=25), w_text=w - 4)

    def label(self, seed, x, y, w, h, text, size, color, font=FONT, align="left", role=None):
        h = max(h, math.ceil(F.line_h(size)) + 2)   # a textbox shorter than its line shows a scrollbar tab in the service

        def post(v):
            if align != "left":
                v["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["horizontalTextAlignment"] = align.capitalize()
        return self._p("title", seed, x, y, w, h, role, size, text, dict(text=text, size=size, color=color.lower(), font=font), post)

    def logo(self, seed, x, y, w, h, item):
        self.report.use_image(item)
        return self._p("logo", seed, x, y, w, h, None, None, "", dict(item=item))

    def bar(self, seed, x, y, w, h, cat_ent, cat_col, m, title, disp, prec, fmt=None, top=7):
        meas = mfield(self.ent, m)

        def post(v):
            no_subtitle(v)
            vis = v["visual"]
            if fmt:
                vis["query"]["queryState"]["Y"]["projections"][0]["format"] = fmt
            vis["query"]["queryState"]["Category"]["projections"][0]["active"] = True
            v["filterConfig"] = {"filters": [topn_filter(hid(f"{self.key}:{seed}:topn"), cat_ent, cat_col, self.ent, m, top)]}
        return self._p("bar", seed, x, y, w, h, "chart title", 12, title, dict(ent=self.ent, m=m, cat_ent=cat_ent, cat_col=cat_col, title=title, disp=disp, prec=prec), post)

    def latest_year_filter(self):
        """Page-level filter: Calendar[<latestYear column>] = 1 (the 0/1 column that marks the latest year with data in the model). No year is typed."""
        ct, ly = self.report.cfg["calendar"]["table"], self.report.cfg["calendar"]["latestYear"]
        self.filters.append({"name": hid(f"{self.key}:latestyear"), "field": cfield(ct, ly), "type": "Categorical",
                             "filter": {"Version": 2, "From": [{"Name": "c", "Entity": ct, "Type": 0}],
                                        "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": ly}}],
                                                                       "Values": [[{"Literal": {"Value": "1L"}}]]}}}]}})

    def line(self, seed, x, y, w, h, cat_ent, cat_col, m, title, fmt=None):
        p = proj(mfield(self.ent, m), fmt=fmt)

        def post(v):
            no_subtitle(v)
            v["visual"]["objects"]["labels"] = [{"properties": {"show": B(False)}}]
        cal = self.report.cfg["calendar"]
        is_month = cat_ent == cal["table"] and cat_col in (cal.get("monthLabel"), cal.get("month"))
        if is_month:
            def post_m(v, _p=post):
                _p(v)
                for o in v["visual"]["objects"]["categoryAxis"]:
                    o["properties"]["fontSize"] = {"expr": {"Literal": {"Value": f"{MONTH_FONT}D"}}}     # 9pt: twelve labels side by side without rotation
            post = post_m
            self.report.month_axes.append({"page": self.display, "chart": title, "w": round(w), "need": month_axis_need(w)})
        v = self._p("line", seed, x, y, w, h, "chart title", 12, title, dict(cat_ent=cat_ent, cat_col=cat_col, color="#113F79", title=title, y_projection=p), post)
        if cat_ent == cal["table"] and cat_col == cal["year"]:
            self.by_year.append(v["name"])
        return v

    def table(self, seed, x, y, w, h, title, cols, top=None):
        """cols: [('col', entity, column, header)] + [('m', measure, header, fmt, disp, prec)]. Column widths add up to the table width minus the
        vertical scrollbar and borders (24 px), so there is no horizontal scrollbar; the row count is what fits under the title and header."""
        projs, fmts, widths = [], [], []
        n = len(cols)
        first = 0.30 if n > 2 else 0.5
        usable = w - 54                                  # the live tables leave ~54 px (scrollbar, cell padding, container padding)
        for i, c in enumerate(cols):
            share = first if i == 0 else (1 - first) / (n - 1)
            cw = int(usable * share)
            if c[0] == "col":
                projs.append(proj(cfield(c[1], c[2]), display=c[3]))
                widths.append({"properties": {"value": D(cw)}, "selector": {"metadata": f"{c[1]}.{c[2]}"}})
            else:
                projs.append(proj(mfield(self.ent, c[1]), display=c[2], fmt=c[3]))
                widths.append({"properties": {"value": D(cw)}, "selector": {"metadata": f"{self.ent}.{c[1]}"}})
                fmts.append({"properties": {"labelDisplayUnits": D(c[4]), "labelPrecision": N(c[5])}, "selector": {"metadata": f"{self.ent}.{c[1]}"}})
        first_m = next(c for c in cols if c[0] == "m")
        sort = {"sort": [{"field": mfield(self.ent, first_m[1]), "direction": "Descending"}]}
        first_c = next(c for c in cols if c[0] == "col")
        top = top or max(3, int((h - 116) // 28))                # measured in the service: title 54 + header 36 + 8 padding + 16 spare, rows 28 px: only whole rows, so no vertical scrollbar

        def post(v):
            no_subtitle(v)
            v["visual"]["visualContainerObjects"]["padding"] = [{"properties": {"right": D(16)}}]       # as on the live tables
            v["filterConfig"] = {"filters": [topn_filter(hid(f"{self.key}:{seed}:topn"), first_c[1], first_c[2], self.ent, first_m[1], top)]}
        return self._p("table", seed, x, y, w, h, "chart title", 12, title,
                       dict(projections=projs, sort=sort, col_fmt=fmts, col_w=widths, title=title), post)

    # ---- writing -----------------------------------------------------------------------------------------------
    def write(self, root):
        pdir = Path(root) / "definition" / "pages" / self.name
        pdir.mkdir(parents=True, exist_ok=True)
        page = {"$schema": PAGE_SCHEMA, "name": self.name, "displayName": self.display,
                "displayOption": "ActualSize" if self.tooltip else "FitToPage", "height": self.h, "width": self.w}
        if self.tooltip:
            page["type"] = "Tooltip"
            page["pageBinding"] = {"name": hid("bind:" + self.key), "type": "Tooltip", "parameters": []}
        if self.hidden:
            page["visibility"] = "HiddenInViewMode"
        bg = {"color": COL(self.bg_color), "transparency": D(0)}
        if self.bg_image:
            self.report.use_image(self.bg_image)
            bg["image"] = {"image": {"name": S(self.bg_image), "url": {"expr": {"ResourcePackageItem": {
                "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": self.bg_image}}}, "scaling": S("Fit")}}
        page["objects"] = {"background": [{"properties": bg}]}
        if self.filters:
            page["filterConfig"] = {"filters": self.filters}
        if self.year_slicer and self.by_year:     # a by-Year chart shows every year: the Year slicer does not filter it (otherwise it is one dot)
            page["visualInteractions"] = [{"source": self.year_slicer, "target": t, "type": "NoFilter"} for t in self.by_year]
        (pdir / "page.json").write_text(json.dumps(page, indent=2, ensure_ascii=False), encoding="utf-8")
        for v in self.visuals:
            self.report.mark_extension(v)
            vd = pdir / "visuals" / v["name"]
            vd.mkdir(parents=True, exist_ok=True)
            (vd / "visual.json").write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding="utf-8")


MONTH_FONT = 9
MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def month_axis_need(_w=None):
    """Chart width (px) 12 month labels need side by side: widest label at MONTH_FONT + 10 px gap each, + 56 px for the value axis and padding."""
    return round(12 * (max(F.text_w(m, MONTH_FONT) for m in MONTH_LABELS) + 10) + 56)


def no_subtitle(v):
    """Charts and tables get no auto subtitle ('<measure> by <column>'): the service adds one when the property is missing."""
    v["visual"].setdefault("visualContainerObjects", {})["subTitle"] = [{"properties": {"show": B(False)}}]
    t = v["visual"]["visualContainerObjects"].get("title")
    if t:
        t[0]["properties"]["titleWrap"] = B(True)          # a long '<KPI> by <dimension>' title wraps to a second line instead of being cut


def topn_filter(name, cat_ent, cat_col, m_ent, m, top):
    """Visual-level TopN filter (same structure as the live hybrid's bar charts)."""
    return {"name": name, "field": cfield(cat_ent, cat_col), "type": "TopN",
            "filter": {"Version": 2,
                       "From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": {
                           "Version": 2,
                           "From": [{"Name": "c", "Entity": cat_ent, "Type": 0}, {"Name": "m", "Entity": m_ent, "Type": 0}],
                           "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat_col}, "Name": "field"}],
                           "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": m}}}],
                           "Top": top}}}, "Type": 2},
                                {"Name": "c", "Entity": cat_ent, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat_col}}],
                                                      "Table": {"SourceRef": {"Source": "subquery"}}}}}]},
            "howCreated": "User"}


class Report:
    """Copy-then-fill from the builder's templates/report (.platform, definition.pbir, report.json, version.json, base theme) and from the live-report
    visual templates. Report-level measures go to definition/reportExtensions.json."""

    def __init__(self, name, cfg, repo, assets, measures_table="Measures"):
        self.name, self.cfg, self.repo, self.assets = name, cfg, Path(repo), assets
        self.pages, self.roles, self.images, self.icons = [], [], set(), set()
        self.month_axes = []     # month charts: width, labels, width needed for all categories without rotation or a scrollbar (checks/check_typography.py)
        self.ent = measures_table
        self.ext = {}            # name -> {"dax", "type", "folder", "kpi", "role"}

    def page(self, key, display, **kw):
        p = Page(self, key, display, **kw)
        self.pages.append(p)
        return p

    def use_image(self, item): self.images.add(item)
    def use_icon(self, item): self.icons.add(item)

    def ext_measure(self, name, dax, kpi=None, role=None, dtype="Text", folder="Generated report measures"):
        if name in self.ext and self.ext[name]["dax"] != dax:
            raise ValueError(f"report measure '{name}' defined twice with different DAX")
        self.ext[name] = {"dax": dax, "type": dtype, "folder": folder, "kpi": kpi, "role": role}
        return name

    def mark_extension(self, node):
        """Measures that live in reportExtensions.json carry SourceRef.Schema = 'extension' wherever a visual uses them."""
        if isinstance(node, dict):
            if "Measure" in node and isinstance(node["Measure"], dict):
                m = node["Measure"]
                if m.get("Property") in self.ext and "Expression" in m and "SourceRef" in m["Expression"]:
                    m["Expression"]["SourceRef"].setdefault("Schema", "extension")
            for v in node.values():
                self.mark_extension(v)
        elif isinstance(node, list):
            for v in node:
                self.mark_extension(v)

    def write(self, out):
        out = Path(out)
        if out.exists():
            raise SystemExit(f"refusing to overwrite existing folder: {out} (use a new timestamped name)")
        tpl_dir = self.repo / "templates" / "report"
        (out / "definition" / "pages").mkdir(parents=True)
        plat = (tpl_dir / ".platform").read_text(encoding="utf-8").replace("__REPORT_NAME__", self.name)
        (out / ".platform").write_text(plat, encoding="utf-8")
        pbir = (tpl_dir / "definition.pbir").read_text(encoding="utf-8").replace("__SEMANTIC_MODEL_ID__", self.cfg["modelId"])
        (out / "definition.pbir").write_text(pbir, encoding="utf-8")
        shutil.copy(tpl_dir / "definition" / "version.json", out / "definition" / "version.json")
        shutil.copytree(tpl_dir / "StaticResources" / "SharedResources", out / "StaticResources" / "SharedResources")
        reg = out / "StaticResources" / "RegisteredResources"
        reg.mkdir(parents=True)
        theme = json.loads((self.assets["theme"]).read_text(encoding="utf-8"))
        tfile = self.cfg["themeName"].replace(" ", "") + ".json"
        theme["name"] = tfile      # validator: the theme's own "name" must equal the name report.json references
        (reg / tfile).write_text(json.dumps(theme, indent=2, ensure_ascii=False), encoding="utf-8")
        rj = json.loads((tpl_dir / "definition" / "report.json").read_text(encoding="utf-8"))
        rj["themeCollection"]["customTheme"] = {"name": tfile, "reportVersionAtImport": rj["themeCollection"]["baseTheme"]["reportVersionAtImport"],
                                                "type": "RegisteredResources"}
        items = [{"name": tfile, "path": tfile, "type": "CustomTheme"}]
        for img in sorted(self.images | self.icons):
            src = self.assets["files"].get(img)
            if src is None:
                raise SystemExit(f"asset not found: {img}")
            shutil.copy(src, reg / img)
            items.append({"name": img, "path": img, "type": "Image"})
        rj["resourcePackages"].append({"name": "RegisteredResources", "type": "RegisteredResources", "items": items})
        (out / "definition" / "report.json").write_text(json.dumps(rj, indent=2, ensure_ascii=False), encoding="utf-8")
        for p in self.pages:
            p.write(out)
        if self.ext:
            known = set(self.ext)
            measures = []
            for n, e in self.ext.items():
                refs = sorted({r for r in re.findall(r"\[([^\]]+)\]", e["dax"]) if r not in known})
                measures.append({"name": n, "dataType": e["type"], "displayFolder": e["folder"],
                                 "references": {"measures": [{"entity": self.ent, "name": r} for r in refs]}, "expression": e["dax"]})
            (out / "definition" / "reportExtensions.json").write_text(
                json.dumps({"$schema": EXT_SCHEMA, "name": "extension", "entities": [{"name": self.ent, "measures": measures}]}, indent=2, ensure_ascii=False),
                encoding="utf-8")
        order = [p.name for p in self.pages if not p.tooltip]
        pj = {"$schema": json.loads((tpl_dir / "definition" / "pages" / "pages.json").read_text(encoding="utf-8"))["$schema"],
              "pageOrder": order + [p.name for p in self.pages if p.tooltip], "activePageName": order[0]}
        (out / "definition" / "pages" / "pages.json").write_text(json.dumps(pj, indent=2), encoding="utf-8")
        meta = Path(str(out) + ".meta")
        meta.mkdir()
        (meta / "roles.json").write_text(json.dumps({"fontScale": 1.0, "roles": self.roles, "monthAxes": self.month_axes}, indent=1, ensure_ascii=False), encoding="utf-8")
        (meta / "report_measures.json").write_text(json.dumps(self.ext, indent=1, ensure_ascii=False), encoding="utf-8")
        return out
