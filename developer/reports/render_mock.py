"""Local LAYOUT MOCK of a generated PBIR page (Pillow). Not a Power BI render: it draws the generated geometry, fonts,
colours and text with sample values so you can see overlap/clipping before any deploy. No Fabric call, no model.

  python developer/reports/render_mock.py <report folder> <out folder> [--page "<display name substring>"] [--samples samples.json] [--scale 1.5]
samples.json (optional): {"measures": {"Revenue TD": "€1,868.3M"}, "numbers": {"Revenue TD": {"value": 1868.3, "target": 1853.5, "py": 1643.2}}}
Status, vs PY label and vs PY colour are COMPUTED from the numbers with the same rule as the generated DAX (never typed in), so they cannot disagree.
KPIs without numbers get deterministic pseudo-random ones that differ per KPI. Every render carries a "Sample data - layout mock" strip.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import fmt as F  # noqa: E402
from common.pbir import CARD_INSET  # noqa: E402
from model_addons.gen_measures import status_word, vs_dir_word, vs_label_text  # noqa: E402

FONTS = Path("C:/Windows/Fonts")
MOCK_LABEL = "Sample data \u2013 layout mock (not a Power BI render)"
SYMBOL_CHARS = set("▲▼◆⬢ⓘ›‹•")
_cache = {}


def font(name, px):
    key = (name, px)
    if key not in _cache:
        f = "seguisb.ttf" if "Semibold" in name else "segoeui.ttf"
        _cache[key] = ImageFont.truetype(str(FONTS / f), px)
    return _cache[key]


def symfont(px):
    key = ("sym", px)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(str(FONTS / "seguisym.ttf"), px)
    return _cache[key]


def lit(node, default=None):
    """First Literal value inside an expr node, unquoted."""
    try:
        v = node["expr"]["Literal"]["Value"]
    except (KeyError, TypeError):
        return default
    if v.startswith("'"):
        return v[1:-1]
    return v.rstrip("DL")


def color_of(node, status=None, default="#000000"):
    try:
        c = node["solid"]["color"]["expr"]
    except (KeyError, TypeError):
        return default
    if "Literal" in c:
        return c["Literal"]["Value"].strip("'")
    if "Conditional" in c:
        for case in c["Conditional"]["Cases"]:
            if status and case["Condition"]["Comparison"]["Right"]["Literal"]["Value"].strip("'") == status:
                return case["Value"]["Literal"]["Value"].strip("'")
        return c["Conditional"]["DefaultValue"]["Literal"]["Value"].strip("'")
    return default


def rgba(hexc, transp=0):
    h = hexc.lstrip("#")
    if len(h) == 8:
        r, g, b, a = (int(h[i:i + 2], 16) for i in (0, 2, 4, 6))
    else:
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4)); a = 255
    return (r, g, b, int(a * (1 - float(transp) / 100)))


def draw_text(img, x, y, w, h, text, fontname, pt, hexc, align="left", sc=1.5):
    px = max(6, round(pt * 1.333 * sc))
    d = ImageDraw.Draw(img)
    f = font(fontname, px)
    # per-character font switch for symbols
    runs, cur, cur_sym = [], "", False
    for ch in text:
        s = ch in SYMBOL_CHARS
        if cur and s != cur_sym:
            runs.append((cur, cur_sym)); cur = ""
        cur += ch; cur_sym = s
    if cur:
        runs.append((cur, cur_sym))
    widths = [d.textlength(t, font=symfont(px) if s else f) for t, s in runs]
    total = sum(widths)
    tx = x * sc + {"left": 0, "center": (w * sc - total) / 2, "right": w * sc - total}[align]
    ty = y * sc + (h * sc - px * 1.25) / 2
    for (t, s), wd in zip(runs, widths):
        d.text((tx, ty), t, font=symfont(px) if s else f, fill=rgba(hexc))
        tx += wd
    return total / sc


def _h(name, salt):
    return int(hashlib.sha1((salt + name).encode()).hexdigest()[:8], 16)


def kpi_numbers(info, samples):
    """{'value','py','target'} in display units (percent points for rates). Samples win; otherwise varied per KPI by hash."""
    name = info["name"]
    given = samples.get("numbers", {}).get(name, {})
    uc = info["uclass"]
    if "value" in given:
        v = float(given["value"])
    elif uc == "pct":
        v = 35 + _h(name, "v") % 600 / 10
    elif uc == "money":
        v = 80 + _h(name, "v") % 19000 / 10
    elif uc == "qty":
        v = 100 + _h(name, "v") % 9000 / 10
    elif uc in ("days", "hours"):
        v = 1 + _h(name, "v") % 900 / 10
    else:
        v = 1000 + _h(name, "v") % 90000
    if "py" in given:
        py = float(given["py"])
    elif uc == "pct":
        py = v - ((_h(name, "p") % 140) - 60) / 10          # between -7.9 and +6.0 points
    else:
        py = v / (1 + ((_h(name, "p") % 220) - 90) / 1000)  # between -9.0% and +12.9%
    tg = None
    if info.get("target"):
        tg = float(given["target"]) if "target" in given else v * (1 + ((_h(name, "t") % 160) - 70) / 1000) if uc != "pct" else min(99.0, v + ((_h(name, "t") % 160) - 70) / 10)
    return {"value": v, "py": py, "target": tg}


def fmt_num(info, x):
    """Text for a sample number x (display units: money in M, quantities in K, percent in points) by the same rules as the report measures."""
    uc, unit = info["uclass"], (info["unit"] or "")
    if uc == "pct":
        return f"{x:.1f}%"
    sym = F.currency_symbol(unit) if uc == "money" else ""
    if uc == "money" and "/" in unit:
        return f"{sym}{round(x):,}/{unit.split('/', 1)[1].strip()}"
    if uc == "money":
        return f"{sym}{x / 1000:,.1f}bn" if abs(x) >= 10000 else f"{sym}{x:,.1f}M"
    if uc == "qty":
        raw = x * 1000
        sfx = F.unit_suffix(info)
        return f"{raw / 1e6:,.1f}M{sfx}" if abs(raw) >= 1e6 else (f"{raw / 1e3:,.1f}K{sfx}" if abs(raw) >= 1e5 else f"{round(raw):,}{sfx}")
    if uc in ("days", "hours"):
        return f"{x:,.1f}{F.unit_suffix(info)}"
    return f"{round(x):,}"


def measure_map(resolved):
    m = {}
    for info in resolved.values():
        for role_ in ("value", "target", "py", "status", "vs_label", "vs_dir", "trend"):
            if info.get(role_):
                m.setdefault(info[role_], (info, role_))
    return m


GOOD, BAD, FLAT, CLEAR, GREY = "#0E7A4B", "#B42318", "#5A5F73", "#FFFFFF00", "#9AA5B1"
STATUS_COL = {"On track": "#113F79", "Watch": "#E8833A", "Off track": "#C00000"}


def ext_sample(meas, ext, resolved, samples):
    """{'text','colour'} for a report-level measure of the generated report (same rules as its DAX), None if unknown."""
    e = ext.get(meas)
    if not e:
        return None
    if not e.get("kpi"):
        m = re.search(r'"((?:[^"]|"")*)"', e["dax"])
        txt = m.group(1).replace('""', '"') if m else ""
        return {"text": txt, "colour": txt if txt.startswith("#") else None}
    info = resolved.get(e["kpi"])
    if not info:
        return None
    n = kpi_numbers(info, samples)
    lower, uc = bool(info.get("lower_better")), info["uclass"]
    st = status_word(n["value"], n["target"], lower) if n["target"] is not None else None
    good = n["value"] < n["py"] if lower else n["value"] > n["py"]
    bad = n["value"] > n["py"] if lower else n["value"] < n["py"]
    r = e["role"]
    if r == "value":
        return {"text": samples.get("measures", {}).get(info["name"]) or fmt_num(info, n["value"]), "colour": None}
    if r == "label":
        if uc == "pct":
            d, unit = n["value"] - n["py"], " pp vs PY"
        else:
            d, unit = (n["value"] - n["py"]) / abs(n["py"]) * 100, "% vs PY"
        return {"text": ("▲ +" if d >= 0 else "▼ −") + f"{abs(d):.1f}{unit}", "colour": None}
    if r == "delta_color":
        return {"text": "", "colour": GOOD if good else (BAD if bad else FLAT)}
    if r == "status":
        return {"text": st or "", "colour": None}
    if r == "pill_color":
        return {"text": "", "colour": STATUS_COL.get(st, CLEAR)}
    if r == "edge":
        return {"text": "", "colour": STATUS_COL.get(st, GREY)}
    if r == "target":
        return {"text": ("Target ◆ " if info.get("assumed") else "Target ") + fmt_num(info, n["target"]) if n["target"] is not None else "", "colour": None}
    return None


def _measure_in(node):
    """Property name of the first Measure found anywhere inside node."""
    if isinstance(node, dict):
        if "Measure" in node and isinstance(node["Measure"], dict):
            return node["Measure"].get("Property")
        for v in node.values():
            r = _measure_in(v)
            if r:
                return r
    elif isinstance(node, list):
        for v in node:
            r = _measure_in(v)
            if r:
                return r
    return None


def _pad(vc):
    p = vc.get("padding", [{}])[0].get("properties", {})
    g = lambda k: float(lit(p.get(k), 0) or 0)
    return g("top"), g("right"), g("bottom"), g("left")


def render_page(rep, pdir, out, samples, resolved, sc):
    page = json.loads((pdir / "page.json").read_text(encoding="utf-8"))
    W, H = page["width"], page["height"]
    STRIP = 0 if page.get("type") == "Tooltip" else 22
    img = Image.new("RGBA", (round(W * sc), round((H + STRIP) * sc)), (243, 245, 249, 255))
    bg = page.get("objects", {}).get("background", [{}])[0].get("properties", {})
    if "image" in bg:
        item = bg["image"]["image"]["url"]["expr"]["ResourcePackageItem"]["ItemName"]
        img.alpha_composite(Image.open(rep / "StaticResources" / "RegisteredResources" / item).convert("RGBA").resize((round(W * sc), round(H * sc))), (0, 0))
    emeta = Path(str(rep) + ".meta") / "report_measures.json"
    ext = json.loads(emeta.read_text(encoding="utf-8")) if emeta.exists() else {}
    vis = [json.loads(p.read_text(encoding="utf-8")) for p in (pdir / "visuals").glob("*/visual.json")]
    for v in sorted(vis, key=lambda v: v["position"]["z"]):
        pos, vv = v["position"], v["visual"]
        x, y, w, h = pos["x"], pos["y"], pos["width"], pos["height"]
        t = vv["visualType"]
        o = vv.get("objects", {})
        vc = vv.get("visualContainerObjects", {})
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        box = [x * sc, y * sc, (x + w) * sc, (y + h) * sc]

        def glass(rad_default=12):
            """Container background + border radius + shadow, as set on the visual container."""
            bgp = vc.get("background", [{}])[0].get("properties", {})
            if lit(bgp.get("show")) != "true":
                return
            rad = float(lit(vc.get("border", [{}])[0].get("properties", {}).get("radius"), rad_default) or rad_default)
            sh = vc.get("dropShadow", [{}])[0].get("properties", {})
            if lit(sh.get("show")) == "true":
                from PIL import ImageFilter
                sl = Image.new("RGBA", img.size, (0, 0, 0, 0))
                ImageDraw.Draw(sl).rounded_rectangle([box[0], box[1] + 4 * sc, box[2], box[3] + 4 * sc], radius=rad * sc, fill=(11, 42, 85, 40))
                img.alpha_composite(sl.filter(ImageFilter.GaussianBlur(7 * sc)))
            d.rounded_rectangle(box, radius=rad * sc, fill=rgba(color_of(bgp["color"], default="#FFFFFF"), lit(bgp.get("transparency"), 0)))
            img.alpha_composite(layer)

        if t == "shape":
            fp = o["fill"][0]["properties"]
            rad = int(lit(o.get("shape", [{}])[0].get("properties", {}).get("roundEdge"), 12) or 12)
            ol = o.get("outline", [{}])[0].get("properties", {})
            oc = ol.get("lineColor") or ol.get("color") or {}
            outline = rgba(color_of(oc, default="#FFFFFF"), lit(ol.get("transparency"), 0)) if lit(ol.get("show")) == "true" else None
            d.rounded_rectangle(box, radius=rad * sc, fill=rgba(color_of(fp["fillColor"]), lit(fp.get("transparency"), 0)), outline=outline, width=max(1, round(sc)))
            img.alpha_composite(layer)
        elif t == "image":
            item = o["image"][0]["properties"]["sourceFile"]["image"]["url"]["expr"]["ResourcePackageItem"]["ItemName"]
            if item.startswith("edge_"):
                m = _measure_in(vc.get("background", [{}])[0].get("properties", {}).get("color"))
                col = (ext_sample(m, ext, resolved, samples) or {}).get("colour") or GREY
                d.rectangle([box[0], box[1], box[2], box[1] + max(1, 2 * sc)], fill=rgba(col))
                img.alpha_composite(layer)
                continue
            im = Image.open(rep / "StaticResources" / "RegisteredResources" / item).convert("RGBA")
            if "logo" in item.lower() or w < 80:
                im.thumbnail((round(w * sc), round(h * sc)))
                img.alpha_composite(im, (round(x * sc), round(y * sc)))
            else:
                img.alpha_composite(im.resize((round(w * sc), round(h * sc))), (round(x * sc), round(y * sc)))
        elif t == "textbox":
            para = o["general"][0]["properties"]["paragraphs"][0]
            run = para["textRuns"][0]
            ts = run.get("textStyle", {})
            glass()
            pt_, pr_, pb_, pl_ = _pad(vc)
            size = float(ts.get("fontSize", "10pt")[:-2])
            if run["value"].strip():
                hh = h if not lit(vc.get("background", [{}])[0].get("properties", {}).get("show")) == "true" else size * 1.333 * 1.5
                draw_text(img, x + pl_, y + pt_, w - pl_ - pr_, hh, run["value"], ts.get("fontFamily", "Segoe UI"), size,
                          ts.get("color", "#000000"), para.get("horizontalTextAlignment", "Left").lower(), sc)
        elif t == "cardVisual":
            meas = vv["query"]["queryState"]["Data"]["projections"][0]["field"]["Measure"]["Property"]
            props = o["value"][0]["properties"]
            es = ext_sample(meas, ext, resolved, samples)
            if es is None:                                   # a model measure (his status / label measure): text from the same numbers and rules
                mm = measure_map(resolved).get(meas)
                es = {"text": "n/a", "colour": None}
                if mm:
                    info_, r_ = mm
                    n_ = kpi_numbers(info_, samples)
                    if r_ == "status" and n_["target"] is not None:
                        es["text"] = status_word(n_["value"], n_["target"], bool(info_.get("lower_better"))) or ""
                    elif r_ in ("value", "trend"):
                        es["text"] = fmt_num(info_, n_["value"])
            fillp = o.get("fillCustom", [{}])[0].get("properties", {})
            if lit(fillp.get("show")) == "true" and _measure_in(fillp.get("fillColor")):
                pc = (ext_sample(_measure_in(fillp["fillColor"]), ext, resolved, samples) or {}).get("colour") or CLEAR
                d.rounded_rectangle(box, radius=10 * sc, fill=rgba(pc))
                img.alpha_composite(layer)
            fcm = _measure_in(props.get("fontColor"))
            fc = (ext_sample(fcm, ext, resolved, samples) or {}).get("colour") if fcm else color_of(props["fontColor"])
            pt_, pr_, pb_, pl_ = _pad(vc)
            text = es["text"]
            if text:
                draw_text(img, x + pl_ + CARD_INSET, y, w - pl_ - CARD_INSET, h, text, lit(props.get("fontFamily"), "Segoe UI"), float(lit(props["fontSize"])), fc or "#1B1D2E",
                          lit(props.get("horizontalAlignment"), "left"), sc)
        elif t == "lineChart" and "NativeVisualCalculation" in json.dumps(vv.get("query", {})):
            pts = [0.4, 0.5, 0.45, 0.6, 0.55, 0.7, 0.65, 0.8, 0.75, 0.9, 0.85, 0.95]
            xs = [box[0] + i * (box[2] - box[0]) / 11 for i in range(12)]
            ys = [box[3] - 2 - p * (box[3] - box[1] - 4) for p in pts]
            poly = list(zip(xs, ys))
            d.polygon(poly + [(xs[-1], box[3]), (xs[0], box[3])], fill=(17, 63, 121, 40))
            d.line(poly, fill=(17, 63, 121, 255), width=max(1, round(sc)))
            d.ellipse([xs[-1] - 3, ys[-1] - 3, xs[-1] + 3, ys[-1] + 3], fill=(17, 63, 121, 255))
            img.alpha_composite(layer)
        elif t in ("barChart", "clusteredBarChart", "lineChart", "tableEx", "columnChart"):
            glass()
            ttl = vc["title"][0]["properties"]
            draw_text(img, x + 10, y + 6, w - 20, 20, lit(ttl.get("text"), ""), "Segoe UI Semibold", 12, "#113F79", "left", sc)
            d2 = ImageDraw.Draw(img)
            if t in ("barChart", "clusteredBarChart"):
                for i in range(6):
                    bw = (w - 150) * (1 - i * 0.14)
                    d2.rectangle([(x + 100) * sc, (y + 36 + i * (h - 50) / 6) * sc, (x + 100 + bw) * sc, (y + 36 + i * (h - 50) / 6 + (h - 50) / 9) * sc], fill=(17, 63, 121, 220))
            elif t == "tableEx":
                for i in range(1, 6):
                    d2.line([(x + 10) * sc, (y + 30 + i * 24) * sc, (x + w - 10) * sc, (y + 30 + i * 24) * sc], fill=(17, 63, 121, 70))
            else:
                pts = [(x + 20 + i * (w - 40) / 11, y + h - 20 - (0.2 + 0.05 * i + (0.1 if i % 3 == 0 else 0)) * (h - 60)) for i in range(12)]
                d2.line([(a * sc, b * sc) for a, b in pts], fill=(17, 63, 121, 255), width=round(2 * sc))
        elif t == "slicer":
            hdr = lit(o["header"][0]["properties"].get("text"), "")
            d.rounded_rectangle([box[0], box[1] + 28 * sc, box[2], box[1] + 60 * sc], radius=4 * sc, fill=(63, 111, 154, 255), outline=(169, 198, 224, 255))
            img.alpha_composite(layer)
            draw_text(img, x, y + 4, w, 22, hdr, "Segoe UI Semibold", 12, "#FFFFFF", "left", sc)
            draw_text(img, x + 8, y + 28, w - 16, 32, "2026 ▼" if hdr == "Year" else "All", "Segoe UI", 10.5, "#FFFFFF", "left", sc)
        elif t == "actionButton":
            tp = next(p for p in o["text"] if "text" in p["properties"])["properties"]
            fl = next((p for p in o.get("fill", []) if "fillColor" in p["properties"]), None)
            fcol = color_of(fl["properties"]["fillColor"], default="#FFFFFF") if fl else "#FFFFFF"
            ftr = lit(fl["properties"].get("transparency"), 0) if fl else 0
            d.rounded_rectangle(box, radius=8 * sc, fill=rgba(fcol, ftr))
            img.alpha_composite(layer)
            draw_text(img, x + 24, y, w - 24, h, lit(tp["text"]), "Segoe UI Semibold", float(lit(tp["fontSize"])), color_of(tp["fontColor"]), "center", sc)
    if STRIP:
        sd = ImageDraw.Draw(img)
        sd.rectangle([0, H * sc, W * sc, (H + STRIP) * sc], fill=(36, 42, 60, 255))
        draw_text(img, 12, H, W - 24, STRIP, MOCK_LABEL, "Segoe UI", 9, "#FFFFFF", "left", sc)
    out = Path(out) / (re.sub(r"[^A-Za-z0-9]+", "_", page["displayName"]).strip("_") + ".png")
    img.convert("RGB").save(out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report"); ap.add_argument("out")
    ap.add_argument("--page"); ap.add_argument("--samples"); ap.add_argument("--scale", type=float, default=1.5)
    a = ap.parse_args(argv)
    rep = Path(a.report)
    samples = json.loads(Path(a.samples).read_text(encoding="utf-8")) if a.samples else {}
    meta = Path(str(rep) + ".meta") / "resolved_kpis.json"
    resolved = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    for pj in sorted((rep / "definition" / "pages").glob("*/page.json")):
        pg = json.loads(pj.read_text(encoding="utf-8"))
        if pg.get("type") == "Tooltip" or (a.page and a.page.lower() not in pg["displayName"].lower()):
            continue
        print(render_page(rep, pj.parent, a.out, samples, resolved, a.scale))


if __name__ == "__main__":
    main()
