"""Draws the contribution calendar as a second panel of the device: one column per week.

python tools/contributions.py                 reads the GitHub API (GITHUB_TOKEN, GITHUB_REPOSITORY_OWNER)
python tools/contributions.py calendar.json   reads a saved API response instead
Writes dist/city.svg, the name the README already links to. Any problem ends with an error, so the last good
picture stays published.
"""
import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

from build import DOT, EDGE, INK, RED, W, dots, measure, panel, save, text, word

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount}}}}}}"""
H, TOP, ROWS, UNLIT = 472, 186, 10, "#cfd1cb"
PITCH = (W - 2 * EDGE - DOT) / 52  # 53 weeks fill the width of the panel


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-contributions"})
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
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    return [(i, names[m - 1]) for (i, m), end in zip(starts, ends) if end - i >= 3][::2]


def chart(total, weeks):
    sums = [sum(d["contributionCount"] for d in week) for week in weeks]
    busiest = max(sums)
    top = len(sums) - 1 - sums[::-1].index(busiest) if busiest else None  # the latest one on a tie
    unit = -(-busiest // ROWS) or 1  # contributions per dot; a started dot counts, so no active week looks empty
    lit = {(i, ROWS - 1 - r) for i, n in enumerate(sums) for r in range(-(-n // unit))}
    x, y = EDGE + DOT / 2, TOP + DOT / 2
    body = dots([(i, r) for i in range(len(sums)) for r in range(ROWS) if (i, r) not in lit], x, y, PITCH, DOT, UNLIT)
    body += dots(sorted(c for c in lit if c[0] != top), x, y, PITCH, DOT, INK)
    body += dots(sorted(c for c in lit if c[0] == top), x, y, PITCH, DOT, RED)

    number, columns = word(f"{total:,}")
    body += dots(number, EDGE + 5, 77, 11, 9.5, INK)
    noun = "contribution" if total == 1 else "contributions"
    end = EDGE + columns * 11 + 22
    body += text(noun, end, 98, 36) + text("in the last year", end, 147, 36)
    if busiest:
        label = f"{busiest:,} in the busiest week"
        key = W - EDGE - measure(label, 36) - 20
        body += f'<circle cx="{key:.1f}" cy="86" r="{DOT / 2}" fill="{RED}"/>'
        body += text(label, W - EDGE, 98, 36, INK, 1)
        body += text("1 per dot" if unit == 1 else f"Up to {unit:,} per dot", W - EDGE, 147, 36, INK, 1)
    for i, name in months(weeks):
        body += text(name, EDGE + i * PITCH, TOP + ROWS * PITCH + 40, 36)
    return panel(H, f"{total:,} {noun} in the last year, one column per week", body)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        reply = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    else:
        reply = fetch(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    save(Path("dist/city.svg"), chart(*calendar(reply)))
