#!/usr/bin/env python3
"""
gen_graph.py - GitHub contribution calendar se ek 3D "contribution skyline" + weekly activity line banata hai (SVG).

  python scripts/gen_graph.py                      -> user = $GITHUB_REPOSITORY_OWNER ya iamaako, out = assets/graph.svg
  python scripts/gen_graph.py iamaako out.svg

Data: github.com/users/<user>/contributions (public page, wahi jo profile pe dikhta hai). Sirf Python standard library.
GitHub Action (.github/workflows/update-graph.yml) isse har kuch ghante me chalata hai, to graph khud update hota rehta hai.
"""
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.dom.minidom
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (compatible; profile-graph/1.0)"
FONT = "Consolas,'Cascadia Mono','SFMono-Regular',Menlo,'DejaVu Sans Mono','Liberation Mono',monospace"
G, DIM, MUTE, WHITE, BG, PANEL = "#39ff6a", "#0e8a3a", "#8b949e", "#e6edf3", "#0b0f14", "#0d1117"
LEVEL_FILL = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
ATTR = re.compile(r'([\w:-]+)="([^"]*)"')


def http_get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                raise
            err = e
        except OSError as e:
            err = e
        if i == tries - 1:
            raise err
        time.sleep(2 * (i + 1))


def fetch_year(user, year):
    """-> {date: (count, level)} us saal ke liye."""
    html = http_get("https://github.com/users/%s/contributions?from=%d-01-01&to=%d-12-31" % (user, year, year))
    cells = {}
    for tag in re.findall(r"<td\b[^>]*>", html):
        a = dict(ATTR.findall(tag))
        if "data-date" in a and "data-level" in a:
            cells[a.get("id", a["data-date"])] = (date.fromisoformat(a["data-date"]), int(a["data-level"]))
    tips = {}
    for attrs, text in re.findall(r"<tool-tip\b([^>]*)>(.*?)</tool-tip>", html, re.S):
        m = re.match(r"\s*([\d,]+)\s+contribution", text)
        tips[dict(ATTR.findall(attrs)).get("for")] = int(m.group(1).replace(",", "")) if m else 0
    if not cells:
        raise RuntimeError("calendar parse nahi hua (%s, %d)" % (user, year))
    return {d: (tips.get(cid, 0), lvl) for cid, (d, lvl) in cells.items()}


def shade(hexcol, k):
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))


def f1(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def build(user, today):
    start = today - timedelta(days=364)
    data = {}
    for y in sorted({start.year, today.year}):
        data.update(fetch_year(user, y))
    days = [start + timedelta(i) for i in range(365)]
    cnt = {d: data.get(d, (0, 0))[0] for d in days}
    lvl = {d: data.get(d, (0, 0))[1] for d in days}
    first = start - timedelta(days=(start.weekday() + 1) % 7)          # Sunday jahan se pehla column shuru
    ncols = (today - first).days // 7 + 1
    total = sum(cnt.values())
    active = sum(1 for v in cnt.values() if v)
    peak_day = max(days, key=lambda d: cnt[d])
    peak = cnt[peak_day]
    streak = 0
    d = today if cnt[today] else today - timedelta(days=1)
    while d >= start and cnt.get(d, 0):
        streak += 1
        d -= timedelta(days=1)
    longest = run = 0
    for d in days:
        run = run + 1 if cnt[d] else 0
        longest = max(longest, run)
    weeks = [0] * ncols
    for d in days:
        weeks[(d - first).days // 7] += cnt[d]

    W, H = 1000, 620
    cw, dx, dy = 16.2, -5.0, 7.5
    total_w = ncols * cw + 6 * abs(dx)
    X0 = (W - total_w) / 2.0 + 6 * abs(dx)
    Y0 = 252.0
    HMAX = 124.0                                   # sabse unchi tower (px)
    maxc = max(1, peak)

    def P(c, r):
        return X0 + c * cw + r * dx, Y0 + r * dy

    body, css = [], []
    for i, col in enumerate(LEVEL_FILL):
        css.append(".t%d{fill:%s}.f%d{fill:%s}.s%d{fill:%s}" % (i, col, i, shade(col, 0.72), i, shade(col, 0.5)))
    css.append("path.b{stroke:%s;stroke-width:.5;stroke-linejoin:round}" % BG)

    # floor plate (geometry)
    fl = [P(-0.3, -0.3), P(ncols + 0.3, -0.3), P(ncols + 0.3, 7.3), P(-0.3, 7.3)]
    body.append('<polygon points="%s" fill="#0a0e13" stroke="%s" stroke-opacity=".5" stroke-width="1"/>' % (" ".join("%s,%s" % (f1(x), f1(y)) for x, y in fl), DIM))
    grid = []
    for c in range(0, ncols + 1, 4):
        a, b = P(c, -0.3), P(c, 7.3)
        grid.append("M%s %sL%s %s" % (f1(a[0]), f1(a[1]), f1(b[0]), f1(b[1])))
    for r in range(0, 8):
        a, b = P(-0.3, r), P(ncols + 0.3, r)
        grid.append("M%s %sL%s %s" % (f1(a[0]), f1(a[1]), f1(b[0]), f1(b[1])))
    body.append('<path d="%s" stroke="%s" stroke-opacity=".16" stroke-width="1" fill="none"/>' % ("".join(grid), G))

    # towers: peeche se aage (row 0 = Sunday peeche), left se right
    for r in range(7):
        for c in range(ncols):
            d0 = first + timedelta(days=c * 7 + r)
            if d0 < start or d0 > today:
                continue
            n, lv = cnt[d0], lvl[d0]
            h = 1.6 if n == 0 else 6 + (HMAX - 6) * (n / float(maxc)) ** 0.8
            x, y = P(c, r)
            top = "M%s %sl%s 0 %s %s %s 0z" % (f1(x), f1(y - h), f1(cw), f1(dx), f1(dy), f1(-cw))
            front = "M%s %sl%s 0 0 %s %s 0z" % (f1(x + dx), f1(y + dy - h), f1(cw), f1(h), f1(-cw))
            side = "M%s %sl%s %s 0 %s %s %sz" % (f1(x + cw), f1(y - h), f1(dx), f1(dy), f1(h), f1(-dx), f1(-dy))
            body.append('<path class="b f%d" d="%s"/><path class="b s%d" d="%s"/><path class="b t%d" d="%s"/>' % (lv, front, lv, side, lv, top))

    # month labels (front edge)
    seen = None
    for c in range(ncols):
        d0 = first + timedelta(days=c * 7 + 3)
        if d0 < start or d0 > today:
            continue
        if seen != d0.month:
            seen = d0.month
            x, y = P(c, 6.9)
            body.append('<text x="%s" y="%s" font-size="11" fill="%s">%s</text>' % (f1(x - 6), f1(y + 20), MUTE, d0.strftime("%b")))
    # peak marker
    pc, pr = (peak_day - first).days // 7, (peak_day.weekday() + 1) % 7
    px, py = P(pc, pr)
    ph = HMAX
    body.append('<path d="M%s %sv-%s" stroke="%s" stroke-width="1" stroke-dasharray="3 3" opacity=".9"/>' % (f1(px + cw / 2 + dx / 2), f1(py - ph - 3), 14, G))
    body.append('<text x="%s" y="%s" font-size="11" fill="%s" text-anchor="middle">peak %d</text>' % (f1(px + cw / 2 + dx / 2), f1(py - ph - 21), G, peak))
    # scanning beam (geometry + code vibe)
    body.append('<rect x="0" y="120" width="2" height="190" fill="%s" opacity="0"><animate attributeName="x" values="40;960" dur="7s" repeatCount="indefinite"/>'
                '<animate attributeName="opacity" values="0;.28;0" dur="7s" repeatCount="indefinite"/></rect>' % G)

    # weekly activity (polyline area)
    cx0, cx1, cy0, cy1 = 66.0, 934.0, 536.0, 396.0
    wm = max(weeks) or 1
    nice = int(math.ceil(wm / 50.0) * 50) or 50
    pts = [(cx0 + (cx1 - cx0) * i / float(max(1, ncols - 1)), cy0 - (cy0 - cy1) * w / float(nice)) for i, w in enumerate(weeks)]
    body.append('<text x="40" y="372" font-size="13" font-weight="700" fill="%s">WEEKLY ACTIVITY</text><text x="176" y="372" font-size="12" fill="%s">// commits + PRs + issues per week</text>' % (WHITE, DIM))
    gl = []
    for k in range(5):
        yy = cy0 - (cy0 - cy1) * k / 4.0
        gl.append("M%s %sH%s" % (f1(cx0), f1(yy), f1(cx1)))
        body.append('<text x="%s" y="%s" font-size="10" fill="%s" text-anchor="end">%d</text>' % (f1(cx0 - 8), f1(yy + 3), MUTE, nice * k / 4))
    body.append('<path d="%s" stroke="%s" stroke-opacity=".18" stroke-width="1" fill="none"/>' % ("".join(gl), G))
    area = "M%s %s" % (f1(pts[0][0]), f1(cy0)) + "".join("L%s %s" % (f1(x), f1(y)) for x, y in pts) + "L%s %sz" % (f1(pts[-1][0]), f1(cy0))
    line = "M" + "L".join("%s %s" % (f1(x), f1(y)) for x, y in pts)
    plen = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
    body.append('<path d="%s" fill="url(#ar)"/>' % area)
    body.append('<path d="%s" fill="none" stroke="%s" stroke-width="2" stroke-linejoin="miter" stroke-dasharray="%s" stroke-dashoffset="0">'
                '<animate attributeName="stroke-dashoffset" from="%s" to="0" dur="2.4s" fill="freeze"/></path>' % (line, G, f1(plen + 4), f1(plen + 4)))
    for i, (x, y) in enumerate(pts):
        big = weeks[i] == max(weeks)
        body.append('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="1"/>' % (f1(x), f1(y), 4 if big else 2.2, "#ffffff" if big else BG, G))
    mi = weeks.index(max(weeks))
    body.append('<text x="%s" y="%s" font-size="11" fill="%s" text-anchor="middle">%d</text>' % (f1(pts[mi][0]), f1(pts[mi][1] - 10), WHITE, weeks[mi]))

    # header (title + stat tags)
    body.append('<text x="40" y="52" font-size="26" font-weight="800" fill="%s">CONTRIBUTION MATRIX</text>' % WHITE)
    body.append('<text x="40" y="74" font-size="12" fill="%s">// github.com/%s  /  last 12 months  /  3D skyline: height = contributions per day</text>' % (DIM, user))
    tags = [("TOTAL", "{:,}".format(total)), ("ACTIVE", "%d/365" % active), ("STREAK", "%dd" % streak), ("LONGEST", "%dd" % longest)]
    x = 960.0
    for label, val in reversed(tags):
        wv = max(len(label), len(val)) * 8.4 + 30
        x -= wv
        pts_ = "%s,%s %s,%s %s,%s %s,%s" % (f1(x + 10), 28, f1(x + wv), 28, f1(x + wv - 10), 70, f1(x), 70)
        body.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="1.2"/>' % (pts_, PANEL, DIM))
        body.append('<text x="%s" y="42" font-size="9" fill="%s" text-anchor="middle" letter-spacing="1">%s</text>' % (f1(x + wv / 2), MUTE, label))
        body.append('<text x="%s" y="62" font-size="17" font-weight="700" fill="%s" text-anchor="middle">%s</text>' % (f1(x + wv / 2), G, val))
        x -= 8

    # legend + stamp
    lx = 40
    body.append('<text x="%d" y="588" font-size="11" fill="%s">less</text>' % (lx, MUTE))
    for i, col in enumerate(LEVEL_FILL):
        body.append('<rect x="%d" y="578" width="11" height="11" rx="2" fill="%s"/>' % (lx + 30 + i * 15, col))
    body.append('<text x="%d" y="588" font-size="11" fill="%s">more</text>' % (lx + 112, MUTE))
    body.append('<text x="960" y="588" font-size="11" fill="%s" text-anchor="end">auto-updated %s UTC  //  peak day %s</text>' % (MUTE, datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), peak_day.strftime("%b %d")))

    defs = ('<style>%s</style><linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s" stop-opacity=".38"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient>' % ("".join(css), G, G))
    frame = ('<g stroke="%s" stroke-width="2" fill="none" stroke-linecap="square"><path d="M10 34V10H34"/><path d="M990 34V10H966"/><path d="M10 586V610H34"/><path d="M990 586V610H966"/></g>' % G)
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="%s">\n'
           '<defs>%s</defs>\n<rect width="%d" height="%d" fill="%s"/>\n%s\n%s\n</svg>\n' % (W, H, W, H, FONT, defs, W, H, BG, "\n".join(body), frame))
    xml.dom.minidom.parseString(svg.encode("utf-8"))
    stats = dict(total=total, active=active, streak=streak, longest=longest, peak=peak, weeks=len(weeks), size_kb=round(len(svg) / 1024.0, 1))
    return svg, stats


def main():
    user = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_REPOSITORY_OWNER", "iamaako")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "assets", "graph.svg")
    today = datetime.now(timezone.utc).date()
    try:
        svg, stats = build(user, today)
    except Exception as e:                      # network / GitHub hiccup: purana graph rehne do, workflow fail (aur email spam) mat karo
        print("WARN: graph update skip (%s: %s)" % (type(e).__name__, e))
        sys.exit(0 if os.path.exists(out) else 1)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(svg)
    print("graph.svg ok:", stats)


if __name__ == "__main__":
    main()
