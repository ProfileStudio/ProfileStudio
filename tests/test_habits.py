"""Coding habits: which commits are read and at what cost, in which time zone, and when there is no card."""
import contextlib
import datetime as dt
import functools
import io
import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from tests import measure, snapshots, support

LOGIN = "fixture-small-user"
TODAY = dt.date(2026, 3, 14)  # the fixture's
ON = {"coding_habits": True, "timezone": "-03:00"}


def fixture_with(changes=None):
    fixture = support.load_fixture("small")
    fixture["config"].update(ON if changes is None else changes)
    return fixture


def commit(oid, when, parents=1):
    return {"oid": oid, "authoredDate": when, "parents": {"totalCount": parents}}


def branch(nodes):
    return {"defaultBranchRef": {"target": {"history": {"nodes": nodes}}}}


def commits_at(when, count, days=10, prefix="c"):
    """count commits spread over that many days, each day at the time of when."""
    first = dt.datetime.strptime(when, "%Y-%m-%dT%H:%M:%SZ")
    return [commit(f"{prefix}{i}", (first - dt.timedelta(days=i % days)).strftime("%Y-%m-%dT%H:%M:%SZ"))
            for i in range(count)]


def answers(fixture, *repositories):
    """Replaces the histories: one answer per scanned repository (tide-notes, then pebble-cli)."""
    fixture["graphql_ops"]["CodingHabits"] = {f"r{i}": repo for i, repo in enumerate(repositories)}
    return fixture


def fetch(fixture, prepare=None, zone=None):
    """(habits, fake) of one fetch_data()."""
    generator = support.load_generator()
    fake = support.FakeGitHub(fixture)
    if prepare:
        prepare(fake)
    support.install(generator, fake, TODAY)
    generator.ctx.today, generator.ctx.login = TODAY, fixture["config"]["login"]
    generator.ctx.zone = zone or generator.parse_zone(fixture["config"].get("timezone", "UTC"))
    return generator.fetch_data(fixture["config"])["habits"], fake


def renderer(theme="terminal", lang="en", zone=dt.timezone.utc):
    generator = support.load_generator()
    generator.ctx.theme, generator.ctx.text = theme, generator.STRINGS[lang]
    generator.ctx.zone, generator.ctx.today, generator.ctx.login = zone, TODAY, LOGIN
    return generator


def summary(times, zone, languages=None, ignore=()):
    """habit_summary() of commits at those instants, all of one repository."""
    habits = {"commits": [{"date": when, "repo": "a/b"} for when in times], "languages": {"a/b": languages or {}}}
    return renderer(zone=zone).habit_summary({"languages_ignore": list(ignore)}, habits)


class NorthernZone(dt.tzinfo):
    """-05:00, and -04:00 from 8 March 2026 07:00 UTC to 1 November 06:00 UTC, without time zone data."""

    STARTS, ENDS = dt.datetime(2026, 3, 8, 7), dt.datetime(2026, 11, 1, 6)

    def fromutc(self, value):
        summer = self.STARTS <= value.replace(tzinfo=None) < self.ENDS
        return value + dt.timedelta(hours=-4 if summer else -5)

    def utcoffset(self, value):
        local = value.replace(tzinfo=None)
        summer = self.STARTS - dt.timedelta(hours=5) <= local < self.ENDS - dt.timedelta(hours=4)
        return dt.timedelta(hours=-4 if summer else -5)

    def dst(self, value):
        return self.utcoffset(value) + dt.timedelta(hours=5)


class RepositoriesTest(unittest.TestCase):
    @staticmethod
    def many(count=300):
        """A fixture with that many repositories, the higher the number the more recently pushed."""
        fixture = fixture_with()
        repos = []
        for i in range(count):
            pushed = dt.datetime(2025, 6, 1) + dt.timedelta(hours=i)
            repos.append({"full_name": f"{LOGIN}/repo-{i:03}", "fork": False, "stargazers_count": 0,
                          "pushed_at": pushed.strftime("%Y-%m-%dT%H:%M:%SZ")})
            fixture["rest"][f"/repos/{LOGIN}/repo-{i:03}/languages"] = {"Python": 100}
        fixture["config"]["projects"] = []
        for page in range(count // 100 + 1):
            fixture["rest"][f"/users/{LOGIN}/repos?type=owner&per_page=100&page={page + 1}"] = \
                repos[page * 100:(page + 1) * 100]
        return fixture

    @staticmethod
    def one_commit_each(fake):
        answer = fake.graphql

        def graphql(query, variables):
            if not query.startswith("query CodingHabits"):
                return answer(query, variables)
            fake.calls.append(("graphql", "CodingHabits"))
            fake.queries.append((query, dict(variables)))
            names = re.findall(r'(r\d+):repository\(owner:\$owner,name:"([^"]+)"\)', query)
            return {alias: branch([commit(name, "2026-03-01T12:00:00Z")]) for alias, name in names}

        fake.graphql = graphql

    def test_only_the_thirty_most_recently_pushed_are_scanned_in_three_queries(self):
        habits, fake = fetch(self.many(), self.one_commit_each)
        queries = [(q, v) for q, v in fake.queries if q.startswith("query CodingHabits")]
        self.assertEqual(len(queries), 3)
        names = [name for q, _ in queries for name in re.findall(r'name:"([^"]+)"', q)]
        self.assertEqual(names, [f"repo-{i:03}" for i in range(299, 269, -1)])
        self.assertEqual(len(habits["commits"]), 30)
        for query, variables in queries:
            self.assertEqual(variables, {"owner": LOGIN, "author": "U_fixture", "since": "2025-03-15T03:00:00Z"})
            self.assertIn("history(first:100,after:null,since:$since,author:{id:$author})", query)

    def test_older_pages_are_read_within_six_queries(self):
        def endless(fake):
            self.one_commit_each(fake)
            answer = fake.graphql

            def graphql(query, variables):
                found = answer(query, variables)
                if query.startswith("query CodingHabits"):
                    for i, (alias, repo) in enumerate(found.items()):
                        history = repo["defaultBranchRef"]["target"]["history"]
                        history["pageInfo"] = {"hasNextPage": True, "endCursor": f"c{len(fake.queries)}-{i}"}
                        history["nodes"] = [commit(f"{len(fake.queries)}-{alias}", "2026-03-01T12:00:00Z")]
                return found

            fake.graphql = graphql

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            habits, fake = fetch(self.many(), endless)
        queries = [q for q, _ in fake.queries if q.startswith("query CodingHabits")]
        self.assertEqual(len(queries), 6)
        self.assertEqual([q.count("after:null") for q in queries], [10, 10, 10, 0, 0, 0])
        self.assertIn('name:"repo-299"){defaultBranchRef{target{... on Commit{history(first:100,after:"c', queries[3])
        self.assertEqual(len(habits["commits"]), 60)
        self.assertIn("at most 6 queries", out.getvalue())

    def test_private_old_and_forked_repositories_are_not_read(self):
        fixture = fixture_with()
        page = fixture["rest"][f"/users/{LOGIN}/repos?type=owner&per_page=100&page=1"]
        page[0]["private"] = True
        page[1]["pushed_at"] = "2025-03-14T00:00:00Z"  # before the period
        page[2]["pushed_at"] = "2026-03-10T00:00:00Z"  # a fork
        habits, fake = fetch(fixture)
        self.assertEqual(habits, {"commits": [], "languages": {}})
        self.assertNotIn(("graphql", "CodingHabits"), fake.calls)

    def test_without_the_option_nothing_more_is_asked(self):
        for changes in ({}, {"coding_habits": False}, {"coding_habits": None}):
            habits, fake = fetch(fixture_with(changes))
            self.assertEqual(habits, {"commits": [], "languages": {}})
            self.assertEqual([n for k, n in fake.calls if k == "graphql"], [LOGIN, "YearCalendars"])
            self.assertNotIn("{id ", fake.queries[0][0])

    def test_the_option_adds_one_query_for_two_repositories_and_no_rest_request(self):
        _, without = fetch(fixture_with({}))
        _, fake = fetch(fixture_with())
        self.assertEqual([n for k, n in fake.calls if k == "graphql"], [LOGIN, "YearCalendars", "CodingHabits"])
        self.assertEqual([c for c in fake.calls if c[0] != "graphql"], [c for c in without.calls if c[0] != "graphql"])


class CommitsTest(unittest.TestCase):
    def test_merges_repeated_commits_and_dates_out_of_the_period_are_left_out(self):
        fixture = answers(
            fixture_with(),
            branch([commit("a", "2026-03-01T12:00:00Z"), commit("merge", "2026-03-01T12:00:00Z", parents=2),
                    commit("first", "2026-03-01T12:00:00Z", parents=0),
                    commit("old", "2025-03-15T02:59:00Z"),  # 14 March 2025 at -03:00
                    commit("edge", "2025-03-15T03:00:00Z"), commit("ahead", "2026-03-15T12:00:00Z")]),
            branch([commit("a", "2026-03-01T12:00:00Z"), commit("b", "2026-03-02T12:00:00Z")]))
        habits, _ = fetch(fixture)
        self.assertEqual([c["date"] for c in habits["commits"]],
                         ["2026-03-01T12:00:00Z", "2026-03-01T12:00:00Z", "2025-03-15T03:00:00Z",
                          "2026-03-02T12:00:00Z"])
        self.assertEqual(sorted(habits["languages"]), [f"{LOGIN}/pebble-cli", f"{LOGIN}/tide-notes"])

    def test_empty_repositories_and_missing_nodes_are_skipped(self):
        for empty in (None, {}, {"defaultBranchRef": None}, {"defaultBranchRef": {"target": None}},
                      {"defaultBranchRef": {"target": {}}}, {"defaultBranchRef": {"target": {"history": None}}},
                      branch([]), branch([None])):
            with self.subTest(repository=empty):
                habits, _ = fetch(answers(fixture_with(), empty, branch([commit("a", "2026-03-01T12:00:00Z")])))
                self.assertEqual([c["repo"] for c in habits["commits"]], [f"{LOGIN}/pebble-cli"])


class ZoneTest(unittest.TestCase):
    def test_a_zone_ahead_and_one_behind_change_the_day(self):
        # Friday 6 March 2026 at 23:30 UTC, and Saturday 7 March at 02:00 UTC
        for when, offset, weekday, hour in (("2026-03-06T23:30:00Z", 9, 6, 8), ("2026-03-07T02:00:00Z", -5, 5, 21),
                                            ("2026-03-06T23:30:00Z", 0, 5, 23)):
            with self.subTest(when=when, offset=offset):
                hours, weekdays = summary([when], dt.timezone(dt.timedelta(hours=offset)))[:2]
                self.assertEqual((weekdays.index(1), hours.index(1)), (weekday, hour))  # Sunday is 0

    def test_each_date_uses_its_own_daylight_saving_offset(self):
        hours = summary(["2026-03-07T12:00:00Z", "2026-03-09T12:00:00Z"], NorthernZone())[0]
        self.assertEqual((hours[7], hours[8]), (1, 1))

    def test_the_period_starts_at_midnight_of_the_offset_of_that_day(self):
        _, fake = fetch(fixture_with(), zone=NorthernZone())  # 15 March 2025 was before its summer time
        self.assertEqual(fake.queries[-1][1]["since"], "2025-03-15T05:00:00Z")


class CardTest(unittest.TestCase):
    def test_a_night_owl_peaks_at_23(self):
        run = snapshots.result("habits")
        card = run.svg("coding-habits.svg")
        self.assertIn("<title>Coding habits. Busiest hour: 23:00. Busiest day: Friday (UTC-03:00)</title>", card)
        for text in ("Peak: 23:00", "Time zone: UTC-03:00", "64 recent commits in public repos, last 12 months",
                     "Commits by main language of their repo", "Python", "Go"):
            self.assertIn(f"{text}</text>", card)
        readme = run.text("README.md")
        self.assertIn("## Habits", readme)
        self.assertIn('alt="Coding habits. Busiest hour: 23:00. Busiest day: Friday (UTC-03:00)"', readme)

    def test_the_week_starts_on_sunday(self):
        card = snapshots.result("habits").svg("coding-habits.svg")
        places = [card.index(f">{day}</text>") for day in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")]
        self.assertEqual(places, sorted(places))

    def test_languages_by_commits_without_the_ignored_ones(self):
        languages = {"HTML": 900, "Python": 500, "CSS": 10}
        for ignore, found in (((), "HTML"), (("HTML",), "Python"), (("HTML", "Python", "CSS"), None)):
            with self.subTest(ignore=ignore):
                shares = summary(["2026-03-01T12:00:00Z"], dt.timezone.utc, languages, ignore)[4]
                self.assertEqual(shares, [(found, 1.0)] if found else [])

    def test_ties_are_named_up_to_three(self):
        generator = renderer()
        names = [str(i) for i in range(24)]
        self.assertEqual(generator.busiest_names([1, 3, 3, 0], names), "1, 2")
        self.assertEqual(generator.busiest_names([2] * 4, names), "no single peak")

    def test_without_code_languages_the_card_says_so(self):
        fixture = fixture_with(dict(ON, languages_ignore=["Python", "HTML", "CSS", "Go", "Shell"]))
        card = support.run_generator(fixture).svg("coding-habits.svg")
        self.assertIn("No code in those repositories</text>", card)

    def test_below_the_minimum_there_is_no_card_and_no_heading(self):
        for count, days, shown in ((49, 10, False), (50, 9, False), (50, 10, True), (0, 10, False)):
            with self.subTest(commits=count, days=days):
                run = support.run_generator(answers(
                    fixture_with(), branch(commits_at("2026-03-10T15:00:00Z", count, days))))
                self.assertEqual("assets/coding-habits.svg" in run.outputs, shown)
                self.assertEqual("## Habits" in run.text("README.md"), shown)
                self.assertEqual("Habits</h2>" in run.text("preview.html"), shown)
                self.assertEqual("needs 50 commits on 10 different days" in run.stdout, not shown)

    def test_the_image_of_an_earlier_run_goes(self):
        for after in (answers(fixture_with(), {}), fixture_with({})):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "data").mkdir()
                for fixture in (fixture_with(), after):
                    (root / "data" / "profile.json").write_bytes(json.dumps(fixture["config"]).encode("utf-8"))
                    support.run_in(root, fixture)
                self.assertFalse((root / "assets" / "coding-habits.svg").exists())

    def test_a_file_of_the_user_stays_and_is_not_shown(self):
        mine = b'<svg xmlns="http://www.w3.org/2000/svg"/>'
        for fixture in (answers(fixture_with(), {}), fixture_with({})):
            run = support.run_generator(fixture, {"assets/coding-habits.svg": mine})
            self.assertEqual(run.outputs["assets/coding-habits.svg"], mine)
            self.assertNotIn("coding-habits", run.text("README.md"))

    def test_a_wrong_option_stops_the_run(self):
        with self.assertRaises(SystemExit) as stop:
            support.run_generator(fixture_with({"coding_habits": "yes"}))
        self.assertIn("coding_habits", str(stop.exception))


@functools.lru_cache(maxsize=None)
def crowded(theme, lang):
    """The widest card: most commits, long zone and language names, three hours and days tied."""
    repos = {f"a/{i}": {name: 1} for i, name in enumerate(
        ("Game Maker Language", "Jupyter Notebook", "Objective-C++", "Visual Basic .NET 2005"))}
    times = [f"2026-03-{day:02}T{hour:02}:00:00Z" for day in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10) for hour in (10, 22, 23)]
    habits = {"commits": [{"date": when, "repo": f"a/{i % 4}"} for i, when in enumerate(times * 100)],
              "languages": repos}
    generator = renderer(theme, lang)
    cfg = {"coding_habits": True, "languages_ignore": [], "timezone": "America/Argentina/ComodRivadavia"}
    return generator.build_habits(cfg, habits)["coding-habits.svg"]


class LayoutTest(unittest.TestCase):
    def test_long_names_and_big_numbers_fit_in_every_theme(self):
        for theme in snapshots.THEMES:
            for lang in ("en", "es"):
                with self.subTest(theme=theme, lang=lang):
                    card = crowded(theme, lang)
                    ET.fromstring(card)
                    found = measure.Card(card, theme)
                    self.assertEqual((found.outside_the_card(), found.outside_their_box(), found.collisions()),
                                     ([], [], []))

    def test_fixture_cards_fit_in_every_theme(self):
        for theme in snapshots.THEMES:
            with self.subTest(theme=theme):
                run = support.run_generator(fixture_with(dict(ON, theme=theme, lang="es")))
                found = measure.Card(run.svg("coding-habits.svg"), theme)
                self.assertEqual((found.outside_the_card(), found.outside_their_box(), found.collisions()), ([], [], []))


if __name__ == "__main__":
    unittest.main()
