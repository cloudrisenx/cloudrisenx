"""Draws assets/hero.svg. Run: python tools/build.py (standard library only).

One device with a clear window. The two boards inside are simplified from the real ones, at the same scale.
The server below them is a rack unit, drawn smaller to fit.
On the left a person types: every keystroke runs along the trace and then lights one dot of the name.
"""
import json
import random
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASE, WINDOW, LINE, METAL, INK, RED = "#dcddd8", "#c8cac4", "#a9aba5", "#b9bbb5", "#1b1d1c", "#d7261e"
W, EDGE, PITCH, DOT = 1200, 96, 18, 15  # EDGE is the left and right margin of everything on a panel
TYPE = json.loads((ROOT / "type.json").read_text(encoding="utf-8"))  # character: [advance, outline], 1000 per em

# 5x7 letters, one hex pair per row, most significant bit on the left.
FONT = dict(item.split(":") for item in """
R:1e11111e141211 I:0e04040404040e S:0f10100e01011e E:1f10101e10101f N:11191915131311 X:11110a040a1111
0:0e11131519110e 1:040c040404040e 2:0e11010204081f 3:0e11010601110e 4:02060a121f0202 5:1f101e0101110e
6:0608101e11110e 7:1f010204080808 8:0e11110e11110e 9:0e11110f01020c ,:0000000000060c
""".split())


def word(chars):
    """Lit (column, row) of a word with proportional letters, and its width in columns."""
    out, x = [], 0
    for ch in chars:
        rows = bytes.fromhex(FONT[ch])
        px = [(c, r) for r, v in enumerate(rows) for c in range(5) if v >> (4 - c) & 1]
        left, right = min(c for c, _ in px), max(c for c, _ in px)
        out += [(x + c - left, r) for c, r in px]
        x += right - left + 2
    return out, x - 1


def dots(cells, x, y, pitch, size, color, extra=""):
    """Round dots. x, y is the centre of column 0, row 0."""
    d = "".join(f"M{x + c * pitch:g} {y + r * pitch:g}h0" for c, r in cells)
    return f'<path d="{d}" stroke="{color}" stroke-width="{size}" stroke-linecap="round"{extra}/>'


def measure(words, size):
    return sum(TYPE[ch][0] for ch in words) * size / 1000


def text(words, x, y, size, color=INK, anchor=0):
    """Small type on the baseline y. anchor 0 starts at x, 1 ends there."""
    k = size / 1000
    x -= measure(words, size) * anchor
    glyphs, at = "", 0
    for ch in words:
        advance, outline = TYPE[ch]
        if outline:
            glyphs += f'<path transform="translate({at})" d="{outline}"/>'
        at += advance
    return f'<g fill="{color}" transform="translate({x:.1f} {y:g}) scale({k:g})">{glyphs}</g>'


def panel(height, title, body, style=""):
    """The casing: a seam 16 inside the edge and a screw at the centre of every corner radius."""
    screws = "".join(f'<circle cx="{x}" cy="{y}" r="13" fill="{METAL}"/><path d="M{x - 6} {y}h12M{x} {y - 6}v12" stroke="{INK}" stroke-width="3"/>'
                     for x in (48, W - 48) for y in (48, height - 48))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" fill="none" role="img" aria-labelledby="t"><title id="t">{title}</title>
{style}<rect width="{W}" height="{height}" rx="48" fill="{CASE}"/>
<rect x="16" y="16" width="{W - 32}" height="{height - 32}" rx="32" stroke="{LINE}" stroke-width="3"/>
{screws}
{body}
</svg>
'''


def boxes(items, color, radius=.6):
    return "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>' for x, y, w, h in items)


def raspberry_pi():
    """85 x 56 mm: pin header, display connector on the left edge, network and USB ports on the right."""
    holes = "".join(f'<circle cx="{x}" cy="{y}" r="2" fill="{WINDOW}" stroke="{METAL}" stroke-width=".8"/>' for x in (3.5, 61.5) for y in (3.5, 52.5))
    return (boxes([(0, 0, 85, 56)], INK, 3) + holes
            + dots([(c, r) for c in range(20) for r in (0, 1)], 8.4, 2.3, 2.54, 1.3, METAL)
            + boxes([(66, 2.5, 21, 16), (69.5, 21.5, 17.5, 14), (69.5, 38.5, 17.5, 14), (22, 16, 15, 15),
                     (7, 49.5, 9, 7.5), (23, 50.5, 7, 6.5), (36, 50.5, 7, 6.5)], METAL)
            + boxes([(43, 16, 14, 11)], "#3b3e3c") + boxes([(1.5, 17, 4, 22)], CASE)
            + boxes([(69.5, 24.5, 17.5, .8), (69.5, 41.5, 17.5, .8)], INK, 0))


def esp32():
    """54 x 28 mm development board: a pin row on both long edges, the radio module, USB on the right."""
    return (boxes([(0, 0, 54, 28)], INK, 1.5)
            + dots([(c, r) for c in range(19) for r in (0, 1)], 4.1, 2, 2.54, 1.3, METAL).replace(" 4.54h0", " 26h0")
            + boxes([(3, 5, 25.5, 18)], "#3b3e3c") + boxes([(10, 6, 17.5, 16)], METAL)
            + f'<path d="M8 7H5v3h3v3H5v3h3v3H5v3" stroke="{METAL}" stroke-width=".9"/>'
            + boxes([(48, 10, 7.5, 8)], METAL) + boxes([(34, 10.5, 7, 7)], METAL))


def server():
    """Front of a two-unit rack server, 85 x 28 like the boards above: four drive bays, a vent and a power button."""
    bays = [(5 + i * 14.5, 4, 13, 9.5) for i in range(4)]
    return (boxes([(0, 0, 85, 28)], INK, 1.5) + boxes(bays, METAL)
            + boxes([(x + 1.5, y + 6.5, 10, 1.2) for x, y, _, _ in bays], INK, .6)
            + dots([(c, r) for c in range(6) for r in range(4)], 65.5, 5, 2.54, 1.3, METAL)
            + f'<circle cx="78.2" cy="20.8" r="2.2" stroke="{METAL}" stroke-width=".9"/>')


def near(x, y, a, b):
    """Distance from a point to the line between a and b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    k = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    return ((x - a[0] - k * dx) ** 2 + (y - a[1] - k * dy) ** 2) ** .5


SCREEN = (76, 37)  # dots across and down on the dark display
CABLE = 44  # the column where the keyboard's trace goes up


def person(hand):
    """A hooded coder at a desk, seen from the side, as {(column, row): color}. hand is 0 or 1, for the two hand positions."""
    grid = {}

    def limb(color, width, *points, gap=0):
        for x in range(SCREEN[0]):
            for y in range(SCREEN[1]):
                d = min(near(x, y, a, b) for a, b in zip(points, points[1:]))
                if d <= width:
                    grid[x, y] = color
                elif d <= width + gap:
                    grid.pop((x, y), None)

    dim, mid = "#5d605d", "#8d908b"
    limb(dim, .6, (6, 14), (8, 30), (20, 30))  # chair
    limb(dim, .6, (14, 31), (14, 35), (8, 36), (20, 36))
    limb(mid, 1.6, (15, 27), (28, 27), (28, 35), (31, 35))  # leg
    limb(mid, 4.1, (14.5, 25), (17, 15))  # hoodie
    limb(CASE, 4.6, (18.6, 7), (19.6, 7), gap=1)  # hood, falling onto the shoulders
    limb(CASE, 2.2, (16, 9.5), (17.5, 12))
    limb(INK, 3.2, (21.6, 8), (22.4, 8.4))  # the opening of the hood
    limb(mid, 1.9, (21.6, 7.6), (21.8, 9.4))  # face
    limb(RED, .5, (20, 7), (24, 7))  # visor
    limb(RED, .5, (21, 8), (24, 8))
    limb(dim, .5, (25, 24), (74, 24))  # desk
    limb(dim, .5, (71, 25), (71, 36))
    limb(mid, .5, (31, 22), (CABLE - 3, 22))  # keyboard
    limb(CASE, 1.5, (18, 16), (21.5, 21.4), (31, 19.4), gap=1)  # arm
    for y in range(12, 18):  # nothing of the hoodie shows in front of the arm
        for x in range(20, 25):
            if grid.get((x, y)) == mid:
                del grid[x, y]
    limb(CASE, .8, (32, 19), (35, 20 + hand))
    limb(CASE, .5, (36, 20 - hand), (37, 21 - hand))
    limb(dim, .5, (60, 20), (60, 23), (56, 23), (64, 23))  # monitor
    limb(dim, .5, (48, 2), (73, 2), (73, 19), (48, 19), (48, 2))
    return grid


def code():
    """Lines of code on the monitor, as short runs of dots in typing order."""
    lines = ["4 7", "2+6 3", "4+3 5 4", "4+8 2", "2+4 6 3", "2+3", "7 4 3"]
    out = []
    for i, line in enumerate(lines):
        indent, _, runs = line.rpartition("+")
        x = 51 + int(indent or 0)
        for run in map(int, runs.split()):
            out.append([(x + k, 4 + 2 * i) for k in range(run)])
            x += run + 1
    return out


def hero():
    mm, pad, top, left = 3.6, 24, 56, W - EDGE - 354
    x, pi_y, esp_y = left + pad, top + pad, top + 2 * pad + 56 * mm
    srv_y = esp_y + 28 * mm + pad
    bottom = srv_y + 28 * mm + pad
    lit, columns = word("RISENX")
    first, last = EDGE + DOT / 2, EDGE + DOT / 2 + (columns - 1) * PITCH
    middle = pi_y + 28 * mm
    row = middle - 3 * PITCH
    led_y = esp_y + 14 * mm
    bus = row + 6 * PITCH + 27
    show_y, show_w, pitch = bus + 18, 552, 7
    show_h = bottom - show_y
    sx, sy = EDGE + (show_w - (SCREEN[0] - 1) * pitch) / 2, show_y + (show_h - (SCREEN[1] - 1) * pitch) / 2

    # Seven row lines fan out from the display connector of the Pi, one for each row of the name.
    rows = [f"M{last + 14:g} {middle + i * PITCH:g}H{x - 26 - abs(i) * 9:g}l{abs(i) * 9} {-i * 9}H{x + 6:g}" for i in range(-3, 4)]
    pin = f"M{last:g} {led_y:.1f}H{x - 6 - 12 * mm:.1f}L{x - 6:g} {esp_y + 2 * mm:.1f}H{x + 4.1 * mm:.1f}"
    net = f"M{last:g} {led_y:.1f}V{srv_y + 14 * mm - 14:.1f}l14 14H{x + 2:g}"
    # One trace from the keyboard to a bus under the name, and from there one line to each column.
    cable = sx + CABLE * pitch
    keyboard = f"M{sx + (CABLE - 3) * pitch:g} {sy + 22 * pitch:g}h{pitch}L{cable:g} {sy + 20 * pitch:g}V{bus + 9:g}"

    def trace(c, y):
        cx = first + c * PITCH
        turn = 9 if cx > cable else -9
        if abs(cx - cable) < 18:
            return f"{keyboard}L{cx:g} {bus - 9:g}V{y:g}"
        return f"{keyboard}l{turn} -9H{cx - turn:g}l{turn} -9V{y:g}"

    used = sorted({c for c, _ in lit})
    stubs = "".join(f"M{first + c * PITCH:g} {bus:g}V{row + 6 * PITCH + 14:g}" for c in used)
    stubs += f"M{first:g} {bus:g}H{last:g}V{led_y:.1f}"

    body = f'<rect x="{left}" y="{top}" width="354" height="{bottom - top:.1f}" rx="{pad}" fill="{WINDOW}" stroke="{LINE}" stroke-width="3"/>'
    body += f'<rect x="{left + 5}" y="{top + 5}" width="344" height="{bottom - top - 10:.1f}" rx="{pad - 5}" stroke="{CASE}" stroke-width="3"/>'
    body += f'<path d="{"".join(rows)}{stubs}{pin}{net}M{cable:g} {bus:g}v24" stroke="{LINE}" stroke-width="3" stroke-linejoin="round"/>'
    body += f'<g transform="translate({x} {pi_y}) scale({mm})">{raspberry_pi()}</g><g transform="translate({x} {esp_y:.1f}) scale({mm})">{esp32()}</g><g transform="translate({x} {srv_y:.1f}) scale({mm})">{server()}</g>'
    body += text("Raspberry Pi", x + 22 * mm, pi_y + 44 * mm, 30, CASE) + text("ESP32", W - EDGE - pad, led_y + 11, 34, INK, 1)
    body += text("Self-hosted server", x + 5 * mm, srv_y + 23.5 * mm, 30, CASE)

    # Keystrokes: uneven like real typing, with a breath between letters.
    rhythm, clock, strokes, previous = random.Random(4), .5, [], None
    for c, r in sorted(lit):
        if previous is not None and c - previous > 1:
            clock += .2
        strokes.append((c, r, clock))
        clock += rhythm.uniform(.06, .1)
        previous = c
    run, hold, wipe = .24, 4.2, .45  # seconds: signal on its way, name complete, name cleared
    done = clock + run
    clear = done + hold
    loop = clear + wipe + .4
    at = lambda t: f"{100 * t / loop:.2f}%"
    frames = []

    def keyframes(name, on, off, start="", settle=""):
        """Hidden until on, shown until off."""
        pop = f"{at(on + .01)}{{opacity:1;{start}}}{at(on + .2)}{{{settle}}}" if start else f"{at(on + .01)}{{opacity:1}}"
        frames.append(f"@keyframes {name}{{0%,{at(on)}{{opacity:0}}{pop}{at(off)}{{opacity:1}}{at(off + .03)},to{{opacity:0}}}}")

    # The display
    body += f'<rect x="{EDGE}" y="{show_y:g}" width="{show_w}" height="{show_h:.1f}" rx="{pad}" fill="{INK}"/>'
    body += f'<path d="{keyboard}" stroke="#5d605d" stroke-width="2" stroke-linejoin="round"/>'
    poses = [person(0), person(1)]
    still = {cell: color for cell, color in poses[0].items() if poses[1].get(cell) == color}
    code_runs = code()
    taken = set(poses[0]) | set(poses[1])
    clear_of = lambda c, r: not (c in (CABLE - 1, CABLE, CABLE + 1) and r <= 22)
    body += dots([(c, r) for c in range(SCREEN[0]) for r in range(SCREEN[1]) if (c, r) not in taken and clear_of(c, r)], sx, sy, pitch, 4, "#2c2f2d")

    def draw(grid, extra=""):
        return "".join(dots([cell for cell in sorted(grid) if grid[cell] == color], sx, sy, pitch, 5.6, color, extra) for color in sorted(set(grid.values())))

    body += draw(still)
    for n, pose in enumerate(poses):
        moving = {cell: color for cell, color in pose.items() if cell not in still}
        body += f'<g class="h{n}" opacity="{1 - n}">{draw(moving)}</g>'
    # The hand moves on every keystroke, then rests.
    for n in (0, 1):
        steps = "".join(f"{at(t)}{{opacity:{int(i % 2 != n)}}}" for i, (_, _, t) in enumerate(strokes))
        frames.append(f"@keyframes h{n}{{0%{{opacity:{1 - n}}}{steps}{at(clock)},to{{opacity:{1 - n}}}}}")
    for i, cells in enumerate(code_runs):
        keyframes(f"c{i}", strokes[i * len(strokes) // len(code_runs)][2], clear)
        body += dots(cells, sx, sy, pitch, 5.6, "#8d908b" if i % 3 else CASE, f' class="k" style="animation-name:c{i}"')

    # The name: the signal runs first, then its dot comes on in red and turns black.
    body += dots([(c, r) for c in range(columns) for r in range(7) if (c, r) not in lit], first, row, PITCH, DOT, "#cfd1cb")
    body += dots(lit, first, row, PITCH, DOT, "#cfd1cb")
    signal = f'stroke="{RED}" stroke-width="5" stroke-linejoin="round" opacity="0" pathLength="100"'
    for c, r, t in strokes:
        body += f'<path class="s" style="animation-delay:{t:.2f}s" d="{trace(c, row + r * PITCH)}" {signal}/>'
    for i, (c, r, t) in enumerate(strokes):
        keyframes(f"d{i}", t + run, clear + wipe * c / columns, f"stroke:{RED};stroke-width:20", f"stroke:{INK};stroke-width:{DOT}")
        body += dots([(c, r)], first, row, PITCH, DOT, INK, f' class="k" style="animation-name:d{i}"')

    # When the name is complete it goes out to the boards.
    for path in rows:
        body += f'<path class="s e" style="animation-delay:{done + .15:.2f}s" d="{path}" {signal}/>'
    for path in (pin, net):
        body += f'<path class="s e" style="animation-delay:{done + .3:.2f}s" d="{path}" {signal}/>'
    body += f'<circle cx="{last:g}" cy="{led_y:.1f}" r="17" fill="{LINE}"/><circle cx="{last:g}" cy="{led_y:.1f}" r="12" fill="#6d2a26"/>'
    keyframes("led", done + .2, clear)
    body += f'<circle class="k" style="animation-name:led" cx="{last:g}" cy="{led_y:.1f}" r="12" fill="{RED}"/>'

    base = f"{loop:.2f}s linear infinite"
    signals = "".join(f"@keyframes {name}{{0%{{stroke-dashoffset:35;opacity:1}}{at(length)}{{stroke-dashoffset:-100;opacity:1}}{at(length + .01)},to{{stroke-dashoffset:-100;opacity:0}}}}"
                      for name, length in (("s", run), ("e", .55)))
    # Without motion the drawing shows the finished name.
    style = f"""<style>
@media (prefers-reduced-motion:no-preference){{
.k{{animation:{base}}}
.s{{stroke-dasharray:35 200;animation:s {base} backwards}}
.s.e{{animation-name:e}}
.h0{{animation:h0 {loop:.2f}s step-end infinite}}.h1{{animation:h1 {loop:.2f}s step-end infinite}}
}}
{signals}
{chr(10).join(frames)}
</style>
"""
    return panel(round(bottom + top), "RISENX. A person in a hood types at a desk, and every keystroke runs along a trace and lights one dot of the name. Beside it, a Raspberry Pi, an ESP32 and a self-hosted server are wired to the name.", body, style)


def save(path, svg):
    xml.dom.minidom.parseString(svg)
    path.parent.mkdir(exist_ok=True)
    path.write_text(svg, encoding="utf-8", newline="\n")
    print(path.name, len(svg.encode()))


if __name__ == "__main__":
    save(ROOT.parent / "assets" / "hero.svg", hero())
