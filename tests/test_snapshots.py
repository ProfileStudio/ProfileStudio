"""Snapshot tests: every card, README.md and preview.html match the stored references."""
import difflib
import re
import unittest
import xml.etree.ElementTree as ET

from tests import snapshots, support

UPDATE_HINT = "If the change is intended, run `python -m tests.update_snapshots` and review the diff."
DARK = "@media (prefers-color-scheme:dark){"


class SnapshotTest(unittest.TestCase):
    maxDiff = None

    def test_output_matches_the_references(self):
        for name, scenario in snapshots.SCENARIOS.items():
            with self.subTest(scenario=name):
                expected, actual = snapshots.stored(name), snapshots.current(name)
                self.assertIsNotNone(expected, f"No reference for {name}. {UPDATE_HINT}")
                self.assertEqual(sorted(actual), sorted(expected), f"{name} writes other files. {UPDATE_HINT}")
                changed = [f for f in sorted(actual) if actual[f] != expected[f]]
                if changed:
                    self.fail(f"{name}: {', '.join(changed)} changed. {UPDATE_HINT}\n"
                              + self._diff(scenario, changed[0], expected, actual))

    @staticmethod
    def _diff(scenario, file, expected, actual):
        if scenario.kind == "hash":
            return f"{file} is stored as a hash; diff the theme-* reference of the same theme."
        split = lambda text: (text or "").replace("><", ">\n<").splitlines()
        lines = difflib.unified_diff(split(expected[file]), split(actual[file]), "stored", "generated", n=1,
                                     lineterm="")
        return "\n".join(line[:200] for line, _ in zip(lines, range(40)))

    def test_no_reference_is_left_over(self):
        folders = {p.name for p in snapshots.SNAPSHOTS.iterdir() if p.is_dir()}
        self.assertEqual(folders - set(snapshots.SCENARIOS), set(), f"Unused references. {UPDATE_HINT}")

    def test_two_runs_give_the_same_output(self):
        for theme in snapshots.THEMES:
            for name in (f"theme-{theme}", f"large-{theme}"):
                with self.subTest(scenario=name):
                    again = snapshots.SCENARIOS[name].run()
                    self.assertEqual(again.outputs, snapshots.result(name).outputs)

    def test_every_card_is_well_formed_xml(self):
        for name in snapshots.SCENARIOS:
            for file, svg in snapshots.result(name).svgs().items():
                with self.subTest(scenario=name, file=file):
                    ET.fromstring(svg)


class ThemeCssTest(unittest.TestCase):
    """Light and dark come from CSS inside each SVG, so both must be there."""

    def cards(self, name):
        cards = snapshots.result(name).svgs()
        self.assertEqual(
            sorted(cards),
            sorted(["header.svg", "project-1.svg", "project-2.svg", "languages.svg", "toolkit.svg",
                    "profile-signal.svg", "consistency-signal.svg", "made-with.svg"]))
        return cards

    def test_the_theme_list_is_complete(self):
        self.assertEqual(sorted(snapshots.THEMES), sorted(support.load_generator().THEMES))
        self.assertEqual(len(snapshots.THEMES), 13)

    def test_adaptive_themes_carry_light_and_dark_rules(self):
        frame = re.compile(r"\.frame\{fill:(#[0-9a-f]{6})")
        for theme in snapshots.ADAPTIVE_THEMES:
            for file, svg in self.cards(f"theme-{theme}").items():
                with self.subTest(theme=theme, file=file):
                    light, found, dark = svg.partition(DARK)
                    self.assertTrue(found, "no dark rules")
                    self.assertRegex(light, frame)
                    self.assertRegex(dark, frame)
                    self.assertNotEqual(frame.search(light).group(1), frame.search(dark).group(1))
                    self.assertNotRegex(svg, "@AL@|@AD@|@P@")

    def test_fixed_palette_themes_have_one_set_of_rules(self):
        for theme in snapshots.FIXED_THEMES:
            for file, svg in self.cards(f"theme-{theme}").items():
                with self.subTest(theme=theme, file=file):
                    self.assertIn(".frame{fill:", svg)
                    self.assertNotIn("prefers-color-scheme", svg)
                    self.assertNotRegex(svg, "@AL@|@AD@|@P@")

    def test_a_forced_scheme_draws_one_palette(self):
        plain = snapshots.result("theme-terminal").svg("header.svg")
        light_rule, dark_rule = ".frame{fill:#fbfbf8", ".frame{fill:#0f1117"
        for name, present in (("scheme-dark", (True, True)), ("scheme-light", (True, False))):
            with self.subTest(scenario=name):
                svg = snapshots.result(name).svg("header.svg")
                self.assertNotIn(DARK, svg)
                self.assertEqual((light_rule in svg, dark_rule in svg), present)
                if present[1]:  # the dark rule applies always, so it has to come after the light one
                    self.assertLess(svg.index(light_rule), svg.index(dark_rule))
        self.assertIn(DARK, plain)


class FixtureRunTest(unittest.TestCase):
    """The runs read what a real run would read, and nothing else."""

    def test_the_large_profile_reads_every_page_and_skips_forks(self):
        run = snapshots.result("large-terminal")
        paths = [key for kind, key in run.fake.calls if kind == "rest"]
        pages = [p for p in paths if p.startswith("/users/")]
        self.assertEqual([p.rsplit("&", 1)[1] for p in pages], ["page=1", "page=2"])
        forks = {r["full_name"] for p in pages for r in run.fake.fixture["rest"][p] if r["fork"]}
        self.assertTrue(forks)
        self.assertFalse(forks & {p[len("/repos/"):-len("/languages")] for p in paths if p.endswith("/languages")})

    def test_the_card_shows_the_fixed_date(self):
        self.assertIn("Updated Mar 14, 2026", snapshots.result("theme-terminal").svg("profile-signal.svg"))


if __name__ == "__main__":
    unittest.main()
