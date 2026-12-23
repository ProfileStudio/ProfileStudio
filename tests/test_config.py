"""Config tests: an invalid profile.json stops the run with a message that says what to fix.

"Clear" means the generator exits with its own message (SystemExit) that names the problem. A
Python traceback does not count: those cases are expected failures, one per missing check, and the
planned profile.json validation (openspec/changes/add-profile-schema) should turn them green.
"""
import json
import unittest

from tests import support


def run(changes=None, remove=(), **kwargs):
    data = support.load_fixture("small")
    for key in remove:
        del data["config"][key]
    data["config"].update(changes or {})
    return support.run_generator(data, **kwargs)


class ConfigTest(unittest.TestCase):
    def assert_exits(self, expected, changes=None, **kwargs):
        """The run stops with a message holding every fragment in expected."""
        with self.assertRaises(SystemExit) as caught:
            run(changes, **kwargs)
        message = caught.exception.code
        self.assertIsInstance(message, str)
        for fragment in (expected,) if isinstance(expected, str) else expected:
            self.assertIn(fragment, message)


class InvalidValueTest(ConfigTest):
    def test_unknown_theme(self):
        self.assert_exits(("Unknown theme 'vaporwave'", "terminal", "git"), {"theme": "vaporwave"})

    def test_unknown_accent(self):
        self.assert_exits(("Unknown accent 'teal'", "cyan"), {"accent": "teal"})

    def test_accent_that_is_not_a_color(self):
        self.assert_exits(("accent", "'#zzz' is not a color"), {"accent": "#zzz"})

    def test_accent_object_without_both_modes(self):
        self.assert_exits('or {"light": "#...", "dark": "#..."}', {"accent": {"light": "#000000"}})

    def test_overrides_that_are_not_an_object(self):
        self.assert_exits("theme_overrides must be an object", {"theme_overrides": "dark"})

    def test_unknown_override_key(self):
        self.assert_exits(("unknown keys ['colours']", "color_scheme"), {"theme_overrides": {"colours": {}}})

    def test_unknown_color_scheme(self):
        self.assert_exits("theme_overrides.color_scheme", {"theme_overrides": {"color_scheme": "sepia"}})

    def test_unknown_color_role(self):
        self.assert_exits(("theme_overrides.dark: unknown ['backgroud']", "background"),
                          {"theme_overrides": {"dark": {"backgroud": "#000000"}}})

    def test_role_color_that_is_not_a_color(self):
        self.assert_exits("theme_overrides.light.text", {"theme_overrides": {"light": {"text": "url(x)"}}})

    def test_language_color_that_is_not_a_color(self):
        self.assert_exits("theme_overrides.languages.Python",
                          {"theme_overrides": {"languages": {"Python": "#12"}}})

    def test_css_of_the_wrong_shape(self):
        self.assert_exits("theme_overrides.css", {"theme_overrides": {"css": {"print": "x"}}})

    def test_css_that_would_close_the_style_element(self):
        self.assert_exits(("theme_overrides.css.both", "is not allowed"),
                          {"theme_overrides": {"css": "</style><script>"}})

    def test_unknown_tile(self):
        self.assert_exits(("tiles", "'commits'", "reviews"), {"tiles": ["commits", "repos", "stars", "prs"]})

    def test_more_tiles_than_fit(self):
        self.assert_exits("tiles", {"tiles": ["repos", "stars", "prs", "followers", "production"]})

    def test_no_github_call_for_a_bad_tile(self):
        data = support.load_fixture("small")
        data["config"]["tiles"] = ["commits"]
        data["rest"], data["graphql"] = {}, {}
        with self.assertRaises(SystemExit):
            support.run_generator(data)

    def test_no_github_call_for_a_bad_theme(self):
        data = support.load_fixture("small")
        data["config"]["theme"] = "vaporwave"
        data["rest"], data["graphql"] = {}, {}  # any call would raise MissingFixture
        with self.assertRaises(SystemExit):
            support.run_generator(data)

    def test_image_in_an_unsupported_format(self):
        """A traceback, but its last line says what to do."""
        with self.assertRaisesRegex(ValueError, "portrait must be a JPEG, PNG or WebP file"):
            run({"portrait": "data/me.gif"}, files={"data/me.gif": b"GIF89a" + b"\x00" * 40})


class AcceptedValueTest(ConfigTest):
    def test_file_with_a_byte_order_mark(self):
        data = support.load_fixture("small")
        text = "\ufeff" + json.dumps(data["config"])
        self.assertIn("assets/header.svg", support.run_generator(data, profile_text=text).outputs)

    def test_hard_to_read_colors_only_warn(self):
        out = run({"theme_overrides": {"light": {"text": "#eeeeee"}}})
        self.assertIn("contrast warning: light: text #eeeeee", out.stdout)
        self.assertIn("assets/header.svg", out.outputs)

    def test_default_colors_do_not_warn(self):
        self.assertNotIn("contrast warning", run().stdout)

    def test_keys_starting_with_an_underscore_are_notes(self):
        self.assertIn("assets/header.svg", run({"_todo": "pick a theme"}).outputs)


class MissingCheckTest(ConfigTest):
    """Each of these ends today in a Python traceback, or is accepted in silence."""

    @unittest.expectedFailure
    def test_missing_profile_file(self):
        """FileNotFoundError."""
        self.assert_exits("profile.json", profile_text=False)

    @unittest.expectedFailure
    def test_profile_that_is_not_json(self):
        """json.JSONDecodeError."""
        self.assert_exits("profile.json", profile_text='{"login": "x",}')

    @unittest.expectedFailure
    def test_missing_login(self):
        """KeyError: 'login'."""
        self.assert_exits("login", remove=("login",))

    @unittest.expectedFailure
    def test_unknown_language(self):
        """KeyError: 'fr'."""
        self.assert_exits(("lang", "fr"), {"lang": "fr"})

    @unittest.expectedFailure
    def test_empty_project_list(self):
        """ValueError from max() of nothing."""
        self.assert_exits("projects", {"projects": []})

    @unittest.expectedFailure
    def test_unknown_project_kind(self):
        """Accepted: the status dot gets an unknown class and is drawn black in both modes."""
        projects = support.load_fixture("small")["config"]["projects"]
        projects[0]["kind"] = "production"
        self.assert_exits("kind", {"projects": projects})

    @unittest.expectedFailure
    def test_override_section_of_the_wrong_type(self):
        """AttributeError: 'list' object has no attribute 'items'."""
        self.assert_exits("theme_overrides.languages", {"theme_overrides": {"languages": ["Python"]}})

    @unittest.expectedFailure
    def test_missing_image_file(self):
        """FileNotFoundError."""
        self.assert_exits("portrait", {"portrait": "data/nope.png"})

    @unittest.expectedFailure
    def test_readme_false_in_a_folder_without_readme(self):
        """FileNotFoundError: the preview is built from README.md even when none is written."""
        self.assertIn("assets/header.svg", run({"readme": False}).outputs)


class ReadmeOffTest(unittest.TestCase):
    def test_an_existing_readme_is_kept_and_previewed(self):
        out = run({"readme": False}, files={"README.md": b"## Written by hand\n"})
        self.assertEqual(out.outputs["README.md"], b"## Written by hand\n")
        self.assertIn("<h2>Written by hand</h2>", out.text("preview.html"))


if __name__ == "__main__":
    unittest.main()
