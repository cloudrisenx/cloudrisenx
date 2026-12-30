"""Draws assets/hero.svg. Run: python tools/build.py (standard library only).

One device with a clear window. The two boards inside are simplified from the real ones, at the same scale.
The server below them is a rack unit, drawn smaller to fit.
"""
import json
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

    # Seven row lines fan out from the display connector of the Pi, one for each row of the name.
    rows = "".join(f"M{last + 14:g} {middle + i * PITCH:g}H{x - 26 - abs(i) * 9:g}l{abs(i) * 9} {-i * 9}H{x + 6:g}" for i in range(-3, 4))
    pin = f"M{x + 4.1 * mm:.1f} {esp_y + 2 * mm:.1f}H{x - 6:g}L{x - 6 - 12 * mm:.1f} {led_y:.1f}H{last:g}"
    net = f"M{x + 2:g} {srv_y + 14 * mm:.1f}H{last + 14:g}l-14 -14V{led_y:.1f}"
    wire = f"M{last:g} {led_y:.1f}V{row + 6 * PITCH + 14:g}"

    body = f'<rect x="{left}" y="{top}" width="354" height="{bottom - top:.1f}" rx="{pad}" fill="{WINDOW}" stroke="{LINE}" stroke-width="3"/>'
    body += f'<rect x="{left + 5}" y="{top + 5}" width="344" height="{bottom - top - 10:.1f}" rx="{pad - 5}" stroke="{CASE}" stroke-width="3"/>'
    body += f'<path d="{rows}{wire}{pin}{net}" stroke="{LINE}" stroke-width="3" stroke-linejoin="round"/>'
    body += f'<g transform="translate({x} {pi_y}) scale({mm})">{raspberry_pi()}</g><g transform="translate({x} {esp_y:.1f}) scale({mm})">{esp32()}</g><g transform="translate({x} {srv_y:.1f}) scale({mm})">{server()}</g>'
    body += text("Raspberry Pi", x + 22 * mm, pi_y + 44 * mm, 30, CASE) + text("ESP32", W - EDGE - pad, led_y + 11, 34, INK, 1)
    body += text("Self-hosted server", x + 5 * mm, srv_y + 23.5 * mm, 30, CASE)
    for path in (pin, net):
        body += f'<path d="{path}" class="s" pathLength="100" stroke="{RED}" stroke-width="5" stroke-linecap="round" opacity="0"/>'
    body += dots([(c, r) for c in range(columns) for r in range(7) if (c, r) not in lit], first, row, PITCH, DOT, "#cfd1cb")
    for c in range(columns):
        cells = [cell for cell in lit if cell[0] == c]
        if cells:
            body += dots(cells, first, row, PITCH, DOT, INK, f' class="n" style="--c:{c}"')
    body += text("Vibe coder", EDGE - 3, (led_y + srv_y + 14 * mm) / 2 + 42, 120)
    body += f'<circle cx="{last:g}" cy="{led_y:.1f}" r="17" fill="{LINE}"/><circle class="led" cx="{last:g}" cy="{led_y:.1f}" r="12" fill="{RED}"/>'
    # Signals leave the ESP32 and the server together, light the LED, and the name comes on. After that only the signals repeat.
    style = """<style>
@media (prefers-reduced-motion:no-preference){
.s{stroke-dasharray:9 200;animation:s 7s linear infinite}
.led{animation:led 7s linear infinite}
.n{animation:n .16s linear backwards;animation-delay:calc(1.05s + var(--c)*16ms)}
}
@keyframes s{0%,4%{stroke-dashoffset:0;opacity:0}5%{opacity:1}14%{stroke-dashoffset:-91;opacity:1}15%,100%{stroke-dashoffset:-91;opacity:0}}
@keyframes led{0%,13.9%{opacity:.15}14.5%,99%{opacity:1}100%{opacity:.15}}
@keyframes n{from{opacity:.08}}
</style>
"""
    return panel(round(bottom + top), "RISENX, vibe coder. A light grey device whose clear window shows a Raspberry Pi, an ESP32 and a self-hosted server wired to the name.", body, style)


def save(path, svg):
    xml.dom.minidom.parseString(svg)
    path.parent.mkdir(exist_ok=True)
    path.write_text(svg, encoding="utf-8", newline="\n")
    print(path.name, len(svg.encode()))


if __name__ == "__main__":
    save(ROOT.parent / "assets" / "hero.svg", hero())
