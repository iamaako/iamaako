#!/usr/bin/env python3
"""
gen_assets.py - profile README ke animated SVG assets banata hai (header, section headings, footer).
Sab kuch geometry + code: 4D tesseract, triangle lattice, n-gon headings, typing code card.

Run:  python scripts/gen_assets.py          ->  assets/header.svg, h-*.svg, footer.svg
Sirf Python standard library. Koi bhi rang / text badalna ho to neeche ke constants badlo.
"""
import itertools
import math
import os
import random
import xml.dom.minidom
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets")

# ---- tum yahan badal sakte ho -------------------------------------------------
NAME = "AARIF KHAN"
TAGS = ["FULL STACK DEVELOPER", "TEAMGTC FOUNDER", "ALWAR, RAJASTHAN"]
CODE = [
    [("const ", "kw"), ("aarif", "var"), (" = {", "tx")],
    [("  role", "pr"), (": ", "tx"), ('"Full Stack Developer"', "st"), (",", "tx")],
    [("  founder", "pr"), (": ", "tx"), ('"TeamGTC"', "st"), (",", "tx")],
    [("  city", "pr"), (": ", "tx"), ('"Alwar, Rajasthan"', "st"), (",", "tx")],
    [("  motto", "pr"), (": ", "tx"), ('"Code with Purpose"', "st"), (",", "tx")],
    [("};", "tx")],
]
HEADINGS = [  # (file, number, polygon sides, label, hint)
    ("h-about", "01", 3, "about_me", "who I am"),
    ("h-stack", "02", 4, "tech_stack", "tools I build with"),
    ("h-stats", "03", 5, "github_stats", "numbers, live"),
    ("h-graph", "04", 6, "contribution_graph", "last 12 months, auto-updated"),
]
# -------------------------------------------------------------------------------

FONT = "Consolas,'Cascadia Mono','SFMono-Regular',Menlo,'DejaVu Sans Mono','Liberation Mono',monospace"
G, G2, DIM, FAINT = "#39ff6a", "#1fd655", "#0e8a3a", "#0a4d22"
CY, MG, AM, WHITE, BG, PANEL, MUTE = "#00e5ff", "#ff2d6f", "#ffd24a", "#e6edf3", "#0b0f14", "#0d1117", "#8b949e"
SYN = {"kw": "#ff7b72", "var": "#79c0ff", "pr": "#79c0ff", "st": "#a5d6ff", "tx": "#c9d1d9"}
CHAR = 0.6  # monospace char width / font-size


def f1(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def ngon(cx, cy, r, n, rot=-90):
    return " ".join("%s,%s" % (f1(cx + r * math.cos(math.radians(rot + 360.0 * i / n))),
                               f1(cy + r * math.sin(math.radians(rot + 360.0 * i / n)))) for i in range(n))


def svg_doc(w, h, defs, body):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="%s">\n'
            '<defs>\n%s\n</defs>\n%s\n</svg>\n' % (w, h, w, h, FONT, defs, body))


def write(name, text):
    xml.dom.minidom.parseString(text.encode("utf-8"))      # well-formed XML check
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("  %-14s %6.1f KB" % (name, len(text.encode("utf-8")) / 1024.0))


# ------------------------------------------------------------------ typing helpers
def reveal(cid, x, y, h, text_w, n, begin, per_char):
    """clipPath jo text ko char-by-char kholta hai. SMIL na chale to text poora dikhta rahega."""
    cw = text_w / float(n)
    dur = n * per_char
    vals = ";".join(f1(i * cw) for i in range(n + 1))
    keys = ";".join("%.4f" % (i / float(n)) for i in range(n + 1))
    return ('<clipPath id="%s"><rect x="%s" y="%s" width="%s" height="%s">'
            '<set attributeName="width" to="0" begin="0s" dur="%ss"/>'
            '<animate attributeName="width" values="%s" keyTimes="%s" calcMode="discrete" dur="%ss" begin="%ss" fill="freeze"/>'
            '</rect></clipPath>' % (cid, f1(x), f1(y), f1(text_w), f1(h), f1(begin), vals, keys, f1(dur), f1(begin))), dur


def cursor(x, y, h, text_w, n, begin, per_char):
    cw = text_w / float(n)
    dur = n * per_char
    xs = ";".join(f1(x + i * cw) for i in range(n + 1))
    keys = ";".join("%.4f" % (i / float(n)) for i in range(n + 1))
    return ('<rect x="%s" y="%s" width="7" height="%s" fill="%s" opacity="0">'
            '<set attributeName="opacity" to="1" begin="%ss" dur="%ss"/>'
            '<animate attributeName="x" values="%s" keyTimes="%s" calcMode="discrete" begin="%ss" dur="%ss"/></rect>'
            % (f1(x), f1(y), f1(h), G, f1(begin), f1(dur), xs, keys, f1(begin), f1(dur)))


# ------------------------------------------------------------------ tesseract (4D hypercube)
def tesseract_frames(cx, cy, scale, frames):
    verts = [(x, y, z, w) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1) for w in (-1, 1)]
    edges = [(i, j) for i in range(16) for j in range(i + 1, 16) if sum(a != b for a, b in zip(verts[i], verts[j])) == 1]
    groups = {"a": [], "b": [], "c": []}
    for i, j in edges:
        wi, wj = verts[i][3], verts[j][3]
        groups["c" if wi != wj else ("a" if wi > 0 else "b")].append((i, j))
    out = {"a": [], "b": [], "c": [], "da": [], "db": []}
    tilt_x, tilt_y = math.radians(-24), math.radians(32)
    for k in range(frames):
        t = 2 * math.pi * k / frames
        pts = []
        for (x, y, z, w) in verts:
            x, w = x * math.cos(t) - w * math.sin(t), x * math.sin(t) + w * math.cos(t)          # XW
            y, z = y * math.cos(2 * t) - z * math.sin(2 * t), y * math.sin(2 * t) + z * math.cos(2 * t)  # YZ (2x)
            f4 = 3.2 / (3.2 - w)
            x, y, z = x * f4, y * f4, z * f4
            y, z = y * math.cos(tilt_x) - z * math.sin(tilt_x), y * math.sin(tilt_x) + z * math.cos(tilt_x)
            x, z = x * math.cos(tilt_y) + z * math.sin(tilt_y), -x * math.sin(tilt_y) + z * math.cos(tilt_y)
            f3 = 6.0 / (6.0 - z)
            pts.append((cx + scale * x * f3, cy + scale * y * f3))
        for g in "abc":
            out[g].append("".join("M%s %sL%s %s" % (f1(pts[i][0]), f1(pts[i][1]), f1(pts[j][0]), f1(pts[j][1])) for i, j in groups[g]))
        out["da"].append("".join("M%s %sh0" % (f1(pts[i][0]), f1(pts[i][1])) for i in range(16) if verts[i][3] > 0))
        out["db"].append("".join("M%s %sh0" % (f1(pts[i][0]), f1(pts[i][1])) for i in range(16) if verts[i][3] < 0))
    return out


def smil_path(frames, dur, stroke, width, opacity=1.0, cap="round", extra=""):
    first = frames[0]
    vals = ";".join(frames + [first])
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-opacity="%s" stroke-linecap="%s" stroke-linejoin="round" %s>'
            '<animate attributeName="d" values="%s" dur="%ss" repeatCount="indefinite"/></path>' % (first, stroke, width, opacity, cap, extra, vals, dur))


# ------------------------------------------------------------------ hero
def hero():
    W, H = 1000, 400
    rnd = random.Random(7)
    defs, body = [], []
    defs.append('<linearGradient id="nm" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="%s"/></linearGradient>' % G)
    defs.append('<radialGradient id="g1" cx="0.18" cy="0.5" r="0.62"><stop offset="0" stop-color="%s" stop-opacity=".20"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>' % (G, G))
    defs.append('<radialGradient id="g2" cx="0.78" cy="0.5" r="0.42"><stop offset="0" stop-color="%s" stop-opacity=".22"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>' % (CY, CY))
    # lattice ka fade mask ki jagah gradient-stroke se (mask/filter har frame dobara render hote hain, bhaari)
    defs.append('<radialGradient id="latg" gradientUnits="userSpaceOnUse" cx="%d" cy="%d" r="560"><stop offset="0.25" stop-color="%s" stop-opacity=".17"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>' % (W // 2, H // 2, G, G))

    body.append('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    body.append('<rect width="%d" height="%d" fill="url(#g1)"/><rect width="%d" height="%d" fill="url(#g2)"/>' % (W, H, W, H))

    # triangle lattice (geometry)
    side = 44.0
    h = side * math.sqrt(3) / 2
    lines = []
    for k in range(0, int(H / h) + 2):
        lines.append("M0 %sH%d" % (f1(k * h), W))
    run = H / math.tan(math.radians(60))
    x0 = -run
    while x0 < W + run:
        lines.append("M%s 0L%s %d" % (f1(x0), f1(x0 + run), H))
        lines.append("M%s 0L%s %d" % (f1(x0 + run), f1(x0), H))
        x0 += side
    body.append('<g><path d="%s" stroke="url(#latg)" stroke-width="1" fill="none"/>' % "".join(lines))
    cells = []
    for _ in range(26):
        i, k = rnd.randint(-2, 24), rnd.randint(0, 10)
        P = lambda a, b: (a * side + b * side / 2.0, b * h)
        tri = [P(i, k), P(i + 1, k), P(i, k + 1)] if rnd.random() < 0.5 else [P(i, k), P(i, k + 1), P(i - 1, k + 1)]
        col = rnd.choice([G, G, CY])
        d = rnd.uniform(0, 6)
        cells.append('<polygon points="%s" fill="%s" opacity="0"><animate attributeName="opacity" values="0;.34;0" dur="%ss" begin="%ss" repeatCount="indefinite"/></polygon>'
                     % (" ".join("%s,%s" % (f1(x), f1(y)) for x, y in tri), col, f1(rnd.uniform(3.5, 7)), f1(d)))
    body.append("".join(cells) + "</g>")

    # frame corners + tech labels
    body.append('<g stroke="%s" stroke-width="2" fill="none" stroke-linecap="square" opacity=".9">'
                '<path d="M14 46V14H46"/><path d="M954 14H986V46"/><path d="M14 354V386H46"/><path d="M986 354V386H954"/></g>' % G)
    body.append('<g font-size="11" fill="%s" opacity=".75"><text x="60" y="30">v2.0 // build: passing</text>'
                '<text x="940" y="30" text-anchor="end">27.55N 76.60E</text></g>' % DIM)

    # ---- right: tesseract + orbits
    cx, cy = 790.0, 198.0
    body.append('<g fill="none" stroke="%s" stroke-opacity=".38" stroke-width="1" stroke-dasharray="2 7">'
                '<g><ellipse cx="%s" cy="%s" rx="172" ry="58"/>'
                '<animateTransform attributeName="transform" type="rotate" from="-24 %s %s" to="336 %s %s" dur="46s" repeatCount="indefinite"/></g>'
                '<g><ellipse cx="%s" cy="%s" rx="150" ry="46"/>'
                '<animateTransform attributeName="transform" type="rotate" from="62 %s %s" to="-298 %s %s" dur="38s" repeatCount="indefinite"/></g></g>'
                % (G, f1(cx), f1(cy), f1(cx), f1(cy), f1(cx), f1(cy), f1(cx), f1(cy), f1(cx), f1(cy), f1(cx), f1(cy)))
    body.append('<g><circle r="3.6" fill="%s"><animateMotion dur="9s" repeatCount="indefinite" path="M%s %s a172 58 0 1 0 344 0 a172 58 0 1 0 -344 0"/></circle>'
                '<animateTransform attributeName="transform" type="rotate" from="-24 %s %s" to="336 %s %s" dur="46s" repeatCount="indefinite"/></g>'
                % (CY, f1(cx - 172), f1(cy), f1(cx), f1(cy), f1(cx), f1(cy)))
    body.append('<g><polygon points="0,-6 5.2,3 -5.2,3" fill="%s"><animateMotion dur="12s" repeatCount="indefinite" path="M%s %s a150 46 0 1 1 300 0 a150 46 0 1 1 -300 0"/></polygon>'
                '<animateTransform attributeName="transform" type="rotate" from="62 %s %s" to="-298 %s %s" dur="38s" repeatCount="indefinite"/></g>'
                % (AM, f1(cx - 150), f1(cy), f1(cx), f1(cy), f1(cx), f1(cy)))
    fr = tesseract_frames(cx, cy, 66.0, 72)
    T = 28
    body.append('<g>')
    body.append(smil_path(fr["a"], T, G, 8, 0.10))       # sasta glow: chauda halka stroke (blur filter nahi)
    body.append(smil_path(fr["b"], T, CY, 8, 0.10))
    body.append(smil_path(fr["c"], T, G2, 1.1, 0.55))
    body.append(smil_path(fr["b"], T, CY, 1.7, 0.95))
    body.append(smil_path(fr["a"], T, G, 1.9, 1.0))
    body.append(smil_path(fr["db"], T, "#d6fff7", 5.2, 1.0))
    body.append(smil_path(fr["da"], T, "#ffffff", 5.2, 1.0))
    body.append("</g>")
    # n-gon badge row (geometry motif)
    for n_, x_ in zip((3, 4, 5, 6), (640, 676, 712, 748)):
        body.append('<polygon points="%s" fill="none" stroke="%s" stroke-opacity=".55" stroke-width="1.2"/>' % (ngon(x_, 362, 11, n_), G))
    body.append('<text x="952" y="366" text-anchor="end" font-size="11" fill="%s" opacity=".8">4D // tesseract.rotate(t)</text>' % DIM)

    # ---- left: whoami + name + tags
    n_who = len("$ whoami")
    clip, dur = reveal("cw", 48, 20, 28, n_who * 8.4, n_who, 0.2, 0.07)
    defs.append(clip)
    body.append('<text x="48" y="44" font-size="14" fill="%s" textLength="%s" lengthAdjust="spacingAndGlyphs" clip-path="url(#cw)">$ whoami</text>' % (G, f1(n_who * 8.4)))
    body.append(cursor(48, 30, 17, n_who * 8.4, n_who, 0.2, 0.07))
    # glitch copies + name
    nm_w = 470
    body.append('<g opacity="0"><set attributeName="opacity" to="1" begin="0.9s" fill="freeze"/>'
                '<text x="46" y="118" font-size="68" font-weight="800" fill="%s" opacity="0" textLength="%d" lengthAdjust="spacingAndGlyphs">%s'
                '<animate attributeName="opacity" values="0;0;.85;0;0;.7;0" keyTimes="0;.88;.9;.92;.96;.97;1" dur="6s" begin="2s" repeatCount="indefinite"/></text>'
                '<text x="51" y="116" font-size="68" font-weight="800" fill="%s" opacity="0" textLength="%d" lengthAdjust="spacingAndGlyphs">%s'
                '<animate attributeName="opacity" values="0;0;.85;0;0;.7;0" keyTimes="0;.88;.9;.92;.96;.97;1" dur="6s" begin="2.04s" repeatCount="indefinite"/></text>'
                '<text x="48" y="117" font-size="68" font-weight="800" fill="none" stroke="%s" stroke-opacity=".16" stroke-width="5" stroke-linejoin="round" textLength="%d" lengthAdjust="spacingAndGlyphs">%s</text>'
                '<text x="48" y="117" font-size="68" font-weight="800" fill="url(#nm)" textLength="%d" lengthAdjust="spacingAndGlyphs">%s</text></g>'
                % (MG, nm_w, escape(NAME), CY, nm_w, escape(NAME), G, nm_w, escape(NAME), nm_w, escape(NAME)))
    # tags (parallelograms)
    x = 48.0
    for idx, t in enumerate(TAGS):
        w = len(t) * 8.4 + 34
        pts = "%s,%s %s,%s %s,%s %s,%s" % (f1(x + 11), 134, f1(x + w), 134, f1(x + w - 11), 160, f1(x), 160)
        fill = G if idx == 0 else "none"
        stroke = G if idx != 2 else CY
        tcol = "#04120a" if idx == 0 else (G if idx == 1 else CY)
        body.append('<g opacity="0"><set attributeName="opacity" to="1" begin="%ss" fill="freeze"/>'
                    '<animateTransform attributeName="transform" type="translate" from="-26 0" to="0 0" begin="%ss" dur=".5s" fill="freeze"/>'
                    '<polygon points="%s" fill="%s" fill-opacity="%s" stroke="%s" stroke-width="1.4"/>'
                    '<text x="%s" y="152" font-size="12" font-weight="700" fill="%s" textLength="%s" lengthAdjust="spacingAndGlyphs">%s</text></g>'
                    % (f1(1.3 + idx * 0.25), f1(1.3 + idx * 0.25), pts, fill, "1" if idx == 0 else "0.0", stroke, f1(x + 17), tcol, f1(len(t) * 8.4), escape(t)))
        x += w + 12

    # ---- code card (the "coding" half)
    cx0, cy0, cw_, ch_ = 48, 188, 432, 176
    body.append('<polygon points="%d,%d %d,%d %d,%d %d,%d %d,%d" fill="%s" fill-opacity=".94" stroke="%s" stroke-width="1.4"/>'
                % (cx0, cy0, cx0 + cw_ - 26, cy0, cx0 + cw_, cy0 + 26, cx0 + cw_, cy0 + ch_, cx0, cy0 + ch_, PANEL, DIM))
    body.append('<path d="M%d %dH%d" stroke="%s" stroke-opacity=".7"/>' % (cx0, cy0 + 26, cx0 + cw_, DIM))
    for i_, c_ in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        body.append('<circle cx="%d" cy="%d" r="4.2" fill="%s"/>' % (cx0 + 16 + i_ * 15, cy0 + 13, c_))
    body.append('<text x="%d" y="%d" font-size="11" fill="%s">aarif.js</text>' % (cx0 + 68, cy0 + 17, MUTE))
    fs, cwid, lh = 15, 15 * 0.6, 23
    t0 = 2.2
    last_end = t0
    for li, line in enumerate(CODE):
        txt = "".join(p for p, _ in line)
        n = len(txt)
        tw = n * cwid
        y_base = cy0 + 54 + li * lh
        cid = "cl%d" % li
        per = 0.045
        clip, dur = reveal(cid, cx0 + 16, y_base - 16, 22, tw, n, t0, per)
        defs.append(clip)
        spans = "".join('<tspan fill="%s">%s</tspan>' % (SYN[k], escape(p).replace(" ", "&#160;")) for p, k in line)
        body.append('<text x="%d" y="%s" font-size="%d" xml:space="preserve" textLength="%s" lengthAdjust="spacingAndGlyphs" clip-path="url(#%s)">%s</text>'
                    % (cx0 + 16, f1(y_base), fs, f1(tw), cid, spans))
        body.append(cursor(cx0 + 16, y_base - 14, 18, tw, n, t0, per))
        last_end = t0 + dur
        t0 = last_end + 0.25
        last_x = cx0 + 16 + tw
        last_y = y_base - 14
    body.append('<rect x="%s" y="%s" width="8" height="18" fill="%s" opacity="0"><set attributeName="opacity" to="1" begin="%ss"/>'
                '<animate attributeName="opacity" values="1;0" calcMode="discrete" dur="1s" begin="%ss" repeatCount="indefinite"/></rect>'
                % (f1(last_x + 3), f1(last_y), G, f1(last_end), f1(last_end)))

    # ---- binary ticker (spells the name)
    bits = " ".join("{:08b}".format(ord(c)) for c in NAME) + "   "
    body.append('<g opacity=".34" font-size="11" fill="%s"><text y="391" xml:space="preserve">%s%s%s<animateTransform attributeName="transform" type="translate" from="0 0" to="-%s 0" dur="26s" repeatCount="indefinite"/></text></g>'
                % (G, bits, bits, bits, f1(len(bits) * 6.6)))
    return svg_doc(W, H, "\n".join(defs), "\n".join(body))


# ------------------------------------------------------------------ section headings
def heading(num, sides, label, hint):
    W, H = 900, 64
    defs = ('<linearGradient id="sw" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="%s" stop-opacity="0"/><stop offset="0.5" stop-color="%s" stop-opacity=".30"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient>'
            '<clipPath id="bar"><polygon points="0,8 868,8 900,32 868,56 0,56"/></clipPath>' % (G, G, G))
    b = []
    b.append('<polygon points="0,8 868,8 900,32 868,56 0,56" fill="%s" stroke="%s" stroke-width="1.2"/>' % (PANEL, DIM))
    b.append('<g clip-path="url(#bar)"><rect x="-120" y="8" width="120" height="48" fill="url(#sw)"><animate attributeName="x" values="-120;900" dur="5.5s" repeatCount="indefinite"/></rect>'
             '<path d="M0 56H900" stroke="%s" stroke-width="2" stroke-dasharray="14 10" opacity=".5"><animate attributeName="stroke-dashoffset" values="0;-48" dur="2.4s" repeatCount="indefinite"/></path></g>' % G)
    b.append('<polygon points="0,8 78,8 60,56 0,56" fill="%s"/>' % G)
    b.append('<text x="14" y="42" font-size="26" font-weight="800" fill="#04120a">%s</text>' % num)
    b.append('<g transform="translate(112 32)"><g><polygon points="%s" fill="none" stroke="%s" stroke-width="2"/>'
             '<polygon points="%s" fill="%s" fill-opacity=".25" stroke="none"/>'
             '<animateTransform attributeName="transform" type="rotate" from="0 0 0" to="360 0 0" dur="24s" repeatCount="indefinite"/></g></g>'
             % (ngon(0, 0, 15, sides), G, ngon(0, 0, 8, sides, rot=-90 + 180.0 / sides), G))
    b.append('<text x="146" y="42" font-size="26" font-weight="700"><tspan fill="%s">// </tspan><tspan fill="%s">%s</tspan></text>' % (DIM, WHITE, escape(label)))
    b.append('<text x="850" y="38" font-size="13" fill="%s" text-anchor="end">%s</text>' % (MUTE, escape(hint)))
    b.append('<g fill="%s"><polygon points="860,32 872,24 872,40" opacity=".35"/><polygon points="872,32 884,24 884,40" opacity=".65"/><polygon points="884,32 896,24 896,40"/></g>' % G)
    return svg_doc(W, H, defs, "\n".join(b))


# ------------------------------------------------------------------ footer (low-poly skyline)
def footer():
    W, H = 1000, 170
    rnd = random.Random(11)
    defs = ('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="#06210f"/></linearGradient>' % BG)
    b = ['<rect width="%d" height="%d" fill="url(#sky)"/>' % (W, H)]
    for layer, (base, amp, col, op) in enumerate(((104, 46, "#0a3d1d", .95), (126, 40, "#0e6a30", .85), (150, 34, "#1fd655", .55))):
        pts = [(0, H)]
        x = -20.0
        while x < W + 60:
            pts.append((x, base - rnd.uniform(0, amp)))
            x += rnd.uniform(34, 70)
        pts.append((W + 40, H))
        b.append('<polygon points="%s" fill="%s" fill-opacity="%s"/>' % (" ".join("%s,%s" % (f1(px), f1(py)) for px, py in pts), col, op))
        b.append('<polyline points="%s" fill="none" stroke="%s" stroke-opacity="%s" stroke-width="1"/>' % (" ".join("%s,%s" % (f1(px), f1(py)) for px, py in pts[1:-1]), G, f1(.25 + layer * .2)))
    for _ in range(26):
        sx, sy = rnd.uniform(10, W - 10), rnd.uniform(8, 80)
        b.append('<circle cx="%s" cy="%s" r="%s" fill="%s" opacity="0"><animate attributeName="opacity" values="0;.9;0" dur="%ss" begin="%ss" repeatCount="indefinite"/></circle>'
                 % (f1(sx), f1(sy), f1(rnd.choice([1, 1.4, 1.8])), rnd.choice([G, CY, WHITE]), f1(rnd.uniform(2.5, 6)), f1(rnd.uniform(0, 5))))
    b.append('<g text-anchor="middle"><text x="500" y="52" font-size="24" font-weight="700" fill="%s">} // thanks for visiting</text>'
             '<text x="500" y="78" font-size="14" fill="%s">if an idea sparks, let us build it: ideas.toReality()</text></g>' % (WHITE, G))
    b.append('<g stroke="%s" stroke-width="2" fill="none" stroke-linecap="square"><path d="M14 30V14H30"/><path d="M986 30V14H970"/></g>' % G)
    return svg_doc(W, H, defs, "\n".join(b))


def main():
    print("assets ->", os.path.normpath(OUT))
    write("header.svg", hero())
    for name, num, sides, label, hint in HEADINGS:
        write(name + ".svg", heading(num, sides, label, hint))
    write("footer.svg", footer())


if __name__ == "__main__":
    main()
