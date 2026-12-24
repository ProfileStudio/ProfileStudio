"""The quality report: each check with and without its problem, and the report of real runs."""
import base64
import os
import struct
import subprocess
import sys
import unittest

from tests import snapshots, support

QUALITY = support.load_generator()  # the checks are pure: one copy serves every test
SMIL = b'<svg xmlns="http://www.w3.org/2000/svg"><rect><animate attributeName="x" dur="1s"/></rect></svg>'
STILL = b'<svg xmlns="http://www.w3.org/2000/svg"><rect/></svg>'
MOVING = ".a{animation:a 1s infinite}@keyframes a{50%{opacity:0}}"
STOP = "@media (prefers-reduced-motion:reduce){.a{animation:none}}"


def svg(css):
    return f'<svg xmlns="http://www.w3.org/2000/svg"><style>{css}</style><rect class="a"/></svg>'.encode()


def gif(frames):
    frame = b"\x21\xf9\x04\x00\x00\x00\x00\x00" + b"\x2c" + struct.pack("<HHHHB", 0, 0, 1, 1, 0) + b"\x02\x02\x44\x01\x00"
    return b"GIF89a" + struct.pack("<HHBBB", 1, 1, 0x80, 0, 0) + b"\x00" * 6 + frame * frames + b"\x3b"


def apng(frames):
    chunk = struct.pack(">I", 8) + b"acTL" + struct.pack(">II", frames, 0) + b"\x00" * 4
    plain = support.png(1, 1)
    return plain[:33] + chunk + plain[33:]


def webp(animated):
    data = bytearray(support.webp_vp8x(1, 1))
    data[20] = 0x12 if animated else 0x10
    return bytes(data)


def alts(text, cards=()):
    return QUALITY.alt_warnings(QUALITY.readme_images(text)[0], cards)


class AltTextTest(unittest.TestCase):
    def test_described_images_are_fine(self):
        self.assertEqual(alts('<img src="a.png" alt="A chart">\n![A logo](b.png)\n'
                              '<a href="x"><img src="c.png" alt="GitHub"></a>'), [])

    def test_missing_too_long_and_blank(self):
        found = alts(f'<img src="a.png">\n<img src="b.png" alt="{"x" * 501}">\n<img src="c.png" alt="  ">')
        self.assertEqual(found, ["a.png has no alt text", "b.png has 501 characters of alt text (limit: 500)",
                                 "c.png has an empty alt text"])

    def test_the_limit_itself_fits_and_entities_count_once(self):
        self.assertEqual(alts(f'<img src="a.png" alt="{"&amp;" * 500}">'), [])

    def test_an_empty_alt_marks_a_decorative_image(self):
        self.assertEqual(alts('<img src="line.png" alt="">\n![](dot.png)\n'
                              '<a href="x"><img src="i.png" alt=""> Docs</a>'), [])

    def test_an_empty_alt_is_not_enough_for_a_link_or_a_card(self):
        self.assertIn("the link has no name", alts('<a href="x"><img src="i.png" alt=""></a>')[0])
        self.assertIn("the link has no name", alts("[![](i.png)](https://example.com)")[0])
        self.assertEqual(alts('<img src="assets/header.svg?v=1" alt="">', {"assets/header.svg"}),
                         ["assets/header.svg has an empty alt text"])

    def test_code_and_comments_are_not_images(self):
        self.assertEqual(alts('```html\n<img src="a.png">\n```\nUse `<img src="b.png">`.\n<!-- <img src="c.png"> -->'), [])

    def test_backticks_inside_an_attribute_stay(self):
        self.assertEqual(QUALITY.readme_images('<img src="a.png" alt="Runs `make`">')[0][0].alt, "Runs `make`")


class SizeTest(unittest.TestCase):
    def test_under_the_budgets(self):
        self.assertEqual(QUALITY.size_warnings({"a.png": bytes(1024 * 1024)}), [])
        self.assertEqual(QUALITY.size_warnings({}), [])

    def test_one_image_over_it_is_named_with_its_size(self):
        self.assertEqual(QUALITY.size_warnings({"assets/header.svg": bytes(1536 * 1024), "b.png": b"x"}),
                         ["assets/header.svg is 1.50 MB (budget per image: 1.00 MB)"])

    def test_the_total_and_each_image(self):
        files = {f"{name}.png": bytes(1024 * 1024) for name in "abc"}
        files["d.png"] = bytes(2 * 1024 * 1024)
        found = QUALITY.size_warnings(files)
        self.assertEqual(len(found), 2)
        self.assertIn("add up to 5.00 MB (budget: 3.00 MB); the largest is d.png", found[1])


class MotionTest(unittest.TestCase):
    def test_what_moves(self):
        for name, data in {"smil": SMIL, "css": svg(MOVING), "gif": gif(2), "apng": apng(3), "webp": webp(True),
                           "transform": SMIL.replace(b"animate ", b"animateTransform "),
                           "longhand": svg(".a{animation-name:a}"),
                           "attribute": b'<svg><rect style="animation: a 1s"/></svg>',
                           "other selector": svg(MOVING + STOP.replace(".a{", ".b{"))}.items():
            with self.subTest(name):
                self.assertTrue(QUALITY.motion_reasons(data))

    def test_what_stays_still(self):
        for name, data in {"static": STILL, "stopped": svg(MOVING + STOP), "all": svg(MOVING + STOP.replace(".a{", "*{")),
                           "paused": svg(MOVING + STOP.replace("animation:none", "animation-play-state:paused")),
                           "only if wanted": svg(f"@media (prefers-reduced-motion:no-preference){{{MOVING}}}"),
                           "none": svg(".a{animation:none}"), "gif": gif(1), "png": support.png(1, 1),
                           "apng": apng(1), "webp": webp(False), "jpeg": support.jpeg(1, 1), "text": b"hello"}.items():
            with self.subTest(name):
                self.assertEqual(QUALITY.motion_reasons(data), set())

    def test_an_animated_image_inside_an_svg(self):
        href = "data:image/webp;base64," + base64.b64encode(webp(True)).decode()
        found = QUALITY.motion_warnings({"assets/header.svg": f'<svg><image href="{href}"/></svg>'.encode()})
        self.assertIn("assets/header.svg keeps moving under reduced motion: an animated WebP", found[0])


class ReportTest(unittest.TestCase):
    def test_nothing_to_say(self):
        self.assertEqual(QUALITY.quality_report('<img src="a.svg" alt="A">', {"a.svg": STILL}),
                         ["Quality report: no problems found."])
        self.assertIn("(1 remote image(s) not checked)",
                      QUALITY.quality_report('<img src="https://example.com/a.gif" alt="A">', {})[0])

    def test_several_at_once(self):
        lines = QUALITY.quality_report('<img src="a.svg">', {"a.svg": SMIL + bytes(2 * 1024 * 1024)},
                                       ["light: text is faint"])
        self.assertEqual(lines[0], "Quality report: 4 warnings")
        self.assertEqual([line.split(":")[0] for line in lines[1:]],
                         ["  - contrast", "  - alt text", "  - size", "  - motion"])

    def test_paths_stay_inside_the_repository(self):
        self.assertIsNone(QUALITY.local_path("https://example.com/a.png"))
        self.assertIsNone(QUALITY.local_path("data:image/png;base64,AA"))
        self.assertEqual(QUALITY.local_path("./my%20art.png?v=1"), "my art.png")
        self.assertEqual(QUALITY.read_images(support.REPO_ROOT / "tests", ["../LICENSE"]), {})


class RunTest(unittest.TestCase):
    def report(self, run):
        return run.stdout[run.stdout.index("Quality report"):]

    def run_small(self, files=None, **changes):
        data = support.load_fixture("small")
        data["config"].update(changes)
        return support.run_generator(data, files)

    def test_our_own_cards_raise_nothing_in_any_theme(self):
        for name, scenario in snapshots.SCENARIOS.items():
            if not scenario.files and not scenario.changes.get("theme_overrides"):
                with self.subTest(name):
                    run = snapshots.result(name)
                    self.assertNotRegex(run.stdout, r"- (alt text|size|motion):")

    def test_no_problems_is_one_line(self):
        self.assertEqual(self.report(snapshots.result("theme-terminal")), "Quality report: no problems found.\n")

    def test_contrast_is_said_once(self):
        run = self.run_small(theme_overrides={"light": {"text": "#eeeeee"}})
        self.assertEqual(run.stdout.count("#eeeeee"), 1)
        self.assertIn("  - contrast: light: text #eeeeee", self.report(run))
        self.assertNotIn("contrast warning", run.stdout)

    def test_a_large_animated_header_and_extra_sections(self):
        portrait = webp(True) + bytes(1100 * 1024)
        run = self.run_small({"data/art.webp": portrait}, portrait="data/art.webp",
                             extra_sections=[{"heading": "Talks", "html": '<img src="data/art.webp">'}])
        report = self.report(run)
        self.assertRegex(report, r"size: assets/header\.svg is 1\.4\d MB")
        self.assertIn("alt text: data/art.webp has no alt text", report)
        self.assertIn("motion: assets/header.svg keeps moving", report)
        self.assertIn("motion: data/art.webp keeps moving", report)

    def test_the_report_comes_with_readme_false(self):
        run = self.run_small(readme=False)
        self.assertNotIn("README.md", run.outputs)
        self.assertIn("Quality report: no problems found.", run.stdout)

    def test_readme_false_checks_the_readme_that_is_there(self):
        run = self.run_small({"README.md": b"![](x.png)\n<img src='y.png'>\n"}, readme=False)
        self.assertIn("alt text: y.png has no alt text", self.report(run))


# A run whose console is sys.stdout, to be started with the encoding of a Windows pipe.
PIPED_RUN = """
import sys
from tests import support
data = support.load_fixture("small")
data["config"]["extra_sections"] = [{"heading": "Talks", "html": '<img src="data/\\u65e5\\u672c\\u2192.png">'}]
support.run_generator(data, out=sys.stdout)
"""


class ConsoleTest(unittest.TestCase):
    def test_a_name_the_console_cannot_write_is_escaped(self):
        run = subprocess.run([sys.executable, "-c", PIPED_RUN], cwd=support.REPO_ROOT, capture_output=True,
                             env=dict(os.environ, PYTHONIOENCODING="cp1252"))
        self.assertEqual(run.returncode, 0, run.stderr.decode("cp1252", "replace"))
        self.assertIn(b"  - alt text: data/\\u65e5\\u672c\\u2192.png has no alt text", run.stdout)

    def test_a_stream_without_an_encoding(self):
        for stream in (object(), type("Stream", (), {"encoding": None})()):
            self.assertEqual(QUALITY.printable("data/\u65e5.png", stream), "data/\u65e5.png")


class HeatmapPaletteTest(unittest.TestCase):
    def card(self, theme, **changes):
        data = support.load_fixture("small")
        data["config"].update(theme=theme, **changes)
        return support.run_generator(data).svg("consistency-signal.svg")

    def test_the_default_keeps_the_colors_of_the_theme(self):
        self.assertNotIn("#2b8fe7", snapshots.result("theme-terminal").svg("consistency-signal.svg"))

    def test_every_theme_takes_the_ramp_and_keeps_its_modes(self):
        for theme in snapshots.THEMES:
            with self.subTest(theme):
                card = self.card(theme, heatmap_palette="colorblind", accent="#ff6600")
                light, _, dark = card.partition("@media (prefers-color-scheme:dark){.h1")
                self.assertEqual(bool(dark), theme in snapshots.ADAPTIVE_THEMES)
                expected = "#225fa6" if theme == "crt" else "#2b8fe7"
                self.assertIn(f".h1{{fill:{expected};fill-opacity:1}}", card)

    def test_a_forced_scheme_and_the_overrides(self):
        card = self.card("terminal", heatmap_palette="colorblind",
                         theme_overrides={"color_scheme": "dark", "css": ".h4{fill:#abcdef}"})
        self.assertNotIn("@media (prefers-color-scheme", card)
        self.assertLess(card.index("#2b8fe7"), card.index("#225fa6"))  # the last one applies
        self.assertLess(card.index("#8ee4ff"), card.index("#abcdef"))

    def test_an_unknown_value_stops_with_a_message(self):
        with self.assertRaises(SystemExit) as caught:
            self.card("terminal", heatmap_palette="colourblind")
        self.assertIn("heatmap_palette", str(caught.exception.code))


class CursorTest(unittest.TestCase):
    def test_the_crt_cursor_stops_under_reduced_motion(self):
        header = snapshots.result("theme-crt").svg("header.svg")
        self.assertNotIn("<animate", header)
        self.assertIn("@media (prefers-reduced-motion:reduce){.cur{animation:none}}", header)


if __name__ == "__main__":
    unittest.main()
