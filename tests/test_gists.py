"""Gists as selected work: what is read from GitHub, what the card shows, and what stops the run.

Every answer is invented (tests/fixtures/small.json). The profile's own gists come from one GraphQL query
(GistsOfLogin); the others from REST, with their stars from GraphQL, one query per owner. A missing count is
left out, never zero. A secret gist, or one GitHub cannot deliver, stops the run with a clear message.
"""
import copy
import io
import re
import unittest
from unittest import mock

from tests import support

OWNER = "fixture-small-user"
GIST_A = "5f2c9a1e0b7d4c3a8e6f1d2b9c0a4e71"  # owned by the profile: 3 files, 12 stars
GIST_B = "a1b2c3d4e5f60718293a4b5c6d7e8f90"  # owned by the profile: 2 files, one without a language, 0 stars
GIST_SECRET = "0c4e8d2f9a1b7c3d5e6f8a0b1c2d3e4f"  # only over REST: secret
GIST_MISSING = "0123456789abcdef0123456789abcdef"  # nowhere: does not exist
THEMES = ("terminal", "editor", "win11", "macos", "ide", "vim", "notebook", "browser", "sql", "git",
          "classic", "handheld", "crt")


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


def repo_items():
    return support.load_fixture("small")["config"]["projects"]


def mixed():
    return [repo_items()[0], gist_item(GIST_A), repo_items()[1], gist_item(GIST_B)]


def own_node(fixture, gist_id):
    """The answer of the profile's GraphQL query for one of its gists; editing it changes that gist's card."""
    return fixture["graphql_ops"]["GistsOfLogin"]["user"][f"g{gist_id}"]


def not_owned(fixture):
    """The profile's gists answered as null, as for gists of another owner: they are asked over REST."""
    fixture["graphql_ops"]["GistsOfLogin"]["user"] = {}
    return fixture


def card_text(out, name):
    return " | ".join(_texts(out.svg(name)))


def _texts(svg):
    return [re.sub(r"<[^>]+>", "", m) for m in re.findall(r"<text[^>]*>(.*?)</text>", svg)]


def asked_rest(out):
    return [key for kind, key in out.fake.calls if kind == "rest"]


def queries_named(out, name):
    return [q for q, _ in out.fake.queries if re.match(rf"\s*query\s+{name}\b", q)]


def rest_failing(status):
    """Every gist request of the run fails with status, as GitHub does for some very popular gists."""
    original = support.FakeGitHub.rest

    def failing(self, path):
        if path.startswith("/gists/"):
            raise SystemExit(f"Error {status} on https://api.github.com{path}: {{\"message\": \"Server Error\"}}")
        return original(self, path)

    return mock.patch.object(support.FakeGitHub, "rest", failing)


def graphql_refusing(marker, message="GraphQL error: [{'message': 'Something went wrong'}]"):
    """GraphQL queries that contain marker fail; the others are answered as usual."""
    original = support.FakeGitHub.graphql

    def refuse(self, query, variables, partial=False):
        if marker in query:
            raise SystemExit(message)
        return original(self, query, variables, partial)

    return mock.patch.object(support.FakeGitHub, "graphql", refuse)


class ReadingTest(unittest.TestCase):
    def test_mixed_repositories_and_gists_share_the_list(self):
        out = support.run_generator(fixture_with(mixed()))
        readme = out.text("README.md")
        self.assertIn("https://github.com/fixture-small-user/tide-notes", readme)
        self.assertIn(f"https://gist.github.com/{OWNER}/{GIST_A}", readme)
        self.assertIn(f"https://gist.github.com/{OWNER}/{GIST_B}", readme)
        self.assertEqual(sorted(n for n in out.outputs if n.startswith("assets/project-")),
                         [f"assets/project-{i}.svg" for i in range(1, 5)])

    def test_own_gist_takes_one_request_and_no_rest(self):
        out = support.run_generator(fixture_with([gist_item(GIST_A)]))
        self.assertEqual(len(queries_named(out, "GistsOfLogin")), 1)
        self.assertFalse([path for path in asked_rest(out) if path.startswith("/gists/")])
        self.assertEqual(queries_named(out, "GistStars"), [])
        self.assertIn("3 files · 12 stars · Feb 10", card_text(out, "project-1.svg"))

    def test_gist_of_another_owner_is_asked_over_rest_with_stars_from_graphql(self):
        out = support.run_generator(not_owned(fixture_with([gist_item(GIST_A)])))
        self.assertIn(f"/gists/{GIST_A}", asked_rest(out))
        self.assertEqual(len(queries_named(out, "GistStars")), 1)
        self.assertIn("3 files · 12 stars · Feb 10", card_text(out, "project-1.svg"))

    def test_only_gists_ask_for_no_repository(self):
        out = support.run_generator(fixture_with([gist_item(GIST_A)]))
        # the owned repositories are asked for their languages, as always; a featured repository is asked for its page
        self.assertFalse([path for path in asked_rest(out)
                          if path.startswith("/repos/fixture-small-user/") and not path.endswith("/languages")])

    def test_without_gists_nothing_new_is_requested(self):
        out = support.run_generator(support.load_fixture("small"))
        self.assertFalse([path for path in asked_rest(out) if path.startswith("/gists/")])
        self.assertEqual(queries_named(out, "GistsOfLogin"), [])
        self.assertEqual(queries_named(out, "GistStars"), [])

    def test_a_gist_changes_no_other_card(self):
        base = support.run_generator(support.load_fixture("small"))
        with_gists = support.run_generator(fixture_with(mixed()))
        for name in base.svgs():
            if not name.startswith("project-"):
                self.assertEqual(base.svg(name), with_gists.svg(name), name)

    def test_one_file_and_several_in_both_languages(self):
        fixture = fixture_with([gist_item(GIST_A)])
        own_node(fixture, GIST_A)["files"] = own_node(fixture, GIST_A)["files"][:1]
        self.assertIn("1 file ·", card_text(support.run_generator(fixture), "project-1.svg"))
        spanish = fixture_with([gist_item(GIST_A)], lang="es")
        own_node(spanish, GIST_A)["files"] = own_node(spanish, GIST_A)["files"][:1]
        self.assertIn("1 archivo ·", card_text(support.run_generator(spanish), "project-1.svg"))
        self.assertIn("3 archivos ·", card_text(support.run_generator(fixture_with([gist_item(GIST_A)], lang="es")),
                                                "project-1.svg"))

    def test_more_than_ten_files_are_all_counted(self):
        fixture = fixture_with([gist_item(GIST_A)])
        extra = [{"name": f"part{i:02}.txt", "size": 10, "language": None} for i in range(12)]
        own_node(fixture, GIST_A)["files"] += extra
        self.assertIn("15 files · 12 stars", card_text(support.run_generator(fixture), "project-1.svg"))

    def test_more_than_ten_files_over_rest_too(self):
        fixture = not_owned(fixture_with([gist_item(GIST_A)]))
        rest = fixture["rest"][f"/gists/{GIST_A}"]
        for i in range(12):
            rest["files"][f"part{i:02}.txt"] = {"filename": f"part{i:02}.txt", "language": None, "size": 10}
        self.assertIn("15 files", card_text(support.run_generator(fixture), "project-1.svg"))

    def test_zero_stars_is_a_real_zero(self):
        self.assertIn("2 files · 0 stars", card_text(support.run_generator(fixture_with([gist_item(GIST_B)])),
                                                     "project-1.svg"))

    def test_file_without_a_language_is_only_left_out_of_the_bar(self):
        out = support.run_generator(fixture_with([gist_item(GIST_B)]))
        self.assertIn("2 files · 0 stars", card_text(out, "project-1.svg"))

    def test_long_name_and_html_in_a_file_name_are_cut_and_escaped(self):
        svg = support.run_generator(fixture_with([gist_item(GIST_B)])).svg("project-1.svg")
        self.assertNotIn("<i>cheat", svg)
        self.assertIn("&lt;i&gt;cheat sheet&lt;/i&gt; &amp; &quot;quick&quot;", svg)
        line = [t for t in _texts(svg) if t.startswith("gist: ")][0]
        self.assertTrue(line.endswith("…"), line)

    def test_repository_line_still_shows_the_repository(self):
        out = support.run_generator(fixture_with(mixed()))
        self.assertIn("fixture-small-user/tide-notes", card_text(out, "project-1.svg"))
        self.assertIn("gist: retry.py", card_text(out, "project-2.svg"))

    def test_window_title_of_a_gist_is_its_file_in_editor_vim_and_notebook(self):
        for theme, not_shown in (("editor", "retry.py/README.md"), ("vim", "retry.py/README.md"),
                                 ("notebook", "retry.py.ipynb")):
            svg = support.run_generator(fixture_with([gist_item(GIST_A)], theme=theme)).svg("project-1.svg")
            self.assertIn(">retry.py<", svg, theme)
            self.assertNotIn(not_shown, svg, theme)


class FooterTest(unittest.TestCase):
    """A status of 27 characters and large numbers must not run into the line at the right of the footer."""

    def test_footer_texts_do_not_touch_in_any_theme_and_language(self):
        status = "Publicado · en mantenimiento"
        for lang in ("en", "es"):
            for theme in THEMES:
                fixture = fixture_with([gist_item(GIST_A, status=status)], theme=theme, lang=lang)
                node = own_node(fixture, GIST_A)
                node["stargazerCount"] = 449
                node["updatedAt"] = "2026-12-17T10:00:00Z"
                node["files"] = node["files"][:1]
                out = support.run_generator(fixture)
                m = out.module
                texts = _texts(out.svg("project-1.svg"))
                meta = texts[texts.index(status) + 1]  # the footer line comes right after the status
                self.assertTrue(re.search(r"17", meta), (theme, lang, meta))  # the date always stays
                room = m.CARD_W - 2 * (m.M + 22)
                used = m.text_width(status, 12) + m.text_width(meta, 11.5) + 32
                self.assertLessEqual(used, room, (theme, lang, meta))

    def test_files_go_before_stars_when_the_footer_is_tight(self):
        fixture = fixture_with([gist_item(GIST_A, status="Publicado · en mantenimiento")], theme="handheld")
        out = support.run_generator(fixture)
        texts = _texts(out.svg("project-1.svg"))
        meta = texts[texts.index("Publicado · en mantenimiento") + 1]
        self.assertNotIn("archivo", meta)
        self.assertNotIn("file", meta)
        self.assertIn("12", meta)  # the stars stay while they fit; this card is tight but fits them


class StarsTest(unittest.TestCase):
    def test_stars_missing_from_graphql_are_left_out_without_a_zero(self):
        fixture = fixture_with([gist_item(GIST_A)])
        own_node(fixture, GIST_A)["stargazerCount"] = None
        text = card_text(support.run_generator(fixture), "project-1.svg")
        self.assertIn("3 files · Feb 10", text)
        self.assertNotIn("star", text)

    def test_the_profile_query_failing_falls_back_to_rest(self):
        console = io.StringIO()
        with graphql_refusing("GistsOfLogin"):
            out = support.run_generator(fixture_with([gist_item(GIST_A)]), out=console)
        self.assertIn("the gists of fixture-small-user are asked one by one", console.getvalue())
        self.assertIn(f"/gists/{GIST_A}", asked_rest(out))
        self.assertIn("3 files · 12 stars · Feb 10", card_text(out, "project-1.svg"))

    def test_refused_stars_of_another_owner_are_left_out_with_a_note(self):
        console = io.StringIO()
        with graphql_refusing("GistStars"):
            out = support.run_generator(not_owned(fixture_with([gist_item(GIST_A)])), out=console)
        self.assertIn("note: stars of the gists left out", console.getvalue())
        self.assertIn("3 files · Feb 10", card_text(out, "project-1.svg"))

    def test_one_stars_query_per_owner_of_gists_over_rest(self):
        out = support.run_generator(not_owned(fixture_with([gist_item(GIST_A), gist_item(GIST_B)])))
        stars = queries_named(out, "GistStars")
        self.assertEqual(len(stars), 1)
        self.assertEqual(stars[0].count("stargazerCount"), 2)

    def test_partial_graphql_answers_keep_their_data_and_note_the_errors(self):
        module = support.load_generator()
        body = {"data": {"user": {"gx": None}}, "errors": [{"message": "Could not resolve to a Gist"}]}
        module.request = lambda url, data=None: (body, {})
        console = io.StringIO()
        with mock.patch("sys.stdout", console):
            self.assertEqual(module.graphql("query { user }", {}, partial=True), {"user": {"gx": None}})
        self.assertIn("note: GraphQL answered with errors", console.getvalue())
        with self.assertRaises(SystemExit):
            module.graphql("query { user }", {})


class RefusalTest(unittest.TestCase):
    def test_secret_gist_through_graphql_stops_the_run(self):
        fixture = fixture_with([gist_item(GIST_A)])
        own_node(fixture, GIST_A)["isPublic"] = False
        with self.assertRaises(SystemExit) as caught:
            support.run_generator(fixture)
        self.assertIn("secret", str(caught.exception.code))
        self.assertIn(GIST_A, str(caught.exception.code))

    def test_secret_gist_through_rest_stops_the_run(self):
        with self.assertRaises(SystemExit) as caught:
            support.run_generator(fixture_with([gist_item(GIST_SECRET)]))
        self.assertIn("secret", str(caught.exception.code))
        self.assertIn("Only public gists", str(caught.exception.code))

    def test_missing_gist_stops_the_run_with_a_clear_message(self):
        with rest_failing(404):
            with self.assertRaises(SystemExit) as caught:
                support.run_generator(fixture_with([gist_item(GIST_MISSING)]))
        self.assertIn("does not exist", str(caught.exception.code))

    def test_rest_server_error_names_the_gist(self):
        with rest_failing(502):
            with self.assertRaises(SystemExit) as caught:
                support.run_generator(not_owned(fixture_with([gist_item(GIST_A)])))
        message = str(caught.exception.code)
        self.assertIn("GitHub could not deliver the gist", message)
        self.assertIn(GIST_A, message)
        self.assertIn("error 502", message)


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
