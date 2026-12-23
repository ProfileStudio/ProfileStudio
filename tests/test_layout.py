"""Layout tests: estimated text widths stay inside each card, and texts do not run into each other.

Every theme is drawn with three profiles: the two fixtures and a long one (tests/long_profile.py).
The overflows the generator has today are listed in KNOWN_BUGS. Each has an expected failure below,
so it stays visible, and test_no_new_overflow keeps anything else from slipping in. When one is
fixed, its test reports "unexpected success": delete its entry and its test.

The notes on each bug say how far it was checked by measuring the card in Chromium: with the fonts
Windows picks (Consolas, Segoe UI), or only with wider ones (Courier New, Arial) like those other
systems use.
"""
import functools
import unittest

from tests import long_profile, measure, snapshots, support

PROFILES = ("small", "large", "long", "long-es")
CODEY = ("editor", "ide")


@functools.lru_cache(maxsize=None)
def cards(profile, theme):
    """{file name: measure.Card} of one profile in one theme."""
    if profile in ("small", "large"):  # already generated for the snapshots
        run = snapshots.result(f"theme-{theme}" if profile == "small" else f"large-{theme}")
    else:
        data = long_profile.data("es" if profile == "long-es" else "en")
        data["config"]["theme"] = theme
        run = support.run_generator(data)
    return {name: measure.Card(svg, theme) for name, svg in run.svgs().items()}


@functools.lru_cache(maxsize=None)
def problems():
    """Every (profile, theme, card file, kind, texts) found."""
    out = []
    for profile in PROFILES:
        for theme in snapshots.THEMES:
            for file, card in cards(profile, theme).items():
                out += [(profile, theme, file, "outside the card", (t,)) for t in card.outside_the_card()]
                out += [(profile, theme, file, "outside its box", (t,)) for t in card.outside_their_box()]
                out += [(profile, theme, file, "collision", pair) for pair in card.collisions()]
    return out


def _has(texts, fragment):
    return any(fragment in t.text for t in texts)


# Each entry: does this problem belong to the bug? Narrow on purpose, so new overflows stay visible.
KNOWN_BUGS = {
    "header_name": lambda profile, theme, file, kind, texts:
        file == "header.svg" and (_has(texts, "Fixture-Sandoval") or _has(texts, "Fixture-Ravensworth")),
    "header_handle": lambda profile, theme, file, kind, texts:
        file == "header.svg" and kind == "outside the card" and profile.startswith("long")
        and _has(texts, long_profile.LOGIN + "@"),
    "project_repo": lambda profile, theme, file, kind, texts:
        file == "project-1.svg" and kind == "outside the card" and profile.startswith("long")
        and texts[0].text.startswith(long_profile.LOGIN + "/"),
    "project_footer": lambda profile, theme, file, kind, texts:
        file.startswith("project-") and kind == "collision" and theme in ("vim", "sql", "handheld", "crt")
        and _has(texts, "In production · Google Cloud") and _has(texts, " commits · "),
    "vim_status_line": lambda profile, theme, file, kind, texts:
        theme == "vim" and file == "project-1.svg" and kind == "collision"
        and _has(texts, "utf-8 · unix") and _has(texts, "/README.md"),
    "toolkit_label": lambda profile, theme, file, kind, texts:
        file == "toolkit.svg" and kind == "collision" and _has(texts, "Infrastructure & Cloud"),
    "classic_tile_label": lambda profile, theme, file, kind, texts:
        theme == "classic" and file == "profile-signal.svg" and kind == "outside its box"
        and _has(texts, "· 12 M"),
    "quoted_chips": lambda profile, theme, file, kind, texts:
        file == "toolkit.svg" and kind == "outside its box" and theme in CODEY and texts[0].text.startswith('"'),
}


class LayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        problems()  # here, so that an error while drawing is never taken for an expected failure

    def test_no_new_overflow(self):
        new = [p for p in problems() if not any(match(*p) for match in KNOWN_BUGS.values())]
        report = "\n".join(f"{profile} / {theme} / {file}: {kind}: " + " <-> ".join(map(repr, texts))
                           for profile, theme, file, kind, texts in new[:40])
        self.assertEqual(len(new), 0, f"{len(new)} layout problems:\n{report}")

    def test_the_checks_see_the_texts(self):
        """Guards the tests themselves: with nothing measured, they would all pass."""
        for theme in snapshots.THEMES:
            found = cards("large", theme)
            with self.subTest(theme=theme):
                self.assertTrue(all(card.texts for card in found.values()))
                self.assertGreater(len(found["profile-signal.svg"].boxes), 3)
                self.assertGreater(len(found["toolkit.svg"].boxes), 20)

    def assert_fixed(self, bug):
        where = sorted({f"{theme}/{file}" for profile, theme, file, kind, texts in problems()
                        if KNOWN_BUGS[bug](profile, theme, file, kind, texts)})
        self.assertEqual(len(where), 0, f"{bug}: still overflows in {', '.join(where)}")

    @unittest.expectedFailure
    def test_bug_header_name_runs_into_the_right_panel(self):
        """The name is never measured: a long one covers the fetch panel.

        Measured: 31 characters on Windows fonts; 22 characters with wider fonts.
        """
        self.assert_fixed("header_name")

    @unittest.expectedFailure
    def test_bug_header_long_handle_leaves_the_card(self):
        """The handle@host line of the fetch panel is not cut: a 39 character login runs off the card.

        Measured on Windows fonts.
        """
        self.assert_fixed("header_handle")

    @unittest.expectedFailure
    def test_bug_project_long_repository_name_leaves_the_card(self):
        """owner/name is printed whole under the title of a narrow project card. Measured on Windows fonts."""
        self.assert_fixed("project_repo")

    @unittest.expectedFailure
    def test_bug_project_status_runs_into_the_commit_count(self):
        """Monospace themes: a status at the documented 28 characters meets "commits · date".

        By the estimate only (0.62 em per character, five digit commit count): no overlap measured.
        """
        self.assert_fixed("project_footer")

    @unittest.expectedFailure
    def test_bug_vim_status_line_covers_the_file_name(self):
        """Narrow vim cards: a long file name runs into "utf-8 · unix". Measured with wider fonts."""
        self.assert_fixed("vim_status_line")

    @unittest.expectedFailure
    def test_bug_toolkit_long_group_label_runs_into_the_chips(self):
        """The label column is a fixed 128 px and labels are never cut or wrapped. Measured on Windows fonts."""
        self.assert_fixed("toolkit_label")

    @unittest.expectedFailure
    def test_bug_classic_tile_labels_are_wider_than_their_tile(self):
        """classic: "CONTRIBUTIONS · 12 MO" crosses the right edge of its tile. Measured on Windows fonts."""
        self.assert_fixed("classic_tile_label")

    @unittest.expectedFailure
    def test_bug_quoted_chips_are_narrower_than_their_text(self):
        """editor and ide size chips for the proportional font but draw "quoted" monospace text.

        By the estimate; with 0.6 em fonts the text passes the chip from about 20 characters.
        """
        self.assert_fixed("quoted_chips")


if __name__ == "__main__":
    unittest.main()
