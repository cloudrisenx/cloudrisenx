"""Draws the README art into assets/. Run: python tools/build.py (standard library only)."""
import random
import xml.dom.minidom
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
YELLOW, CYAN, PINK, RED, WHITE = "#fcee0a", "#00e5ff", "#ff2e88", "#ff2a2a", "#ffffff"
INK, LINE = "#04070b", "#1c5c6b"

# 5x7 letters, one hex pair per row, most significant bit on the left.
FONT = dict(line.split(":") for line in """
A:0e11111f111111 B:1e11111e11111e C:0e11101010110e D:1e11111111111e E:1f10101e10101f
F:1f10101e101010 G:0e11101711110f H:1111111f111111 I:0e04040404040e J:0702020202120c K:11121418141211
L:1010101010101f M:111b1515111111 N:11191915131311 O:0e11111111110e P:1e11111e101010
R:1e11111e141211 S:0f10100e01011e T:1f040404040404 U:1111111111110e V:11111111110a04
W:1111111515150a X:11110a040a1111 Y:11110a04040404 0:0e11131519110e 1:040c040404040e 2:0e11010204081f
3:0e11010601110e 4:02060a121f0202 5:1f101e0101110e 6:0608101e11110e 7:1f010204080808
8:0e11110e11110e 9:0e11110f01020c /:01010204081010 .:00000000000c0c ,:0000000000060c -:0000000e000000
""".split())
# 7x7 section icons in the same format.
ICONS = {
    "projects": "7741495d494177",       # chip on a board
    "how-i-work": "1d23474041221c",     # loop
    "tools": "4020102040000f",          # prompt and cursor
    "contributions": "01010505151555",  # rising bars
    "contact": "3e41001c220008",        # signal
}


def bits(rows, width):
    """(column, row) of every lit pixel."""
    values = [int(rows[i:i + 2], 16) for i in range(0, 14, 2)]
    return [(c, r) for r, v in enumerate(values) for c in range(width) if v >> (width - 1 - c) & 1]


def word(text):
    """Lit pixels of a word with proportional letters, and its width in columns."""
    out, x = [], 0
    for ch in text:
        if ch == " ":
            x += 3
            continue
        px = bits(FONT[ch], 5)
        left, right = min(c for c, _ in px), max(c for c, _ in px)
        out += [(x + c - left, r) for c, r in px]
        x += right - left + 2
    return out, x - 1


def boxes(items):
    return "".join(f"M{x:g} {y:g}h{w:g}v{h:g}h{-w:g}z" for x, y, w, h in items)


def pixels(px, x, y, size):
    """Pixel letters as one path; neighbours in a row are joined so no seams show."""
    runs, seen = [], set(px)
    for c, r in sorted(px, key=lambda p: (p[1], p[0])):
        if (c - 1, r) not in seen:
            n = 1
            while (c + n, r) in seen:
                n += 1
            runs.append((x + c * size, y + r * size, n * size, size))
    return boxes(runs)


def write(text, x, y, size, color):
    return f'<path d="{pixels(word(text)[0], x, y, size)}" fill="{color}"/>'


def stack(text, x, y, size, color):
    """Letters under each other, centred on x."""
    d = ""
    for i, ch in enumerate(text):
        px, w = word(ch)
        d += pixels(px, x - w * size / 2, y + i * size * 8.6, size)
    return f'<path d="{d}" fill="{color}"/>'


def cut(x, y, w, h, a, b=0):
    """Rectangle with the top right and bottom left corners cut by a, the others by b."""
    return (f"M{x + b} {y}H{x + w - a}L{x + w} {y + a}V{y + h - b}L{x + w - b} {y + h}"
            f"H{x + a}L{x} {y + h - a}V{y + b}z")


def hazard(x, y, w, h, step, color=YELLOW):
    return ('<path d="' + "".join(
        f"M{x + i + h:g} {y}h{step / 2:g}l{-h} {h}h{-step / 2:g}z" for i in range(0, w - h, step)
    ) + f'" fill="{color}"/>')


def skyline(rng, x0, x1, base, low, high, wmin, wmax, mast=44):
    """Silhouette boxes from x0 to x1."""
    out, x = [], x0
    while x < x1:
        w = rng.randint(wmin, wmax)
        h = rng.randint(low, high)
        out.append((x, base - h, w, h))
        if rng.random() < .45:  # setback on the roof
            s = rng.randint(6, 20)
            out.append((x + w * .25, base - h - s, w * .5, s))
        if rng.random() < .4:  # mast
            out.append((x + w * .5, base - h - mast, 2, mast))
        x += w + rng.choice((0, 0, 3))
    return out


def windows(rng, buildings, w, h, dx, dy, chance):
    out = []
    for bx, by, bw, bh in buildings:
        if bw < dx * 2:
            continue
        cols = int((bw - 8) // dx)
        pad = (bw - cols * dx + dx - w) / 2
        for r in range(int((bh - 8) // dy)):
            if rng.random() < .22:  # dark floor
                continue
            out += [(round(bx + pad + c * dx, 1), by + 8 + r * dy, w, h)
                    for c in range(cols) if rng.random() < chance]
    return out


def lit(rng, wins, colors):
    """Shares the windows between the colours; one colour can appear twice to weigh more."""
    groups = [[] for _ in colors]
    for win in wins:
        rng.choice(groups).append(win)
    return "".join(f'<path d="{boxes(g)}" fill="{c}" opacity="{o}"/>' for g, (c, o) in zip(groups, colors))


def rain(rng, width, height, n, length):
    """Falling lines; the picture repeats after `height`, shifted by height * .22."""
    return "".join(f"M{rng.randint(0, width + 140)} {rng.randint(0, height)}l{-length * .22:.0f} {length}"
                   for _ in range(n))


STYLE_END = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"


def coder(x, y):
    """Someone in a hood with a laptop, sitting on a roof edge at (x, y)."""
    return f'''<path d="M760 640l26-52H1200v52z" fill="{INK}"/><path d="M786 588H1200" stroke="{CYAN}" stroke-width="2.500"/>
{hazard(792, 598, 420, 16, 32)}
<g transform="translate({x} {y})"><path d="M-92 -76L-18 -132L-8 -84L-66 -28z" fill="{CYAN}" opacity=".28"/>
<path d="M50 0C64 -34 60 -78 36 -94C44 -112 38 -142 10 -144C-12 -145 -24 -128 -21 -112L-25 -102L-18 -99C-17 -93 -12 -90 -5 -89C-17 -80 -21 -68 -23 -56L-52 -36L-22 -30L-62 -22C-80 -18 -82 0 -64 0z" fill="{INK}"/>
<path d="M50 0C64 -34 60 -78 36 -94C44 -112 38 -142 10 -144" fill="none" stroke="{PINK}" stroke-width="3.500"/>
<path d="M-21 -112L-25 -102L-18 -99C-17 -93 -12 -90 -5 -89C-17 -80 -21 -68 -23 -56L-52 -36" fill="none" stroke="{CYAN}" stroke-width="3"/>
<path d="M-40 -28H-84L-100 -78" fill="none" stroke="#d9fbff" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/></g>'''


def hero():
    rng = random.Random(2077)
    W, H, HORIZON = 1200, 640, 500

    # The city is drawn once and reused upside down as the street reflection.
    far = skyline(rng, -10, 860, HORIZON, 90, 190, 34, 70) + skyline(rng, 860, W, HORIZON, 200, 330, 34, 64)
    mid = skyline(rng, -10, 830, HORIZON, 50, 130, 48, 92) + skyline(rng, 830, W, HORIZON, 110, 230, 48, 80)
    near = [(0, 408, 54, 92), (228, 396, 240, 104), (560, 384, 34, 116), (594, 352, 262, 148),
            (880, 246, 92, 254), (896, 226, 60, 20), (1060, 136, 140, 364), (1084, 108, 92, 28), (1128, 60, 3, 48),
            (924, 176, 3, 50)]
    near_wins = [w for w in windows(rng, [near[0], (228, 440, 240, 60), near[4], near[6]], 9, 6, 15, 14, .5)
                 if not 890 < w[0] < 954 and not 1090 < w[0] < 1164]  # the blade signs hang there
    dim = "#1b3540"
    city = [
        f'<path d="{boxes(far)}" fill="#0c3340"/>',
        lit(rng, windows(rng, far, 3, 3, 8, 9, .3), [(CYAN, .45), ("#8fdde8", .4)]),
        f'<path d="{boxes(mid)}" fill="#081a24"/>',
        lit(rng, windows(rng, mid, 5, 4, 10, 10, .5), [(CYAN, .9), (YELLOW, .95), (YELLOW, .7), (PINK, .95)]),
        f'<path d="{boxes(near)}" fill="{INK}"/>',
        lit(rng, near_wins, [(YELLOW, .85), (CYAN, .6), (dim, 1)]),
        f'<path d="M881 500V247h90M1061 500V137h139" fill="none" stroke="{CYAN}" stroke-width="2.5"/>',
        f'<path d="M595 500V353h260V500" fill="none" stroke="{PINK}" stroke-width="2.5"/>',
        f'<path d="{cut(612, 372, 226, 52, 12)}" fill="#26040f" stroke="{PINK}" stroke-width="3"/>',
        write("RASPBERRY PI", 725 - word("RASPBERRY PI")[1] * 1.5, 387.5, 3, "#ffc2da"),
        lit(rng, windows(rng, [(600, 428, 250, 72)], 12, 8, 18, 16, .6), [(YELLOW, .8), (CYAN, .6), (dim, 1)]),
        f'<path d="{cut(902, 258, 50, 226, 12)}" fill="#02222b" stroke="{CYAN}" stroke-width="3"/>',
        f'<g class="fl">{stack("ESP32", 927, 275, 5, "#c9f9ff")}</g>',
        f'<path d="{cut(1102, 164, 56, 280, 14)}" fill="#2a0505" stroke="{RED}" stroke-width="3"/>',
        stack("INDONESIA", 1130, 171, 3.5, "#ffd0c8"),
        f'<path d="{cut(244, 404, 208, 34, 9)}" fill="#02222b" stroke="{CYAN}" stroke-width="2.5"/>',
        write("SELF-HOSTED", 348 - word("SELF-HOSTED")[1] * 1.4, 411.2, 2.8, "#c9f9ff"),
    ]

    # Wet street: broken neon streaks below each light source.
    streaks = ""
    for i, (x, w, color, n) in enumerate([(300, 440, YELLOW, 34), (348, 190, CYAN, 20), (725, 230, PINK, 34),
                                          (927, 60, CYAN, 22), (1130, 70, RED, 22), (110, 150, CYAN, 12)]):
        items = []
        for _ in range(n):
            y = rng.randint(0, 26) * 5
            length = round(rng.uniform(.1, .5) * w * (.6 + y / 200))
            items.append((round(x + rng.uniform(-.5, .5) * (w - length * .5) - length / 2), HORIZON + 7 + y, length, 2.5))
        streaks += f'<path class="w{i % 2}" d="{boxes(items)}" fill="{color}" opacity=".8"/>'
    ripples = boxes([(rng.randint(-40, 1100), HORIZON + 4 + i * 4.4, rng.randint(200, 700), 1.8) for i in range(31)])

    px, cols = word("RISENX")
    pitch, nx, ny = 24, 74, 112

    def dots(cells):
        return "".join(f"M{nx + c * pitch} {ny + r * pitch}h.01" for c, r in cells)

    unlit = dots([(c, r) for r in range(7) for c in range(cols) if (c, r) not in px])
    name = dots(px)
    vibe, vibe_w = word("VIBE CODER")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t"><title id="t">RISENX, vibe coder. A neon city at night in the rain.</title>
<style>
.n path,.ring{{fill:none;stroke-linecap:round}}
.bl{{animation:bl 2.4s ease-in-out infinite}}
.fl{{animation:fl 11s steps(1) infinite}}
.w0{{animation:w 3.4s ease-in-out infinite}}.w1{{animation:w 4.6s ease-in-out -2s infinite}}
.r1{{animation:rn 1.1s linear infinite}}.r2{{animation:rn 1.9s linear infinite}}
.c1{{animation:c1 19s linear -9.5s infinite}}.c2{{animation:c2 27s linear -13.5s infinite}}
.gc{{animation:gc 8s steps(1) infinite}}.gp{{animation:gp 8s steps(1) infinite}}
.sl{{opacity:0;animation:sl 8s steps(1) infinite}}
.g1{{animation:gl 5s ease-in-out infinite}}.g2{{animation:gl 5s ease-in-out -1.6s infinite}}.g3{{animation:gl 5s ease-in-out -3.2s infinite}}
@keyframes bl{{50%{{opacity:.25}}}}
@keyframes gl{{50%{{opacity:.45}}}}
@keyframes fl{{0%,62%,65%,100%{{opacity:1}}61%,64%{{opacity:.35}}}}
@keyframes w{{50%{{opacity:.28;transform:translateX(7px)}}}}
@keyframes rn{{to{{transform:translate(-141px,640px)}}}}
@keyframes c1{{from{{transform:translateX(-900px)}}to{{transform:translateX(900px)}}}}
@keyframes c2{{from{{transform:translateX(1000px)}}to{{transform:translateX(-1000px)}}}}
@keyframes gc{{0%,90%,95%,100%{{transform:none}}91%{{transform:translateX(-12px)}}93%{{transform:translateX(5px)}}}}
@keyframes gp{{0%,90%,95%,100%{{transform:none}}91%{{transform:translateX(12px)}}93%{{transform:translateX(-4px)}}}}
@keyframes sl{{0%,90%,95%,100%{{opacity:0}}91%{{opacity:1;transform:translateX(26px)}}93%{{opacity:1;transform:translateX(-16px)}}}}
{STYLE_END}
</style>
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#030509"/><stop offset=".45" stop-color="#05131b"/><stop offset="1" stop-color="#0d4a58"/></linearGradient>
<linearGradient id="st" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{INK}" stop-opacity=".15"/><stop offset="1" stop-color="{INK}" stop-opacity=".7"/></linearGradient>
<radialGradient id="hp"><stop offset="0" stop-color="{PINK}" stop-opacity=".5"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></radialGradient>
<radialGradient id="hc"><stop offset="0" stop-color="{CYAN}" stop-opacity=".4"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>
<radialGradient id="hr"><stop offset="0" stop-color="{RED}" stop-opacity=".45"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
<pattern id="sc" width="8" height="5" patternUnits="userSpaceOnUse"><path d="M0 0h8v1.6H0z" fill="#000" opacity=".3"/></pattern>
<clipPath id="p"><path d="{cut(2, 2, W - 4, H - 4, 46, 12)}"/></clipPath>
<clipPath id="s"><path d="M0 {ny + 2.5 * pitch}h{W}v{pitch * 2}H0z"/></clipPath>
<clipPath id="road"><path d="M0 {HORIZON}h{W}v{H - HORIZON}H0z"/></clipPath>
</defs>
<g clip-path="url(#p)">
<path d="M0 0h{W}v{HORIZON}H0z" fill="url(#sky)"/>
<ellipse cx="985" cy="230" rx="270" ry="250" fill="url(#hp)"/>
<g class="ring" stroke="{WHITE}" stroke-width="13">
<path class="g1" d="M912 116A126 126 0 0 1 1106 188"/><path class="g2" d="M873 178A126 126 0 0 0 882 298"/><path class="g3" d="M1111 226A126 126 0 0 1 1008 347"/></g>
<circle class="bl" cx="888" cy="140" r="8" fill="{RED}"/>
<g id="city">{"".join(city)}</g>
<ellipse cx="725" cy="398" rx="200" ry="90" fill="url(#hp)"/><ellipse cx="927" cy="372" rx="90" ry="170" fill="url(#hc)"/><ellipse cx="1130" cy="305" rx="110" ry="200" fill="url(#hr)"/>
<circle class="bl" cx="1129.500" cy="60" r="5" fill="{RED}"/><circle class="bl" cx="925.500" cy="176" r="4" fill="{RED}"/>
<g class="c1"><path d="M650 318l10-7h26l14 7-6 5h-40z" fill="{INK}" stroke="#2f7282" stroke-width="1.500"/><path d="M701 318h9" stroke="{WHITE}" stroke-width="4"/><path d="M648 319h-50" stroke="{RED}" stroke-width="3" opacity=".8"/></g>
<g class="c2"><path d="M800 78l-8-5h-20l-11 5 5 4h30z" fill="{INK}" stroke="#2f7282" stroke-width="1.500"/><path d="M760 78h-8" stroke="{WHITE}" stroke-width="3"/><path d="M802 79h36" stroke="{RED}" stroke-width="2.500" opacity=".8"/></g>
<g clip-path="url(#road)"><path d="M0 {HORIZON}h{W}v{H - HORIZON}H0z" fill="#071c25"/>
<use href="#city" transform="translate(0 {HORIZON * 1.6:g}) scale(1 -.6)" opacity=".9"/>
<path d="{ripples}" fill="{INK}" opacity=".7"/><path d="M0 {HORIZON}h{W}v{H - HORIZON}H0z" fill="url(#st)"/>{streaks}</g>
<path d="M0 {HORIZON}h{W}" stroke="{CYAN}" stroke-width="2" opacity=".7"/>
{coder(1022, 588)}
<g fill="none" stroke-linecap="round"><g class="r2"><path id="ra" d="{rain(rng, W, H, 60, 18)}" stroke="#7fdcea" stroke-width="1.300" opacity=".3"/><use href="#ra" y="-640" x="141"/></g>
<g class="r1"><path id="rb" d="{rain(rng, W, H, 46, 34)}" stroke="#c9f9ff" stroke-width="2" opacity=".4"/><use href="#rb" y="-640" x="141"/></g></g>
<g class="n"><path d="{unlit}" stroke="#16323d" stroke-width="9"/>
<g class="gc"><path d="{name}" stroke="{CYAN}" stroke-width="19" transform="translate(-7 -1)"/></g>
<g class="gp"><path d="{name}" stroke="{PINK}" stroke-width="19" transform="translate(7 1)"/></g>
<path d="{name}" stroke="{WHITE}" stroke-width="19"/>
<g clip-path="url(#s)"><g class="sl"><path d="{name}" stroke="{YELLOW}" stroke-width="19"/></g></g></g>
<path d="{cut(70, 298, vibe_w * 8 + 48, 88, 22)}" fill="{PINK}"/><path d="{cut(62, 290, vibe_w * 8 + 48, 88, 22)}" fill="{YELLOW}"/>
<path d="{pixels(vibe, 86, 306, 8)}" fill="#050505"/>
<path d="M0 0h{W}v{H}H0z" fill="url(#sc)"/>
<path d="M60 50h12v12H60z" fill="{RED}" class="bl"/>{write("GITHUB.COM/CLOUDRISENX", 86, 45.500, 3, "#b9eef6")}
<path d="M34 84V28h56M34 556v50" fill="none" stroke="{CYAN}" stroke-width="3"/>
</g>
<path d="{cut(2, 2, W - 4, H - 4, 46, 12)}" fill="none" stroke="{LINE}" stroke-width="3"/>
<path d="M{W - 200} 2h152L{W - 2} 48v70" fill="none" stroke="{YELLOW}" stroke-width="5"/>
</svg>
'''


def divider(name, accent, seed):
    rng = random.Random(seed)
    W, H = 1200, 72
    back = skyline(rng, 120, 965, 66, 18, 40, 24, 50, 14)
    front = skyline(rng, 120, 965, 66, 12, 30, 30, 60, 12)
    icon = "".join(f"M{24 + c * 8} {12 + r * 8}h.01" for c, r in bits(ICONS[name], 7))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" aria-hidden="true">
<style>.m{{animation:m 7s linear infinite}}@keyframes m{{from{{transform:translateX(-520px)}}to{{transform:translateX(520px)}}}}{STYLE_END}</style>
<defs><clipPath id="p"><path d="{cut(1, 1, W - 2, H - 2, 20)}"/></clipPath><clipPath id="q"><path d="M112 0h862v{H}H112z"/></clipPath></defs>
<g clip-path="url(#p)"><path d="M0 0h{W}v{H}H0z" fill="#05131b"/>
<g clip-path="url(#q)"><path d="{boxes(back)}" fill="#0c3340"/>{lit(rng, windows(rng, back, 3, 3, 8, 8, .4), [(CYAN, .6), ("#8fdde8", .4)])}
<path d="{boxes(front)}" fill="{INK}"/>{lit(rng, windows(rng, front, 5, 4, 10, 8, .6), [(YELLOW, .9), (CYAN, .8), (PINK, .9)])}
<path d="M112 67h862" stroke="{accent}" stroke-width="5"/><path class="m" d="M500 67h90" stroke="{WHITE}" stroke-width="5"/></g>
<path d="M0 0h112L92 {H}H0z" fill="{accent}"/>
<path d="{icon}" stroke="#050505" stroke-width="7.500" stroke-linecap="round"/>
{hazard(984, 20, 190, 32, 36, accent)}</g>
<path d="{cut(1, 1, W - 2, H - 2, 20)}" fill="none" stroke="{LINE}" stroke-width="2"/></svg>
'''


def save(path, svg):
    """Refuses to write a picture that is not valid XML or that is too heavy for a phone."""
    xml.dom.minidom.parseString(svg.encode())
    if len(svg) > 150_000:
        raise ValueError(f"{path.name} is too large")
    path.parent.mkdir(exist_ok=True)
    path.write_text(svg, encoding="utf-8", newline="\n")
    print(f"{path.name} {len(svg) / 1024:.1f} KB")


if __name__ == "__main__":
    save(ASSETS / "hero.svg", hero())
    for seed, (section, color) in enumerate(zip(ICONS, (YELLOW, CYAN, PINK, YELLOW, CYAN))):
        save(ASSETS / f"{section}.svg", divider(section, color, seed + 10))
