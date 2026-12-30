"""Run: python tools/test_contributions.py"""
import unittest
import xml.dom.minidom
from datetime import date, timedelta

from build import INK, RED
from contributions import ROWS, calendar, chart


def reply(counts, start=date(2026, 1, 1)):
    """An API response for these daily counts. The start is a Thursday, so the first week is partial."""
    weeks = []
    for i, n in enumerate(counts):
        day = start + timedelta(i)
        weekday = day.isoweekday() % 7
        if not weeks or weekday == 0:
            weeks.append({"contributionDays": []})
        weeks[-1]["contributionDays"].append({"date": day.isoformat(), "weekday": weekday, "contributionCount": n})
    return {"data": {"user": {"contributionsCollection": {"contributionCalendar": {
        "totalContributions": sum(counts), "weeks": weeks}}}}}


class Contributions(unittest.TestCase):
    def test_draws_every_week(self):
        """Dots drawn for the busiest week, and for all other weeks."""
        for counts, red, black in (([0] * 365, 0, 0), ([1] * 200 + [5000] + [0] * 164, ROWS, 29), ([3], 3, 0), ([1], 1, 0)):
            total, weeks = calendar(reply(counts))
            svg = chart(total, weeks)
            xml.dom.minidom.parseString(svg)
            columns = [p for p in svg.split("<path") if 'stroke-width="15"' in p]
            drawn = {color: sum(p.count("h0") for p in columns if color in p) for color in (INK, RED)}
            self.assertEqual(drawn, {INK: black, RED: red})
            self.assertIn(f"{total:,} contribution{'' if total == 1 else 's'} in the last year", svg)

    def test_refuses_bad_replies(self):
        for bad in ({"errors": [{"message": "x"}]}, {"data": {"user": None}}, {"message": "Bad credentials"}, reply([])):
            with self.assertRaises(ValueError):
                calendar(bad)


if __name__ == "__main__":
    unittest.main()
