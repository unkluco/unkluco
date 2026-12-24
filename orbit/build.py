"""Generate the profile images and the text version in README.md with Python 3.10+."""

import argparse
from html import escape
import json
import re
from math import pi, sin, cos, ceil
from pathlib import Path
from random import Random
import unicodedata
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KEYS = ("tin", "ai", "toan")
INTRO_SECONDS = 3.5
OUTRO_SECONDS = 3.5
labels = ["Tin học", "Trí tuệ nhân tạo", "Toán học"]
inks = ["#c9bcff", "#84f2eb", "#ffce94"]
ICONS = set(
    "trophy atom code algebra balloons bridge chip city compass temple flag geometry".split()
)

sans = "Arial, 'Liberation Sans', sans-serif"
mono = "Consolas, 'Liberation Mono', monospace"
serif = "'Times New Roman', 'Liberation Serif', serif"


def txt(x, y, t, size, c, w=400, f=sans, a="start", spacing=0, mx=None, extra=""):
    if mx:
        # Estimate font widths without relying on fonts installed on the build machine.
        units = 0
        for ch in unicodedata.normalize("NFD", t):
            if unicodedata.combining(ch):
                continue
            if f == mono:
                units += 0.60
            elif ch in " .ilI:!|·,":
                units += 0.285
            elif ch in "fjrt()":
                units += 0.38
            elif ch in "MWmw@":
                units += 0.88
            elif ch.isupper():
                units += 0.71
            else:
                units += 0.57 if w >= 600 else 0.55
        size = min(size, round((mx - spacing * len(t)) / max(units, 1), 1))
    return f'<text x="{x}" y="{y}" text-anchor="{a}" fill="{c}" font-size="{size}" font-family="{f}" font-weight="{w}" letter-spacing="{spacing}" {extra}>{escape(t)}</text>'


def path(d, fill="none", s="none", sw=1, o=1, ex=""):
    return f'<path d="{d}" fill="{fill}" stroke="{s}" stroke-width="{sw}" opacity="{o}" {ex}/>'


def circ(x, y, r, c, o=1, ex=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{o}" {ex}/>'


def rec(x, y, w, h, c, r=0, o=1, ex=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" opacity="{o}" {ex}/>'


def group(b, t="", ex=""):
    return f'<g transform="{t}" {ex}>{b}</g>'


def grad(id, cols, xy='x2="0" y2="1"', rad=False):
    typ = "radialGradient" if rad else "linearGradient"
    s = f'<{typ} id="{id}" {xy}>'
    for k, it in enumerate(cols):
        a = it.split(":")
        s += f'<stop offset="{a[2] if len(a) > 2 else round(k / (len(cols) - 1), 3)}" stop-color="#{a[0]}" stop-opacity="{a[1] if len(a) > 1 else 1}"/>'
    return s + f"</{typ}>"


def star(x, y, z, col, cl=""):
    return group(
        path("M0-10 Q1-1 9 0 Q1 1 0 10 Q-1 1-9 0 Q-1-1 0-10", col),
        f"translate({x} {y}) scale({z})",
        cl,
    )


def poly(arr, c, ex=""):
    return path("M" + " ".join(f"{x:g},{y:g}" for x, y in arr) + "Z", c, ex=ex)


def animated(b, cls, dur, delay, ease="ease-in-out"):
    return f'<g style="animation:{cls} {dur}s {ease} {delay}s infinite">{b}</g>'


def charts(x, y, col):
    return group(
        "".join(rec(i * 9, -h, 6, h, col, 1.6) for i, h in enumerate([14, 21, 10])),
        f"translate({x} {y})",
    )


# highlight, gilt, reflected edge, deep edge, enamel, dark field, aura, letter
palette = {
    "gold": "fffed4 ffd464 f99529 a33c13 9e4813 3d1923 ffb32c ffda7e",
    "silver": "ffffff dff6ff 8db7ef 475888 4669ae 1a234f 84baff d0e5ff",
    "lilac": "fff7ff f7d2ff ce8aff 7849ba 7944b4 30185c c97dff e4b5ff",
    "azure": "f3ffff 98eaff 5195ff 3350b5 2860bf 142652 579dff a1cdff",
    "violet": "fef7ff d4c9ff 9388ff 5444b6 534bbb 241f59 9480ff c8beff",
    "teal": "eeffff 8cf6ef 3ac7d3 1479a0 127588 0b304b 2acddf 87e7ed",
    "cyan": "ffffff ddffff 8acffa 4175b1 197684 092d4b 3de8ef b9f8ff",
    "aqua": "ffffff daffff 99cdf9 475898 405dba 182754 7797ff c3dcff",
    "bronze": "fff7da ffcb9e e17a41 923520 ab5123 481b23 ff8142 ffc395",
    "platinum": "ffffff f2f4ff a3bafa 5d6395 6860ae 2d2652 b6a7ff e1dcff",
}


def paint(p):
    return ["#" + v for v in palette[p].split()]


def url(p, k):
    return f"url(#{p}{k})"


def materials():
    s = ""
    for p, c in palette.items():
        hi, g, b, d, m, l, f, t = c.split()
        s += grad(
            p + "rim",
            [hi, g, hi, b, d, b, g, hi, b],
            'x1=".15" y1=".05" x2=".78" y2=".92"',
        )
        s += grad(p + "edge", [hi, b, d, b], 'x2=".12" y2="1"')
        s += grad(p + "lit", [hi, g, b, g], 'x2=".4" y2="1"')
        s += grad(p + "field", [m, l], 'cx=".41" cy=".24" r=".78"', True)
        s += grad(p + "aura", [f + ":.5", f + ":.28", f + ":0"], "", True)
        s += grad(p + "ribbon", [l, m, l], 'x2="1" y2="0"')
    return s


rounded = 'stroke-linejoin="round" stroke-linecap="round"'


def ink(d, c, w=2.5, o=1):
    return path(d, s=c, sw=w, o=o, ex=rounded)


def loop(r, c, w=1, o=1, ex=""):
    return circ(0, 0, r, "none", o, f'stroke="{c}" stroke-width="{w}" ' + ex)


def gemstar(x, y, r, col, n=5):
    pts = []
    for j in range(n * 2):
        k = r * (0.46 if j % 2 else 1)
        t = pi * j / n
        pts.append((round(x + sin(t) * k, 1), round(y - cos(t) * k, 1)))
    return poly(pts, col)


def glyph(item):
    icon = item["icon"]
    p = item["color"]
    hi, g, b, d, m, l, f, t = paint(p)
    shine = url(p, "lit")
    if icon == "trophy":
        s = ink("M-18-14H-27Q-26 4-11 6 M18-14H27Q26 4 11 6", g, 4)
        s += path(
            "M-19-19H19Q18 8 4 11V16Q4 19 12 19V23H-12V19Q-4 19-4 16V11Q-18 8-19-19Z",
            shine,
        )
        s += path("M-18-18H-8Q-10 1-1 10Q-14 8-18-18", hi, o=0.68)
        s += rec(-21, -22, 42, 4, hi, 2) + gemstar(0, -7, 10, m)
    if icon == "code":
        s = ink("M-13-11-26 1-13 13 M13-11 26 1 13 13 M6-19-6 20", shine, 5.3)
        s += star(19, -19, 0.62, hi) + star(-20, 21, 0.43, g)
    if icon == "balloons":
        s = ""
        for x, y, col, k in [(-16, -5, b, 1), (16, -6, g, -1), (0, -14, hi, 0)]:
            s += ink(f"M{x} {y + 12}Q{x + 5 * k} 14 {-5 * k} 25", col, 1.6)
            s += group(
                path(
                    "M0 14C-5 12-12 5-12-2A12 12 0 0 1 12-2C12 5 5 12 0 14L3 17H-3Z",
                    col,
                    l,
                    1,
                )
                + ink("M-7-4Q-6-8-2-9", m, 2.1, 0.6),
                f"translate({x} {y})",
            )
    if icon == "bridge":
        s = ink(
            "M-27 9H27M-24 9V2Q-12-11 0 2T26 0 M-23 9Q-14-21-5-3 M-15 8V-7M-7 9V-5 M7 8V-5M15 9V-8M23 9V-1 M-19 16Q-14 13-8 16T3 16T14 16L19 16",
            g,
            2.8,
        )
        s += path("M-3-6A11 11 0 0 1 18-6Z", hi) + star(-12, -18, 0.65, hi)
    if icon == "city":
        s = ink(
            "M-23 18V0H-13V18M-9 18V-15L3-21V18M2-21V-27M8 18V-6L18-1V18M-26 18H26",
            shine,
            3,
        )
        s += ink("M-5-9H-1M-5-2H-1M-5 5H-1M-5 12H-1", hi, 2) + star(16, -16, 0.77, hi)
    if icon == "compass":
        s = loop(21, g, 2) + loop(25, b, 1, 0.85, 'stroke-dasharray="1 4.24"')
        for j in range(4):
            s += group(
                path("M0-28 6-6 0 0Z", hi) + path("M0-28-6-6 0 0Z", b),
                f"rotate({j * 90 + 25})",
            )
        s += circ(0, 0, 5, l) + circ(0, 0, 3, g)
    if icon == "temple":
        s = path(
            "M-27-10Q-10-11 0-24Q10-11 27-10L21-6H-21ZM-24 3Q-10 2 0-10Q10 2 24 3L21 6H-21Z",
            shine,
        )
        s += ink(
            "M-16-8V1M16-8V1M-15 6V17M15 6V17 M-20 18H20M-24 23H24M-6 18V13A6 6 0 0 1 6 13V18",
            g,
            3,
        )
    if icon == "flag":
        s = (
            path("M-25 18-7-5 2 6 10-4 26 18Z", shine)
            + ink("M-7-2V-24", hi, 3)
            + path("M-7-23Q0-27 14-21L9-16 12-10Q3-15-7-11Z", g)
        )
        s += path("M-18 16-7 3-4 8-7 7Z", m)
    if icon == "atom":
        s = ""
        for a in [0, 60, 120]:
            s += group(
                f'<ellipse rx="29" ry="11.8" stroke="{g}" stroke-width="2" fill="none"/>'
                + circ(29, 0, 3.4, hi),
                f"rotate({a - 20})",
            )
        s += circ(0, 0, 6, hi) + star(0, 0, 1.15, hi)
    if icon == "chip":
        s = rec(-19, -19, 38, 38, "none", 5, ex=f'stroke="{g}" stroke-width="2.7"')
        for j in range(4):
            s += group(ink("M-11-19V-26M0-19V-26M11-19V-26", g, 3), f"rotate({j * 90})")
        s += txt(0, 7, "AI", 21, hi, 700, mono, "middle")
    if icon == "algebra":
        s = txt(
            -3, 14, "x", 52, hi, 700, serif, "middle", extra='font-style="italic"'
        ) + txt(16, -7, "2", 22, g, 700, serif, "middle")
        s += ink("M-21 22H22", g, 1.9) + star(-18, -17, 0.55, g)
    if icon == "geometry":
        s = ink(
            "M-20 18-1-19 20 18 M0-19V-26M-16 7Q0 15 16 7M21 20 16 17 M-25 18Q0 28 25 18",
            g,
            2.8,
        )
        s += circ(0, -16, 6, g) + circ(0, -16, 3, m) + star(0, 0, 0.67, hi)
    return group(s, "translate(0 -5)")


def wreath(p, wing):
    hi, g, b, d, m, l, f, t = paint(p)
    side = ""
    if wing:
        for j in range(4):
            x = 92 - 6 * j
            y = -41 + 17 * j
            side += path(
                f"M50 {y + 22}Q73 {y + 15} {x} {y}L{x - 5} {y + 15}Q74 {y + 26} 47 {y + 32}Z",
                url(p, "rim"),
                l,
                0.85,
            )
            side += path(f"M54 {y + 24}L{x - 3} {y + 5}L{x - 7} {y + 12}Z", hi, o=0.65)
    else:
        side = ink("M48 43Q83 14 64-35", b, 1.8)
        for j in range(7):
            a = (j * 10.7 - 30) * pi / 180
            x = 70 * cos(a)
            y = 70 * sin(a)
            side += group(
                path("M0 6Q-3-5 9-15Q12-1 0 6", url(p, "lit"))
                + path("M1 5Q3-2 9-15Q10-1 1 5", b),
                f"translate({x:.1f} {y:.1f}) rotate({j * 10.7 - 32})",
            )
    return side + group(side, "scale(-1 1)")


def emblem(item, pos):
    icon = item["icon"]
    short = len(item["year"]) <= 4
    p = item["color"]
    hi, g, b, d, m, l, f, t = paint(p)
    rim = url(p, "rim")
    face = url(p, "field")
    s = wreath(p, icon in ("trophy", "code", "atom", "algebra"))
    # Faceted outer frame, recessed enamel and polished inner rim
    n = (
        8
        if icon in ("city", "temple", "flag", "bridge")
        else 12
        if icon in ("atom", "chip", "algebra", "geometry")
        else 16
    )

    def point(j, r):
        a = j * 2 * pi / n
        return round(r * sin(a), 2), round(-r * cos(a), 2)

    def shell(r, col, stroke, sw=1):
        return poly(
            [point(j, r) for j in range(n)],
            col,
            f'style="stroke:{stroke};stroke-width:{sw};stroke-linejoin:round"',
        )

    s += group(shell(63, d, l, 2), "translate(0 3)") + shell(63, rim, g, 1)
    for j in range(n):
        s += poly(
            [point(j, 62), point(j + 1, 62), point(j + 0.5, 51)],
            hi if j % 2 else m,
            'style="opacity:.47"',
        )
    s += shell(54.5, l, d, 0.9) + shell(52, face, g, 1.8)
    for j in range(0, 360, 15):
        s += group(path("M0-46 6-45 0-17Z", g, o=0.075), f"rotate({j})")
    s += loop(44.5, b, 1, 0.83) + loop(40, g, 1.3, 0.73, 'stroke-dasharray="1.2 3.83"')
    s += glyph(item)
    for a in [-90, 90, 0]:
        s += group(
            path("M0-64 6-57 0-50-6-57Z", l)
            + path("M0-62 4-57 0-52-4-57Z", g)
            + path("M0-62V-52L-4-57Z", hi),
            f"rotate({a})",
        )
    # Ribbed folded tails behind the year
    tail = path("M37 41 67 38 60 49 66 62 40 65Z", url(p, "edge"), l, 1) + path(
        "M41 59 49 57 40 65Z", d
    )
    s += tail + group(tail, "scale(-1 1)")
    s += path("M-48 34Q0 39 48 34V58Q0 64-48 58Z", url(p, "ribbon"), rim, 1.8)
    s += txt(
        0,
        54,
        item["year"],
        18.8 if short else 15.5,
        hi,
        700,
        mono,
        "middle",
        1 if short else 0,
        mx=86,
    )
    if short:
        s += star(34, 48, 0.4, hi) + star(-34, 48, 0.4, hi)
    s += animated(
        star(-39, -44, 0.98, hi) + star(51, 17, 0.58, hi),
        "glow",
        3.7,
        -round(0.67 * pos, 2),
    )
    return s


def head(m, w, h, profile, *, compact=False):
    hero_height = 532 if m else 440
    defs = grad("sky", ["080d20", "191537", "231642"], 'x2="1" y2=".05"')
    defs += grad("nebula", ["af74ff:.78", "7d5cf8:.4", "6d4fff:0"], "", True)
    defs += grad("ocean", ["67cfff:.43", "316eff:.15", "4c6aff:0"], "", True)
    defs += grad(
        "world",
        ["12112f", "191844", "392781", "8561e6", "dbc8ff", "fcf7ff"],
        'cx=".32" cy=".83" r=".92"',
        True,
    )
    defs += grad("shade", ["0b0b21:0", "0c0b22:.9", "0c0b22"], 'x2="0" y2="1"')
    defs += grad(
        "moon",
        ["fffaff", "c9b9ff", "8369d4", "382971"],
        'cx=".28" cy=".17" r=".91"',
        True,
    )
    defs += grad(
        "band",
        ["acbaff:.18", "95e5ff", "ffffff", "f7ceff", "b594ff:.22"],
        'x2="1" y2=".15"',
    )
    defs += grad("beam", ["768bff", "d3bbff", "91edff"], 'x2="1" y2="0"')
    defs += '<clipPath id="planet">' + circ(0, 0, 119, "white") + "</clipPath>"
    sky = (
        rec(0, 0, w, hero_height, "url(#sky)")
        + circ(w - 160, 140, 350, "url(#nebula)")
        + circ(80, 360, 400, "url(#ocean)", 0.55)
    )
    rng = Random(34)
    for i in range(146):
        x = rng.randrange(w)
        y = rng.randrange(330)
        if x < 500 and 25 < y < 206 or m and x < 205 and y < 265:
            continue
        sky += circ(
            x,
            y,
            rng.choice([0.55, 0.8, 1, 1.35]),
            "#dad7ff",
            rng.choice([0.28, 0.4, 0.66, 0.85]),
        )
    for i, (x, y, s) in enumerate(
        [
            (536, 50, 0.7),
            (622, 122, 1.1),
            (568, 200, 0.56),
            (927, 181, 1.2),
            (906, 36, 0.6),
            (692, 44, 0.41),
        ]
    ):
        if m and x in (536, 692):
            continue
        sky += animated(
            star(x - (456 if m else 0), y + (30 if m else 0), s, "#e2daff"),
            "glow",
            3 + i % 3,
            -i * 0.45,
        )
    planet = circ(0, 0, 196, "url(#nebula)") + circ(0, 0, 119, "url(#world)")
    belts = ""
    for j in range(46):
        y = -127 + j * 5.6
        belts += path(
            f"M-150 {y:g}q95 51 296 5",
            s=rng.choice(["#cfabff", "#969bff", "#5737c4"]),
            sw=round(rng.uniform(0.4, 4), 1),
            o=rng.choice([0.08, 0.11, 0.15, 0.2]),
        )
    planet += '<g clip-path="url(#planet)">' + group(belts, "rotate(-24)") + "</g>"
    planet += circ(0, 0, 118.8, "none", 0.84, 'stroke="url(#band)" stroke-width="1.4"')

    def rings(front):
        b = ""
        for r, sw, op in [
            (153, 1, 0.5),
            (169, 3, 0.65),
            (174, 1, 0.9),
            (185, 10, 0.45),
            (194, 2, 0.88),
            (199, 2, 0.33),
            (212, 0.85, 0.75),
            (236, 0.8, 0.56),
        ]:
            b += path(
                f"M-{r} 0a{r} {round(r * 0.215, 1)} 0 0 {int(not front)} {2 * r} 0",
                s="url(#band)",
                sw=sw,
                o=op,
            )
        return group(b, "rotate(-23)")

    art = rings(False) + planet + rings(True)
    art += group(
        '<ellipse rx="263" ry="98" fill="none" stroke="#d5d2ff" opacity=".48" stroke-dasharray="2 5"/>',
        "rotate(-27)",
    )
    art += group(
        animated(
            circ(221, 0, 39, "url(#ocean)")
            + circ(221, 0, 7, "#efffff")
            + star(221, 0, 1.8, "white"),
            "turn",
            15,
            -6,
            "linear",
        ),
        "rotate(-23) scale(1 .29)",
    )
    art += animated(
        circ(-175, -65, 18, "url(#moon)")
        + circ(150, 56, 10, "url(#moon)")
        + star(134, -64, 1.25, "white"),
        "bob",
        6,
        0,
    )
    art += star(-104, 74, 0.91, "#eeffff")
    if compact:
        return compact_head(profile, w, h, defs, art)
    b = sky
    b += rec(0, hero_height - 242, w, 242, "url(#shade)")
    defs += grad("vignette", ["0c0b22:0", "0c0b22:.75", "0c0b22:1", "0c0b22:1"])
    b += rec(0, 254 if m else 205, w, 280, "url(#vignette)") + rec(
        0, 530 if m else 480, w, h - 450, "#0c0b22"
    )
    background = b
    b = ""
    x = 30 if m else 48
    b += charts(x, 57, "#a5e7ff") + txt(
        x + 37,
        55,
        profile["handle"].upper() + "   /   CODEFORCES",
        17,
        "#baebff",
        700,
        mono,
        spacing=1.7,
    )
    b += txt(
        x - 2,
        117 if m else 135,
        profile["name"],
        51 if m else 61,
        "#fcfbff",
        700,
        spacing=-2.2,
        mx=w - 60 if m else 524,
    )
    y = 168 if m else 187
    b += rec(x, y - 27, 97, 38, "#b6aaff", 19, 0.16, 'stroke="#c1b3ff"')
    b += txt(x + 48, y, profile["rank"], 20, "#d1c0ff", 700, a="middle")
    if m:
        b += txt(x, 207, "Rating cao nhất", 19, "#c4c7e6") + txt(
            x, 254, str(profile["peak"]), 46, "#fff", 700, mono
        )
    else:
        b += txt(x + 120, y, "Rating cao nhất", 21, "#c6c9e6") + txt(
            x + 282, y + 2, str(profile["peak"]), 27, "white", 700, mono
        )
    body = rec(0, 0, w, h, "#0c0b22") + background
    body += group(circ(0, 0, 410, "url(#ocean)", 0.23), f"translate(0 {h - 260})")
    body += group(circ(0, 0, 390, "url(#nebula)", 0.18), f"translate({w} {h - 165})")
    rng = Random(287)
    for i in range(118):
        body += circ(
            rng.randrange(w),
            rng.randrange(344 if m else 320, h),
            rng.choice([0.5, 0.65, 0.8, 1.2]),
            "#b7c3ff",
            rng.choice([0.22, 0.28, 0.39]),
        )
    extra, scenes = bookends(profile, m, w, h)
    body += scenes
    body += group(
        animated(art, "bob", 9, -3),
        "translate(414 208) scale(.56)" if m else "translate(765 120) scale(.84)",
        'class="traveller"',
    )
    body += group(b, ex='class="identity"')
    return defs + extra, body


def compact_head(profile, w, h, defs, art):
    """A single panel with room for a pair of badges inside GitHub's fixed frame."""
    body = rec(0, 0, w, h, "url(#sky)")
    body += circ(404, 58, 288, "url(#nebula)", .87)
    body += circ(30, 150, 252, "url(#ocean)", .59)
    body += rec(0, 32, w, h - 32, "url(#shade)")
    body += circ(500, 494, 245, "url(#nebula)", .17)
    rng = Random(42)
    for _ in range(122):
        x, y = rng.randrange(w), rng.randrange(h)
        if x < 330 and 15 < y < 140:
            continue
        body += circ(x, y, rng.choice([.5, .75, 1]), "#d0ddff", rng.uniform(.24, .64))
    identity = txt(25, 36, profile["handle"].upper() + " / CODEFORCES", 17,
                   "#afeaff", 700, mono, spacing=1.45, mx=280)
    identity += txt(23, 81, profile["name"], 38, "#fbfbff", 700, spacing=-1.25, mx=306)
    identity += rec(24, 96, 82, 30, "#ac93fa", 15, .21)
    identity += txt(65, 117, profile["rank"], 18, "#dbcfff", 700, a="middle", mx=73)
    identity += txt(120, 117, "Rating cao nhất", 17, "#d9d9f4")
    identity += txt(253, 118, str(profile["peak"]), 22, "#fff", 700, mono)
    body += group(circ(270, 162, 324, "url(#nebula)", .78), ex='class="cinema"')
    body += group(animated(art, "bob", 8, -2), "translate(422 78) scale(.46)", 'class="traveller"')
    body += group(identity, ex='class="identity"')
    title = txt(270, 322, profile["intro"], 22, "#d8d6ff", a="middle", mx=456)
    title += txt(270, 385, profile["name"], 48, "#fbfbff", 700, a="middle", spacing=-1.4, mx=475)
    title += txt(270, 435, profile["handle"].upper() + " / CODEFORCES", 20,
                 "#a9e7ff", 700, mono, "middle", 1.6, mx=432)
    body += group(title, ex='class="opening"')
    thanks = txt(270, 340, profile["outro"], 33, "#f8f6ff", 700, a="middle", mx=458)
    thanks += star(270, 398, 1, "#ceefff")
    body += group(thanks, ex='class="closing"')
    return defs, body


def symbol(k, c):
    if k == 0:
        return ink("M-7-8-15 0-7 8M7-8 15 0 7 8M3-12-3 12", c, 2.7)
    if k == 1:
        return (
            rec(-10, -10, 20, 20, "none", 3, ex=f'stroke="{c}" stroke-width="2.1"')
            + "".join(
                group(ink("M-5-10V-14M0-10V-14M5-10V-14", c, 2), f"rotate({j * 90})")
                for j in range(4)
            )
            + rec(-4, -4, 8, 8, c, 1)
        )
    return ink("M9-7V-10H-8L1 0-8 10H9V7", c, 2.6)


def nav(k, m, w):
    y = 318 if m else 265
    left = 20 if m else 40
    size = (w - 2 * left) / 3
    xx = round(left + size * k, 2)
    s = ""
    for j in range(3):
        active = j == k
        col = inks[j] if active else "#9699be"
        mid = round(left + (j + 0.5) * size, 1)
        w2 = (53, 84, 60)[j] if not m else (38, 27, 48)[j]
        s += group(
            symbol(j, col),
            f"translate({mid - w2} {y - 2}) scale({0.82 if m else 0.94})",
        )
        s += txt(
            mid + 17,
            y + 5,
            ["Tin", "AI", "Toán"][j] if m else labels[j],
            22,
            col,
            700,
            a="middle",
            spacing=-0.35,
        )
    s += rec(left, y + 27, w - 2 * left, 2, "#8385b8", 1, 0.25)
    s += rec(xx + 1, y + 26, round(size - 2, 1), 4, inks[k], 2, 0.29)
    s += group(
        f'<g class="meter">{rec(0, 0, round(size - 2, 1), 4, inks[k], 2)}</g>',
        f"translate({xx + 1} {y + 26})",
    )
    return s


def constellations(k, x, y, z):
    col = inks[k]
    s = ""
    for rot in [-30, 32]:
        s += group(
            f'<ellipse rx="110" ry="49" stroke="{col}" stroke-width=".55" fill="none" opacity=".24" stroke-dasharray="1 2"/>'
            + circ(110, 0, 1.7, col)
            + circ(-110, 0, 1.25, col),
            f"rotate({rot})",
        )
    rng = Random(x + y)
    for i in range(22):
        t = rng.random() * pi * 2
        r = rng.randrange(78, 108)
        xx = round(cos(t) * r, 1)
        yy = round(sin(t) * r * 0.8, 1)
        s += circ(xx, yy, rng.choice([0.4, 0.6, 0.88]), col, 0.73)
    return group(s, f"translate({x} {y}) scale({z})")


def badge(item, k, pos, m, count, *, compact=False):
    large = count <= 2 and not compact
    if compact:
        x, y = (270 if count == 1 else 141 + pos * 258), 282
        z, f, dy, mx = 1.04, 24, 103, 242
    elif large:
        z = 2.14 if m else 2.07
        x = 270 if m else (500 if count == 1 else 265 + pos * 470)
        y = (850 if count == 1 else 550 + pos * 602) if m else 502
        f = 44 if m else 42
        dy = 203
        mx = 458 if m else 440
    else:
        cols = 2 if m else (3 if count in (3, 5, 6) else 4)
        rows = ceil(count / cols)
        row, col_idx = divmod(pos, cols)
        across = min(cols, count - row * cols)
        step = (516 if m else 968) / cols
        x = round((270 if m else 500) + (col_idx - (across - 1) / 2) * step)
        if m:
            y = round(448 + row * 920 / (rows - 1))
        else:
            y = 400 + row * 312 if rows > 1 else 556
        z = 1.04 if m else (1.15 if cols == 3 else 1)
        f = 24 if m else 22.5
        dy = 105 if m else 102
        mx = 242 if m else 230
    p = item["color"]
    hi, g, b, d, field, l, shine, col = paint(p)
    s = circ(x, y, round(z * 119), url(p, "aura"), 0.84)
    if large:
        s += constellations(k, x, y, z)
    else:
        s += group(
            f'<ellipse rx="106" ry="44" stroke="{shine}" stroke-width=".9" opacity=".34" fill="none" stroke-dasharray="2 4"/>'
            + circ(106, 0, 2, hi, 0.79)
            + circ(-106, 0, 1.9, g, 0.82),
            f"translate({x} {y}) rotate({-24 if pos % 2 == 0 else 24})",
        )
    s += animated(
        star(x - 87 * z, y - 18 * z, 0.57 * z, g)
        + star(x + 81 * z, y + 31 * z, 0.59 * z, hi),
        "glow",
        round(3.2 + 0.27 * pos, 2),
        -pos * 0.75,
    )
    gfx = group(emblem(item, pos), f"scale({z})")
    s += group(
        animated(
            gfx, "float", round(4.6 + (pos % 3) * 0.45, 2), round(-0.23 - pos * 1.22, 2)
        ),
        f"translate({x} {y})",
    )
    label = txt(
        x,
        y + dy,
        item["award"],
        f,
        col,
        700,
        a="middle",
        spacing=-0.55 if not large else -1.1,
        mx=mx,
    )
    for line, st in enumerate(item["lines"]):
        if large:
            bold = line == 0 or (line == 1 and item["lines"][0].startswith("Olympic"))
            size = 29 if bold else 25
            baseline = y + dy + 47 + line * 38
        else:
            bold = line == 0
            size = (20.7 if m else 19.4) if bold else (19.1 if m else 17.8)
            baseline = y + dy + 29 + line * (23.6 if m else 24)
        label += txt(
            x,
            round(baseline, 1),
            st,
            size,
            "#f5f5ff" if bold else "#bbc3e1",
            700 if bold else 400,
            a="middle",
            spacing=-0.3 if bold else -0.1,
            mx=mx,
        )
    return '<g class="prize">' + s + '<g class="caption">' + label + "</g></g>\n"


def pages(profile):
    """Keep each category together. Allow extra screens as the collection grows."""
    plan = []
    for k, key in enumerate(KEYS):
        items = profile[key]
        if not items:
            raise ValueError(f"{key}: need at least one award")
        for j, item in enumerate(items):
            if item["icon"] not in ICONS or item["color"] not in palette:
                raise ValueError(f"{key}[{j}]: unknown icon or color")
            lines = item["lines"]
            if not isinstance(lines, list) or not 1 <= len(lines) <= 4:
                raise ValueError(f"{key}[{j}]: supply 1 to 4 caption lines")
            for value in [item["year"], item["award"], *lines]:
                if not isinstance(value, str) or not value.strip() or "\n" in value:
                    raise ValueError(f"{key}[{j}]: expected non-empty single-line text")
        for start in range(0, len(items), 8):
            chunk = items[start : start + 8]
            seconds = max(8, 6 + len(chunk))
            plan.append((k, chunk, seconds))
    return plan


def bookends(profile, mobile, w, h):
    """Draw an opening title and a closing flight against one continuous sky."""
    cx = w // 2
    defs = grad("night", ["090b24", "191341", "0a102c"])
    defs += grad("flare", ["ffffff", "9cedff:.76", "af84ff:.24", "684fff:0"], "", True)
    defs += grad(
        "horizon",
        ["0c0d26", "111231:1:.82", "1e1a50:1:.93", "564bc0:1:.98", "c2f7ff"],
        'cx=".5" cy=".5" r=".5"',
        True,
    )
    defs += grad("trail", ["67eeff:0", "89dbff", "d3b0ff", "fff0cb"], 'x2="1" y2="0"')
    sky = rec(0, 0, w, h, "url(#night)")
    sky += circ(cx, 512 if mobile else 308, w * 0.65, "url(#nebula)", 0.71)
    sky += circ(w * 0.07, h * 0.68, w * 0.68, "url(#ocean)", 0.34)
    rng = Random(79)
    for i in range(260):
        x, y = rng.randrange(w), rng.randrange(h)
        sky += circ(
            x,
            y,
            rng.choice([0.5, 0.75, 0.9, 1.3]),
            "#ced6ff",
            rng.choice([0.21, 0.42, 0.72]),
        )
    for j, (x, y) in enumerate(
        [
            (0.12, 0.21),
            (0.63, 0.095),
            (0.87, 0.36),
            (0.08, 0.51),
            (0.82, 0.14),
            (0.26, 0.11),
            (0.71, 0.89),
            (0.19, 0.8),
            (0.95, 0.72),
        ]
    ):
        sky += animated(
            star(round(w * x), round(h * y), [0.6, 0.94, 1.2][j % 3], "#d5e3ff"),
            "glow",
            2 + j % 3,
            -j * 0.78,
        )
    # Keep the title, legend and plane separate so the transition can stagger them.
    title_y = 820 if mobile else 588
    intro = txt(
        cx,
        title_y,
        profile["intro"],
        28 if mobile else 30,
        "#cecaff",
        400,
        a="middle",
        mx=w - 62,
    )
    intro += txt(
        cx,
        title_y + (85 if mobile else 97),
        profile["name"],
        56 if mobile else 86,
        "#fcfcff",
        700,
        a="middle",
        spacing=-2.2,
        mx=w - 55,
    )
    line_y = title_y + (140 if mobile else 148)
    intro += path(f"M{cx - 141} {line_y}h120m42 0h120", s="#b7baff", sw=1.3, o=0.62)
    intro += star(cx, line_y, 1.24, "#eeeaff")
    legend = ""
    for i, label in enumerate(labels):
        x = 178 if mobile else [198, 416, 718][i]
        y = 1046 + 80 * i if mobile else 812
        legend += group(symbol(i, inks[i]), f"translate({x - 33} {y - 7}) scale(1.05)")
        legend += txt(x, y, label, 27 if mobile else 24, inks[i], 700)
    streak = path("M-185 0L0-1.4V1.4Z", "url(#trail)") + star(0, 0, 1, "#fff")
    intro += group(
        group(streak, ex='class="comet"'),
        f"translate({w * 0.48} {h * 0.07}) rotate(-26)",
    )
    opening = group(intro, ex='class="intro-copy"') + group(legend, ex='class="legend"')

    # The bright limb of a distant planet sits below the farewell.
    base = h - (259 if mobile else 165)
    radius = round(w * 1.15)
    arc = circ(cx, base + radius, radius, "url(#horizon)")
    arc += circ(
        cx, base + radius, radius, "none", 0.92, 'stroke="#cdffff" stroke-width="2"'
    )
    for j in (7, 18, 35):
        arc += circ(
            cx,
            base + radius,
            radius + j,
            "none",
            0.25,
            'stroke="#b4bcff" stroke-width="1"',
        )
    arc += circ(cx, base, 155, "url(#flare)", 0.66)
    arc += group(circ(0, 0, 135, "url(#flare)"), f"translate({cx} {base}) scale(2 .09)")
    y = 947 if mobile else 534
    closing = group(arc, ex='class="dawn"')
    closing += txt(
        cx,
        y,
        profile["outro"],
        42 if mobile else 58,
        "#fcfcff",
        700,
        a="middle",
        spacing=-1.3,
        mx=w - 48,
    )
    closing += txt(
        cx,
        y + (73 if mobile else 67),
        "@" + profile["github"],
        27 if mobile else 28,
        "#b7daff",
        700,
        mono,
        "middle",
        spacing=2,
    )
    # A dotted loop and a folded paper plane share one coordinate system.
    route = "M-355 30C-282 86-171 84-111 9C-54-64-127-91-138-27C-149 39-56 69 71-45"
    trace = path(
        route,
        s="url(#trail)",
        sw=2.8,
        o=0.95,
        ex='class="trace" stroke-dasharray="5 9" stroke-linecap="round"',
    )
    plane = path("M-61-26 72-54 6 50-8 9Z", "#ebefff")
    plane += path("M-8 9 72-54-18 30Z", "#8791e4")
    plane += path("M-18 30-11-3 72-54-8 9Z", "#bbbcff")
    plane += path("M-61-26 72-54-11-3Z", "#fcffff")
    plane += path("M-8 9 72-54 6 50Z", "url(#beam)")
    plane += path("M-18 30-8 9-5 20Z", "#6765c3")
    plane += star(72, -54, 1.2, "#fff")
    flight = trace + group(
        animated(plane, "float", 3.5, 0), "translate(110 -62) rotate(-6)"
    )
    closing += group(
        group(flight, ex='class="flight"'),
        "translate(306 755) scale(.83)" if mobile else "translate(525 383)",
    )
    return defs, group(sky, ex='class="cinema"') + group(
        opening, ex='class="opening"'
    ) + group(closing, ex='class="closing"')


def scene_style(total, mobile, *, compact=False):
    """Use seconds on the shared loop, including when extra pages are added."""
    start = INTRO_SECONDS
    end = total - OUTRO_SECONDS

    def frames(name, pairs):
        stops = "".join(
            f"{round(sec * 100 / total, 5)}%{{{rule}}}" for sec, rule in pairs
        )
        return f"@keyframes {name}{{{stops}}}\n"

    center = (
        "translate(270px,510px) scale(1.02)"
        if mobile
        else "translate(500px,306px) scale(1.55)"
    )
    corner = (
        "translate(414px,208px) scale(.56)"
        if mobile
        else "translate(765px,120px) scale(.84)"
    )
    far = (
        "translate(140px,278px) scale(.55)"
        if mobile
        else "translate(210px,166px) scale(.52)"
    )
    if compact:
        center = "translate(266px,153px) scale(.93)"
        corner = "translate(422px,78px) scale(.46)"
        far = "translate(270px,158px) scale(.77)"
    css = frames(
        "journey",
        [
            (t, "transform:" + v)
            for t, v in [
                (0, center),
                (start - 1.08, center),
                (start - 0.03, corner),
                (end - 0.5, corner),
                (end + 0.43, far),
                (total - 0.72, far),
                (total, center),
            ]
        ],
    )
    for name, stops in [
        (
            "skyFade",
            [
                (0, 1),
                (start - 1, 1),
                (start, 0),
                (end - 0.55, 0),
                (end + 0.25, 1),
                (total, 1),
            ],
        ),
        (
            "headerFade",
            [
                (0, 0),
                (start - 0.72, 0),
                (start - 0.04, 1),
                (end - 0.55, 1),
                (end + 0.03, 0),
                (total, 0),
            ],
        ),
        (
            "openingFade",
            [(0, 1), (start - 1, 1), (start - 0.39, 0), (total - 0.55, 0), (total, 1)],
        ),
        (
            "closingFade",
            [
                (0, 0),
                (end - 0.35, 0),
                (end + 0.27, 1),
                (total - 0.78, 1),
                (total - 0.21, 0),
                (total, 0),
            ],
        ),
    ]:
        css += frames(name, [(s, f"opacity:{o}") for s, o in stops])
    for name, begin, finish, initial, final in [
        ("shoot", 0, 2.4, "translateX(-500px)", "translateX(840px)"),
        ("fly", end - 0.34, end + 0.94, "translate(-90px,60px)", "translate(0,0)"),
        ("rise", end - 0.36, end + 0.96, "translateY(100px)", "translateY(0)"),
    ]:
        css += frames(
            name,
            [
                (begin, "transform:" + initial),
                (finish, "transform:" + final),
                (total, "transform:" + final),
            ],
        )
    css += f"""
    .cinema,.opening,.closing{{opacity:0}}
    .cinema,.identity,.traveller,.opening,.closing,.comet,.flight,.dawn{{
        animation-duration:{total}s;animation-timing-function:cubic-bezier(.38,0,.18,1);animation-iteration-count:infinite
    }}
    .cinema{{animation-name:skyFade}}
    .identity{{animation-name:headerFade}}
    .traveller{{animation-name:journey}}
    .opening{{animation-name:openingFade}}
    .closing{{animation-name:closingFade}}
    .comet{{animation-name:shoot;animation-timing-function:linear}}
    @keyframes dash {{to{{stroke-dashoffset:-14}}}}
    .trace{{animation:dash .7s linear infinite}}
    .flight{{animation-name:fly}}
    .dawn{{animation-name:rise}}
    @keyframes arrive {{from{{transform:translateY(22px);opacity:.05}}to{{transform:translateY(0);opacity:1}}}}
    .intro-copy{{animation:arrive .6s ease-out both}}
    .legend{{animation:arrive .62s .16s ease-out both}}
    """
    return css


def style(plan, mobile, *, compact=False):
    total = INTRO_SECONDS + sum(duration for _, _, duration in plan) + OUTRO_SECONDS
    css = """
    @keyframes bob {0%,100%{transform:translateY(-4px)}50%{transform:translateY(5px)}}
    @keyframes turn {to{transform:rotate(360deg)}}
    @keyframes glow {0%,100%{opacity:.24}50%{opacity:1}}
    @keyframes float {0%,100%{transform:translateY(-5px)}50%{transform:translateY(5px)}}
    .panel,.meter{animation-duration:TOTALs;animation-iteration-count:infinite}
    .panel{opacity:0;animation-timing-function:cubic-bezier(.37,0,.2,1)}
    .page0{opacity:1}
    .meter{animation-timing-function:linear}
    """.replace("TOTAL", str(total))
    css += scene_style(total, mobile, compact=compact)
    offset = INTRO_SECONDS
    fade = round(0.495 * 100 / total, 5)
    for i, (_, _, secs) in enumerate(plan):
        until = round(secs * 100 / total, 5)
        end = round((secs + 0.495) * 100 / total, 5)
        delay = round(offset - 0.55 - (total if offset else 0), 2)
        css += f"""
    .page{i}{{animation-name:show{i};animation-delay:{delay}s}}
    .page{i} .meter{{animation-name:fill{i};animation-delay:{delay}s}}
    @keyframes show{i}{{
      0%{{opacity:0;transform:translateY(11px)}}
      {fade}%,{until}%{{opacity:1;transform:translateY(0)}}
      {end}%,100%{{opacity:0;transform:translateY(-10px)}}
    }}
    @keyframes fill{i}{{0%{{transform:scaleX(0)}}{until}%,100%{{transform:scaleX(1)}}}}
    """
        offset += secs
    return (
        css
        + "@media (prefers-reduced-motion:reduce){*{animation:none!important}.meter{opacity:0}}"
    )


def render(profile, plan, mobile, *, compact=False):
    w, h = (540, 1585) if mobile else (1000, 940)
    if compact:
        w, h = 540, 566
        plan = [(k, items[j:j + 2], 5.5) for k, items, _ in plan for j in range(0, len(items), 2)]
    defs, b = head(mobile, w, h, profile, compact=compact)
    defs += materials()
    title = escape(profile["name"]) + " · Tin học, Trí tuệ nhân tạo và Toán học"
    desc = escape(
        summary(profile)
        + " "
        + "; ".join(describe(item) for _, chunk, _ in plan for item in chunk)
    )
    for index, (k, items, _) in enumerate(plan):
        panel = nav(k, mobile, w)
        count = len(items)
        if compact:
            panel = group(panel, "translate(0 -158)")
            # Six indicators for twelve achievements. The list may grow.
            gap = min(20, 310 / len(plan))
            for n in range(len(plan)):
                x = w / 2 + (n - (len(plan) - 1) / 2) * gap
                panel += circ(x, 526, 4 if n == index else 3, inks[k], 1 if n == index else .26)
        elif count == 2:
            panel += (
                rec(42, 960, w - 84, 1, "#c6c5ff", o=0.17)
                if mobile
                else path("M500 380V828", s="#b7b7ff", o=0.16)
            )
        if count > 3 and not mobile:
            panel += rec(55, 624, w - 110, 1, "#c6c5ff", o=0.14)
        panel += "".join(
            badge(item, k, pos, mobile, count, compact=compact) for pos, item in enumerate(items)
        )
        b += f'\n<!-- {labels[k]} -->\n<g class="panel page{index}">\n{panel}</g>\n'
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">
    <title id="title">{title}</title>
    <desc id="desc">{desc}</desc>
    <defs><clipPath id="edge">{rec(0, 0, w, h, "white", 23)}</clipPath>{defs}</defs>
    <style>{style(plan, mobile, compact=compact)}</style>
    <g clip-path="url(#edge)">{b}</g>
</svg>
"""
    svg = "\n".join(line.rstrip() for line in svg.splitlines()) + "\n"
    ET.fromstring(svg)
    return svg


def summary(data):
    return f"{data['name']} · Codeforces {data['handle']} · {data['rank']} · Rating cao nhất {data['peak']}."


def describe(item):
    return " · ".join([item["year"], item["award"], *item["lines"]])


BASE = "https://raw.githubusercontent.com/unkluco/unkluco/main/orbit"
# GitHub measures the iframe before the final width is known. Switch the
# background inside a single diagram, keeping its measured outer size fixed.
CELLS = 50 * 47
HOVER_CSS = """
@media (min-height:160px) and (min-aspect-ratio:96/100){
  .root{transform-box:fill-box;transform-origin:50% 0;scale:min(1,tan(atan2(96.26vh,100vw)))}
}
.orbit rect{fill:none!important;stroke:none!important}
.orbit .nodeLabel,.orbit p{display:block;margin:0!important;padding:0!important;line-height:0}
.orbit foreignObject div{max-width:none!important}
.orbit p{background:#0c0b22;border-radius:23px;overflow:hidden}
.orbit p::after{
  content:"✦  Rê chuột để thắp sáng từng vùng";
  display:block;height:108px;text-align:center;
  font:20px/78px Arial,sans-serif;color:#c1c5e5;
  background:linear-gradient(90deg,transparent,#777cb577,transparent) center top/68% 1px no-repeat
}
.skyboard{
  display:grid;position:relative;isolation:isolate;overflow:hidden;
  width:1000px;height:940px;border-radius:23px;
  background:#0c0b22 url(BASE/quy-dao.svg) center/100% 100% no-repeat;
  grid-template-columns:repeat(50,1fr);grid-template-rows:repeat(47,1fr)
}
.skyboard i{display:block;position:relative;margin:0;padding:0}
.skyboard i::before,.skyboard i:hover::after{
  content:"";position:absolute;pointer-events:none;
  top:50%;left:50%;transform:translate(-50%,-50%)
}
.skyboard i::before{
  width:300px;height:300px;display:none;opacity:0;
  background:radial-gradient(circle,#ffffffed 0%,#c5f3ff9c 2%,#97eaff60 9%,#9388ff42 29%,#a27aff24 44%,transparent 69%);
  mix-blend-mode:screen;transition:opacity .11s ease-out,display .11s allow-discrete
}
.skyboard i:hover::before{display:block;opacity:1;transition:none}
.skyboard i:hover::after{
  display:block;width:26px;height:26px;background:white;
  clip-path:polygon(50% 0,58% 40%,100% 50%,58% 60%,50% 100%,42% 60%,0 50%,42% 40%)
}
@media (prefers-reduced-motion:reduce){.skyboard i::before{transition:none}}
@media (max-width:600px){
  .skyboard{height:1048px;background-image:url(BASE/quy-dao-gon.svg)}
  .orbit p::after{content:none}
}
@media (hover:none) and (pointer:coarse){
  .skyboard{
    width:540px;height:1585px;background-image:url(BASE/quy-dao-mobile.svg);
    grid-template-columns:repeat(25,1fr);grid-template-rows:repeat(94,1fr)
  }
  .orbit p::after{
    content:"✦  Chạm để thắp sáng";height:165px;
    font:22px/106px Arial,sans-serif;text-align:left;padding-left:30px
  }
}
@media (hover:none) and (pointer:coarse) and (min-height:160px){
  .root{transform-box:fill-box;transform-origin:50% 0;scale:min(1,tan(atan2(32.24vh,100vw)))}
}
"""


def diagram(data):
    style = re.sub(r"\s*\n\s*", "", HOVER_CSS.replace("BASE", BASE))
    config = {
        "theme": "base",
        "flowchart": {"htmlLabels": True, "padding": 0, "diagramPadding": 0, "wrappingWidth": 1000},
        "themeCSS": style
    }
    init = json.dumps(config, ensure_ascii=False, separators=(",", ":"))
    label = "<span class='skyboard'>" + "<i></i>" * CELLS + "</span>"
    code = (
        "%%{init: " + init + "}%%\nflowchart TD\n"
        f"  accTitle: Quỹ đạo thành tích của {data['name']}\n"
        "  accDescr: Rê chuột để thắp sáng từng vùng. Danh sách thành tích nằm bên dưới.\n"
        '  K["' + label + '"]:::orbit'
    )
    if len(code) > 49000:
        raise ValueError("Mermaid source too long")
    return "```mermaid\n" + code + "\n```"


START = "<!-- orbit:start -->"
END = "<!-- orbit:end -->"


def readme(data, plain=False):
    """Rebuild only our marked section, preserving anything the owner adds outside it."""
    file = ROOT / "README.md"
    previous = file.read_text(encoding="utf8") if file.exists() else ""
    if previous and (
        previous.count(START) != 1
        or previous.count(END) != 1
        or previous.index(END) < previous.index(START)
    ):
        raise ValueError("README.md: expected a single orbit:start / orbit:end block")
    before = previous.partition(START)[0]
    after = previous.partition(END)[2] if previous else "\n"
    count = sum(len(data[key]) for key in KEYS)
    alt = escape(summary(data))
    picture = f"""<picture>
  <source media="(max-width: 650px)" srcset="./orbit/quy-dao-mobile.svg">
  <img src="./orbit/quy-dao.svg" width="100%" alt="{alt}">
</picture>"""
    visual = picture if plain else diagram(data)
    block = f"""{visual}

<details>
<summary>Xem đầy đủ {count} thành tích</summary>

"""
    for key, label in zip(
        KEYS, ["Tin học và lập trình thi đấu", "Trí tuệ nhân tạo", "Toán học"]
    ):
        block += f"#### {label}\n\n"
        for item in data[key]:
            year, award = escape(item["year"]), escape(item["award"])
            caption = escape(" · ".join(item["lines"]))
            block += f"- **{year} · {award}** — {caption}\n"
        block += "\n"
    block += f"**Codeforces** · {escape(data['handle'])} · {escape(data['rank'])} · Rating cao nhất **{data['peak']}**.\n\n</details>"
    return before + START + "\n" + block + "\n" + END + after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check for stale output without modifying files",
    )
    parser.add_argument(
        "--plain", action="store_true",
        help="Keep the original picture markup instead of the interactive Mermaid view",
    )
    args = parser.parse_args()
    data = json.loads((HERE / "achievements.json").read_text(encoding="utf8"))
    plan = pages(data)
    results = {
        HERE / "quy-dao.svg": render(data, plan, False),
        HERE / "quy-dao-mobile.svg": render(data, plan, True),
        HERE / "quy-dao-gon.svg": render(data, plan, True, compact=True),
        ROOT / "README.md": readme(data, plain=args.plain),
    }
    for file, content in results.items():
        if args.check:
            if not file.exists() or file.read_text(encoding="utf8") != content:
                raise SystemExit(f"Regenerate {file.name} with python orbit/build.py")
        else:
            file.write_bytes(content.encode("utf8"))
    print(f"{len(plan)} pages, {sum(len(items) for _, items, _ in plan)} badges.")


if __name__ == "__main__":
    main()
