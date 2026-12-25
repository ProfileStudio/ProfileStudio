"""Gists as selected work: what is read from GitHub, what the card shows, and what stops the run.

Every answer is invented (tests/fixtures/small.json). A gist and a repository can sit in the same list;
the stars of the gists come from one GraphQL query per owner, and a missing count is left out, never zero.
"""
import copy
import io
import json
import unittest
from unittest import mock

from tests import support

OWNER = "fixture-small-user"
GIST_A = "5f2c9a1e0b7d4c3a8e6f1d2b9c0a4e71"  # 3 files, 12 stars
GIST_B = "a1b2c3d4e5f60718293a4b5c6d7e8f90"  # 2 files, one without a language, 0 stars
GIST_SECRET = "0c4e8d2f9a1b7c3d5e6f8a0b1c2d3e4f"


def gist_item(gist_id, **changes):
    item = {"gist": gist_id, "title": "Retry helper", "label": "GIST", "desc": "A small invented gist.",
            "stack": ["Python", "Backoff"], "status": "Public gist", "kind": "proto"}
    item.update(changes)
    return item


def fixture_with(projects, **changes):
    fixture = support.load_fixture("small")
    fixture["config"]["projects"] = projects
    fixture["config"].update(changes)
    return fixture


def alone_with_stars(gist_id, stars):
    """A fixture with one gist whose star count is stars: the answer of GraphQL is by position."""
    fixture = fixture_with([gist_item(gist_id)])
    fixture["graphql_ops"]["GistStars"] = {"user": {"g0": {"stargazerCount": stars}}}
    return fixture


def repo_items():
    return support.load_fixture("small")["config"]["projects"]


MIXED = lambda: [repo_items()[0], gist_item(GIST_A), repo_items()[1], gist_item(GIST_B)]  # noqa: E731


def card_text(out, name):
    return " | ".join(text for text in _texts(out.svg(name)))


def _texts(svg):
    import re
    return [re.sub(r"<[^>]+>", "", m) for m in re.findall(r"<text[^>]*>(.*?)</text>", svg)]


class ReadingTest(unittest.TestCase):
    def test_mixed_repositories_and_gists_share_the_list(self):
        out = support.run_generator(fixture_with(MIXED()))
        readme = out.text("README.md")
        self.assertIn("https://github.com/fixture-small-user/tide-notes", readme)
        self.assertIn(f"https://gist.github.com/{OWNER}/{GIST_A}", readme)
        self.assertIn(f"https://gist.github.com/{OWNER}/{GIST_B}", readme)
        self.assertEqual(sorted(n for n in out.outputs if n.startswith("assets/project-")),
                         [f"assets/project-{i}.svg" for i in range(1, 5)])

    def test_only_gists_ask_for_no_repository(self):
        out = support.run_generator(fixture_with([gist_item(GIST_A)]))
        asked = [key for kind, key in out.fake.calls if kind == "rest"]
        self.assertIn(f"/gists/{GIST_A}", asked)
        # the owned repositories are asked for their languages, as always; a featured repository is asked for its own page
        self.assertFalse([path for path in asked if path.startswith("/repos/fixture-small-user/")
                          and not path.endswith("/languages")])
        self.assertIn("project-1.svg", " ".join(out.outputs))

    def test_without_gists_nothing_new_is_requested(self):
        out = support.run_generator(support.load_fixture("small"))
        asked = [key for kind, key in out.fake.calls if kind == "rest"]
        self.assertFalse([path for path in asked if path.startswith("/gists/")])
        self.assertFalse([query for query, _ in out.fake.queries if "GistStars" in query])

    def test_a_gist_changes_no_other_card(self):
        base = support.run_generator(support.load_fixture("small"))
        mixed = support.run_generator(fixture_with(MIXED()))
        for name in base.svgs():
            if not name.startswith("project-"):
                self.assertEqual(base.svg(name), mixed.svg(name), name)

    def test_one_file_and_several_in_both_languages(self):
        fixture = fixture_with([gist_item(GIST_A)])
        fixture["rest"][f"/gists/{GIST_A}"]["files"] = {
            "retry.py": {"filename": "retry.py", "language": "Python", "size": 1480}}
        self.assertIn("1 file ·", card_text(support.run_generator(fixture), "project-1.svg"))
        spanish = fixture_with([gist_item(GIST_A)], lang="es")
        spanish["rest"][f"/gists/{GIST_A}"]["files"] = fixture["rest"][f"/gists/{GIST_A}"]["files"]
        self.assertIn("1 archivo ·", card_text(support.run_generator(spanish), "project-1.svg"))
        self.assertIn("3 archivos ·", card_text(support.run_generator(fixture_with([gist_item(GIST_A)], lang="es")),
                                                "project-1.svg"))

    def test_files_stars_and_date_replace_commits(self):
        text = card_text(support.run_generator(fixture_with([gist_item(GIST_A)])), "project-1.svg")
        self.assertIn("3 files · 12 stars · Feb 10", text)
        self.assertNotIn("commits", text)

    def test_zero_stars_is_a_real_zero(self):
        text = card_text(support.run_generator(alone_with_stars(GIST_B, 0)), "project-1.svg")
        self.assertIn("0 stars", text)

    def test_file_without_a_language_is_only_left_out_of_the_bar(self):
        out = support.run_generator(alone_with_stars(GIST_B, 0))
        self.assertIn("2 files · 0 stars", card_text(out, "project-1.svg"))

    def test_long_name_and_html_in_a_file_name_are_cut_and_escaped(self):
        fixture = fixture_with([gist_item(GIST_B)])
        svg = support.run_generator(fixture).svg("project-1.svg")
        self.assertNotIn("<i>cheat", svg)
        self.assertIn("&lt;i&gt;cheat sheet&lt;/i&gt; &amp; &quot;quick&quot;", svg)
        line = [t for t in _texts(svg) if t.startswith("gist: ")][0]
        self.assertTrue(line.endswith("…"), line)

    def test_repository_line_still_shows_the_repository(self):
        out = support.run_generator(fixture_with(MIXED()))
        self.assertIn("fixture-small-user/tide-notes", card_text(out, "project-1.svg"))
        self.assertIn("gist: retry.py", card_text(out, "project-2.svg"))


class StarsTest(unittest.TestCase):
    def test_stars_missing_from_graphql_are_left_out_with_a_note(self):
        fixture = fixture_with([gist_item(GIST_A)])
        fixture["graphql_ops"]["GistStars"] = {"user": None}
        out = support.run_generator(fixture)
        text = card_text(out, "project-1.svg")
        self.assertIn("3 files · Feb 10", text)
        self.assertNotIn("star", text)

    def test_graphql_refusal_leaves_stars_out_and_the_run_goes_on(self):
        original = support.FakeGitHub.graphql

        def refuse(self, query, variables):
            if "GistStars" in query:
                raise SystemExit("GraphQL error: [{'message': 'Something went wrong'}]")
            return original(self, query, variables)

        console = io.StringIO()
        with mock.patch.object(support.FakeGitHub, "graphql", refuse):
            out = support.run_generator(fixture_with([gist_item(GIST_A)]), out=console)
        self.assertIn("note: stars of the gists left out", console.getvalue())
        self.assertIn("3 files · Feb 10", card_text(out, "project-1.svg"))
        self.assertNotIn("stars", card_text(out, "project-1.svg"))

    def test_one_query_for_all_gists_of_an_owner(self):
        out = support.run_generator(fixture_with([gist_item(GIST_A), gist_item(GIST_B)]))
        stars = [q for q, _ in out.fake.queries if "GistStars" in q]
        self.assertEqual(len(stars), 1)
        self.assertEqual(stars[0].count("stargazerCount"), 2)


class RefusalTest(unittest.TestCase):
    def test_secret_gist_stops_the_run(self):
        with self.assertRaises(SystemExit) as caught:
            support.run_generator(fixture_with([gist_item(GIST_SECRET)]))
        self.assertIn("secret", str(caught.exception.code))
        self.assertIn("Only public gists", str(caught.exception.code))

    def test_missing_gist_stops_the_run_with_a_clear_message(self):
        original = support.FakeGitHub.rest

        def missing(self, path):
            if path.startswith("/gists/"):
                raise SystemExit(f"Error 404 on https://api.github.com{path}: {{\"message\": \"Not Found\"}}")
            return original(self, path)

        with mock.patch.object(support.FakeGitHub, "rest", missing):
            with self.assertRaises(SystemExit) as caught:
                support.run_generator(fixture_with([gist_item(GIST_A)]))
        self.assertIn("does not exist", str(caught.exception.code))


class ConfigTest(unittest.TestCase):
    def assert_exits(self, projects, *fragments):
        with self.assertRaises(SystemExit) as caught:
            support.run_generator(fixture_with(projects))
        message = str(caught.exception.code)
        for fragment in fragments:
            self.assertIn(fragment, message)

    def test_repo_and_gist_together(self):
        item = dict(repo_items()[1], gist=GIST_A)
        self.assert_exits([repo_items()[0], item], "projects[1]: use either repo or gist, not both.")

    def test_neither_repo_nor_gist(self):
        item = copy.deepcopy(repo_items()[1])
        del item["repo"]
        self.assert_exits([repo_items()[0], item], "projects[1]: give a repo (owner/name) or a gist id.")

    def test_gist_id_that_is_not_hexadecimal(self):
        self.assert_exits([repo_items()[0], gist_item("not-a-gist")], "projects[1].gist")

    def test_other_errors_of_the_same_item_are_still_reported(self):
        item = dict(repo_items()[1], gist=GIST_A)
        del item["title"]
        self.assert_exits([repo_items()[0], item], "projects[1]: use either repo or gist, not both.",
                          "projects[1].title: missing, it is required.")

    def test_a_repo_with_a_bad_format_keeps_its_message(self):
        self.assert_exits([repo_items()[0], dict(repo_items()[1], repo="atlas")], "projects[1].repo")


if __name__ == "__main__":
    unittest.main()
