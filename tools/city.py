"""Draws the contribution calendar as a night city: one tower per week, one floor per day.

python tools/city.py                 reads the GitHub API (GITHUB_TOKEN, GITHUB_REPOSITORY_OWNER)
python tools/city.py calendar.json   reads a saved API response instead
Writes dist/city.svg. Any problem ends with an error, so the last good picture stays published.
"""
import json
import os
import random
import sys
import urllib.request
from datetime import date
from math import sqrt
from pathlib import Path

from build import CYAN, INK, LINE, PINK, RED, STYLE_END, WHITE, YELLOW, cut, rain, save, word, write

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""
LEVELS = {"NONE": "#17404d", "FIRST_QUARTILE": "#0b8297", "SECOND_QUARTILE": CYAN,
          "THIRD_QUARTILE": YELLOW, "FOURTH_QUARTILE": WHITE}
W, H, BASE, LEFT, STEP = 1200, 510, 420, 56, 20.5
LOW, HIGH = 64, 240  # tower height of an empty week and of the busiest week


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "contribution-city"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def calendar(response):
    """The total and the non-empty weeks, or ValueError when the API gave no usable calendar."""
    if response.get("errors"):
        raise ValueError(f"GitHub API error: {response['errors']}")
    user = (response.get("data") or {}).get("user")
    if not user:
        raise ValueError("GitHub API returned no user")
    data = user["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in data["weeks"] if w["contributionDays"]]
    if not weeks:
        raise ValueError("the contribution calendar is empty")
    return data["totalContributions"], weeks


def months(weeks):
    """(column, name) where a month starts, every other month so that the names can be large."""
    starts = []
    for i, week in enumerate(weeks):
        day = date.fromisoformat(week[0]["date"])
        if not starts or day.month != starts[-1][1]:
            starts.append((i, day.month))
    ends = [i for i, _ in starts[1:]] + [len(weeks)]
    names = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
    return [(i, names[m - 1]) for (i, m), end in zip(starts, ends) if end - i >= 3][::2]


def height(total, busiest):
    """Square root, so that one huge week does not flatten the others."""
    return LOW if not total else round(LOW + 10 + (HIGH - LOW - 10) * sqrt(total / busiest))


def city(total, weeks):
    sums = [sum(d["contributionCount"] for d in week) for week in weeks]
    busiest = max(sums)
    top = len(sums) - 1 - sums[::-1].index(busiest) if busiest else None  # the latest one on a tie
    x0 = LEFT + (53 - len(weeks)) * STEP / 2
    towers = ""
    for i, (week, count) in enumerate(zip(weeks, sums)):
        x, h = round(x0 + i * STEP, 1), height(count, busiest)
        color = RED if i == top else CYAN if count else LINE
        towers += (f'<path d="M{x} {BASE}V{BASE - h}h18V{BASE}" fill="{"#2a0505" if i == top else INK}" '
                   f'stroke="{color}" stroke-width="{3 if i == top else 1.5}"/>')
        floor = (h - 8) / 7
        rows = max(1, int(floor // 8))
        lights = {}
        for day in week:
            y = BASE - h + 4 + day["weekday"] * floor
            lights.setdefault(day["contributionLevel"], []).extend(
                f"M{x + dx} {y + floor / 2 + (r - (rows - 1) / 2) * 8:.1f}h.01" for r in range(rows) for dx in (5, 13))
        dots = "".join(f'<path d="{"".join(d)}" stroke="{LEVELS[level]}"/>' for level, d in lights.items())
        towers += f'<g class="d" style="animation-delay:{i * .1 - 14:.1f}s">{dots}</g>'

    flag = ""
    if top is not None:
        x, y = round(x0 + top * STEP + 9, 1), BASE - height(busiest, busiest)
        text = f"{busiest:,} IN ONE WEEK"
        w = word(text)[1] * 3.5 + 32
        left = min(max(x - w / 2, 34), W - 34 - w)
        flag = (f'<path d="M{x} {y}v-14" stroke="{RED}" stroke-width="3"/>'
                f'<path d="{cut(round(left, 1), y - 58, w, 44, 10)}" fill="{RED}"/>'
                + write(text, left + 16, y - 48, 3.5, WHITE))
    labels = "".join(write(name, x0 + i * STEP, 462, 5, "#a9dfe9") for i, name in months(weeks))
    number = f"{total:,}"
    nx = 56 + word(number)[1] * 10 + 28
    legend = "".join(f'<circle cx="{962 + i * 26}" cy="57" r="8" fill="{c}"/>' for i, c in enumerate(LEVELS.values()))
    rng = random.Random(7)
    noun = "CONTRIBUTION" if total == 1 else "CONTRIBUTIONS"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t"><title id="t">{number} {noun.lower()} in the last year, drawn as a city with one tower per week</title>
<style>
.d path{{fill:none;stroke-width:6.2;stroke-linecap:round}}
.d{{animation:d 14s steps(1) infinite}}.beam{{animation:b 14s linear infinite}}.bl{{animation:l 2.4s ease-in-out infinite}}.r{{animation:r 1.7s linear infinite}}
@keyframes d{{0%,4%,100%{{opacity:1}}1%{{opacity:.2}}2%{{opacity:.7}}3%{{opacity:.35}}}}
@keyframes b{{0%{{transform:none;opacity:1}}37.900%{{transform:translateX({53 * STEP}px);opacity:1}}40%,100%{{transform:translateX({53 * STEP}px);opacity:0}}}}
@keyframes l{{50%{{opacity:.3}}}}
@keyframes r{{to{{transform:translate(-112px,{H}px)}}}}
{STYLE_END}
</style>
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#030509"/><stop offset=".5" stop-color="#05131b"/><stop offset="1" stop-color="#0d4a58"/></linearGradient>
<linearGradient id="be"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset="1" stop-color="{CYAN}" stop-opacity=".45"/></linearGradient>
<radialGradient id="hp"><stop offset="0" stop-color="{PINK}" stop-opacity=".2"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></radialGradient>
<clipPath id="p"><path d="{cut(2, 2, W - 4, H - 4, 46, 12)}"/></clipPath><clipPath id="w"><path d="M0 {BASE}h{W}v34H0z"/></clipPath></defs>
<g clip-path="url(#p)"><path d="M0 0h{W}v{BASE}H0z" fill="url(#sky)"/><path d="M0 {BASE}h{W}v{H - BASE}H0z" fill="{INK}"/>
<ellipse cx="800" cy="330" rx="520" ry="250" fill="url(#hp)"/>
<g fill="none" stroke="{CYAN}" stroke-linecap="round"><g class="r" opacity=".25"><path id="ra" d="{rain(rng, W, H, 50, 24)}" stroke-width="1.500"/><use href="#ra" x="112" y="-{H}"/></g></g>
<g id="c">{towers}</g>
<path class="beam" d="M{LEFT - 40} 130h50v{BASE - 130}h-50z" fill="url(#be)" opacity="0"/>
<g clip-path="url(#w)"><use href="#c" transform="translate(0 {BASE * 1.4:g}) scale(1 -.4)" opacity=".4"/></g>
<path d="M0 {BASE}h{W}" stroke="{CYAN}" stroke-width="2.500"/>
<g class="bl">{f'<circle cx="{x0 + top * STEP + 9:.1f}" cy="{BASE - HIGH}" r="6" fill="{RED}"/>' if top is not None else ""}</g>{flag}{labels}
{write(number, 56, 36, 10, WHITE)}{write(noun, nx, 34, 4.500, YELLOW)}{write("IN THE LAST YEAR", nx, 75, 4.500, "#a9dfe9")}
{write("LESS", 874, 46.500, 3, "#a9dfe9")}{legend}{write("MORE", 1086, 46.500, 3, "#a9dfe9")}</g>
<path d="{cut(2, 2, W - 4, H - 4, 46, 12)}" fill="none" stroke="{LINE}" stroke-width="3"/>
<path d="M{W - 200} 2h152L{W - 2} 48v70" fill="none" stroke="{YELLOW}" stroke-width="5"/>
</svg>
'''


if __name__ == "__main__":
    if len(sys.argv) > 1:
        reply = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    else:
        reply = fetch(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    save(Path("dist/city.svg"), city(*calendar(reply)))
