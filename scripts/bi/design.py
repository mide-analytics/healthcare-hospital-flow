"""Draw the NHS-styled page backgrounds (navigation rail, banner, KPI tile frames, card frames, icons) as PNGs.

Power BI : powerbi/backgrounds/pbi_<page>.png   1920 x 1080 (copied into the report's RegisteredResources)
Tableau  : tableau/images/tab_<page>.png        1600 x 1000 (bitmap zone at the back of each dashboard)
Every icon is drawn here from simple shapes (no third-party artwork, no NHS logo). Fonts: Hind (open licence,
a close match to the NHS Frutiger typeface); live numbers are rendered by Power BI / Tableau on top.
SYNTHETIC DATA - Thamesbrook University Hospitals NHS FT is fictional.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pages as PG  # noqa: E402
from palette import (NHS_BLUE, NHS_DARK_BLUE, NHS_BRIGHT_BLUE, NHS_LIGHT_BLUE, NHS_PALE_GREY, NHS_MID_GREY,  # noqa: E402
                     NHS_DARK_GREY, TEXT, WHITE, TINT_BLUE, BORDER)

ROOT = PG.ROOT
FONT_DIR = os.path.join(ROOT, "assets", "fonts")   # Hind (SIL Open Font License), bundled so the script runs on Windows too
S = 3   # supersampling factor
_fc = {}


def font(weight, px):
    key = (weight, px)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(os.path.join(FONT_DIR, f"Hind-{weight}.ttf"), int(round(px * S)))
    return _fc[key]


def rgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def sc(*v):
    return [x * S for x in v]


# ------------------------------------------------------------------ icons (unit-box line art, round caps)
def _line(d, pts, w, col):
    d.line(pts, fill=col, width=int(w), joint="curve")
    r = w / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)


def icon(d, name, cx, cy, size, col):
    """Draw icon `name` centred at (cx, cy) (already supersampled coords), size = box edge."""
    s = size
    w = max(2.0, s * 0.085)

    def P(x, y):
        return (cx + (x - 0.5) * s, cy + (y - 0.5) * s)

    def L(*pts):
        _line(d, [P(*p) for p in pts], w, col)

    def R(x0, y0, x1, y1, r=0.06, fill=None):
        d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=r * s, outline=col, width=int(w), fill=fill)

    def C(x, y, r, fill=False):
        a, b = P(x - r, y - r), P(x + r, y + r)
        if fill:
            d.ellipse([a, b], fill=col)
        else:
            d.ellipse([a, b], outline=col, width=int(w))

    def arc(x, y, r, a0, a1):
        d.arc([P(x - r, y - r), P(x + r, y + r)], a0, a1, fill=col, width=int(w))

    if name == "home":
        L((0.12, 0.5), (0.5, 0.16), (0.88, 0.5))
        L((0.24, 0.42), (0.24, 0.86), (0.76, 0.86), (0.76, 0.42))
        L((0.42, 0.86), (0.42, 0.62), (0.58, 0.62), (0.58, 0.86))
    elif name == "hospital":
        R(0.14, 0.3, 0.86, 0.88, 0.04)
        L((0.5, 0.42), (0.5, 0.7))
        L((0.36, 0.56), (0.64, 0.56))
        L((0.32, 0.3), (0.32, 0.14), (0.68, 0.14), (0.68, 0.3))
    elif name == "ambulance":
        L((0.06, 0.72), (0.06, 0.3), (0.6, 0.3), (0.6, 0.72))
        L((0.6, 0.42), (0.78, 0.42), (0.94, 0.58), (0.94, 0.72), (0.06, 0.72))
        C(0.26, 0.76, 0.08)
        C(0.76, 0.76, 0.08)
        L((0.33, 0.39), (0.33, 0.61))
        L((0.22, 0.5), (0.44, 0.5))
    elif name == "bed":
        L((0.08, 0.24), (0.08, 0.84))
        L((0.08, 0.68), (0.92, 0.68), (0.92, 0.84))
        L((0.08, 0.54), (0.92, 0.54), (0.92, 0.68))
        R(0.18, 0.38, 0.38, 0.52, 0.05)
    elif name == "discharge":
        L((0.58, 0.28), (0.58, 0.12), (0.14, 0.12), (0.14, 0.88), (0.58, 0.88), (0.58, 0.72))
        L((0.36, 0.5), (0.92, 0.5))
        L((0.76, 0.34), (0.92, 0.5), (0.76, 0.66))
    elif name == "exit":
        L((0.46, 0.2), (0.46, 0.12), (0.14, 0.12), (0.14, 0.88), (0.46, 0.88), (0.46, 0.8))
        L((0.36, 0.5), (0.9, 0.5))
        L((0.74, 0.34), (0.9, 0.5), (0.74, 0.66))
        C(0.3, 0.5, 0.03, True)
    elif name == "sliders":
        for y, k in ((0.24, 0.32), (0.5, 0.66), (0.76, 0.44)):
            L((0.1, y), (0.9, y))
            C(k, y, 0.09, True)
    elif name == "clock":
        C(0.5, 0.5, 0.38)
        L((0.5, 0.28), (0.5, 0.5), (0.66, 0.6))
    elif name == "stopwatch":
        C(0.5, 0.56, 0.34)
        L((0.42, 0.1), (0.58, 0.1))
        L((0.5, 0.1), (0.5, 0.22))
        L((0.5, 0.36), (0.5, 0.56), (0.64, 0.56))
        L((0.8, 0.22), (0.86, 0.28))
    elif name == "hourglass":
        L((0.22, 0.1), (0.78, 0.1))
        L((0.22, 0.9), (0.78, 0.9))
        L((0.28, 0.1), (0.28, 0.24), (0.5, 0.5), (0.72, 0.24), (0.72, 0.1))
        L((0.28, 0.9), (0.28, 0.76), (0.5, 0.5), (0.72, 0.76), (0.72, 0.9))
        d.polygon([P(0.36, 0.84), P(0.64, 0.84), P(0.5, 0.68)], fill=col)
    elif name == "people":
        C(0.36, 0.3, 0.13)
        arc(0.36, 0.86, 0.26, 180, 360)
        C(0.7, 0.36, 0.1)
        arc(0.72, 0.86, 0.2, 200, 340)
    elif name == "calendar":
        R(0.12, 0.2, 0.88, 0.88, 0.06)
        L((0.12, 0.38), (0.88, 0.38))
        L((0.32, 0.1), (0.32, 0.26))
        L((0.68, 0.1), (0.68, 0.26))
        for x in (0.32, 0.5, 0.68):
            for y in (0.54, 0.72):
                C(x, y, 0.035, True)
    elif name == "week":
        R(0.1, 0.2, 0.9, 0.86, 0.06)
        L((0.1, 0.38), (0.9, 0.38))
        for i, x in enumerate((0.22, 0.33, 0.44, 0.56, 0.67, 0.78)):
            C(x, 0.56, 0.035, True)
        C(0.67, 0.72, 0.05, True)
        C(0.78, 0.72, 0.05, True)
    elif name == "clipboard":
        R(0.18, 0.16, 0.82, 0.9, 0.06)
        R(0.36, 0.08, 0.64, 0.22, 0.04)
        L((0.32, 0.54), (0.46, 0.68), (0.7, 0.42))
    elif name == "clipboardx":
        R(0.18, 0.16, 0.82, 0.9, 0.06)
        R(0.36, 0.08, 0.64, 0.22, 0.04)
        L((0.36, 0.42), (0.64, 0.7))
        L((0.64, 0.42), (0.36, 0.7))
    elif name == "check":
        C(0.5, 0.5, 0.38)
        L((0.32, 0.52), (0.45, 0.65), (0.69, 0.38))
    elif name == "warning":
        L((0.5, 0.12), (0.92, 0.86), (0.08, 0.86), (0.5, 0.12))
        L((0.5, 0.4), (0.5, 0.62))
        C(0.5, 0.75, 0.04, True)
    elif name == "gauge":
        arc(0.5, 0.62, 0.4, 180, 360)
        L((0.1, 0.62), (0.9, 0.62))
        L((0.5, 0.62), (0.72, 0.38))
        C(0.5, 0.62, 0.06, True)
    elif name == "plus":
        R(0.12, 0.12, 0.88, 0.88, 0.16)
        L((0.5, 0.3), (0.5, 0.7))
        L((0.3, 0.5), (0.7, 0.5))
    elif name == "userclock":
        C(0.36, 0.28, 0.14)
        arc(0.36, 0.86, 0.28, 180, 290)
        C(0.7, 0.68, 0.2)
        L((0.7, 0.58), (0.7, 0.68), (0.78, 0.74))
    elif name == "arrowin":
        L((0.42, 0.12), (0.86, 0.12), (0.86, 0.88), (0.42, 0.88))
        L((0.1, 0.5), (0.64, 0.5))
        L((0.48, 0.34), (0.64, 0.5), (0.48, 0.66))
    elif name == "percent":
        C(0.28, 0.28, 0.12)
        C(0.72, 0.72, 0.12)
        L((0.78, 0.16), (0.22, 0.84))
    elif name == "sun":
        C(0.5, 0.5, 0.18)
        for k in range(8):
            a = k * math.pi / 4
            L((0.5 + 0.3 * math.cos(a), 0.5 + 0.3 * math.sin(a)), (0.5 + 0.42 * math.cos(a), 0.5 + 0.42 * math.sin(a)))
    elif name == "list":
        for y in (0.24, 0.5, 0.76):
            C(0.16, y, 0.05, True)
            L((0.32, y), (0.88, y))
    elif name == "filter":
        L((0.1, 0.16), (0.9, 0.16), (0.58, 0.52), (0.58, 0.86), (0.42, 0.76), (0.42, 0.52), (0.1, 0.16))
    elif name == "reset":
        arc(0.5, 0.52, 0.34, 210, 500)
        L((0.12, 0.22), (0.2, 0.36), (0.36, 0.3))
    elif name == "pulse":
        L((0.04, 0.56), (0.3, 0.56), (0.4, 0.28), (0.52, 0.82), (0.62, 0.44), (0.7, 0.56), (0.96, 0.56))
    elif name == "heartpulse":
        _heart(d, cx, cy - s * 0.02, s * 0.86, col)
        _line(d, [P(0.18, 0.5), P(0.36, 0.5), P(0.44, 0.34), P(0.54, 0.66), P(0.62, 0.46), P(0.68, 0.5), P(0.82, 0.5)], w, WHITE_RGBA)
    elif name == "bulb":
        C(0.5, 0.4, 0.26)
        L((0.4, 0.74), (0.6, 0.74))
        L((0.42, 0.86), (0.58, 0.86))
    else:
        raise KeyError(name)


WHITE_RGBA = (255, 255, 255, 255)


def _heart(d, cx, cy, s, col):
    pts = []
    for k in range(200):
        t = 2 * math.pi * k / 200
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x / 34 * s, cy - y / 34 * s - s * 0.04))
    d.polygon(pts, fill=col)


# ------------------------------------------------------------------ primitives
def shadow_card(img, box, radius, fill=WHITE, blur=10, alpha=34, dy=3):
    x0, y0, x1, y1 = sc(*box)
    m = int(blur * S * 2 + dy * S)
    cx0, cy0 = max(0, x0 - m), max(0, y0 - m)
    cx1, cy1 = min(img.size[0], x1 + m), min(img.size[1], y1 + m)
    sh = Image.new("RGBA", (cx1 - cx0, cy1 - cy0), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0 - cx0, y0 - cy0 + dy * S, x1 - cx0, y1 - cy0 + dy * S), radius * S, fill=(33, 43, 50, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur * S / 2))
    img.alpha_composite(sh, (cx0, cy0))
    ImageDraw.Draw(img).rounded_rectangle((x0, y0, x1, y1), radius * S, fill=rgb(fill), outline=rgb("#DDE3E6"), width=max(1, S // 2))


def text(d, xy, s, fnt, col, anchor="la", spacing=0):
    x, y = xy
    if spacing:
        for ch in s:
            d.text((x * S, y * S), ch, font=fnt, fill=col, anchor=anchor)
            x += fnt.getlength(ch) / S + spacing
        return x
    d.text((x * S, y * S), s, font=fnt, fill=col, anchor=anchor)
    return x + fnt.getlength(s) / S


def fit(s, fnt, maxw):
    while fnt.getlength(s) / S > maxw and len(s) > 4:
        s = s[:-2].rstrip() + "\u2026"
    return s


def gradient_banner(img, box, radius):
    x0, y0, x1, y1 = sc(*box)
    w, h = x1 - x0, y1 - y0
    g = Image.new("RGBA", (w, h))
    stops = [(0.0, rgb(NHS_DARK_BLUE)), (0.55, rgb(NHS_BLUE)), (1.0, rgb(NHS_BRIGHT_BLUE))]
    gd = ImageDraw.Draw(g)
    for x in range(w):
        t = x / max(1, w - 1)
        for (ta, ca), (tb, cb) in zip(stops, stops[1:]):
            if ta <= t <= tb:
                u = (t - ta) / (tb - ta)
                c = tuple(int(ca[i] + (cb[i] - ca[i]) * u) for i in range(3)) + (255,)
                break
        gd.line([(x, 0), (x, h)], fill=c)
    # decoration: faint cross pattern, ECG pulse and a hospital silhouette on the right
    deco = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(deco)
    unit = h / 100
    for i, (fx, fy, fs) in enumerate([(0.62, 0.22, 10), (0.70, 0.72, 7), (0.80, 0.18, 6), (0.93, 0.78, 9), (0.57, 0.80, 6), (0.88, 0.40, 5)]):
        cx, cy, a = fx * w, fy * h, fs * unit
        dd.rounded_rectangle((cx - a, cy - a / 3, cx + a, cy + a / 3), a / 6, fill=(255, 255, 255, 30))
        dd.rounded_rectangle((cx - a / 3, cy - a, cx + a / 3, cy + a), a / 6, fill=(255, 255, 255, 30))
    pts, base = [], h * 0.62
    xs = [0.50, 0.66, 0.69, 0.715, 0.74, 0.76, 0.78, 0.86, 0.88, 0.90, 0.915, 0.93, 1.0]
    ys = [0, 0, -0.10, 0.18, -0.42, 0.30, 0, 0, -0.06, 0.12, -0.26, 0, 0]
    for fx, fy in zip(xs, ys):
        pts.append((fx * w, base + fy * h))
    dd.line(pts, fill=(65, 182, 230, 150), width=int(3.2 * S), joint="curve")
    # hospital silhouette
    bx, by, bw, bh = w * 0.80, h * 0.30, w * 0.11, h * 0.70
    dd.rectangle((bx, by + bh * 0.18, bx + bw, h), fill=(255, 255, 255, 26))
    dd.rectangle((bx + bw * 0.28, by, bx + bw * 0.72, h), fill=(255, 255, 255, 30))
    cxx, cyy, a = bx + bw * 0.5, by + bh * 0.16, bh * 0.08
    dd.rectangle((cxx - a, cyy - a / 3, cxx + a, cyy + a / 3), fill=(255, 255, 255, 120))
    dd.rectangle((cxx - a / 3, cyy - a, cxx + a / 3, cyy + a), fill=(255, 255, 255, 120))
    for r_ in range(3):
        for c_ in range(2):
            wx = bx + bw * (0.06 + c_ * 0.78)
            wy = by + bh * (0.34 + r_ * 0.18)
            dd.rectangle((wx, wy, wx + bw * 0.12, wy + bh * 0.08), fill=(255, 255, 255, 40))
    g.alpha_composite(deco)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius * S, fill=255)
    img.paste(g, (x0, y0), mask)


# ------------------------------------------------------------------ page
def draw_page(tool, page_idx):
    L = PG.LAYOUT[tool]
    key, nav_label, nav_icon, title, subtitle = PG.PAGES[page_idx]
    W, H = L["W"], L["H"]
    img = Image.new("RGBA", (W * S, H * S), rgb(NHS_PALE_GREY))
    d = ImageDraw.Draw(img)
    # ---- navigation rail
    d.rectangle(sc(0, 0, L["rail"], H), fill=rgb(NHS_BLUE))
    e = L["emblem"]
    ex, ey = (L["rail"] - e) / 2, (L["nav_y0"] - e) / 2 - 4
    d.rounded_rectangle(sc(ex, ey, ex + e, ey + e), radius=12 * S, fill=rgb(WHITE))
    icon(d, "heartpulse", (ex + e / 2) * S, (ey + e / 2) * S, e * 0.78 * S, rgb(NHS_BLUE))
    nav = PG.nav_rects(tool)
    for i, (pk, lab, ic, _, _) in enumerate(PG.PAGES):
        x0, y0, x1, y1 = nav[i]
        active = i == page_idx
        if active:
            d.rounded_rectangle(sc(8, y0 + 6, L["rail"] - 8, y1 - 6), radius=12 * S, fill=rgb(NHS_DARK_BLUE))
            d.rounded_rectangle(sc(0, y0 + 18, 4, y1 - 18), radius=2 * S, fill=rgb(WHITE))
        col = rgb(WHITE) if active else (255, 255, 255, 205)
        isz = 34 if tool == "pbi" else 30
        icon(d, ic, (L["rail"] / 2) * S, (y0 + (36 if tool == "pbi" else 32)) * S, isz * S, col)
        if tool == "pbi":   # Tableau draws the caption on its navigation button instead
            text(d, (L["rail"] / 2, y0 + 74), lab, font("SemiBold" if active else "Medium", 13.5), col, anchor="mm")
    if tool == "pbi":
        y0 = H - 108
        icon(d, "reset", (L["rail"] / 2) * S, (y0 + 30) * S, 28 * S, (255, 255, 255, 205))
        text(d, (L["rail"] / 2, y0 + 64), "Reset filters", font("Medium", 12), (255, 255, 255, 205), anchor="mm")
    # ---- banner
    by0, by1 = L["banner"]
    gradient_banner(img, (L["x0"], by0, L["x1"], by1), 16 if tool == "pbi" else 14)
    d = ImageDraw.Draw(img)
    bx = L["x0"] + (30 if tool == "pbi" else 24)
    h = by1 - by0
    text(d, (bx, by0 + h * 0.15), PG.EYEBROW, font("SemiBold", L["eyebrow_px"]), (255, 255, 255, 215), spacing=0.6)
    text(d, (bx, by0 + h * 0.30), title, font("Bold", L["title_px"]), rgb(WHITE))
    text(d, (bx, by0 + h * 0.70), subtitle, font("Regular", L["sub_px"]), (255, 255, 255, 230))
    # ---- filter strip
    fx0, fy0, fx1, fy1 = PG.filter_rect(tool)
    shadow_card(img, (fx0, fy0, fx1, fy1), 12, blur=8, alpha=22)
    d = ImageDraw.Draw(img)
    fh = fy1 - fy0
    icon(d, "filter", (fx0 + 26) * S, (fy0 + fh / 2) * S, (18 if tool == "pbi" else 15) * S, rgb(NHS_BLUE))
    text(d, (fx0 + 44, fy0 + fh / 2), "FILTERS", font("SemiBold", 12 if tool == "pbi" else 10.5), rgb(NHS_BLUE), anchor="lm")
    hint = ("Click a bar or row to cross-filter  \u00b7  Ctrl+click the rail in Desktop"
            if tool == "pbi" else "Click a bar to filter this page (click again to clear)  \u00b7  use the tabs below to change page")
    if key == "overview" and tool == "tab":
        hint = "Trust-wide view of the latest month  \u00b7  open a page on the left for site filters and detail"
    text(d, (fx1 - 20, fy0 + fh / 2), hint, font("Regular", 12 if tool == "pbi" else 10.5), rgb(NHS_MID_GREY), anchor="rm")
    # ---- KPI tiles
    tiles = PG.TILES[key]
    for (tk, lab, ic, foot), r in zip(tiles, PG.tile_rects(tool, len(tiles))):
        x0, y0, x1, y1 = r
        shadow_card(img, r, L["radius"])
        d = ImageDraw.Draw(img)
        ph = 24 if tool == "pbi" else 20
        maxw = (x1 - x0) - (80 if tool == "pbi" else 66)
        px = L["pill_px"]
        while True:   # shrink the pill text (never truncate) until pill + icon fit the tile
            pf = font("SemiBold", px)
            pw = pf.getlength(lab) / S + len(lab) * 0.5 + 20
            if pw <= maxw or px < 8:
                break
            px -= 0.5
        d.rounded_rectangle(sc(x0 + 12, y0 + 12, x0 + 12 + pw, y0 + 12 + ph), radius=ph / 2 * S, fill=rgb(NHS_BLUE))
        text(d, (x0 + 22, y0 + 12 + ph / 2 + 1), lab, pf, rgb(WHITE), anchor="lm", spacing=0.5)
        cr = 25 if tool == "pbi" else 20
        ccx, ccy = x1 - 14 - cr, y0 + 12 + cr
        d.ellipse(sc(ccx - cr, ccy - cr, ccx + cr, ccy + cr), fill=rgb(TINT_BLUE))
        icon(d, ic, ccx * S, ccy * S, cr * 1.1 * S, rgb(NHS_BLUE))
        foot = PG.TILE_FOOT_TABLEAU.get(tk, foot) if tool == "tab" else foot
        ff = font("Regular", L["tile_foot_px"])
        text(d, ((x0 + x1) / 2, y1 - (16 if tool == "pbi" else 13)), fit(foot, ff, x1 - x0 - 24), ff, rgb(NHS_MID_GREY), anchor="mm")
    # ---- cards
    for ck, ctitle, csub, pos in PG.CARDS[key]:
        if tool == "tab":
            csub = PG.TAB_SUBTITLE.get(ck, csub)
        r = PG.card_rect(tool, pos)
        x0, y0, x1, y1 = r
        shadow_card(img, r, L["radius"])
        d = ImageDraw.Draw(img)
        story = ck.endswith("_story")
        if story:
            d.rounded_rectangle(sc(x0, y0, x0 + 6, y1), radius=3 * S, fill=rgb(NHS_BLUE))
            icon(d, "bulb", (x1 - 30) * S, (y0 + 26) * S, 24 * S, rgb(NHS_BLUE))
        else:
            d.rounded_rectangle(sc(x0 + 16, y0 + 15, x0 + 20, y0 + 15 + L["card_title_px"] * 1.25), radius=2 * S, fill=rgb(NHS_BLUE))
        tx = x0 + (28 if not story else 24)
        tf = font("SemiBold", L["card_title_px"])
        text(d, (tx, y0 + 13), fit(ctitle, tf, x1 - tx - 20), tf, rgb(TEXT))
        sf = font("Regular", L["card_sub_px"])
        text(d, (tx, y0 + 15 + L["card_title_px"] * 1.35), fit(csub, sf, x1 - tx - 20), sf, rgb(NHS_MID_GREY))
    # ---- footer
    text(d, (L["x0"] + 2, L["footer"] + 8 if tool == "pbi" else L["footer"] + 6), PG.FOOTER,
         font("Regular", 11.5 if tool == "pbi" else 10), rgb(NHS_MID_GREY), anchor="lm")
    out = img.resize((W, H), Image.LANCZOS).convert("RGB")
    return out


def main():
    od = {"pbi": os.path.join(ROOT, "powerbi", "backgrounds"), "tab": os.path.join(ROOT, "tableau", "images")}
    for tool, folder in od.items():
        os.makedirs(folder, exist_ok=True)
        for i, p in enumerate(PG.PAGES):
            im = draw_page(tool, i)
            fn = os.path.join(folder, f"{tool}_{p[0]}.png")
            im.save(fn, optimize=True)
    print("backgrounds:", ", ".join(sorted(os.listdir(od["pbi"]) + os.listdir(od["tab"]))))


if __name__ == "__main__":
    main()
