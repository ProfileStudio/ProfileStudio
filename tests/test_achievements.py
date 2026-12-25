"""Achievements: thresholds, what each number counts and costs, missing data, and when there is no card."""
import contextlib
import datetime as dt
import io
import json
import re
import tempfile
import unittest
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path

from tests import measure, snapshots, support

LOGIN = "fixture-small-user"
FILE = "achievements.svg"
ORGS = f"/users/{LOGIN}/orgs?per_page=100"
REPOS = f"/users/{LOGIN}/repos?type=owner&per_page=100&page=1"
ON = {"achievements": True}
FIXTURE_COUNTS = {"stars": 5, "followers": 3, "years": 5, "languages": 5, "merged_prs": 7, "reviews": 40,
                  "contributed_to": 2, "organizations": 2}
THRESHOLDS = {  # a second copy: a change of the thresholds must be on purpose
    "stars": (10, 50, 250, 1000, 5000), "followers": (10, 50, 250, 1000, 5000), "years": (1, 3, 5, 10, 15),
    "languages": (3, 6, 10, 15, 25), "merged_prs": (5, 25, 100, 400, 1000), "reviews": (5, 25, 100, 400, 1000),
    "contributed_to": (1, 5, 15, 40, 100), "organizations": (1, 2, 3, 5, 10),
}


def fixture_with(changes=None):
    fixture = support.load_fixture("small")
    fixture["config"].update(ON if changes is None else changes)
    return fixture


def fetch(fixture, prepare=None):
    """(achievements, fake, what was printed) of one fetch_data()."""
    generator = support.load_generator()
    fake = support.FakeGitHub(fixture)
    if prepare:
        prepare(fake)
    today = dt.date.fromisoformat(fixture["today"])
    support.install(generator, fake, today)
    generator.ctx.today, generator.ctx.login = today, LOGIN
    generator.ctx.zone = generator.parse_zone(fixture["config"].get("timezone", "UTC"))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        data = generator.fetch_data(fixture["config"])
    return data["achievements"], fake, out.getvalue()


def refuse(kind, start, error):
    """prepare() for fetch(): the requests that start like that fail as a real one would."""
    def prepare(fake):
        answer = getattr(fake, kind)

        def failing(what, *args):
            if what.startswith(start):
                raise error
            return answer(what, *args)

        setattr(fake, kind, failing)
    return prepare


def draw(reached, theme="terminal", lang="en", option=True):
    generator = support.load_generator()
    generator.ctx.theme, generator.ctx.text, generator.ctx.login = theme, generator.STRINGS[lang], LOGIN
    generator.ctx.accent = generator.DEFAULT_ACCENT.get(theme, "cyan")
    return generator.build_achievements({"achievements": option}, reached)[FILE]


def requests(fake):
    return [c for c in fake.calls if c[0] == "graphql" or c == ("rest", ORGS)]


class ThresholdTest(unittest.TestCase):
    def test_below_at_and_above_every_threshold(self):
        generator = support.load_generator()
        self.assertEqual(generator.ACHIEVEMENTS, THRESHOLDS)
        for key, thresholds in THRESHOLDS.items():
            for level, threshold in enumerate(thresholds, 1):
                with self.subTest(achievement=key, level=level):
                    found = [generator.achievement_level(key, n) for n in (threshold - 1, threshold, threshold + 1)]
                    after = level + (level < 5 and thresholds[level] == threshold + 1)
                    self.assertEqual(found, [level - 1, level, after])

    def test_the_reference_has_the_same_table(self):
        text = (support.GENERATOR.parents[1] / "reference" / "configuration.md").read_text(encoding="utf-8")
        section = text.split("\n## Achievements\n")[1].split("\n## ")[0]
        rows = re.findall(r"^\| [^|]+ \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|", section, re.M)
        self.assertEqual([tuple(map(int, row)) for row in rows], list(THRESHOLDS.values()))


class DataTest(unittest.TestCase):
    def test_what_each_number_counts(self):
        reached, _, printed = fetch(fixture_with())
        self.assertEqual(reached, FIXTURE_COUNTS)
        self.assertEqual(printed, "")

    def test_private_repositories_do_not_count(self):
        fixture = fixture_with()
        fixture["rest"][REPOS][0]["private"] = True  # tide-notes: 4 stars, Python, HTML and CSS
        reached, _, _ = fetch(fixture)
        self.assertEqual((reached["stars"], reached["languages"]), (1, 2))

    def test_ignored_languages_do_not_count(self):
        reached, _, _ = fetch(fixture_with(dict(ON, languages_ignore=["HTML", "CSS"])))
        self.assertEqual(reached["languages"], 3)

    def test_years_are_complete_ones_in_the_time_zone_of_the_user(self):
        # created on 15 March 2020 at 01:30 UTC; today is 14 March 2026
        for zone, years in (("UTC", 5), ("-03:00", 6)):
            self.assertEqual(fetch(fixture_with(dict(ON, timezone=zone)))[0]["years"], years)

    def test_an_account_of_29_february_and_a_new_one(self):
        generator = support.load_generator()
        generator.ctx.zone = dt.timezone.utc
        for created, today, years in (("2024-02-29T12:00:00Z", (2025, 2, 28), 0), ("2024-02-29T12:00:00Z", (2025, 3, 1), 1),
                                      ("2026-03-14T08:00:00Z", (2026, 3, 14), 0)):
            generator.ctx.today = dt.date(*today)
            self.assertEqual(generator.full_years(created), years)

    def test_the_other_card_does_not_change_the_repositories_of_others(self):
        reached, _, _ = fetch(fixture_with(dict(ON, notable_contributions=True)))
        self.assertEqual(reached, FIXTURE_COUNTS)


class RequestTest(unittest.TestCase):
    def test_without_the_option_nothing_more_is_asked(self):
        for changes in ({}, {"achievements": False}, {"achievements": None}):
            reached, fake, _ = fetch(fixture_with(changes))
            self.assertEqual(reached, {})
            self.assertEqual(requests(fake), [("graphql", LOGIN), ("graphql", "YearCalendars")])
            text = " ".join(q for q, _ in fake.queries)
            self.assertNotIn("createdAt", text)
            self.assertNotIn("commitContributionsByRepository", text)

    def test_the_option_adds_two_requests(self):
        for option in (True, {}, {"locked": True}):
            _, without, _ = fetch(fixture_with({}))
            _, fake, _ = fetch(fixture_with({"achievements": option}))
            self.assertEqual(sorted(fake.calls), sorted(without.calls + [("graphql", "PublicActivity"), ("rest", ORGS)]))

    def test_the_query_of_the_level_is_shared(self):
        _, without, _ = fetch(fixture_with({"level": True}))
        reached, fake, _ = fetch(fixture_with(dict(ON, level=True)))
        self.assertEqual(reached, FIXTURE_COUNTS)
        self.assertEqual(sorted(fake.calls), sorted(without.calls + [("rest", ORGS)]))

    def test_the_other_card_is_not_paid_for(self):
        _, fake, _ = fetch(fixture_with())
        self.assertNotIn(("graphql", "ExternalPulls"), fake.calls)


class MissingDataTest(unittest.TestCase):
    ERRORS = (SystemExit("Error 403 on https://api.github.com/..."), urllib.error.URLError("timed out"), TimeoutError())

    def test_organizations_that_cannot_be_read_are_left_out(self):
        for error in self.ERRORS:
            with self.subTest(error=error):
                reached, _, printed = fetch(fixture_with(), refuse("rest", ORGS, error))
                self.assertEqual(reached, {k: n for k, n in FIXTURE_COUNTS.items() if k != "organizations"})
                self.assertIn("left out of the achievements", printed)

    def test_searches_that_fail_leave_out_only_their_achievements(self):
        for error in self.ERRORS:
            with self.subTest(error=error):
                reached, _, _ = fetch(fixture_with(), refuse("graphql", "query PublicActivity", error))
                self.assertEqual(set(FIXTURE_COUNTS) - set(reached), {"merged_prs", "reviews"})

    def test_a_query_the_level_needs_still_stops_the_run(self):
        with self.assertRaises(SystemExit):
            fetch(fixture_with(dict(ON, level=True)), refuse("graphql", "query PublicActivity", SystemExit("no")))

    def test_an_account_without_a_date(self):
        fixture = fixture_with()
        del fixture["graphql"]["user"]["createdAt"]
        self.assertNotIn("years", fetch(fixture)[0])

    def test_a_missing_number_is_not_shown_as_a_locked_zero(self):
        card = draw({"stars": 12, "followers": 0}, option={"locked": True})
        self.assertIn(">Followers</text>", card)
        self.assertNotIn(">Organizations</text>", card)


class CardTest(unittest.TestCase):
    def test_only_what_is_earned_with_level_and_progress(self):
        run = snapshots.result("achievements")
        card = run.svg(FILE)
        for text in ("PR reviews", "Level II", "Next: 100", "Years on GitHub", "Level III", "Next: 10"):
            self.assertIn(f">{text}</text>", card)
        for text in ("Stars", "Followers", "Locked"):  # 5 stars and 3 followers
            self.assertNotIn(f">{text}</text>", card)
        self.assertIn("## Achievements", run.text("README.md"))
        self.assertIn('alt="Achievements: Years on GitHub III, PR reviews II, Organizations II, Languages I, '
                      'Merged PRs I, Repos of others I"', run.text("README.md"))

    def test_three_stars_are_no_achievement(self):
        self.assertNotIn("Stars", draw({"stars": 3, "years": 1}))

    def test_locked_ones_go_last_when_asked(self):
        card = snapshots.result("achievements-locked-es-classic").svg(FILE)
        for text in ("Estrellas", "Seguidores", "Bloqueado", "Se obtiene con 10"):
            self.assertIn(f">{text}</text>", card)
        self.assertGreater(card.index(">Estrellas</text>"), card.index(">Lenguajes</text>"))
        self.assertIn(". Bloqueado: Estrellas, Seguidores</title>", card)

    def test_everything_at_the_top(self):
        for extra in (0, 10 ** 7):
            card = draw({key: levels[-1] + extra for key, levels in THRESHOLDS.items()})
            self.assertEqual((card.count(">Level V</text>"), card.count(">Top level</text>")), (8, 8))
            self.assertNotIn("Next:", card)

    def test_a_bar_is_full_only_at_the_top_level(self):
        def lit(theme, n):
            card = draw({"stars": n}, theme)
            if theme == "macos":
                return float(re.findall(r'width="([\d.]+)" height="8" rx="4.0" class="ac"', card)[0])
            return len(re.findall(r'<rect [^>]*height="8" rx="\d" class="ac"', card))

        for theme in ("terminal", "classic", "crt", "macos"):
            with self.subTest(theme=theme):
                self.assertLess(lit(theme, 4999), lit(theme, 5000))

    def test_the_marks_say_the_level_without_color(self):
        for level, n in enumerate(THRESHOLDS["stars"], 1):
            card = draw({"stars": n})
            solid = len(re.findall(r'<path d="M\d+ 39h4v4h-4z" class="ac"/>', card))
            hollow = len(re.findall(r'<path d="M\d+ 39h4v4h-4zM\d+ 40v2h2v-2z" class="t2"/>', card))
            self.assertEqual((solid, hollow), (level, 5 - level))

    def test_a_new_user_has_no_card_and_no_heading(self):
        fixture = self.new_user()
        for option in (True, {"locked": True}):
            fixture["config"]["achievements"] = option
            run = support.run_generator(fixture)
            self.assertNotIn(f"assets/{FILE}", run.outputs)
            self.assertIn("no threshold has been reached yet", run.stdout)
            for name in ("README.md", "preview.html"):
                self.assertNotIn("chievements", run.text(name))

    @staticmethod
    def new_user():
        fixture = fixture_with()
        fixture["graphql"]["user"]["createdAt"] = "2026-03-01T00:00:00Z"
        fixture["config"]["languages_ignore"] = ["HTML", "CSS", "Shell"]
        fixture["rest"][ORGS] = []
        fixture["graphql_ops"]["PublicActivity"] = {"merged": {"issueCount": 0}, "reviews": {"issueCount": 0}}
        for year in fixture["graphql_ops"]["YearCalendars"]["user"].values():
            year["commitContributionsByRepository"] = []
        return fixture

    def test_the_image_of_an_earlier_run_goes(self):
        for after in (self.new_user(), fixture_with({})):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "data").mkdir()
                for fixture, there in ((fixture_with(), True), (after, False)):
                    (root / "data" / "profile.json").write_bytes(json.dumps(fixture["config"]).encode("utf-8"))
                    support.run_in(root, fixture)
                    self.assertEqual((root / "assets" / FILE).exists(), there)

    def test_a_file_of_the_user_stays_and_is_not_shown(self):
        mine = b'<svg xmlns="http://www.w3.org/2000/svg"/>'
        for fixture in (self.new_user(), fixture_with({})):
            run = support.run_generator(fixture, {f"assets/{FILE}": mine})
            self.assertEqual(run.outputs[f"assets/{FILE}"], mine)
            self.assertNotIn(FILE, run.text("README.md"))

    def test_a_wrong_option_stops_the_run(self):
        for option in ("yes", {"locked": "yes"}, {"lock": True}, 1):
            with self.subTest(option=option):
                with self.assertRaises(SystemExit) as stop:
                    support.run_generator(fixture_with({"achievements": option}))
                self.assertIn("achievements", str(stop.exception))


class LookTest(unittest.TestCase):
    MIXED = dict({key: 9_999_999 for key in THRESHOLDS}, stars=999, followers=9, organizations=0, languages=14)

    def test_texts_fit_in_every_theme_and_language(self):
        for theme in snapshots.THEMES:
            for lang in ("en", "es"):
                with self.subTest(theme=theme, lang=lang):
                    card = draw(self.MIXED, theme, lang, {"locked": True})
                    ET.fromstring(card)
                    found = measure.Card(card, theme)
                    self.assertEqual((found.outside_the_card(), found.outside_their_box(), found.collisions()),
                                     ([], [], []))

    def test_symbols_are_all_different_and_complete(self):
        generator = support.load_generator()
        for symbols in (generator.SYMBOLS, generator.PIXEL_SYMBOLS):
            self.assertEqual(list(symbols), list(THRESHOLDS))
            self.assertEqual(len(set(symbols.values())), len(THRESHOLDS))
        for rows in generator.PIXEL_SYMBOLS.values():
            self.assertEqual((len(rows), {len(row) for row in rows}), (11, {11}))

    def test_badges_use_only_colors_of_the_theme(self):
        generator = support.load_generator()
        for theme in snapshots.THEMES:
            generator.ctx.theme = theme
            for key in THRESHOLDS:
                for level in (0, 3):
                    badge = generator.achievement_badge(key, level, 0, 0)
                    self.assertNotRegex(badge, r'(?:fill|stroke|style)="|#[0-9a-f]{3}')
                    self.assertNotRegex(badge, r"<(?!/?(?:g|path|rect)\b)")

    def test_a_custom_accent_reaches_the_badges(self):
        card = support.run_generator(fixture_with(dict(ON, accent="#ff6600"))).svg(FILE)
        self.assertIn(".ac{fill:#ff6600}", card)

    def test_the_accent_and_the_symbols_stand_out_on_their_tile(self):
        generator = support.load_generator()
        for theme in snapshots.ADAPTIVE_THEMES:
            generator.ctx.theme, generator.ctx.accent = theme, generator.DEFAULT_ACCENT[theme]
            panel = generator.fills(".tile")
            for cls in (".ac", ".t1", ".t2"):
                for mode, color in generator.fills(cls).items():
                    with self.subTest(theme=theme, cls=cls, mode=mode):
                        self.assertGreaterEqual(generator.contrast(color, panel[mode]), 3)


if __name__ == "__main__":
    unittest.main()
