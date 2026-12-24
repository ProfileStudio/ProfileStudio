"""The optional tile metrics and the level: what each one counts, what it costs and how it is drawn."""
import datetime as dt
import unittest

from tests import measure, snapshots, support

ACTIVITY = ["reviews", "issues", "discussions_answered", "merged_pr_ratio"]
HISTORY = ["contributed_to", "contributions_all_time", "merged_pr_ratio", "reviews"]
DEFAULT_QUERY = """query($login:String!){user(login:$login){followers{totalCount}
            contributionsCollection{totalPullRequestContributions contributionYears
              contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(changes=None, fixture=None):
    """(metrics, fake) of one fetch_data() on the small fixture."""
    fixture = fixture or support.load_fixture("small")
    fixture["config"].update(changes or {})
    generator = support.load_generator()
    fake = support.FakeGitHub(fixture)
    today = dt.date.fromisoformat(fixture["today"])
    support.install(generator, fake, today)
    generator.ctx.today, generator.ctx.login = today, fixture["config"]["login"]
    return generator.fetch_data(fixture["config"])["metrics"], fake


def graphql_requests(fake):
    return [name for kind, name in fake.calls if kind == "graphql"]


class MetricTest(unittest.TestCase):
    def test_each_metric(self):
        metrics, fake = fetch({"tiles": ACTIVITY})
        self.assertEqual((metrics["reviews"], metrics["issues"]), (23, 9))
        self.assertEqual(metrics["discussions_answered"], 2)
        self.assertEqual(metrics["merged_pr_ratio"], 87)  # 7 of 8, rounded down
        metrics, fake = fetch({"tiles": ["contributed_to", "contributions_all_time"]})
        # kettle, lantern and compass: own repositories and the private one are left out
        self.assertEqual(metrics["contributed_to"], 3)
        self.assertEqual(metrics["contributions_all_time"], 703)

    def test_searches_are_limited_to_public_items(self):
        _, fake = fetch({"level": True})
        searches = next(v for q, v in fake.queries if q.startswith("query PublicActivity"))
        self.assertEqual(len(searches), 5)
        for query in searches.values():
            self.assertIn("is:public", query)

    def test_merged_ratio_without_pull_requests(self):
        fixture = support.load_fixture("small")
        fixture["graphql_ops"]["PublicActivity"].update(merged={"issueCount": 0}, unmerged={"issueCount": 0})
        self.assertIsNone(fetch({"tiles": ["merged_pr_ratio"]}, fixture)[0]["merged_pr_ratio"])

    def test_merged_ratio_never_rounds_up_to_100(self):
        fixture = support.load_fixture("small")
        fixture["graphql_ops"]["PublicActivity"].update(merged={"issueCount": 999}, unmerged={"issueCount": 1})
        self.assertEqual(fetch({"tiles": ["merged_pr_ratio"]}, fixture)[0]["merged_pr_ratio"], 99)

    def test_new_account(self):
        fixture = support.load_fixture("small")
        contrib = fixture["graphql"]["user"]["contributionsCollection"]
        contrib["contributionYears"] = []
        metrics, fake = fetch({"tiles": ["contributions_all_time"]}, fixture)
        self.assertEqual(metrics["contributions_all_time"], 0)
        self.assertNotIn("YearCalendars", graphql_requests(fake))

    def test_years_are_grouped_and_end_today(self):
        fixture = support.load_fixture("small")
        years = list(range(2026, 2014, -1))  # twelve
        fixture["graphql"]["user"]["contributionsCollection"]["contributionYears"] = years
        calendar = {"contributionCalendar": {"totalContributions": 1, "weeks": []}}
        fixture["graphql_ops"]["YearCalendars"] = {"user": {f"y{y}": calendar for y in years}}
        metrics, fake = fetch({"tiles": ["contributions_all_time"]}, fixture)
        queries = [q for q, _ in fake.queries if q.startswith("query YearCalendars")]
        self.assertEqual(len(queries), 3)
        self.assertEqual(metrics["contributions_all_time"], 12)
        self.assertIn('to:"2026-03-14T23:59:59Z"', queries[-1])
        self.assertIn('from:"2015-01-01T00:00:00Z",to:"2015-12-31T23:59:59Z"', queries[0])


class CostTest(unittest.TestCase):
    def test_a_default_profile_asks_what_it_always_did(self):
        for changes in (None, {"tiles": ["stars", "followers", "prs", "repos"], "level": False}):
            metrics, fake = fetch(changes)
            self.assertEqual(graphql_requests(fake), ["fixture-small-user", "YearCalendars"])
            self.assertEqual(fake.queries[0][0], DEFAULT_QUERY)
            self.assertNotIn("level", metrics)

    def test_extra_requests_by_option(self):
        for changes, extra in (
            ({"tiles": ["reviews", "issues", "contributed_to"]}, []),
            ({"tiles": ["merged_pr_ratio", "discussions_answered"]}, ["PublicActivity"]),
            ({"level": True}, ["PublicActivity"]),
            ({"tiles": ["contributions_all_time"]}, []),
        ):
            with self.subTest(changes=changes):
                # YearCalendars is what every profile asks for its streaks; no option adds a second one
                self.assertEqual(graphql_requests(fetch(changes)[1])[1:], ["YearCalendars"] + extra)


class LevelTest(unittest.TestCase):
    def level(self, merged_prs=0, reviews=0, issues=0, answers=0, stars=0, repos=0):
        return support.load_generator().level_of(dict(merged_prs=merged_prs, reviews=reviews, issues=issues,
                                                      answers=answers, stars=stars, repos=repos))

    def test_reference_points_of_the_design(self):
        self.assertEqual(self.level(), 1)
        self.assertEqual(self.level(3, 0, 2, 0, 2, 5), 2)
        self.assertEqual(self.level(60, 40, 20, 2, 50, 25), 6)
        self.assertEqual(self.level(900, 1200, 300, 20, 1500, 80), 10)
        self.assertEqual(self.level(*[10 ** 6] * 6), 10)

    def test_private_repositories_do_not_count(self):
        fixture = support.load_fixture("small")
        page = fixture["rest"]["/users/fixture-small-user/repos?type=owner&per_page=100&page=1"]
        before = fetch({"level": True}, fixture)[0]["level"]
        page.append({"full_name": "fixture-small-user/secret", "fork": False, "private": True,
                     "stargazers_count": 100000})
        fixture["rest"]["/repos/fixture-small-user/secret/languages"] = {}
        self.assertEqual(fetch({"level": True}, fixture)[0]["level"], before)

    def test_it_is_off_by_default(self):
        svg = snapshots.result("theme-terminal").svg("profile-signal.svg")
        self.assertNotIn("Level", svg)


class DrawingTest(unittest.TestCase):
    """The new tiles and the level, in every theme and language."""

    def card(self, theme, lang, tiles, fixture=None):
        fixture = fixture or support.load_fixture("small")
        fixture["config"].update(theme=theme, lang=lang, tiles=tiles, level=True)
        return support.run_generator(fixture).svg("profile-signal.svg")

    def huge(self):
        fixture = support.load_fixture("small")
        contrib = fixture["graphql"]["user"]["contributionsCollection"]
        contrib["totalPullRequestReviewContributions"] = 999999
        contrib["totalIssueContributions"] = 1234567
        calendar = {"contributionCalendar": {"totalContributions": 499999, "weeks": []}}
        fixture["graphql_ops"]["YearCalendars"] = {"user": {"y2025": calendar, "y2026": calendar}}
        fixture["graphql_ops"]["PublicActivity"].update(
            merged={"issueCount": 5000}, unmerged={"issueCount": 0}, answers={"discussionCount": 999999})
        return fixture

    def test_nothing_leaves_its_tile(self):
        for theme in snapshots.THEMES:
            for lang in ("en", "es"):
                for tiles in (ACTIVITY, HISTORY):
                    for fixture in (None, self.huge()):
                        with self.subTest(theme=theme, lang=lang, tiles=tiles, huge=bool(fixture)):
                            card = measure.Card(self.card(theme, lang, tiles, fixture), theme)
                            self.assertEqual(card.outside_the_card(), [])
                            self.assertEqual(card.outside_their_box(), [])
                            self.assertEqual(card.collisions(), [])

    def test_percentage_large_numbers_and_level(self):
        svg = self.card("terminal", "en", ACTIVITY)
        self.assertIn(">87%<", svg)
        self.assertIn("Level 4 of 10", svg)
        svg = self.card("terminal", "en", ["issues", "contributions_all_time"], self.huge())
        self.assertIn(">1.2M<", svg)
        self.assertIn(">999998<", svg)

    def test_no_pull_requests_shows_a_dash_and_no_bar(self):
        fixture = support.load_fixture("small")
        fixture["graphql_ops"]["PublicActivity"].update(merged={"issueCount": 0}, unmerged={"issueCount": 0})
        one = self.card("macos", "en", ["merged_pr_ratio"], fixture)
        self.assertIn(">—<", one)
        self.assertNotIn('class="track"', one)


if __name__ == "__main__":
    unittest.main()
