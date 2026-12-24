"""Notable contributions: which repositories the card lists, what it costs and when it is absent."""
import contextlib
import datetime as dt
import io
import json
import tempfile
import unittest
from pathlib import Path

from tests import measure, snapshots, support

ON = {"notable_contributions": True}


def fixture_with(changes=None):
    fixture = support.load_fixture("small")
    fixture["config"].update(ON if changes is None else changes)
    return fixture


def pull(name, stars, private=False):
    return {"repository": {"nameWithOwner": name, "stargazerCount": stars, "isPrivate": private,
                           "owner": {"login": name.split("/")[0]}}}


def answers(fixture, pulls, commits=()):
    """Replaces the contributions elsewhere of the fixture."""
    fixture["graphql_ops"]["ExternalPulls"] = {"search": {
        "issueCount": len(pulls), "pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": list(pulls)}}
    years = fixture["graphql_ops"]["YearCalendars"]["user"]
    for collection in years.values():
        collection["commitContributionsByRepository"] = []
    next(iter(years.values()))["commitContributionsByRepository"] = list(commits)
    return fixture


def fetch(fixture, prepare=None):
    """(external repositories, fake) of one fetch_data()."""
    generator = support.load_generator()
    fake = support.FakeGitHub(fixture)
    if prepare:
        prepare(fake)
    today = dt.date.fromisoformat(fixture["today"])
    support.install(generator, fake, today)
    generator.ctx.today, generator.ctx.login = today, fixture["config"]["login"]
    return generator.fetch_data(fixture["config"])["external"], fake


class DataTest(unittest.TestCase):
    def test_other_peoples_repositories_by_stars(self):
        external, _ = fetch(fixture_with())
        self.assertEqual([(r["name"], r["stars"], r["prs"]) for r in external], [
            ("Open-Atlas/atlas", 48210, 1), ("sample-labs/harbor", 2300, 3),
            ("lantern-works/kettle", 87, 1), ("quiet-org/almanac", 87, 0)])  # tie: more pull requests first

    def test_own_repository_with_many_commits_is_left_out(self):
        own = pull("Fixture-Small-User/tide-notes", 9999)  # the owner is compared without case
        external, _ = fetch(answers(fixture_with(), [own], [own] * 3))
        self.assertEqual(external, [])

    def test_private_and_missing_repositories_are_skipped(self):
        external, _ = fetch(answers(fixture_with(), [None, {}, {"repository": None}, pull("a/secret", 5, True)],
                                    [{"repository": None}]))
        self.assertEqual(external, [])

    def test_equal_numbers_keep_a_stable_order(self):
        repos = [pull("b/zeta", 5), pull("A/Beta", 5), pull("a/alpha", 5)]
        for order in (repos, repos[::-1]):
            external, _ = fetch(answers(fixture_with(), order))
            self.assertEqual([r["name"] for r in external], ["a/alpha", "A/Beta", "b/zeta"])

    def test_every_page_of_the_search_is_read(self):
        def paged(fake):
            answer = fake.graphql

            def graphql(query, variables):
                found = answer(query, variables)
                if query.startswith("query ExternalPulls"):
                    first = variables["after"] is None
                    found["search"].update(issueCount=1500, nodes=[pull("a/first" if first else "a/second", 1)],
                                           pageInfo={"hasNextPage": first, "endCursor": "next" if first else None})
                return found

            fake.graphql = graphql

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            external, fake = fetch(fixture_with(), paged)
        self.assertIn("1500 merged pull requests elsewhere", out.getvalue())  # past the limit of the search
        self.assertEqual([r["name"] for r in external if r["prs"]], ["a/first", "a/second"])
        searches = [v for q, v in fake.queries if q.startswith("query ExternalPulls")]
        self.assertEqual([v["after"] for v in searches], [None, "next"])
        self.assertIn("-user:fixture-small-user", searches[0]["q"])
        self.assertIn("is:public", searches[0]["q"])

    def test_without_the_option_nothing_more_is_asked(self):
        for changes in ({}, {"notable_contributions": False}, {"notable_contributions": None}):
            external, fake = fetch(fixture_with(changes))
            self.assertEqual(external, [])
            self.assertEqual([n for k, n in fake.calls if k == "graphql"], ["fixture-small-user", "YearCalendars"])
            self.assertFalse(any("commitContributionsByRepository" in q for q, _ in fake.queries))

    def test_the_option_adds_one_request(self):
        for option in (True, {}):
            _, fake = fetch(fixture_with({"notable_contributions": option}))
            self.assertEqual([n for k, n in fake.calls if k == "graphql"],
                             ["fixture-small-user", "YearCalendars", "ExternalPulls"])


class CardTest(unittest.TestCase):
    def test_rows_and_labels(self):
        run = snapshots.result("notable")
        card = run.svg("notable-contributions.svg")
        for text in ("Open-Atlas/atlas", "★ 48210", "1 merged PR", "3 merged PRs", "commits"):
            self.assertIn(f">{text}</text>", card)
        self.assertNotIn("0 merged", card)
        self.assertNotIn("tide-notes", card)
        self.assertIn("## Contributions", run.text("README.md"))
        self.assertIn('alt="Open source contributions: Open-Atlas/atlas, sample-labs/harbor, lantern-works/kettle, '
                      '1 more"', run.text("README.md"))

    def test_max_and_exclusions(self):
        card = support.run_generator(fixture_with({"notable_contributions": {
            "max": 2, "exclude": ["open-atlas", "Lantern-Works/Kettle"]}})).svg("notable-contributions.svg")
        self.assertIn(">sample-labs/harbor</text>", card)
        self.assertIn(">quiet-org/almanac</text>", card)
        self.assertNotIn("atlas", card)
        self.assertNotIn("kettle", card)

    def test_names_from_github_are_escaped(self):
        run = support.run_generator(answers(fixture_with(), [pull('a/x<y>&"z', 1)]))
        self.assertIn("a/x&lt;y&gt;&amp;&quot;z", run.svg("notable-contributions.svg"))
        self.assertNotIn("<y>", run.text("README.md"))

    def test_nothing_elsewhere_means_no_card_and_no_heading(self):
        for fixture in (answers(fixture_with(), []),
                        fixture_with({"notable_contributions": {"exclude": [
                            "open-atlas", "sample-labs", "lantern-works", "quiet-org"]}})):
            run = support.run_generator(fixture)
            self.assertNotIn("assets/notable-contributions.svg", run.outputs)
            for name in ("README.md", "preview.html"):
                self.assertNotIn("Contributions</h2>", run.text(name))
                self.assertNotIn("## Contributions", run.text(name))
                self.assertNotIn("notable", run.text(name))

    def test_the_image_of_an_earlier_run_goes(self):
        for after in (answers(fixture_with(), []), fixture_with({})):
            run = self.run_twice(fixture_with(), after)
            self.assertNotIn("assets/notable-contributions.svg", run)

    def test_a_file_of_the_user_stays_and_is_not_shown(self):
        mine = b'<svg xmlns="http://www.w3.org/2000/svg"/>'
        run = support.run_generator(answers(fixture_with(), []), {"assets/notable-contributions.svg": mine})
        self.assertEqual(run.outputs["assets/notable-contributions.svg"], mine)
        self.assertNotIn("notable", run.text("README.md"))

    def run_twice(self, first, second):
        """{file name: bytes} of the assets after two runs on one folder."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data").mkdir()
            for fixture in (first, second):
                (root / "data" / "profile.json").write_text(json.dumps(fixture["config"]), encoding="utf-8")
                support.run_in(root, fixture)
            return {f"assets/{p.name}": p.read_bytes() for p in (root / "assets").glob("*.svg")}

    def test_a_wrong_option_stops_the_run(self):
        for option in ({"max": 0}, {"max": 11}, {"exclude": ["a/b/c"]}, {"limit": 3}, "yes"):
            with self.subTest(option=option):
                with self.assertRaises(SystemExit) as stop:
                    support.run_generator(fixture_with({"notable_contributions": option}))
                self.assertIn("notable_contributions", str(stop.exception))


class LayoutTest(unittest.TestCase):
    def test_long_names_and_big_numbers_fit_in_every_theme(self):
        pulls = [pull("o" * 39 + "/" + "w" * 100, 999999)] * 120 + [pull("Wide-MMMM-Owner-Name-Here/MMMMMMMMMMMMMMM", 7)]
        pulls += [pull(f"a/repo-{i}", i) for i in range(20)]
        for theme in snapshots.THEMES:
            for lang in ("en", "es"):
                changes = {"theme": theme, "lang": lang, "notable_contributions": {"max": 10}}
                card = support.run_generator(answers(fixture_with(changes), pulls)).svg("notable-contributions.svg")
                found = measure.Card(card, theme)
                with self.subTest(theme=theme, lang=lang):
                    self.assertEqual((found.outside_the_card(), found.outside_their_box(), found.collisions()),
                                     ([], [], []))


if __name__ == "__main__":
    unittest.main()
