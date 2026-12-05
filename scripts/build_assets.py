#!/usr/bin/env python3
"""Build the theme-paired SVG cards in ../assets used by the profile README.

Every word is shaped with HarfBuzz and outlined to vector paths, so each card
renders identically on macOS, Windows, Linux and mobile, and no line can
overflow its box. Each card is written twice: <name>-dark.svg and
<name>-light.svg, which the README pairs with <picture>.

    pip install fonttools uharfbuzz
    python scripts/build_assets.py

To change a number or a line of copy, edit it in this file and re-run.

The hero carries the live visitor count, so it is served by api/hero.js on
Vercel rather than from ./assets. This script exports what that function
needs to api/_hero-template.json: the hero with a gap where its top-right
status cluster goes, plus the pieces it assembles there on every request.
"""
import base64
import io
import json
import math
import re
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
W = 840
# Square head-and-shoulders crop, embedded in the hero (SVG images can't load URLs).
AVATAR = base64.b64encode((ROOT / "avatar.jpg").read_bytes()).decode()


# ── type ────────────────────────────────────────────────────────────────────

class Font:
    def __init__(self, key, file, wght=None):
        tt = TTFont(ROOT / "fonts" / file)
        if wght is not None and "fvar" in tt:
            tt = instancer.instantiateVariableFont(tt, {"wght": wght})
        buf = io.BytesIO()
        tt.save(buf)
        data = buf.getvalue()
        self.key = key
        self.tt = TTFont(io.BytesIO(data))
        self.hb = hb.Font(hb.Face(data))
        self.upm = self.tt["head"].unitsPerEm
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.paths = {}

    def shape(self, s, feat=None):
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True, **(feat or {})})
        return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def outline(self, gid):
        if gid not in self.paths:
            pen = SVGPathPen(self.glyphs, ntos=lambda v: str(round(v)))
            self.glyphs[self.order[gid]].draw(pen)
            self.paths[gid] = pen.getCommands()
        return self.paths[gid]

    def width(self, s, size, ls=0, feat=None):
        g = self.shape(s, feat)
        return sum(a for _, a, _, _ in g) * size / self.upm + ls * max(len(g) - 1, 0)


F = {
    "sans": Font("a", "Geist.ttf", 400),
    "sans5": Font("b", "Geist.ttf", 500),
    "sans6": Font("c", "Geist.ttf", 600),
    "sans7": Font("d", "Geist.ttf", 700),
    "mono": Font("m", "GeistMono.ttf", 400),
    "mono5": Font("n", "GeistMono.ttf", 500),
    "serif": Font("s", "InstrumentSerif-Italic.ttf"),
}
TNUM = {"tnum": True}


def measure(s, font="sans", size=14, ls=0, feat=None):
    return F[font].width(s, size, ls, feat)


def wrap(s, font, size, maxw, ls=0):
    lines, cur = [], ""
    for word in s.split(" "):
        trial = f"{cur} {word}".strip()
        if not cur or measure(trial, font, size, ls) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines += [cur] if cur else []
    return [re.sub(r"\s+[·—]$", "", ln) for ln in lines]


def n(v):
    """Compact number formatting for coordinates."""
    v = round(v, 2)
    return str(int(v)) if v == int(v) else f"{v:g}"


# ── themes ──────────────────────────────────────────────────────────────────
# Dark matches GitHub's dark canvas; light matches GitHub's light canvas.
# a1/a2/a3 carry the brand gradient (violet → blue → cyan) from the old header.

THEMES = {
    "dark": dict(
        card0="#121923", card1="#0d1117", surface="#161b22", surface2="#1c232c",
        border="#30363d", hair="#262c35", fg="#e6edf3", fg2="#9198a1", fg3="#6e7681",
        a1="#a78bfa", a2="#60a5fa", a3="#22d3ee", onbrand="#ffffff",
        green="#3fb950", amber="#d29922", blue="#58a6ff",
        gold="#e3b341", silver="#b1bac4", glow=0.20, grid=0.09, strand=0.16,
    ),
    "light": dict(
        card0="#ffffff", card1="#f6f8fa", surface="#f6f8fa", surface2="#eef1f4",
        border="#d0d7de", hair="#e4e8ec", fg="#1f2328", fg2="#59636e", fg3="#818b98",
        a1="#7c3aed", a2="#2563eb", a3="#0891b2", onbrand="#ffffff",
        green="#1a7f37", amber="#9a6700", blue="#0969da",
        gold="#b08800", silver="#8c959f", glow=0.09, grid=0.11, strand=0.18,
    ),
}

# ── motion ──────────────────────────────────────────────────────────────────
# Everything is CSS so prefers-reduced-motion can switch it off. Elements
# that animate in rest visible, so a static render shows the finished state.

CSS = """
.r{animation:rise .9s cubic-bezier(.2,.7,.2,1) both}
@keyframes rise{from{opacity:0;transform:translateY(10px)}}
.fade{animation:fade 1.2s ease-out both}
@keyframes fade{from{opacity:0}}
.ping{transform-box:fill-box;transform-origin:center;animation:ping 2.4s cubic-bezier(0,0,.2,1) infinite}
@keyframes ping{0%{transform:scale(1);opacity:.75}75%,100%{transform:scale(2.8);opacity:0}}
.flow{animation:flow 1.4s linear infinite}
@keyframes flow{to{stroke-dashoffset:-20}}
.pk{animation:pk 4s cubic-bezier(.45,0,.55,1) infinite}
@keyframes pk{from{stroke-dashoffset:3}to{stroke-dashoffset:-101}}
.pkt{animation:pkt 4s cubic-bezier(.45,0,.55,1) infinite}
@keyframes pkt{from{stroke-dashoffset:10}to{stroke-dashoffset:-94}}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 48s linear infinite}
.spinr{transform-box:fill-box;transform-origin:center;animation:spin 72s linear infinite reverse}
@keyframes spin{to{transform:rotate(360deg)}}
.breathe{transform-box:fill-box;transform-origin:center;animation:breathe 4.8s ease-in-out infinite}
@keyframes breathe{0%,100%{opacity:.55;transform:scale(.94)}50%{opacity:1;transform:scale(1.04)}}
.blink{animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.sweep{animation:sweep 7s cubic-bezier(.6,0,.4,1) infinite}
@keyframes sweep{0%{transform:translateX(0);opacity:0}12%,80%{opacity:1}100%{transform:translateX(var(--d,640px));opacity:0}}
.nudge{animation:nudge 2.4s ease-in-out infinite}
@keyframes nudge{0%,100%{transform:none}50%{transform:translate(2px,-2px)}}
.draw{animation:draw 2.2s cubic-bezier(.4,0,.2,1) both}
@keyframes draw{from{stroke-dashoffset:100}}
.grow{transform-box:fill-box;transform-origin:bottom;animation:grow 1.1s cubic-bezier(.2,.7,.2,1) both}
@keyframes grow{from{transform:scaleY(0)}}
.lit{animation:lit 4s ease-in-out infinite}
@keyframes lit{0%,100%{opacity:.35}8%,22%{opacity:1}40%{opacity:.35}}
.tk{opacity:0;animation:tk 10s cubic-bezier(.2,.7,.2,1) infinite}
.tk2{animation-delay:5s}
@keyframes tk{0%{opacity:0;transform:translateY(14px)}6%,44%{opacity:1;transform:none}50%,100%{opacity:0;transform:translateY(-14px)}}
.wave{animation:wave 9s linear infinite}
.growx{transform-box:fill-box;transform-origin:left;animation:growx 1s cubic-bezier(.2,.7,.2,1) both}
@keyframes growx{from{transform:scaleX(0)}}
@keyframes wave{to{transform:translateX(-280px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.tk1{opacity:1}.pk,.pkt{opacity:0}}
"""


# ── document ────────────────────────────────────────────────────────────────

class Svg:
    def __init__(self, theme, w, h, label):
        self.t = THEMES[theme]
        self.theme = theme
        self.w, self.h, self.label = w, h, label
        self.defs, self.body, self.glyphs = [], [], {}
        self.k = 0

    def id(self, prefix="i"):
        self.k += 1
        return f"{prefix}{self.k}"

    def add(self, *parts):
        self.body.extend(parts)

    def text(self, x, y, s, font="sans", size=14, fill=None, anchor="start",
             ls=0, op=None, feat=None, attrs=""):
        """Outline a single line of text. Returns the SVG string (not added)."""
        f = F[font]
        sc = size / f.upm
        glyphs = f.shape(s, feat)
        lsu = ls / sc
        total = sum(a for _, a, _, _ in glyphs) + lsu * max(len(glyphs) - 1, 0)
        if anchor == "middle":
            x -= total * sc / 2
        elif anchor == "end":
            x -= total * sc
        pen, uses = 0.0, []
        for gid, adv, xo, yo in glyphs:
            d = f.outline(gid)
            if d:
                key = f"{f.key}{gid}"
                self.glyphs[key] = d
                y_attr = f' y="{round(yo)}"' if yo else ""
                uses.append(f'<use href="#{key}" x="{round(pen + xo)}"{y_attr}/>')
            pen += adv + lsu
        fill = self.t["fg"] if fill is None else fill
        o = f' opacity="{op}"' if op is not None else ""
        return (f'<g transform="translate({n(x)} {n(y)}) scale({sc:.5f} {-sc:.5f})" '
                f'fill="{fill}"{o}{attrs}>{"".join(uses)}</g>')

    def t_(self, *a, **kw):
        self.add(self.text(*a, **kw))

    def runs(self, x, y, parts, anchor="start"):
        """Inline runs: [(text, font, size, fill[, ls])]. Returns total width."""
        widths = [measure(p[0], p[1], p[2], p[4] if len(p) > 4 else 0) for p in parts]
        total = sum(widths)
        if anchor == "middle":
            x -= total / 2
        elif anchor == "end":
            x -= total
        out = []
        for p, w in zip(parts, widths):
            out.append(self.text(x, y, p[0], p[1], p[2], p[3], ls=p[4] if len(p) > 4 else 0))
            x += w
        self.add("".join(out))
        return total

    def lin(self, x1, y1, x2, y2, stops, op=1):
        gid = self.id("g")
        st = "".join(f'<stop offset="{n(o)}" stop-color="{c}"' +
                     (f' stop-opacity="{a}"' if a != 1 else "") + "/>"
                     for o, c, a in stops)
        self.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" '
                         f'x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}">{st}</linearGradient>')
        return f"url(#{gid})"

    def brand(self, x1, y1, x2, y2):
        t = self.t
        return self.lin(x1, y1, x2, y2, [(0, t["a1"], 1), (0.5, t["a2"], 1), (1, t["a3"], 1)])

    def radial(self, cx, cy, r, color, op):
        gid = self.id("r")
        self.defs.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{n(cx)}" '
                         f'cy="{n(cy)}" r="{n(r)}"><stop stop-color="{color}" stop-opacity="{op}"/>'
                         f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
        return f"url(#{gid})"

    def render(self):
        label = escape(self.label, quote=True)
        glyphs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in sorted(self.glyphs.items()))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{label}">'
                f'<title>{label}</title><style>{" ".join(CSS.split())}</style>'
                f'<defs>{glyphs}{"".join(self.defs)}</defs>{"".join(self.body)}</svg>')


# ── primitives ──────────────────────────────────────────────────────────────

def card(s, glows=(), grid=None, r=16, w=None):
    """Card surface with optional radial glows and a fading dot grid."""
    t = s.t
    cw = w or s.w
    bg = s.lin(0, 0, 0, s.h, [(0, t["card0"], 1), (1, t["card1"], 1)])
    clip = s.id("c")
    s.defs.append(f'<clipPath id="{clip}"><rect x="1" y="1" width="{cw - 2}" '
                  f'height="{s.h - 2}" rx="{r - 1}"/></clipPath>')
    s.add(f'<rect x=".5" y=".5" width="{cw - 1}" height="{s.h - 1}" rx="{r}" fill="{bg}"/>')
    inner = []
    for cx, cy, rad, key, k in glows:
        inner.append(f'<rect width="{s.w}" height="{s.h}" '
                     f'fill="{s.radial(cx, cy, rad, t[key], t["glow"] * k)}"/>')
    if grid:
        cx, cy, rad = grid
        pat, mask = s.id("p"), s.id("m")
        s.defs.append(f'<pattern id="{pat}" width="18" height="18" patternUnits="userSpaceOnUse">'
                      f'<circle cx="1" cy="1" r=".9" fill="{t["fg"]}" opacity="{t["grid"]}"/></pattern>'
                      f'<mask id="{mask}"><rect width="{s.w}" height="{s.h}" '
                      f'fill="{s.radial(cx, cy, rad, "#fff", 1)}"/></mask>')
        inner.append(f'<rect width="{s.w}" height="{s.h}" fill="url(#{pat})" mask="url(#{mask})"/>')
    if inner:
        s.add(f'<g clip-path="url(#{clip})">{"".join(inner)}</g>')
    s.add(f'<rect x=".5" y=".5" width="{cw - 1}" height="{s.h - 1}" rx="{r}" '
          f'fill="none" stroke="{t["border"]}"/>')
    return clip


ICON_CACHE = {}


def icon(s, name, x, y, size, color, sw=1.6, brand=False):
    """Lucide (stroke) or Simple Icons (fill) glyph, drawn at size px."""
    key = ("brands" if brand else "lucide", name)
    if key not in ICON_CACHE:
        src = (ROOT / "icons" / key[0] / f"{name}.svg").read_text()
        src = re.sub(r"<!--.*?-->|<title>.*?</title>", "", src, flags=re.S)
        inner = re.search(r"<svg[^>]*>(.*)</svg>", src, re.S).group(1)
        ICON_CACHE[key] = re.sub(r"\s+", " ", inner).replace(" />", "/>").strip()
    sc = size / 24
    if brand:
        return (f'<g transform="translate({n(x)} {n(y)}) scale({sc:.4f})" fill="{color}">'
                f'{ICON_CACHE[key]}</g>')
    return (f'<g transform="translate({n(x)} {n(y)}) scale({sc:.4f})" fill="none" '
            f'stroke="{color}" stroke-width="{n(sw / sc)}" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICON_CACHE[key]}</g>')


def pill(s, x, y, label, font="sans5", size=12, h=26, pad=12, fill=None, stroke=None,
         color=None, dot=None, ping=False, anchor="start", ls=0):
    """Rounded chip. Returns its width."""
    t = s.t
    tw = measure(label, font, size, ls)
    lead = 14 if dot else 0
    w = tw + pad * 2 + lead
    if anchor == "end":
        x -= w
    elif anchor == "middle":
        x -= w / 2
    s.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{h}" rx="{h / 2}" '
          f'fill="{fill or t["surface"]}" stroke="{stroke or t["border"]}"/>')
    if dot:
        cx, cy = x + pad + 3.5, y + h / 2
        if ping:
            s.add(f'<circle class="ping" cx="{n(cx)}" cy="{n(cy)}" r="3.5" fill="{dot}"/>')
        s.add(f'<circle cx="{n(cx)}" cy="{n(cy)}" r="3.5" fill="{dot}"/>')
    s.t_(x + pad + lead, y + h / 2 + size * 0.36, label, font, size, color or t["fg"], ls=ls)
    return w


def packet(s, d, color, dur=4, delay=0, width=3.2, trail=True):
    """A glowing dot that travels along path d (normalised with pathLength)."""
    style = f' style="animation-duration:{dur}s;animation-delay:{delay}s"'
    out = []
    if trail:
        out.append(f'<path class="pkt" d="{d}" pathLength="100" fill="none" stroke="{color}" '
                   f'stroke-width="{n(width * 0.7)}" stroke-linecap="round" stroke-opacity=".35" '
                   f'stroke-dasharray="7 200"{style}/>')
    out.append(f'<path class="pk" d="{d}" pathLength="100" fill="none" stroke="{color}" '
               f'stroke-width="{n(width)}" stroke-linecap="round" stroke-dasharray="0.01 200"{style}/>')
    s.add("".join(out))


def arrow_ne(s, x, y, color, size=12):
    s.add(f'<g class="nudge"><path d="M{n(x)} {n(y + size)} L{n(x + size)} {n(y)} '
          f'M{n(x + 3)} {n(y)} H{n(x + size)} V{n(y + size - 3)}" fill="none" stroke="{color}" '
          f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></g>')


CARDS = {}


def cardfn(name):
    def reg(fn):
        CARDS[name] = fn
        return fn
    return reg


def runs_str(s, x, y, parts):
    """Like Svg.runs but returns (svg, width) instead of adding."""
    out, x0 = [], x
    for p in parts:
        ls = p[4] if len(p) > 4 else 0
        out.append(s.text(x, y, p[0], p[1], p[2], p[3], ls=ls))
        x += measure(p[0], p[1], p[2], ls)
    return "".join(out), x - x0


# ── 01 hero ─────────────────────────────────────────────────────────────────

TICKER = [
    [("$100M+", "fg"), (" ARR managed", "fg2"), (" • ", "a1"), ("4", "fg"),
     (" USPTO Patents", "fg2"), (" • ", "a1"), ("100+", "fg"), (" Releases", "fg2")],
    [("Group PM Director", "fg"), (" @ ", "fg2"), ("HCL Software", "fg"), (" • ", "a1"),
     ("5", "fg"), (" Ventures Built", "fg2")],
]


def hero_base(theme):
    """The hero minus its status cluster, which api/hero.js fills in live."""
    s = Svg(theme, W, 336,
            "Abdul Wasey. Product Leader | AI Inventor | Entrepreneur. Group Manager (Associate "
            "Director) & AI R&D Lead at HCL Software, 9+ years in enterprise tech across 4 continents. "
            "$100M+ ARR managed • 4 USPTO Patents • 100+ Releases. Group PM Director @ HCL Software • "
            "5 Ventures Built. Open to AI PM leadership roles.__VISITORS__")
    t = s.t
    cx, cy, core = 688, 186, 46
    card(s, glows=[(730, 30, 430, "a1", 1.0), (520, 360, 320, "a3", 0.65)], grid=(cx, cy, 230))

    # signal strands: many inputs converge on one engine
    strands = []
    for i, y0 in enumerate([88, 118, 150, 186, 222, 256, 290]):
        ang = math.radians(-62 + i * 20.6)
        ex, ey = cx + core * math.cos(ang), cy + core * math.sin(ang)
        c2x, c2y = cx + 110 * math.cos(ang), cy + 110 * math.sin(ang)
        strands.append(f"M840 {y0} C800 {y0} {n(c2x)} {n(c2y)} {n(ex)} {n(ey)}")
    s.add(f'<g fill="none" stroke="{t["fg"]}" stroke-opacity="{t["strand"]}" stroke-width="1">' +
          "".join(f'<path d="{d}"/>' for d in strands) + "</g>")

    # rings
    s.add(f'<circle cx="{cx}" cy="{cy}" r="106" fill="none" stroke="{t["border"]}" stroke-opacity=".7"/>')
    s.add(f'<circle class="spinr" cx="{cx}" cy="{cy}" r="82" fill="none" stroke="{t["fg3"]}" '
          f'stroke-opacity=".55" stroke-dasharray="1 5"/>')
    s.add(f'<circle class="spin" cx="{cx}" cy="{cy}" r="60" fill="none" stroke="{t["fg2"]}" '
          f'stroke-opacity=".45" stroke-dasharray="10 6 2 6"/>')
    orbit = "".join(
        f'<circle cx="{n(cx + 82 * c)}" cy="{n(cy + 82 * d)}" r="3.6" fill="{t[k]}"/>'
        for c, d, k in [(0.7071, -0.7071, "a1"), (0.7071, 0.7071, "a2"),
                        (-0.7071, 0.7071, "a3"), (-0.7071, -0.7071, "fg2")])
    s.add(f'<g class="spin" style="animation-duration:36s">{orbit}</g>')

    # packets along the strands, then out along the exit line to the ticker
    for i, d in enumerate(strands):
        packet(s, d, t[("a1", "a2", "a3")[i % 3]], dur=3.4 + (i % 4) * 0.45, delay=-i * 0.7, width=3)
    tx, ty, size = 78, 272.5, 14.5
    widest = max(sum(measure(p, "mono", size) for p, _ in line) for line in TICKER)
    bw = tx - 36 + widest + 34
    exit_d = f"M{cx - core} {cy} C{cx - 70} {cy} {cx - 86} 267 {n(36 + bw)} 267"
    s.add(f'<path d="{exit_d}" fill="none" stroke="{s.brand(36 + bw, 0, cx - core, 0)}" '
          f'stroke-width="1.4" stroke-opacity=".8"/>')
    packet(s, exit_d, t["a2"], dur=2.6, delay=-0.4, width=3.4)

    # engine core: the photo, ringed in the brand gradient
    s.add(f'<circle class="breathe" cx="{cx}" cy="{cy}" r="80" '
          f'fill="{s.radial(cx, cy, 80, t["a1"], 0.42)}"/>')
    face = s.id("f")
    s.defs.append(f'<clipPath id="{face}"><circle cx="{cx}" cy="{cy}" r="{core}"/></clipPath>')
    s.add(f'<circle cx="{cx}" cy="{cy}" r="{core}" fill="{t["surface"]}"/>'
          f'<image href="data:image/jpeg;base64,{AVATAR}" x="{cx - core}" y="{cy - core}" '
          f'width="{2 * core}" height="{2 * core}" clip-path="url(#{face})" '
          f'preserveAspectRatio="xMidYMid slice"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{core}" fill="none" '
          f'stroke="{s.brand(cx - core, cy - core, cx + core, cy + core)}" stroke-width="2"/>')

    # top row
    s.runs(36, 47.5, [("PRODUCT LEADER", "mono5", 11, t["fg2"], 1.3),
                      ("  |  ", "mono5", 11, t["fg3"], 1.3),
                      ("AI INVENTOR", "mono5", 11, t["fg2"], 1.3),
                      ("  |  ", "mono5", 11, t["fg3"], 1.3),
                      ("ENTREPRENEUR", "mono5", 11, t["fg2"], 1.3)])
    s.add("<!--CLUSTER-->")  # status pill + live visitors pill, placed by api/hero.js
    s.add(f'<line x1="36" y1="72.5" x2="804" y2="72.5" stroke="{t["hair"]}"/>')
    sw = s.lin(36, 0, 176, 0, [(0, t["a2"], 0), (0.5, t["a2"], 1), (1, t["a3"], 0)])
    s.add(f'<g class="sweep" style="--d:628px"><rect x="36" y="72" width="140" height="1.2" fill="{sw}"/></g>')

    # identity
    s.add('<g class="r">' + s.text(32, 154, "Abdul Wasey", "sans6", 72, t["fg"], ls=-3.2) + "</g>")
    s.add('<g class="r" style="animation-delay:.12s">' +
          s.text(36, 192, "Group Manager (Associate Director) & AI R&D Lead", "sans5", 17, t["fg"]) +
          runs_str(s, 36, 217, [("HCL Software", "sans5", 15, t["fg2"]),
                                ("  ·  ", "sans", 15, t["fg3"]),
                                ("9+ years in enterprise tech", "sans", 15, t["fg2"]),
                                ("  ·  ", "sans", 15, t["fg3"]),
                                ("4 continents", "sans", 15, t["fg2"])])[0] + "</g>")

    # command bar with the rotating headline
    s.add(f'<g class="r" style="animation-delay:.24s"><rect x="36" y="244" width="{n(bw)}" height="46" '
          f'rx="12" fill="{t["surface"]}" stroke="{t["border"]}"/>' +
          s.text(55, 273, "›", "mono5", 19, t["a1"]) + "</g>")
    for k, line in enumerate(TICKER, 1):
        body, w = runs_str(s, tx, ty, [(p, "mono", size, t[c]) for p, c in line])
        s.add(f'<g class="tk tk{k}">{body}<rect class="blink" x="{n(tx + w + 4)}" y="{ty - 12}" '
              f'width="7.5" height="15" rx="1" fill="{t["a1"]}"/></g>')
    s.add(f'<circle cx="{n(36 + bw)}" cy="267" r="2.6" fill="{t["a2"]}"/>')

    s.t_(804, 318, "awasey.vercel.app ↗", "mono", 11, t["fg3"], anchor="end")
    return s


# ── contact cards ───────────────────────────────────────────────────────────

CONTACTS = {
    "linkedin": ("LinkedIn", "in/awbilgrami", ("linkedin", True), ("#0a66c2", "#4c9be8")),
    "portfolio": ("Portfolio", "awasey.vercel.app", ("globe", False), ("a1", "a1")),
    "email": ("Email", "a.wasey40@gmail.com", ("gmail", True), ("#ea4335", "#ff6b5e")),
}


# Three-up rows carry their 8px gutter inside the first two images, so the
# README can place them with no whitespace at 33.65% / 33.65% / 32.69%: the row
# then spans exactly the hero's width at every screen size and never wraps.
ROW_GUTTER = 8


def contact_card(key, gutter):
    label, handle, (ic, is_brand), (c_light, c_dark) = CONTACTS[key]

    def build(theme):
        s = Svg(theme, 272 + gutter, 76, f"{label}: {handle}")
        t = s.t
        card(s, r=14, w=272)
        color = c_dark if theme == "dark" else c_light
        color = t.get(color, color)
        s.add(f'<rect x="16" y="16" width="44" height="44" rx="11" fill="{t["surface"]}" stroke="{t["border"]}"/>')
        s.add(icon(s, ic, 27, 27, 22, color, sw=1.7, brand=is_brand))
        s.t_(74, 35.5, label, "sans6", 15, t["fg"])
        s.t_(74, 56, handle, "mono", 12, t["fg2"])
        arrow_ne(s, 245, 18, t["fg3"], 9)
        return s
    return build


for _i, _k in enumerate(CONTACTS):
    CARDS[f"contact-{_k}"] = contact_card(_k, ROW_GUTTER if _i < 2 else 0)


# ── section headers ─────────────────────────────────────────────────────────

SECTIONS = [
    ("who", "01", "Who I am", "9+ yrs · 4 continents"),
    ("impact", "02", "Impact at a glance", "6 numbers"),
    ("principles", "03", "How I think about AI products", "5 principles"),
    ("thinking", "04", "What I'm thinking about", "thinking.yaml"),
    ("ship", "05", "What I ship", "2 platforms · 3 ventures"),
    ("toolkit", "06", "AI product toolkit", "5 disciplines"),
    ("career", "07", "Career progression", "2016 — now"),
    ("products", "08", "Enterprise products I've led", "7 products"),
    ("awards", "09", "Awards & recognition", "2022 — 2025"),
    ("activity", "10", "GitHub activity", "live"),
]


def section_header(num, title, meta):
    def build(theme):
        s = Svg(theme, W, 58, title)
        t = s.t
        s.t_(1, 37, num, "mono5", 13, t["a1"], ls=0.6)
        s.t_(36, 38, title, "sans6", 26, t["fg"], ls=-0.6)
        s.t_(W - 1, 37, meta, "mono", 11.5, t["fg3"], anchor="end", ls=0.2)
        s.add(f'<line x1="0" y1="54.5" x2="{W}" y2="54.5" stroke="{t["border"]}"/>')
        s.add(f'<rect x="0" y="53.5" width="120" height="2" fill="{s.brand(0, 0, 120, 0)}"/>')
        hl = s.lin(0, 0, 90, 0, [(0, t["fg"], 0), (0.5, t["fg"], 0.55), (1, t["fg"], 0)])
        s.add(f'<g class="sweep" style="--d:760px;animation-duration:9s"><rect x="0" y="54" '
              f'width="90" height="1" fill="{hl}"/></g>')
        return s
    return build


for _key, _num, _title, _meta in SECTIONS:
    CARDS[f"section-{_key}"] = section_header(_num, _title, _meta)


@cardfn("subhead-ventures")
def subhead_ventures(theme):
    s = Svg(theme, W, 34, "Other ventures")
    t = s.t
    w = measure("OTHER VENTURES", "mono5", 11.5, 1.6)
    s.t_(0, 21, "OTHER VENTURES", "mono5", 11.5, t["fg2"], ls=1.6)
    s.add(f'<line x1="{n(w + 14)}" y1="17.5" x2="{W}" y2="17.5" stroke="{t["hair"]}"/>')
    return s


def delay(sec):
    return f' style="animation-delay:{sec:.2f}s"'


def metric_row(s, x0, x1, y, items, num_size=24):
    """Evenly spaced (number, label) cells separated by hairlines."""
    t = s.t
    cw = (x1 - x0) / len(items)
    for i, (num, label) in enumerate(items):
        x = x0 + i * cw + (0 if i == 0 else 20)
        if i:
            s.add(f'<line x1="{n(x0 + i * cw)}" y1="{y - 22}" x2="{n(x0 + i * cw)}" y2="{y + 20}" '
                  f'stroke="{t["hair"]}"/>')
        s.add(f'<g class="r"{delay(0.15 + i * 0.07)}>' +
              s.text(x, y, num, "sans6", num_size, t["fg"], ls=-0.6, feat=TNUM) +
              s.text(x, y + 20, label, "sans", 12.5, t["fg2"]) + "</g>")


BRAND_COLORS = {
    # name: (light, dark)
    "nextdotjs": ("fg", "fg"), "typescript": ("#3178c6", "#4b9be8"), "claude": ("#d97757", "#e08a6c"),
    "postgresql": ("#4169e1", "#6b8cff"), "nestjs": ("#e0234e", "#f0476c"), "go": ("#00add8", "#29c4ec"),
    "timescale": ("#d4a017", "#fdb515"), "clickhouse": ("#c9a800", "#ffcc01"),
    "jira": ("#0052cc", "#4c9aff"), "confluence": ("#1868db", "#4c9aff"), "figma": ("#f24e1e", "#ff7262"),
    "miro": ("#050038", "#ffd02f"), "mixpanel": ("#7856ff", "#9b85ff"), "postman": ("#ff6c37", "#ff8a5c"),
    "react": ("#087ea4", "#61dafb"), "python": ("#3776ab", "#5a9fd4"), "nodedotjs": ("#5fa04e", "#7cc26a"),
    "docker": ("#2496ed", "#4aaaf5"), "kubernetes": ("#326ce5", "#5b8cf0"),
}


def brand_color(s, name):
    c = BRAND_COLORS[name][s.theme == "dark"]
    return s.t.get(c, c)


def chip_row(s, x, y, items, h=30, gap=8, size=12.5, maxx=None):
    """Chips with optional brand icon: items = [(label, icon_or_None)]. Returns end x."""
    t = s.t
    for label, ic in items:
        tw = measure(label, "sans5", size)
        lead = 22 if ic else 0
        w = tw + 24 + lead
        if maxx and x + w > maxx:
            break
        s.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{h}" rx="{h / 2}" '
              f'fill="{t["surface"]}" stroke="{t["border"]}"/>')
        if ic:
            s.add(icon(s, ic, x + 11, y + (h - 14) / 2, 14, brand_color(s, ic), brand=True))
        s.t_(x + 12 + lead, y + h / 2 + size * 0.36, label, "sans5", size, t["fg"])
        x += w + gap
    return x


# ── who: what I care about ──────────────────────────────────────────────────

CARE = [
    "How do you turn AI capability into $30M+ pipeline (not just a demo)?",
    "When should the AI decide, and when should a human stay in the loop?",
    "How do you build products that work for a Top 3 German Bank AND a D2C startup?",
    "What does product-market fit look like when the model is probabilistic?",
    "How do you scale across 4 continents without losing velocity?",
]


@cardfn("care")
def care(theme):
    s = Svg(theme, W, 262, "What I care about most: " + " ".join(CARE))
    t = s.t
    card(s, glows=[(800, 260, 300, "a2", 0.7)])
    q = s.lin(0, 40, 0, 230, [(0, t["a1"], 1), (1, t["a3"], 1)])
    s.add(s.text(818, 236, "?", "serif", 230, q, anchor="end", op=0.16 if theme == "dark" else 0.12))
    s.t_(28, 42, "What I care about most", "sans6", 15, t["fg"])
    s.t_(812, 42, "5 open questions", "mono", 11, t["fg3"], anchor="end")
    s.add(f'<line x1="28" y1="60.5" x2="812" y2="60.5" stroke="{t["hair"]}"/>')
    for i, line in enumerate(CARE):
        y = 96 + i * 36
        glyph = "└──" if i == len(CARE) - 1 else "├──"
        s.add(f'<g class="r"{delay(0.08 * i)}>' +
              s.text(28, y, glyph, "mono", 14, t["fg3"]) +
              s.text(72, y, line, "sans", 15, t["fg"]) + "</g>")
    return s


# ── 02 impact ───────────────────────────────────────────────────────────────

IMPACT = [
    ("$100M+", "ARR Managed", "AI/ML & Data Suite", "bars"),
    ("$75M+", "Leakage Prevented", "F500 US Bank (550% ROI)", "shield"),
    ("100+", "Releases Shipped", "6 Platforms Launched", "grid"),
    ("4", "USPTO Patents", "AI Engines Invented", "docs"),
    ("770", "GMAT Score", "99.9th Percentile", "gauge"),
    ("7,000+", "Children Educated", "Sir Syed Society", "people"),
]


def mini_viz(s, kind, x, y, c):
    """44×40 glyph whose bottom-right corner sits at (x, y)."""
    t = s.t
    if kind == "bars":
        out = []
        for i, h in enumerate([10, 16, 23, 31, 40]):
            out.append(f'<rect class="grow"{delay(0.3 + i * 0.08)} x="{x - 44 + i * 9}" y="{y - h}" '
                       f'width="6" height="{h}" rx="1.5" fill="{c}" opacity="{0.35 + i * 0.16:.2f}"/>')
        return "".join(out)
    if kind == "shield":
        return icon(s, "shield-check", x - 34, y - 36, 32, c, sw=1.6)
    if kind == "grid":
        out = []
        for i in range(100):
            cx, cy = i % 10, i // 10
            out.append(f'<rect class="fade"{delay(0.2 + cx * 0.06)} x="{n(x - 40 + cx * 4)}" '
                       f'y="{n(y - 38 + cy * 4)}" width="3" height="3" rx=".6" fill="{c}" '
                       f'opacity="{0.35 + (cx + cy) * 0.035:.2f}"/>')
        return "".join(out)
    if kind == "docs":
        out = []
        for i in range(4):
            dx = x - 44 + i * 11
            out.append(f'<g class="r"{delay(0.3 + i * 0.1)}><path d="M{dx} {y - 34} h6 l4 4 v16 h-10z" '
                       f'fill="{t["surface2"]}" stroke="{c}" stroke-width="1.2" stroke-linejoin="round"/>'
                       f'<path d="M{dx + 2.5} {y - 24} h5 M{dx + 2.5} {y - 20.5} h5" stroke="{c}" '
                       f'stroke-width="1" stroke-linecap="round"/></g>')
        return "".join(out)
    if kind == "gauge":
        cx, cy, r, pct = x - 22, y - 6, 20, 99.9
        arc = f"M{cx - r} {cy} A{r} {r} 0 0 1 {cx + r} {cy}"
        end = math.radians(180 - pct * 1.8)
        return (f'<path d="{arc}" fill="none" stroke="{t["hair"]}" stroke-width="4" stroke-linecap="round"/>'
                f'<path class="draw" d="{arc}" pathLength="100" fill="none" stroke="{c}" stroke-width="4" '
                f'stroke-linecap="round" stroke-dasharray="{pct} 100"/>'
                f'<circle cx="{n(cx + r * math.cos(end))}" cy="{n(cy - r * math.sin(end))}" r="2.2" fill="{t["fg"]}"/>')
    if kind == "people":
        out = []
        for i in range(21):
            cx, cy = i % 7, i // 7
            out.append(f'<circle cx="{n(x - 42 + cx * 6.6)}" cy="{n(y - 22 + cy * 8)}" r="2.3" fill="{c}" '
                       f'opacity="{0.3 + ((cx * 3 + cy * 5) % 7) * 0.1:.2f}"/>')
        return "".join(out)
    return ""


@cardfn("impact")
def impact(theme):
    s = Svg(theme, W, 292, "Impact at a glance: " + "; ".join(
        f"{a} {b} ({c})" for a, b, c, _ in IMPACT))
    t = s.t
    card(s, glows=[(120, 0, 360, "a1", 0.6), (760, 300, 320, "a3", 0.5)])
    tw, th, gap = (W - 40 - 24) / 3, 120, 12
    for i, (num, label, sub, viz) in enumerate(IMPACT):
        x, y = 20 + (i % 3) * (tw + gap), 20 + (i // 3) * (th + gap)
        c = t[("a1", "a2", "a3")[i % 3]]
        parts = []
        if num.startswith("$"):
            parts.append(("$", "sans6", 40, t["fg2"], -1.2))
            num = num[1:]
        if num.endswith("+"):
            parts += [(num[:-1], "sans6", 40, t["fg"], -1.2), ("+", "sans6", 40, t["fg2"], -1.2)]
        else:
            parts.append((num, "sans6", 40, t["fg"], -1.2))
        body, _ = runs_str(s, x + 22, y + 62, parts)
        s.add(f'<g class="r"{delay(i * 0.07)}><rect x="{n(x)}" y="{y}" width="{n(tw)}" height="{th}" rx="12" '
              f'fill="{t["surface"]}" fill-opacity=".72" stroke="{t["hair"]}"/>'
              f'<rect x="{n(x + 22)}" y="{y + 18}" width="18" height="2.5" rx="1.25" fill="{c}"/>' + body +
              s.text(x + 22, y + 89, label, "sans5", 14, t["fg"]) +
              s.text(x + 22, y + 107, sub, "mono", 11.5, t["fg3"]) +
              mini_viz(s, viz, x + tw - 20, y + 58, c) + "</g>")
    return s


# ── 03 principles ───────────────────────────────────────────────────────────

PRINCIPLES = [
    ("The patent test", "Engines, not integrations."),
    ("Fallbacks are the product", "Design the fallback first."),
    ("Metrics before magic", "Business case, not the model card."),
    ("Scale is a design choice", "Enterprise and startup — simultaneously."),
    ("Ship, then optimize", "Idea to 30 users in 15 days."),
]


@cardfn("principles")
def principles(theme):
    s = Svg(theme, W, 228, "How I think about AI products, five principles: " +
            "; ".join(f"{i + 1}. {a}: {b}" for i, (a, b) in enumerate(PRINCIPLES)))
    t = s.t
    card(s, glows=[(420, 0, 420, "a2", 0.55)])
    tw, gap = (W - 40 - 40) / 5, 10
    xs = [20 + i * (tw + gap) for i in range(5)]
    nodes = [x + 24 for x in xs]
    s.add(f'<line x1="{n(nodes[0])}" y1="34" x2="{n(nodes[-1])}" y2="34" stroke="{t["border"]}"/>')
    d = f"M{n(nodes[0])} 34 H{n(nodes[-1])}"
    s.add(f'<path d="{d}" fill="none" stroke="{s.brand(nodes[0], 0, nodes[-1], 0)}" stroke-width="1.6" '
          f'stroke-dasharray="3 7" class="flow" opacity=".9"/>')
    packet(s, d, t["a2"], dur=5.5, width=4)
    for i, (title, tag) in enumerate(PRINCIPLES):
        x = xs[i]
        c = t[("a1", "a2", "a3", "a2", "a1")[i]]
        lines = wrap(title, "sans6", 15.5, tw - 36)
        tags = wrap(tag, "sans", 12.5, tw - 36)
        body = "".join(s.text(x + 18, 104 + k * 20, ln, "sans6", 15.5, t["fg"], ls=-0.2)
                       for k, ln in enumerate(lines))
        body += "".join(s.text(x + 18, 152 + k * 17, ln, "sans", 12.5, t["fg2"])
                        for k, ln in enumerate(tags))
        s.add(f'<line x1="{n(nodes[i])}" y1="40" x2="{n(nodes[i])}" y2="58" stroke="{t["border"]}"/>'
              f'<circle cx="{n(nodes[i])}" cy="34" r="6" fill="{t["card0"]}" stroke="{c}" stroke-width="1.6"/>'
              f'<circle class="lit" style="animation-delay:{i * 0.9:.1f}s;animation-duration:5.5s" '
              f'cx="{n(nodes[i])}" cy="34" r="2.6" fill="{c}"/>')
        s.add(f'<g class="r"{delay(0.1 + i * 0.08)}><rect x="{n(x)}" y="58" width="{n(tw)}" height="150" '
              f'rx="12" fill="{t["surface"]}" fill-opacity=".72" stroke="{t["hair"]}"/>' +
              s.text(x + 18, 82, f"0{i + 1}", "mono5", 12, c, ls=0.6) + body + "</g>")
    return s


# ── 04 thinking.yaml ────────────────────────────────────────────────────────

THINKING = {
    "current": [
        ("How agentic AI changes enterprise workflows", "(built it: Glaux's autonomous process mining)"),
        ("LLM evaluation frameworks that correlate with business value, not just accuracy", ""),
        ("When to use RAG vs fine-tuning vs prompt engineering", "(shipped all three)"),
        ("AI observability as a product category, not a feature", "(building Strix for this)"),
    ],
    "exploring": [
        ("Multi-agent orchestration for enterprise compliance", "(Glaux + regulatory engine)"),
        ("AI-native product management — specs that machines can verify", "(Clarion's MCP bridge)"),
        ("Sustainable AI: data center energy optimization", "(shipping DCEM at HCL)"),
        ('The gap between "AI can do this" and "users trust AI to do this"', ""),
    ],
    "believe": [
        ("The best AI PMs can read a model card AND present to a Fortune 500 CTO", ""),
        ("A working prototype changes the conversation faster than a 50-slide deck", ""),
        ("Enterprise scale and startup speed are not opposites — I prove this daily", ""),
        ("The PM who understands the data pipeline has an unfair advantage", ""),
    ],
}


@cardfn("thinking")
def thinking(theme):
    lines = []
    for i, (key, items) in enumerate(THINKING.items()):
        if i:
            lines.append(None)
        lines.append(("key", key))
        lines += [("item", it) for it in items]
    lines.append(("cursor", None))
    lh, top = 20.5, 74
    h = int(top + len(lines) * lh + 14)
    label = "thinking.yaml — " + " ".join(
        f"{k}: " + "; ".join(f"{a} {b}".strip() for a, b in v) + "." for k, v in THINKING.items())
    s = Svg(theme, W, h, label)
    t = s.t
    card(s, glows=[(760, 0, 360, "a1", 0.5)])
    # window chrome
    s.add(f'<path d="M1 42.5 H{W - 1}" stroke="{t["border"]}"/>')
    lights = ("#ff5f57", "#febc2e", "#28c840")
    s.add("".join(f'<circle cx="{22 + i * 18}" cy="21.5" r="5.5" fill="{c}" opacity=".85"/>'
                  for i, c in enumerate(lights)))
    tab_w = measure("thinking.yaml", "mono", 12) + 44
    s.add(f'<path d="M86 42.5 V14 a6 6 0 0 1 6 -6 H{n(86 + tab_w - 6)} a6 6 0 0 1 6 6 V42.5" '
          f'fill="{t["card1"]}" stroke="{t["border"]}"/><rect x="87" y="41" width="{n(tab_w - 2)}" '
          f'height="3" fill="{t["card1"]}"/><rect x="86" y="8" width="{n(tab_w)}" height="2" rx="1" '
          f'fill="{s.brand(86, 0, 86 + tab_w, 0)}"/>')
    s.add(f'<circle cx="101" cy="26" r="3.5" fill="{t["a3"]}"/>')
    s.t_(112, 30, "thinking.yaml", "mono", 12, t["fg"])
    s.t_(W - 22, 30, "YAML  ·  UTF-8  ·  LF", "mono", 11, t["fg3"], anchor="end")
    # code
    size, cx0 = 13, 72
    for i, ln in enumerate(lines):
        y = top + i * lh
        s.t_(48, y, str(i + 1), "mono", 12, t["fg3"], anchor="end", op=0.8)
        if ln is None:
            continue
        kind, val = ln
        if kind == "key":
            body, _ = runs_str(s, cx0, y, [(val, "mono5", size, t["a1"]), (":", "mono", size, t["fg3"])])
        elif kind == "item":
            main, proof = val
            parts = [("  - ", "mono", size, t["fg3"]), (main, "mono", size, t["fg"])]
            if proof:
                parts.append((" " + proof, "mono", size, t["a3"]))
            body, _ = runs_str(s, cx0, y, parts)
        else:
            s.add(f'<rect x="1" y="{n(y - 14.5)}" width="{W - 2}" height="{lh}" fill="{t["fg"]}" opacity=".035"/>')
            body = f'<rect class="blink" x="{cx0}" y="{n(y - 12.5)}" width="8" height="16" rx="1" fill="{t["a1"]}"/>'
        s.add(f'<g class="r"{delay(0.04 * i)}>{body}</g>')
    return s


# ── 05 flagship: Clarion ────────────────────────────────────────────────────

CLARION_STAGES = ["Classification", "Sentiment", "Themes", "Embeddings",
                  "Opportunity clustering", "Validation", "Spec generation"]


@cardfn("clarion")
def clarion(theme):
    s = Svg(theme, W, 436,
            "Clarion, AI-native product management (getclarion.in). A full-loop PM platform I designed "
            "and built. 20-source signal ingestion feeds a 7-stage AI pipeline: " +
            ", ".join(CLARION_STAGES) + ", confidence-scored at every stage, producing human PRDs and "
            "machine-verifiable SPEC.md served to coding agents through an MCP server with 7 tools. "
            "230+ features, 12 modules, 192 API routes, 30 users in 15 days. Built with Next.js 15, "
            "TypeScript, Claude AI and PostgreSQL.")
    t = s.t
    card(s, glows=[(760, 0, 420, "a1", 1.0), (80, 420, 300, "a2", 0.5)], grid=(620, 210, 260))
    s.t_(32, 44, "AI-NATIVE PRODUCT MANAGEMENT", "mono5", 11, t["a1"], ls=1.4)
    s.t_(790, 44, "getclarion.in", "mono", 12, t["fg2"], anchor="end")
    arrow_ne(s, 797, 34, t["fg2"], 9)
    s.t_(30, 94, "Clarion", "sans6", 42, t["fg"], ls=-1.4)
    s.t_(32, 122, "A full-loop PM platform I designed and built.", "sans", 15, t["fg2"])

    # pipeline: sources → 7 stages → outputs
    ly = 214
    s.add(f'<g class="r"{delay(0.1)}><rect x="32" y="{ly - 34}" width="150" height="68" rx="12" '
          f'fill="{t["surface"]}" stroke="{t["border"]}"/>' +
          s.text(48, ly - 8, "20+ sources", "sans6", 15, t["fg"]) +
          s.text(48, ly + 13, "Zendesk · Gong · Slack", "sans", 11.5, t["fg2"]) + "</g>")
    ox = 656
    for k, (title, sub) in enumerate([("PRD", "for humans"), ("SPEC.md", "MCP · 7 tools")]):
        y = ly - 38 + k * 42
        s.add(f'<g class="r"{delay(0.5 + k * 0.08)}><rect x="{ox}" y="{y}" width="152" height="34" rx="10" '
              f'fill="{t["surface"]}" stroke="{t["border"]}"/>' +
              s.text(ox + 14, y + 22, title, "mono5", 12.5, t["fg"]) +
              s.text(ox + 139, y + 22, sub, "sans", 11.5, t["fg2"], anchor="end") + "</g>")
    x0, x1 = 236, 592
    xs = [x0 + i * (x1 - x0) / 6 for i in range(7)]
    track = f"M182 {ly} H{ox}"
    s.add(f'<path d="{track}" stroke="{t["border"]}" fill="none"/>')
    s.add(f'<path d="M{ox - 18} {ly} C{ox - 8} {ly} {ox - 8} {ly - 21} {ox} {ly - 21} '
          f'M{ox - 18} {ly} C{ox - 8} {ly} {ox - 8} {ly + 21} {ox} {ly + 21}" stroke="{t["border"]}" fill="none"/>')
    s.add(f'<path d="M182 {ly} H{ox - 18}" fill="none" stroke="{s.brand(182, 0, ox, 0)}" stroke-width="1.6" '
          f'stroke-dasharray="3 7" class="flow"/>')
    packet(s, f"M182 {ly} H{ox - 18}", t["a2"], dur=4.2, width=4.2)
    for i, (x, label) in enumerate(zip(xs, CLARION_STAGES)):
        c = t[("a1", "a1", "a2", "a2", "a2", "a3", "a3")[i]]
        above = i % 2 == 0
        words = wrap(label, "sans5", 12, 118)
        ys = ([ly - 26 - (len(words) - 1 - k) * 15 for k in range(len(words))] if above
              else [ly + 36 + k * 15 for k in range(len(words))])
        lab = "".join(s.text(x, yy, w_, "sans5", 12, t["fg2"], anchor="middle") for w_, yy in zip(words, ys))
        s.add(f'<line x1="{n(x)}" y1="{ly + (-16 if above else 16)}" x2="{n(x)}" '
              f'y2="{ly + (-9 if above else 9)}" stroke="{t["border"]}"/>')
        s.add(f'<g class="r"{delay(0.15 + i * 0.06)}><circle cx="{n(x)}" cy="{ly}" r="9" fill="{t["card0"]}" '
              f'stroke="{c}" stroke-width="1.6"/><circle class="lit" style="animation-delay:{0.25 + i * 0.42:.2f}s;'
              f'animation-duration:4.2s" cx="{n(x)}" cy="{ly}" r="3.6" fill="{c}"/>{lab}</g>')
    s.t_(411, ly + 82, "confidence-scored at every stage", "mono", 10.5, t["fg3"], anchor="middle")

    s.add(f'<line x1="32" y1="318.5" x2="808" y2="318.5" stroke="{t["hair"]}"/>')
    metric_row(s, 32, 808, 352, [("230+", "Features"), ("12", "Modules"), ("192", "API Routes"),
                                 ("30", "Users in 15 Days")])
    chip_row(s, 32, 390, [("Next.js 15", "nextdotjs"), ("TypeScript", "typescript"),
                          ("Claude AI", "claude"), ("PostgreSQL", "postgresql")], h=28, size=12)
    return s


# ── 05 flagship: Strix ──────────────────────────────────────────────────────

STRIX_LAYERS = [
    ("L1 · COLLECTION", "Go agent", "with eBPF"),
    ("L2 · INGESTION", "NestJS + Fastify", "45K+ RPS"),
    ("L3 · STORAGE", "TimescaleDB", "+ ClickHouse traces"),
    ("L4 · PRESENTATION", "React 18", "dashboards"),
]
STRIX_LLM = ["Prompt registry", "6 eval scorers", "RAG analytics", "Model A/B", "Agent monitoring"]


@cardfn("strix")
def strix(theme):
    s = Svg(theme, W, 462,
            "Strix, production-grade APM and LLM observability, in design. LLM workloads need "
            "observability that's built native, not bolted on. Four-layer architecture: collection "
            "(Go agent with eBPF), ingestion (NestJS + Fastify at 45K+ RPS), storage (TimescaleDB for "
            "metrics, ClickHouse for traces), presentation (React 18 dashboards). LLM observability "
            "suite: " + ", ".join(STRIX_LLM) + ". 20+ modules, 95+ integrations, 18 unique features, "
            "5 cloud providers. Built with NestJS, Go (eBPF), TimescaleDB and ClickHouse.")
    t = s.t
    card(s, glows=[(780, 0, 420, "a3", 1.0), (60, 440, 300, "a1", 0.45)], grid=(420, 210, 300))
    s.t_(32, 44, "PRODUCTION-GRADE APM + LLM OBSERVABILITY", "mono5", 11, t["a3"], ls=1.4)
    pill(s, 808, 28, "In design", "sans5", 11.5, h=24, dot=t["amber"], ping=True, anchor="end")
    s.t_(30, 94, "Strix", "sans6", 42, t["fg"], ls=-1.4)
    s.t_(32, 122, "LLM workloads need observability that's built native, not bolted on.", "sans", 15, t["fg2"])

    bx, bw, gap, by, bh = 32, (776 - 3 * 22) / 4, 22, 152, 84
    for i, (tag, title, sub) in enumerate(STRIX_LAYERS):
        x = bx + i * (bw + gap)
        c = t[("a1", "a2", "a3", "a2")[i]]
        s.add(f'<g class="r"{delay(0.1 + i * 0.08)}><rect x="{n(x)}" y="{by}" width="{n(bw)}" height="{bh}" '
              f'rx="12" fill="{t["surface"]}" stroke="{t["border"]}"/>'
              f'<rect x="{n(x + 16)}" y="{by + 16}" width="6" height="6" rx="1.5" fill="{c}"/>' +
              s.text(x + 28, by + 22.5, tag, "mono5", 10, t["fg3"], ls=0.8) +
              s.text(x + 16, by + 50, title, "sans6", 15, t["fg"]) +
              s.text(x + 16, by + 69, sub, "sans", 12, t["fg2"]) + "</g>")
        if i < 3:
            ax = x + bw
            d = f"M{n(ax + 2)} {by + bh / 2} H{n(ax + gap - 2)}"
            s.add(f'<path d="{d}" stroke="{c}" stroke-width="1.6" stroke-dasharray="3 4" class="flow" fill="none"/>'
                  f'<path d="M{n(ax + gap - 6)} {by + bh / 2 - 4} l4 4 l-4 4" fill="none" stroke="{c}" '
                  f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    # telemetry trace under the layers
    tr = f"M32 {by + bh + 26} H808"
    s.add(f'<path d="{tr}" stroke="{t["hair"]}" fill="none"/>')
    packet(s, tr, t["a3"], dur=5, width=3.6)

    s.t_(32, 290, "LLM OBSERVABILITY SUITE", "mono5", 10.5, t["fg3"], ls=1.2)
    x = 32
    for k, item in enumerate(STRIX_LLM):
        w = pill(s, x, 302, item, "sans5", 12.5, h=30, dot=t[("a1", "a2", "a3", "a2", "a1")[k]])
        x += w + 8

    s.add(f'<line x1="32" y1="350.5" x2="808" y2="350.5" stroke="{t["hair"]}"/>')
    metric_row(s, 32, 808, 384, [("20+", "Modules"), ("95+", "Integrations"), ("18", "Unique Features"),
                                 ("5", "Cloud Providers")])
    chip_row(s, 32, 420, [("NestJS", "nestjs"), ("Go (eBPF)", "go"), ("TimescaleDB", "timescale"),
                          ("ClickHouse", "clickhouse")], h=28, size=12)
    return s


# ── 05 other ventures ───────────────────────────────────────────────────────

VENTURES = {
    "yum-spices": dict(
        name="Yum Spices", status=("LIVE", "green"), link="yumspices.co", viz="growth",
        desc="$5K → $100K ARR (80% CAGR). Full-stack e-commerce. 30-member all-women workforce. "
             "Razorpay + WhatsApp Business.",
        tech=["React 18", "Express.js", "MongoDB", "Razorpay", "Socket.IO"]),
    "glaux": dict(
        name="Glaux", status=("BUILDING", "blue"), link=None, viz="graph",
        desc="World's first multi-LLM process mining (Claude/GPT/Ollama). Regulatory compliance engine. "
             "100% structural coverage. Ex-COO HP Enterprise as advisor.",
        tech=["Python", "FastAPI", "React Flow", "PostgreSQL", "Claude AI"]),
    "ultracode": dict(
        name="Ultracode", status=("BETA", "amber"), link=None, viz="editor",
        desc="AI app builder. Natural language → production web apps. Monaco Editor + real container "
             "execution (Daytona). 90%+ accuracy.",
        tech=["React 18", "Supabase", "Claude AI", "GPT-4", "WebSocket"]),
}


def smooth(pts):
    """Catmull-Rom through pts as a cubic Bézier path."""
    d = f"M{n(pts[0][0])} {n(pts[0][1])}"
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{n(c1[0])} {n(c1[1])} {n(c2[0])} {n(c2[1])} {n(p2[0])} {n(p2[1])}"
    return d


def venture_viz(s, kind, x, y, w, h, c):
    t = s.t
    if kind == "growth":
        vals = [5, 9, 16.2, 29.2, 52.5, 100]
        x0, x1, yb, yt = x + 18, x + w - 22, y + h - 30, y + 42
        pts = [(x0 + i * (x1 - x0) / 5, yb - v / 100 * (yb - yt)) for i, v in enumerate(vals)]
        line = smooth(pts)
        area = s.lin(0, yt, 0, yb, [(0, c, 0.28), (1, c, 0)])
        s.add(f'<path d="{line} L{n(x1)} {yb} L{n(x0)} {yb}Z" fill="{area}" class="fade"/>'
              f'<line x1="{n(x0)}" y1="{yb}" x2="{n(x1)}" y2="{yb}" stroke="{t["border"]}"/>'
              f'<path class="draw" d="{line}" pathLength="100" stroke-dasharray="100" fill="none" '
              f'stroke="{c}" stroke-width="2" stroke-linecap="round"/>'
              f'<circle class="ping" cx="{n(x1)}" cy="{n(yt)}" r="3.5" fill="{c}"/>'
              f'<circle cx="{n(x1)}" cy="{n(yt)}" r="3.5" fill="{c}"/>')
        s.t_(x + 18, y + 26, "80% CAGR", "mono5", 10.5, c, ls=0.4)
        s.t_(x1, y + 26, "$100K ARR", "mono5", 11, t["fg"], anchor="end")
        s.t_(x0, yb + 17, "$5K", "mono", 10.5, t["fg3"])
    elif kind == "graph":
        cx = x + 16
        for label, k in [("Claude", "a1"), ("GPT", "a2"), ("Ollama", "a3")]:
            cx += pill(s, cx, y + 14, label, "mono", 10, h=20, pad=8, color=t[k]) + 6
        nodes = {"s": (x + 30, y + 92), "a": (x + 82, y + 66), "b": (x + 82, y + 118),
                 "c": (x + 136, y + 92), "d": (x + w - 30, y + 92)}
        edges = [("s", "a"), ("s", "b"), ("a", "c"), ("b", "c"), ("c", "d")]
        for a, b in edges:
            (ax, ay), (bx, by) = nodes[a], nodes[b]
            mx = (ax + bx) / 2
            s.add(f'<path d="M{ax} {ay} C{mx} {ay} {mx} {by} {bx} {by}" fill="none" stroke="{t["fg3"]}" '
                  f'stroke-width="1.3" stroke-dasharray="3 4" class="flow"/>')
        sa, ca, da = nodes["s"], nodes["c"], nodes["d"]
        packet(s, f"M{sa[0]} {sa[1]} C{(sa[0] + 82) / 2 + x / 2} {sa[1]} {x + 56} {y + 66} {x + 82} {y + 66} "
                  f"C{x + 109} {y + 66} {x + 109} {ca[1]} {ca[0]} {ca[1]} L{da[0]} {da[1]}", c, dur=3.6, width=3.4)
        for k, (nx, ny) in nodes.items():
            col = t["green"] if k == "d" else c
            s.add(f'<rect x="{nx - 11}" y="{ny - 8}" width="22" height="16" rx="5" fill="{t["card0"]}" '
                  f'stroke="{col}" stroke-width="1.4"/>')
        dx, dy = nodes["d"]
        s.add(f'<path d="M{dx - 4} {dy} l3 3 l5 -6" fill="none" stroke="{t["green"]}" stroke-width="1.6" '
              f'stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == "editor":
        s.add("".join(f'<circle cx="{x + 18 + i * 10}" cy="{y + 17}" r="3" fill="{t["fg3"]}" opacity=".6"/>'
                      for i in range(3)))
        s.add(f'<line x1="{x}" y1="{y + 30.5}" x2="{x + w}" y2="{y + 30.5}" stroke="{t["hair"]}"/>')
        s.t_(x + 16, y + 52, "› natural language", "mono", 10.5, t["a1"])
        bars = [(0, 118, "a1"), (14, 86, "a2"), (14, 132, "fg3"), (28, 64, "a3"), (14, 104, "fg3")]
        for i, (ind, bw, k) in enumerate(bars):
            s.add(f'<rect class="growx"{delay(0.3 + i * 0.18)} x="{x + 16 + ind}" y="{y + 64 + i * 10.5}" '
                  f'width="{bw}" height="5" rx="2.5" fill="{t[k]}" opacity=".8"/>')
        s.add(f'<circle class="ping" cx="{x + 20}" cy="{y + h - 16}" r="3" fill="{t["green"]}"/>'
              f'<circle cx="{x + 20}" cy="{y + h - 16}" r="3" fill="{t["green"]}"/>')
        s.t_(x + 30, y + h - 12.5, "container · running", "mono", 10, t["fg2"])


def venture_card(key):
    v = VENTURES[key]

    def build(theme):
        s = Svg(theme, W, 180, f'{v["name"]} ({v["status"][0].lower()}). {v["desc"]} Built with '
                f'{", ".join(v["tech"])}.' + (f' {v["link"]}' if v["link"] else ""))
        t = s.t
        c = t[v["status"][1]]
        card(s, glows=[(700, 0, 320, {"green": "a3", "blue": "a2", "amber": "a1"}[v["status"][1]], 0.6)])
        w = pill(s, 28, 24, v["status"][0], "mono5", 10.5, h=24, pad=10, dot=c, ping=True, ls=1.2)
        if v["link"]:
            s.t_(28 + w + 14, 40, v["link"], "mono", 12, t["fg2"])
            arrow_ne(s, 28 + w + 20 + measure(v["link"], "mono", 12), 31, t["fg2"], 8)
        s.t_(27, 86, v["name"], "sans6", 26, t["fg"], ls=-0.7)
        lines = wrap(v["desc"], "sans", 13.5, 540)
        for k, ln in enumerate(lines):
            s.t_(28, 112 + k * 19, ln, "sans", 13.5, t["fg2"])
        s.t_(28, 112 + len(lines) * 19 + 15, "  ·  ".join(v["tech"]), "mono5", 11.5, t["a2"])
        px, py, pw, ph = 596, 20, 224, 140
        s.add(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="12" fill="{t["surface"]}" '
              f'fill-opacity=".8" stroke="{t["hair"]}"/>')
        venture_viz(s, v["viz"], px, py, pw, ph, c)
        return s
    return build


for _k in VENTURES:
    CARDS[f"venture-{_k}"] = venture_card(_k)


# ── 06 toolkit ──────────────────────────────────────────────────────────────

CORE_AI = [
    ("LLMs", "Claude · GPT · Ollama", "messages-square"),
    ("RAG Pipelines", "pgvector · embeddings", "database"),
    ("Prompt Engineering", "38 production prompts", "square-terminal"),
    ("Agentic AI", "MCP · multi-step workflows", "bot"),
    ("AI Evaluation", "confidence scoring · calibration", "gauge"),
    ("Responsible AI", "human-in-the-loop design", "shield-check"),
    ("Fine-tuning vs RAG", "tradeoff analysis", "sliders-horizontal"),
    ("LLM Observability", "prompt registry · evals", "activity"),
]
DOMAIN = [
    ("Enterprise SaaS", "$100M+ ARR", "building-2"),
    ("AIOps", "full stack observability", "server-cog"),
    ("FinTech", "F500 banks · compliance", "landmark"),
    ("Process Mining", "multi-LLM · regulatory", "git-branch"),
    ("E-Commerce", "D2C · payments · logistics", "shopping-bag"),
    ("Sustainability", "data center energy", "leaf"),
]
PRODUCT_TOOLS = [("Jira", "jira"), ("Confluence", "confluence"), ("Figma", "figma"), ("Aha.io", None),
                 ("Miro", "miro"), ("Mixpanel", "mixpanel"), ("Postman", "postman")]
TECH = [("TypeScript", "typescript"), ("Next.js 15", "nextdotjs"), ("React 18", "react"),
        ("Python", "python"), ("Node.js", "nodedotjs"), ("PostgreSQL", "postgresql"),
        ("Docker", "docker"), ("Kubernetes", "kubernetes"), ("Claude Code", "claude")]
DATA = [
    ("A/B Testing", "28%", "adoption lift", "flask-conical"),
    ("North Star Framework", "30%", "ARR growth", "target"),
    ("RICE Prioritization", "42%", "delivery improvement", "list-ordered"),
    ("Customer Advisory", "200+", "interviews", "users"),
    ("Analyst Relations", "", "Gartner · Forrester · IDC", "chart-line"),
]


def group_label(s, y, label, right=None):
    t = s.t
    w = measure(label, "mono5", 11, 1.4)
    s.t_(28, y, label, "mono5", 11, t["fg2"], ls=1.4)
    end = W - 28
    if right:
        s.t_(end, y, right, "mono", 11, t["fg3"], anchor="end")
        end -= measure(right, "mono", 11) + 14
    s.add(f'<line x1="{n(28 + w + 14)}" y1="{y - 3.5}" x2="{n(end)}" y2="{y - 3.5}" stroke="{t["hair"]}"/>')


@cardfn("toolkit-ai")
def toolkit_ai(theme):
    s = Svg(theme, W, 502, "AI product toolkit. Core AI / ML depth: " +
            "; ".join(f"{a} ({b})" for a, b, _ in CORE_AI) + ". Domain depth: " +
            "; ".join(f"{a} ({b})" for a, b, _ in DOMAIN) + ".")
    t = s.t
    card(s, glows=[(120, 0, 380, "a3", 0.6), (760, 480, 360, "a1", 0.5)])
    group_label(s, 42, "CORE AI / ML DEPTH", "8 capabilities")
    tw, th = (W - 56 - 30) / 4, 106
    for i, (title, sub, ic) in enumerate(CORE_AI):
        x, y = 28 + (i % 4) * (tw + 10), 60 + (i // 4) * (th + 10)
        c = t[("a1", "a2", "a3")[i % 3]]
        subs = wrap(sub, "sans", 12.5, tw - 32)
        s.add(f'<g class="r"{delay(i * 0.05)}><rect x="{n(x)}" y="{y}" width="{n(tw)}" height="{th}" rx="12" '
              f'fill="{t["surface"]}" fill-opacity=".72" stroke="{t["hair"]}"/>' +
              icon(s, ic, x + 16, y + 16, 20, c, sw=1.6) +
              s.text(x + 16, y + 60, title, "sans6", 14, t["fg"]) +
              "".join(s.text(x + 16, y + 79 + k * 15.5, ln, "sans", 12.5, t["fg2"]) for k, ln in enumerate(subs)) +
              "</g>")
    group_label(s, 320, "DOMAIN DEPTH", "6 industries")
    tw, th = (W - 56 - 20) / 3, 64
    for i, (title, sub, ic) in enumerate(DOMAIN):
        x, y = 28 + (i % 3) * (tw + 10), 338 + (i // 3) * (th + 10)
        c = t[("a1", "a2", "a3")[(i + 1) % 3]]
        s.add(f'<g class="r"{delay(0.3 + i * 0.05)}><rect x="{n(x)}" y="{y}" width="{n(tw)}" height="{th}" '
              f'rx="12" fill="{t["surface"]}" fill-opacity=".72" stroke="{t["hair"]}"/>'
              f'<rect x="{n(x + 14)}" y="{y + 14}" width="36" height="36" rx="10" fill="{c}" fill-opacity=".1"/>' +
              icon(s, ic, x + 22, y + 22, 20, c, sw=1.6) +
              s.text(x + 64, y + 29, title, "sans6", 14, t["fg"]) +
              s.text(x + 64, y + 48, sub, "sans", 12.5, t["fg2"]) + "</g>")
    return s


def chip_flow(s, x0, y, items, maxx, h=32, gap=8, size=12.5):
    """Wrapping chip layout. Returns the y below the last row."""
    t = s.t
    x = x0
    for label, ic in items:
        tw = measure(label, "sans5", size)
        w = tw + 24 + 22
        if x + w > maxx:
            x, y = x0, y + h + gap
        s.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{h}" rx="{h / 2}" '
              f'fill="{t["surface"]}" stroke="{t["border"]}"/>')
        if ic:
            s.add(icon(s, ic, x + 12, y + (h - 15) / 2, 15, brand_color(s, ic), brand=True))
        else:  # Aha! has no open glyph: a monogram in its brand blue
            col = "#0073cf" if s.theme == "light" else "#3d9be9"
            s.add(f'<rect x="{n(x + 12)}" y="{n(y + (h - 15) / 2)}" width="15" height="15" rx="4" fill="{col}"/>' +
                  s.text(x + 19.5, y + h / 2 + 3.6, "a!", "sans7", 9.5, "#ffffff", anchor="middle"))
        s.t_(x + 34, y + h / 2 + size * 0.36, label, "sans5", size, t["fg"])
        x += w + gap
    return y + h


@cardfn("toolkit-stack")
def toolkit_stack(theme):
    s = Svg(theme, W, 504, "Product & strategy: " + ", ".join(a for a, _ in PRODUCT_TOOLS) +
            ". Technical (I build): " + ", ".join(a for a, _ in TECH) + ". Data & experimentation: " +
            "; ".join(f"{a} ({(b + ' ' + c).strip()})" for a, b, c, _ in DATA) + ".")
    t = s.t
    card(s, glows=[(780, 0, 360, "a2", 0.6)])
    group_label(s, 42, "PRODUCT & STRATEGY")
    chip_flow(s, 28, 58, PRODUCT_TOOLS, W - 28)
    group_label(s, 124, "TECHNICAL (I BUILD)")
    yend = chip_flow(s, 28, 140, TECH, W - 28)
    y0 = yend + 40
    group_label(s, y0, "DATA & EXPERIMENTATION")
    for i, (title, num, what, ic) in enumerate(DATA):
        y = y0 + 16 + i * 44
        c = t[("a1", "a2", "a3", "a2", "a1")[i]]
        if i:
            s.add(f'<line x1="28" y1="{y + 0.5}" x2="{W - 28}" y2="{y + 0.5}" stroke="{t["hair"]}"/>')
        s.add(icon(s, ic, 30, y + 13, 18, c, sw=1.6))
        s.t_(60, y + 27, title, "sans5", 14, t["fg"])
        parts = ([(num, "sans6", 15, c), ("  " + what, "sans", 13.5, t["fg2"])] if num
                 else [(what, "sans", 13.5, t["fg2"])])
        s.runs(W - 28, y + 27, parts, anchor="end")
    return s


# ── 07 career ───────────────────────────────────────────────────────────────

CAREER = [  # year, role, sub-role, separator used in plain text, company, highlights
    ("2024", "GROUP MANAGER (ASSOC. DIRECTOR)", "AI R&D Lead", "━", "HCL Software",
     ["4 Patents", "$25M Pipeline", "Stevie Award", "Google/Anthropic/Cisco", "4 Continents"]),
    ("2022", "SENIOR MANAGER", "PM", "—", "HCL Software ($1.4B)",
     ["$100M+ ARR", "50+ Releases", "World's 1st Business Process AI", "F500 Clients"]),
    ("2020", "DEPUTY → MANAGER", "PM", "—", "HCL Software",
     ["Google Cloud Marketplace", "14 Verticals", "$3.5M Net New", "Top 3 German Bank"]),
    ("2019", "SENIOR PM", None, "", "Centilytics (Stanford X)",
     ["5 PMs", "$500K+ Savings Month 1", "$5M Pipeline"]),
    ("2018", "SR. CONSULTANT PM", None, "", "Managineers India",
     ["Built PM Function from 0", "8-Member Team", "2x Revenue Growth"]),
    ("2016", "SENIOR BUSINESS ANALYST", None, "", "HCL Technologies ($14B)",
     ["Fast-Tracked Top 5%", "European Bank $800K/Year Savings"]),
]


@cardfn("career")
def career(theme):
    s = Svg(theme, W, 500, "Career progression. " + " ".join(
        f"{y}: {r}{' — ' + sub if sub else ''}, {co}. {' · '.join(h)}." for y, r, sub, _, co, h in CAREER))
    t = s.t
    card(s, glows=[(0, 0, 360, "a1", 0.6)])
    lx, step, y0 = 100, 76, 50
    ys = [y0 + i * step for i in range(len(CAREER))]
    s.add(f'<line x1="{lx}" y1="{ys[0] - 5}" x2="{lx}" y2="{ys[-1] - 5}" stroke="{t["border"]}" stroke-width="1.5"/>')
    s.add(f'<path class="draw" d="M{lx} {ys[0] - 5} V{ys[-1] - 5}" pathLength="100" stroke-dasharray="100" '
          f'stroke="{s.lin(0, ys[0], 0, ys[-1], [(0, t["a1"], 1), (0.5, t["a2"], 1), (1, t["a3"], 0.2)])}" '
          f'stroke-width="1.5" fill="none" style="animation-duration:2.6s"/>')
    for i, (yr, role, sub, _, co, hl) in enumerate(CAREER):
        y = ys[i]
        now = i == 0
        s.t_(28, y, yr, "mono5", 13, t["a1"] if now else t["fg2"], feat=TNUM)
        if now:
            s.t_(28, y + 18, "→ now", "mono", 10.5, t["fg3"])
            s.add(f'<circle class="ping" cx="{lx}" cy="{y - 5}" r="5" fill="{t["a1"]}"/>'
                  f'<circle cx="{lx}" cy="{y - 5}" r="5.5" fill="{t["a1"]}"/>')
        else:
            s.add(f'<circle cx="{lx}" cy="{y - 5}" r="5" fill="{t["card1"]}" stroke="{t["fg3"]}" stroke-width="1.5"/>')
        parts = [(role, "sans6", 13.5, t["fg"], 0.5)]
        if sub:
            parts += [("  —  ", "sans", 13.5, t["fg3"]), (sub, "sans5", 13.5, t["fg2"])]
        hparts = []
        for k, item in enumerate(hl):
            if k:
                hparts.append(("  ·  ", "sans", 13, t["fg3"]))
            hparts.append((item, "sans", 13, t["fg2"]))
        rb, _ = runs_str(s, 126, y, parts)
        hb_, _ = runs_str(s, 126, y + 24, hparts)
        s.add(f'<g class="r"{delay(0.1 + i * 0.08)}>{rb}' +
              s.text(W - 28, y, co, "sans5", 13, t["fg"] if now else t["fg2"], anchor="end") + hb_ + "</g>")
        if i < len(CAREER) - 1:
            s.add(f'<line x1="126" y1="{y + 47.5}" x2="{W - 28}" y2="{y + 47.5}" stroke="{t["hair"]}"/>')
    return s


# ── 08 enterprise products ──────────────────────────────────────────────────

PRODUCTS = [
    ("MyXalytics", ["Data Analytics", "& Reporting"], "chart-column"),
    ("iControl", ["Business Flow", "Observability"], "workflow"),
    ("IntelliOps", ["Full-Stack", "AIOps Suite"], "brain-circuit"),
    ("FinOps", ["Cloud Cost", "Management"], "coins"),
    ("iObserve", ["Full-Stack", "Observability"], "eye"),
    ("DCEM", ["Data Center", "Energy Mgmt"], "zap"),
    ("Telco Obs.", ["5G Network", "Observability"], "radio-tower"),
]


@cardfn("products")
def products(theme):
    s = Svg(theme, W, 176, "Enterprise products I've led: " +
            "; ".join(f"{a} ({' '.join(b)})" for a, b, _ in PRODUCTS) + ".")
    t = s.t
    card(s, glows=[(420, 180, 420, "a2", 0.55)])
    tw, gap = (W - 40 - 60) / 7, 10
    for i, (name, sub, ic) in enumerate(PRODUCTS):
        x = 20 + i * (tw + gap)
        cx = x + tw / 2
        c = t[("a1", "a2", "a3")[i % 3]]
        s.add(f'<g class="r"{delay(i * 0.06)}><rect x="{n(x)}" y="20" width="{n(tw)}" height="136" rx="12" '
              f'fill="{t["surface"]}" fill-opacity=".72" stroke="{t["hair"]}"/>'
              f'<rect x="{n(cx - 20)}" y="36" width="40" height="40" rx="11" fill="{c}" fill-opacity=".1"/>' +
              icon(s, ic, cx - 11, 45, 22, c, sw=1.6) +
              s.text(cx, 102, name, "sans6", 14, t["fg"], anchor="middle") +
              "".join(s.text(cx, 122 + k * 15, ln, "sans", 11.5, t["fg2"], anchor="middle")
                      for k, ln in enumerate(sub)) +
              f'<rect class="lit" style="animation-delay:{i * 0.55:.2f}s;animation-duration:3.85s" '
              f'x="{n(cx - 14)}" y="20" width="28" height="2" rx="1" fill="{c}"/></g>')
    return s


# ── 09 awards ───────────────────────────────────────────────────────────────

AWARDS = [
    ("2025", "Gold Stevie Award", "Innovation in Technology", "International Business Awards", "trophy", "gold"),
    ("2025", "2Good Award", "Exceptional Performance", "HCL Software", "award", "a1"),
    ("2024", "AI Innovation Award", "Process Mining & Regulatory AI", "HCL Software", "sparkles", "a2"),
    ("2024", "Silver Stevie Award", "AI Product Excellence", "International Business Awards", "trophy", "silver"),
    ("2024", "4 USPTO Patents Filed", "", "U.S. Patent Office", "file-badge", "a3"),
    ("2023", "GMAT 770", "(99.9th Percentile)", "GMAC", "graduation-cap", "a2"),
    ("2022-2025", "Distinguished Performance", "(2x Consecutive)", "HCL Software", "star", "a1"),
]


@cardfn("awards")
def awards(theme):
    s = Svg(theme, W, 392, "Awards and recognition: " + "; ".join(
        f"{y} {a}{' — ' + b if b else ''}, {o}" for y, a, b, o, _, _ in AWARDS) + ".")
    t = s.t
    card(s, glows=[(140, 0, 320, "gold", 0.9), (760, 380, 320, "a1", 0.5)])
    for i, (yr, title, sub, org, ic, ck) in enumerate(AWARDS):
        y = 24 + i * 50
        c = t[ck]
        if i:
            s.add(f'<line x1="28" y1="{y + 0.5}" x2="{W - 28}" y2="{y + 0.5}" stroke="{t["hair"]}"/>')
        parts = [(title, "sans6", 14.5, t["fg"])]
        if sub:
            parts.append(("   " + sub, "sans", 13.5, t["fg2"]))
        body, _ = runs_str(s, 168, y + 30, parts)
        s.add(f'<g class="r"{delay(i * 0.06)}>' +
              s.text(28, y + 30, yr, "mono5", 12.5, t["fg2"], feat=TNUM) +
              f'<circle cx="134" cy="{y + 25}" r="17" fill="{c}" fill-opacity=".12"/>' +
              icon(s, ic, 125, y + 16, 18, c, sw=1.7) + body +
              s.text(W - 28, y + 30, org, "sans", 13, t["fg2"], anchor="end") + "</g>")
    return s


# ── closing ─────────────────────────────────────────────────────────────────

QUOTE = ("I don’t just manage products — I build them. From $100M ARR enterprise suites to $100K ARR "
         "bootstrapped ventures. The best products emerge when you understand both the business problem "
         "and the technology deeply enough to make hard tradeoffs.")
OPEN_TO = ["Enterprise SaaS", "AIOps", "Observability", "FinTech", "Regulated Industries"]


@cardfn("quote")
def quote(theme):
    lines = wrap(QUOTE, "serif", 25, 700)
    qy, lh = 78, 35
    after = qy + (len(lines) - 1) * lh
    h = int(after + 150)
    s = Svg(theme, W, h, f"“{QUOTE}” — Abdul Wasey. Open to AI PM leadership roles across " +
            " · ".join(OPEN_TO) + ".")
    t = s.t
    card(s, glows=[(0, 0, 420, "a1", 0.9), (840, h, 420, "a3", 0.7)])
    q = s.lin(28, 40, 80, 120, [(0, t["a1"], 1), (1, t["a3"], 1)])
    s.add(s.text(26, 128, "“", "serif", 150, q, op=0.9))
    for k, ln in enumerate(lines):
        s.add(f'<g class="r"{delay(k * 0.1)}>' + s.text(86, qy + k * lh, ln, "serif", 25, t["fg"]) + "</g>")
    s.t_(88, after + 34, "— ABDUL WASEY", "mono5", 11, t["fg3"], ls=1.4)
    s.add(f'<line x1="28" y1="{after + 62.5}" x2="{W - 28}" y2="{after + 62.5}" stroke="{t["hair"]}"/>')
    yb = after + 100
    s.add(f'<circle class="ping" cx="36" cy="{yb - 5}" r="4" fill="{t["green"]}"/>'
          f'<circle cx="36" cy="{yb - 5}" r="4" fill="{t["green"]}"/>')
    s.t_(50, yb, "Open to AI PM leadership roles across", "sans5", 14, t["fg"])
    x = 50 + measure("Open to AI PM leadership roles across", "sans5", 14) + 14
    for k, item in enumerate(OPEN_TO):
        x += pill(s, x, yb - 18, item, "sans5", 12, h=26, pad=11) + 6
    return s


CTAS = {
    "connect": ("Let's Connect", "mail", False, True),
    "portfolio": ("Portfolio", "vercel", True, False),
    "linkedin": ("LinkedIn", "linkedin", True, False),
}


def cta_button(key, gutter):
    label, ic, is_brand, primary = CTAS[key]

    def build(theme):
        s = Svg(theme, 272 + gutter, 56, label)
        t = s.t
        if primary:
            s.add(f'<rect x=".5" y=".5" width="271" height="55" rx="14" fill="{s.brand(0, 0, 272, 56)}"/>')
            s.add('<rect x=".5" y=".5" width="271" height="27" rx="14" fill="#ffffff" opacity=".08"/>')
            fg = t["onbrand"]
            col = fg
        else:
            card(s, r=14, w=272)
            fg = t["fg"]
            col = ("#0a66c2" if theme == "light" else "#4c9be8") if ic == "linkedin" else t["fg"]
        tw = measure(label, "sans6", 15)
        x = 136 - (tw + 28) / 2
        s.add(icon(s, ic, x, 19, 18, col, sw=1.8, brand=is_brand))
        s.t_(x + 28, 33.4, label, "sans6", 15, fg)
        return s
    return build


for _i, _k in enumerate(CTAS):
    CARDS[f"cta-{_k}"] = cta_button(_k, ROW_GUTTER if _i < 2 else 0)


@cardfn("footer")
def footer(theme):
    s = Svg(theme, W, 96, "")
    t = s.t
    fade, mask = s.lin(0, 0, W, 0, [(0, "#fff", 0), (0.25, "#fff", 1), (0.75, "#fff", 1), (1, "#fff", 0)]), s.id("m")
    s.defs.append(f'<mask id="{mask}"><rect width="{W}" height="96" fill="{fade}"/></mask>')
    waves = []
    for k, (amp, op, dur) in enumerate([(14, 0.9, 9), (9, 0.5, 13), (5, 0.35, 17)]):
        pts = " ".join(f"{n(x)},{n(48 + amp * math.sin((x / 280) * 2 * math.pi + k))}"
                       for x in range(0, W + 281, 10))
        waves.append(f'<g class="wave" style="animation-duration:{dur}s"><polyline points="{pts}" fill="none" '
                     f'stroke="{s.brand(0, 0, W + 280, 0)}" stroke-width="{1.6 - k * 0.4:.1f}" opacity="{op}"/></g>')
    s.add(f'<g mask="url(#{mask})">{"".join(waves)}</g>')
    s.add(f'<circle class="breathe" cx="{W / 2}" cy="48" r="16" fill="{s.radial(W / 2, 48, 16, t["a2"], 0.5)}"/>'
          f'<circle cx="{W / 2}" cy="48" r="4" fill="{t["card1"]}" stroke="{s.brand(W / 2 - 4, 0, W / 2 + 4, 0)}" '
          f'stroke-width="1.6"/>')
    return s


# ── live hero template ──────────────────────────────────────────────────────
# api/hero.js lays out the status cluster exactly as below, right-aligned at
# x=804: [● Open to AI PM leadership roles] 8px [(eye) 1,376 visitors].

def export_hero_template():
    out = {}
    sans6 = F["sans6"]
    for theme in THEMES:
        s = hero_base(theme)
        t = s.t
        mark = len(s.body)
        status_w = pill(s, 0, 30, "Open to AI PM leadership roles", "sans5", 12, h=26,
                        dot=t["green"], ping=True)
        status = "".join(s.body[mark:])
        del s.body[mark:]
        digits = {}
        for ch in "0123456789,":
            (gid, adv, _, _), = sans6.shape(ch, TNUM)
            key = f"{sans6.key}{gid}"
            s.glyphs[key] = sans6.outline(gid)
            digits[ch] = [key, adv]
        label = s.text(0, 0, "visitors", "sans", 12, t["fg2"])  # registers its glyphs before render
        out[theme] = {
            "svg": s.render(),
            "status": status,
            "statusW": round(status_w, 2),
            "eye": icon(s, "eye", 0, 0, 14, t["a1"], sw=1.6),
            "label": label,
            "labelW": round(measure("visitors", "sans", 12), 2),
            "digits": digits,
            "scale": 12 / sans6.upm,
            "fg": t["fg"], "surface": t["surface"], "border": t["border"],
        }
    path = ROOT.parent / "api" / "_hero-template.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(f"exported hero template → {path}")

# ── plain-text twin ─────────────────────────────────────────────────────────
# Everything drawn above, as text, written between the PLAIN markers in the
# README. Keeps the profile searchable, copyable and screen-reader friendly.

def plaintext():
    md = ["**Abdul Wasey** — Product Leader | AI Inventor | Entrepreneur  ",
          " · ".join("".join(p for p, _ in line) for line in TICKER) + "  ",
          "[LinkedIn](https://www.linkedin.com/in/awbilgrami/) · [Portfolio](https://awasey.vercel.app) · "
          "[a.wasey40@gmail.com](mailto:a.wasey40@gmail.com)", ""]
    md += ["#### What I care about most", "", "```", "What I care about most:"]
    md += [("└── " if i == len(CARE) - 1 else "├── ") + q for i, q in enumerate(CARE)]
    md += ["```", "", "#### Impact at a glance", "",
           "| " + " | ".join(a for a, *_ in IMPACT) + " |",
           "|" + ":-:|" * len(IMPACT),
           "| " + " | ".join(f"**{b}**" for _, b, *_ in IMPACT) + " |",
           "| " + " | ".join(c for _, _, c, _ in IMPACT) + " |", "",
           "#### How I think about AI products", ""]
    md += [f"{i + 1}. **{a}** — {b}" for i, (a, b) in enumerate(PRINCIPLES)]
    md += ["", "#### What I'm thinking about", "", "```yaml"]
    for i, (key, items) in enumerate(THINKING.items()):
        md += ([""] if i else []) + [f"{key}:"] + [f"  - {a} {b}".rstrip() for a, b in items]
    md += ["```", "", "#### What I ship", "",
           "**[Clarion](https://getclarion.in)** — AI-Native Product Management. " +
           " · ".join(CLARION_STAGES) + ". Next.js 15 · TypeScript · Claude AI · PostgreSQL. "
           "230+ Features · 12 Modules · 192 API Routes · 30 Users in 15 Days.", "",
           "**Strix** — Production-Grade APM + LLM Observability (in design). " +
           " → ".join(f"{a.split(' · ')[1].title()} ({b} {c})" for a, b, c in STRIX_LAYERS) + ". " +
           " · ".join(STRIX_LLM) + ". NestJS · Go (eBPF) · TimescaleDB · ClickHouse. "
           "20+ Modules · 95+ Integrations · 18 Unique Features · 5 Cloud Providers.", ""]
    for v in VENTURES.values():
        name = f'[{v["name"]}](https://{v["link"]})' if v["link"] else v["name"]
        md.append(f'- **{v["status"][0]} · {name}** — {v["desc"]} ' + " ".join(f"`{x}`" for x in v["tech"]))
    md += ["", "#### AI product toolkit", "",
           "- **Core AI / ML Depth:** " + " · ".join(f"{a} ({b})" for a, b, _ in CORE_AI),
           "- **Product & Strategy:** " + " · ".join(a for a, _ in PRODUCT_TOOLS),
           "- **Data & Experimentation:** " + " · ".join(f"{a} ({(b + ' ' + c).strip()})" for a, b, c, _ in DATA),
           "- **Technical (I Build):** " + " · ".join(a for a, _ in TECH),
           "- **Domain Depth:** " + " · ".join(f"{a} ({b})" for a, b, _ in DOMAIN), "",
           "#### Career progression", "", "```"]
    for yr, role, sub, sep, co, hl in CAREER:
        md += [f"{yr} ━━ {role}{f' {sep} {sub}' if sub else ''} ━ {co}", "        " + " · ".join(hl), ""]
    md[-1] = "```"
    md += ["", "#### Enterprise products I've led", "",
           " · ".join(f"**{a}** ({' '.join(b)})" for a, b, _ in PRODUCTS), "",
           "#### Awards & recognition", "", "| Year | Award | Organization |", "|:----:|:------|:------------|"]
    for yr, title, sub, org, _, _ in AWARDS:
        sub = f" — {sub}" if sub and not sub.startswith("(") else (f" {sub}" if sub else "")
        md.append(f"| {yr} | **{title}**{sub} | {org} |")
    md += ["", f"> *\"{QUOTE.replace('’', chr(39))}\"*", "",
           "**Open to AI PM leadership roles across " + " · ".join(OPEN_TO) + "**"]
    return "\n".join(md)


def sync_readme():
    readme = ROOT.parent / "README.md"
    start, end = "<!--PLAIN:START-->", "<!--PLAIN:END-->"
    if not readme.exists():
        return
    text = readme.read_text()
    if start in text and end in text:
        head, rest = text.split(start, 1)
        tail = rest.split(end, 1)[1]
        readme.write_text(f"{head}{start}\n\n{plaintext()}\n\n{end}{tail}")
        print("synced plain-text block in README.md")


# ── main ────────────────────────────────────────────────────────────────────

def main(only=()):
    OUT.mkdir(exist_ok=True)
    for name, fn in CARDS.items():
        if only and not any(name.startswith(o) for o in only):
            continue
        for theme in THEMES:
            (OUT / f"{name}-{theme}.svg").write_text(fn(theme).render())
    print(f"built {len(CARDS) if not only else 'selected'} cards → {OUT}")
    export_hero_template()
    sync_readme()


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
