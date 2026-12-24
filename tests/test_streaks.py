"""Streaks over the whole history, the configured time zone and the excluded weekdays."""
import datetime as dt
import unittest
import zoneinfo
from unittest import mock

from tests import measure, snapshots, support

TODAY = dt.date(2026, 3, 14)  # a Saturday, the day of the fixtures
WEEKEND = {5, 6}
generator = support.load_generator()  # one copy is enough for the pure functions


def days(first, last, n=1):
    """{date: n} for every day from first to last, both ISO dates."""
    a, b = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    return {a + dt.timedelta(i): n for i in range((b - a).days + 1)}


def calendar(counts):
    found = [{"date": d.isoformat(), "contributionCount": n} for d, n in sorted(counts.items())]
    return {"totalContributions": sum(counts.values()), "weeks": [{"contributionDays": found}] if found else []}


def streaks(counts, today=TODAY, skip=()):
    return generator.streaks(counts, today, skip)


class RuleTest(unittest.TestCase):
    def test_new_account(self):
        self.assertEqual(streaks({}), (0, 0))
        self.assertEqual(streaks(days("2026-03-01", "2026-03-14", 0)), (0, 0))

    def test_morning_without_commits(self):
        counts = days("2026-03-04", "2026-03-13")
        counts[TODAY] = 0
        self.assertEqual(streaks(counts), (10, 10))

    def test_a_day_without_contributions_before_today_ends_it(self):
        self.assertEqual(streaks(days("2026-03-01", "2026-03-12")), (0, 12))

    def test_across_years(self):
        self.assertEqual(streaks(days("2025-12-25", "2026-01-05"), dt.date(2026, 1, 5)), (12, 12))

    def test_leap_year(self):
        self.assertEqual(streaks(days("2024-02-27", "2024-03-02"), dt.date(2024, 3, 2)), (5, 5))
        self.assertEqual(streaks(days("2024-01-01", "2024-12-31"), dt.date(2024, 12, 31)), (366, 366))

    def test_an_empty_year_ends_it(self):
        counts = {**days("2023-12-01", "2023-12-31"), **days("2025-01-01", "2025-01-03")}
        self.assertEqual(streaks(counts), (0, 31))

    def test_days_after_today_are_left_out(self):
        counts = dict(days("2026-03-12", "2026-03-14"))
        counts[dt.date(2026, 3, 15)] = 0
        counts[dt.date(2026, 3, 16)] = 5
        self.assertEqual(streaks(counts), (3, 3))

    def test_today_not_in_the_calendar_yet(self):
        self.assertEqual(streaks(days("2026-03-12", "2026-03-14"), dt.date(2026, 3, 15)), (3, 3))

    def test_excluded_days_in_the_middle(self):
        counts = {**days("2026-03-02", "2026-03-06"), **days("2026-03-09", "2026-03-13")}
        self.assertEqual(streaks(counts, skip=WEEKEND), (10, 10))
        self.assertEqual(streaks(counts), (5, 5))

    def test_excluded_days_at_the_start_and_the_end(self):
        counts = days("2026-03-09", "2026-03-13")  # Monday to Friday
        counts.update(days("2026-03-07", "2026-03-08", 0))
        self.assertEqual(streaks(counts, dt.date(2026, 3, 16), WEEKEND | {0}), (5, 5))
        self.assertEqual(streaks(counts, dt.date(2026, 3, 16), WEEKEND), (5, 5))  # Monday is today
        self.assertEqual(streaks(counts, dt.date(2026, 3, 17), WEEKEND), (0, 5))

    def test_an_excluded_day_with_contributions_adds_one(self):
        self.assertEqual(streaks(days("2026-03-06", "2026-03-09"), dt.date(2026, 3, 9), WEEKEND), (4, 4))

    def test_calendars_are_joined_by_date(self):
        first, second = calendar(days("2025-12-28", "2026-01-02", 2)), calendar(days("2025-12-31", "2026-01-04"))
        counts = generator.daily_counts(first, second)
        self.assertEqual(len(counts), 8)
        self.assertEqual(counts[dt.date(2026, 1, 1)], 2)


def data(history=None, year_days=None, **config):
    """The small fixture with these days per year, and these days in the 52 week calendar."""
    fixture = support.load_fixture("small")
    fixture["config"].update(config)
    if history is not None:
        fixture["graphql"]["user"]["contributionsCollection"]["contributionYears"] = sorted(history, reverse=True)
        fixture["graphql_ops"]["YearCalendars"] = {
            "user": {f"y{y}": {"contributionCalendar": calendar(c)} for y, c in history.items()}}
    if year_days is not None:
        fixture["graphql"]["user"]["contributionsCollection"]["contributionCalendar"] = calendar(year_days)
    return fixture


def card_streaks(fixture):
    """(current, longest) as the activity card draws them."""
    card = measure.Card(support.run_generator(fixture).svg("consistency-signal.svg"), "terminal")
    found = [int(t.text.split()[0]) for t in card.texts if t.text.endswith((" days", " días"))]
    return tuple(found)


class CardTest(unittest.TestCase):
    def test_old_record(self):
        recent = days("2026-03-12", "2026-03-14")
        fixture = data({2023: days("2023-05-01", "2023-06-09"), 2026: recent}, recent)
        self.assertEqual(card_streaks(fixture), (3, 40))

    def test_current_streak_longer_than_the_heatmap_and_across_years(self):
        history = {y: days(f"{y}-01-01", f"{y}-12-31") for y in (2023, 2024, 2025)}
        history[2026] = days("2026-01-01", "2026-03-14")
        self.assertEqual(card_streaks(data(history)), (1169, 1169))

    def test_new_account(self):
        self.assertEqual(card_streaks(data({}, {})), (0, 0))

    def test_the_longest_label_says_it_is_historic(self):
        self.assertIn("longest streak ever", snapshots.result("theme-terminal").svg("consistency-signal.svg"))
        self.assertIn("mayor racha histórica", snapshots.result("spanish").svg("consistency-signal.svg"))

    def test_four_digits_fit_in_every_theme_and_language(self):
        history = {y: days(f"{y}-01-01", f"{y}-12-31") for y in (2023, 2024, 2025)}
        history[2026] = days("2026-01-01", "2026-03-14")
        for theme in snapshots.THEMES:
            for lang in ("en", "es"):
                with self.subTest(theme=theme, lang=lang):
                    svg = support.run_generator(data(history, theme=theme, lang=lang)).svg("consistency-signal.svg")
                    card = measure.Card(svg, theme)
                    self.assertIn(">1169 ", svg)
                    self.assertEqual((card.outside_the_card(), card.collisions()), ([], []))


def at(moment):
    """A fixture whose clock reads this UTC time."""
    return dt.datetime.fromisoformat(moment).replace(tzinfo=dt.timezone.utc)


def run_at(moment, fixture):
    module = support.load_generator()
    install = support.install

    def fixed(target, fake, today):
        install(target, fake, at(moment))

    with mock.patch.object(support, "load_generator", lambda: module), mock.patch.object(support, "install", fixed):
        return support.run_generator(fixture)


class TimeZoneTest(unittest.TestCase):
    def today(self, moment, zone):
        return at(moment).astimezone(generator.parse_zone(zone)).date().isoformat()

    def test_offsets_move_the_day(self):
        self.assertEqual(self.today("2026-03-14T02:00", "UTC"), "2026-03-14")
        self.assertEqual(self.today("2026-03-14T02:00", "-03:00"), "2026-03-13")
        self.assertEqual(self.today("2026-03-14T23:00", "+05:30"), "2026-03-15")
        self.assertEqual(self.today("2026-03-14T10:00", "+14:00"), "2026-03-15")

    def test_behind_utc_the_empty_tomorrow_does_not_end_the_streak(self):
        counts = {**days("2026-03-11", "2026-03-13"), **days("2026-03-14", "2026-03-15", 0)}
        fixture = data({2026: counts}, counts, timezone="-03:00")
        run = run_at("2026-03-15T01:00", fixture)  # the 14th in -03:00
        self.assertIn(">3 days<", run.svg("consistency-signal.svg"))
        self.assertIn("Updated Mar 14, 2026", run.svg("profile-signal.svg"))

    def test_ahead_of_utc_today_is_not_in_the_calendar_yet(self):
        counts = days("2026-03-12", "2026-03-14")
        run = run_at("2026-03-14T20:00", data({2026: counts}, counts, timezone="+09:00"))
        self.assertIn(">3 days<", run.svg("consistency-signal.svg"))
        self.assertIn("Updated Mar 15, 2026", run.svg("profile-signal.svg"))

    def test_new_year_behind_utc(self):
        """The calendar is already in the new year while today is still in the old one."""
        counts = {**days("2025-12-30", "2025-12-31"), dt.date(2026, 1, 1): 1}
        fixture = data({2025: days("2025-12-30", "2025-12-31"), 2026: {dt.date(2026, 1, 1): 1}},
                       counts, timezone="-03:00")
        run = run_at("2026-01-01T01:00", fixture)
        self.assertIn(">2 days<", run.svg("consistency-signal.svg"))
        query = next(q for q, _ in run.fake.queries if q.startswith("query YearCalendars"))
        self.assertIn('to:"2026-01-01T23:59:59Z"', query)

    def test_iana_names(self):
        santiago = dt.timezone(dt.timedelta(hours=-3))
        with mock.patch.object(zoneinfo, "available_timezones", return_value={"America/Santiago"}), \
                mock.patch.object(zoneinfo, "ZoneInfo", return_value=santiago) as load:
            self.assertEqual(self.today("2026-03-14T02:00", "America/Santiago"), "2026-03-13")
        load.assert_called_with("America/Santiago")

    @unittest.skipUnless("America/Santiago" in zoneinfo.available_timezones(), "no time zone data here")
    def test_real_time_zone_data(self):
        self.assertEqual(self.today("2026-07-14T03:30", "America/Santiago"), "2026-07-13")  # -04:00 in July
        self.assertEqual(self.today("2026-01-14T03:30", "America/Santiago"), "2026-01-14")  # -03:00 in January

    def stops(self, fixture):
        with self.assertRaises(SystemExit) as caught, \
                mock.patch.object(support.FakeGitHub, "graphql", side_effect=AssertionError("asked too early")):
            support.run_generator(fixture)
        return str(caught.exception)

    def test_without_time_zone_data_it_offers_both_ways_out(self):
        with mock.patch.object(zoneinfo, "available_timezones", return_value=set()):
            message = self.stops(data(timezone="America/Santiago"))
        for part in ('"-03:00"', "pip install tzdata", "no time zone data"):
            self.assertIn(part, message)

    def test_an_offset_or_utc_needs_no_data(self):
        with mock.patch.object(zoneinfo, "available_timezones", side_effect=AssertionError("not needed")):
            for zone in ("UTC", "-03:00"):
                self.today("2026-03-14T02:00", zone)

    def test_values_that_are_not_zones(self):
        with mock.patch.object(zoneinfo, "available_timezones", return_value={"America/Santiago", "localtime"}):
            for zone in ("America/Nowhere", "america/santiago", "localtime", "-3", "", None, 5):
                with self.subTest(zone=zone):
                    message = self.stops(data(timezone=zone))
                    self.assertIn("timezone:", message)
                    self.assertNotIn("tzdata", message)
        for zone in ("+15:00", "-03:75", "+14:30"):
            with self.subTest(zone=zone):
                self.assertIn("out of range", self.stops(data(timezone=zone)))


class SkipDaysOptionTest(unittest.TestCase):
    def stops(self, value):
        with self.assertRaises(SystemExit) as caught, \
                mock.patch.object(support.FakeGitHub, "graphql", side_effect=AssertionError("asked too early")):
            support.run_generator(data(streak_skip_days=value))
        return str(caught.exception)

    def test_invalid_values(self):
        for value, part in ((["sunday", "funday"], "must be a list"), ("sunday", "must be a list"),
                            (["Sunday"], "must be a list"), ([1], "must be a list"), (None, "must be a list"),
                            (["sunday", "sunday"], "repeats"), (list(generator.WEEKDAYS), "all seven")):
            with self.subTest(value=value):
                self.assertIn(part, self.stops(value))

    def test_listed_with_the_other_mistakes_before_github_is_called(self):
        fixture = data(timezone="America/Nowhere", streak_skip_days=["sunday", "sunday"], tiels=[])
        fixture["rest"], fixture["graphql"] = {}, {}  # any call would raise MissingFixture
        with self.assertRaises(SystemExit) as caught:
            support.run_generator(fixture)
        message = str(caught.exception)
        self.assertIn("data/profile.json has 3 errors:", message)
        for part in ("timezone: unknown 'America/Nowhere'", "streak_skip_days: ['sunday', 'sunday'] repeats a day.",
                     "tiels: unknown key. Did you mean 'tiles'?"):
            self.assertIn(part, message)

    def test_the_card_uses_it(self):
        counts = {**days("2026-03-02", "2026-03-06"), **days("2026-03-09", "2026-03-13")}
        fixture = data({2026: counts}, counts, streak_skip_days=["saturday", "sunday"])
        self.assertEqual(card_streaks(fixture), (10, 10))


if __name__ == "__main__":
    unittest.main()
