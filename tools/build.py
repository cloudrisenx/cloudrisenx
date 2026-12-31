"""Draws assets/hero.svg. Run: python tools/build.py (standard library only).

One device with a clear window. The two boards inside are simplified from the real ones, at the same scale.
The server below them is a rack unit, drawn smaller to fit.
On the left a person types (coder.webp, generated with SDXL Turbo; only the code on the monitor is drawn here). The server draws the empty dots, then for every keystroke the Pi
picks a dot through the line of its row and the ESP32 lights it.
"""
import base64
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


# Lines of code on the monitor in typing order: indent, then the length of each word.
CODE = [(0, 24, 41), (10, 32, 17), (10, 41, 22), (20, 27, 15, 17), (20, 41), (10, 15), (0, 29, 46), (10, 20, 34)]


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
    show_y, show_w = bus + 18, 552
    show_h = bottom - show_y

    # Seven row lines fan out from the display connector of the Pi, one for each row of the name.
    rows = [f"M{last + 14:g} {middle + i * PITCH:g}H{x - 26 - abs(i) * 9:g}l{abs(i) * 9} {-i * 9}H{x + 6:g}" for i in range(-3, 4)]
    pin = f"M{last:g} {led_y:.1f}H{x - 6 - 12 * mm:.1f}L{x - 6:g} {esp_y + 2 * mm:.1f}H{x + 4.1 * mm:.1f}"
    net = f"M{last:g} {led_y:.1f}V{srv_y + 14 * mm - 14:.1f}l14 14H{x + 2:g}"

    def select(r, cx):
        """From the Pi along the line of row r."""
        k = r - 3
        return f"M{x + 6:g} {middle + k * 9:g}H{x - 26:g}l{-abs(k) * 9} {k * 9}H{cx:g}"

    def light(c, r):
        """From the ESP32 over the bus and up column c."""
        cx, y = first + c * PITCH, row + r * PITCH
        start = f"M{x + 4.1 * mm:.1f} {esp_y + 2 * mm:.1f}H{x - 6:g}L{x - 6 - 12 * mm:.1f} {led_y:.1f}H{last:g}"
        return start + (f"V{y:g}" if c == columns - 1 else f"V{bus + 9:g}l-9 -9H{cx + 9:g}l-9 -9V{y:g}")

    fill = f"M{x + 2:g} {srv_y + 14 * mm:.1f}H{last + 14:g}l-14 -14V{bus + 9:g}l-9 -9H{first:g}"

    used = sorted({c for c, _ in lit})
    stubs = "".join(f"M{first + c * PITCH:g} {bus:g}V{row + 6 * PITCH + 14:g}" for c in used)
    stubs += f"M{first:g} {bus:g}H{last:g}V{led_y:.1f}"

    body = f'<rect x="{left}" y="{top}" width="354" height="{bottom - top:.1f}" rx="{pad}" fill="{WINDOW}" stroke="{LINE}" stroke-width="3"/>'
    body += f'<rect x="{left + 5}" y="{top + 5}" width="344" height="{bottom - top - 10:.1f}" rx="{pad - 5}" stroke="{CASE}" stroke-width="3"/>'
    body += f'<path d="{"".join(rows)}{stubs}{pin}{net}M{EDGE + show_w} {led_y:.1f}H{last:g}" stroke="{LINE}" stroke-width="3" stroke-linejoin="round"/>'
    body += f'<g transform="translate({x} {pi_y}) scale({mm})">{raspberry_pi()}</g><g transform="translate({x} {esp_y:.1f}) scale({mm})">{esp32()}</g><g transform="translate({x} {srv_y:.1f}) scale({mm})">{server()}</g>'
    body += text("Raspberry Pi", x + 22 * mm, pi_y + 44 * mm, 30, CASE) + text("ESP32", W - EDGE - pad, led_y + 11, 34, INK, 1)
    body += text("Self-hosted server", x + 5 * mm, srv_y + 23.5 * mm, 30, CASE)

    # Keystrokes: uneven like real typing, with a breath between letters.
    begin, sweep = .3, .9  # the server's signal
    rhythm, clock, strokes, previous = random.Random(4), begin + sweep + .3, [], None
    for c, r in sorted(lit):
        if previous is not None and c - previous > 1:
            clock += .2
        strokes.append((c, r, clock))
        clock += rhythm.uniform(.08, .12)
        previous = c
    pick, run, hold, wipe = .2, .42, 4.2, .45  # seconds: signal on its way, name complete, name cleared
    done = clock + run
    clear = done + hold
    loop = clear + wipe + .4
    at = lambda t: f"{100 * t / loop:.2f}%"
    frames = []

    def keyframes(name, on, off, start="", settle=""):
        """Hidden until on, shown until off."""
        pop = f"{at(on + .01)}{{opacity:1;{start}}}{at(on + .2)}{{{settle}}}" if start else f"{at(on + .01)}{{opacity:1}}"
        frames.append(f"@keyframes {name}{{0%,{at(on)}{{opacity:0}}{pop}{at(off)}{{opacity:1}}{at(off + .03)},to{{opacity:0}}}}")

    # The picture, with code that grows on the monitor while the name is typed.
    picture = base64.b64encode((ROOT / "coder.webp").read_bytes()).decode()
    body += f'<clipPath id="display"><rect width="{show_w}" height="{show_h:.1f}" rx="{pad}"/></clipPath><g transform="translate({EDGE} {show_y:g})"><g clip-path="url(#display)">'
    body += f'<image width="{show_w}" height="{show_h:.1f}" preserveAspectRatio="xMidYMid slice" href="data:image/webp;base64,{picture}"/>'
    words = [(line, k) for line, (_, *lengths) in enumerate(CODE) for k in range(len(lengths))]
    for i, (line, k) in enumerate(words):
        indent, *lengths = CODE[line]
        keyframes(f"c{i}", strokes[i * len(strokes) // len(words)][2], clear)
        body += f'<rect class="k" style="animation-name:c{i}" x="{160 + indent + sum(lengths[:k]) + 7 * k}" y="{66 + 12 * line}" width="{lengths[k]}" height="4.6" rx="2.3" fill="{RED if (line, k) == (3, 2) else INK}"/>'
    body += "</g></g>"

    # The empty dots appear from the right as the server's signal runs along the bus.
    for c in range(columns):
        keyframes(f"b{c}", begin + sweep * (1 - .6 * c / columns), clear + wipe + .1)
        body += dots([(c, r) for r in range(7)], first, row, PITCH, DOT, "#cfd1cb", f' class="k" style="animation-name:b{c}"')
    signal = 'stroke-width="5" stroke-linejoin="round" opacity="0" pathLength="100"'
    body += f'<path class="s f" style="animation-delay:{begin}s" d="{fill}" stroke="{INK}" {signal}/>'
    for i, (c, r, t) in enumerate(strokes):
        body += f'<path class="s p" style="animation-delay:{t:.2f}s" d="{select(r, first + c * PITCH)}" stroke="{INK}" {signal}/>'
        body += f'<path class="s" style="animation-delay:{t + pick:.2f}s" d="{light(c, r)}" stroke="{RED}" {signal}/>'
    # A picked dot gets a ring. When the ESP32 reaches it, it comes on in red and turns black.
    for i, (c, r, t) in enumerate(strokes):
        body += f'<circle class="o" style="animation-delay:{t + pick:.2f}s" cx="{first + c * PITCH:g}" cy="{row + r * PITCH:g}" r="8" fill="#cfd1cb" stroke="{INK}" stroke-width="3" opacity="0"/>'
        keyframes(f"d{i}", t + run, clear + wipe * c / columns, f"stroke:{RED};stroke-width:20", f"stroke:{INK};stroke-width:{DOT}")
        body += dots([(c, r)], first, row, PITCH, DOT, INK, f' class="k" style="animation-name:d{i}"')

    body += f'<circle cx="{last:g}" cy="{led_y:.1f}" r="17" fill="{LINE}"/><circle cx="{last:g}" cy="{led_y:.1f}" r="12" fill="#6d2a26"/>'
    keyframes("led", done + .2, clear)  # the name is complete
    body += f'<circle class="k" style="animation-name:led" cx="{last:g}" cy="{led_y:.1f}" r="12" fill="{RED}"/>'

    base = f"{loop:.2f}s linear infinite"
    signals = "".join(f"@keyframes {name}{{0%{{stroke-dashoffset:35;opacity:1}}{at(length)}{{stroke-dashoffset:-100;opacity:1}}{at(length + .01)},to{{stroke-dashoffset:-100;opacity:0}}}}"
                      for name, length in (("s", run - pick), ("p", pick), ("f", sweep)))
    signals += f"@keyframes o{{0%,{at(run - pick)}{{opacity:1}}{at(run - pick + .01)},to{{opacity:0}}}}"
    # Without motion the drawing shows the finished name.
    style = f"""<style>
@media (prefers-reduced-motion:no-preference){{
.k{{animation:{base}}}
.s{{stroke-dasharray:35 200;animation:s {base}}}.s.p{{animation-name:p}}.s.f{{animation-name:f}}
.o{{animation:o {base}}}
}}
{signals}
{chr(10).join(frames)}
</style>
"""
    return panel(round(bottom + top), "RISENX. A person with headphones, seen from behind, types code at a desk by a window with a red night skyline. Beside it, a self-hosted server draws the empty dots of the name, a Raspberry Pi picks a dot for every keystroke and an ESP32 lights it.", body, style)


def save(path, svg):
    xml.dom.minidom.parseString(svg)
    path.parent.mkdir(exist_ok=True)
    path.write_text(svg, encoding="utf-8", newline="\n")
    print(path.name, len(svg.encode()))


if __name__ == "__main__":
    save(ROOT.parent / "assets" / "hero.svg", hero())
