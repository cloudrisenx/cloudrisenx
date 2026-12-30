"""Run: python tools/test_city.py"""
import unittest
import xml.dom.minidom
from datetime import date, timedelta

from city import HIGH, LOW, calendar, city, height


def reply(counts, start=date(2026, 1, 1)):
    """An API response for these daily counts. The start is a Thursday, so the first week is partial."""
    weeks = []
    for i, n in enumerate(counts):
        day = start + timedelta(i)
        weekday = day.isoweekday() % 7
        if not weeks or weekday == 0:
            weeks.append({"contributionDays": []})
        weeks[-1]["contributionDays"].append({"date": day.isoformat(), "weekday": weekday, "contributionCount": n,
                                              "contributionLevel": "FOURTH_QUARTILE" if n else "NONE"})
    return {"data": {"user": {"contributionsCollection": {"contributionCalendar": {
        "totalContributions": sum(counts), "weeks": weeks}}}}}


class City(unittest.TestCase):
    def test_draws_every_day_once(self):
        for counts in ([0] * 365, [1] * 200 + [5000] + [0] * 164, [3]):
            total, weeks = calendar(reply(counts))
            svg = city(total, weeks)
            xml.dom.minidom.parseString(svg)
            self.assertEqual(svg.count('class="d"'), len(weeks))
            self.assertEqual(svg.count("#2a0505"), int(sum(counts) > 0))  # the busiest week
            self.assertIn(f"{sum(counts):,} contributions in the last year", svg)

    def test_heights(self):
        self.assertEqual(height(0, 0), LOW)
        self.assertGreater(height(1, 5000), LOW)
        self.assertEqual(height(5000, 5000), HIGH)

    def test_refuses_bad_replies(self):
        for bad in ({"errors": [{"message": "x"}]}, {"data": {"user": None}}, {"message": "Bad credentials"}, reply([])):
            with self.assertRaises(ValueError):
                calendar(bad)


if __name__ == "__main__":
    unittest.main()
