"""The layouts of the language card ("languages_layout"): bars, two columns and donut.

The cards are drawn by calling the builder of an already generated run with other languages: one full
run per theme is enough for every case.
"""
import itertools
import re
import unittest
import xml.etree.ElementTree as ET

from tests import measure, snapshots, support

NEW_LAYOUTS = ("compact", "donut")
SVG = measure.SVG
NINE = {"Python": 500, "TypeScript": 220, "JavaScript": 120, "Go": 70, "Rust": 40, "HTML": 30, "CSS": 15,
        "Shell": 4, "PLpgSQL": 1}
LONG = "A Programming Language With A Name That Never Seems To Come To An End At All"


def generator(theme="terminal"):
    return snapshots.result(f"theme-{theme}").module


def draw(layout, languages, theme="terminal", **changes):
    module = generator(theme)
    cfg = {**module.option_defaults(), **support.load_fixture("small")["config"], "theme": theme}
    if layout:
        cfg["languages_layout"] = layout
    cfg.update(changes)
    return module.build_languages(cfg, languages)["languages.svg"]


def texts(svg):
    return [el.text for el in ET.fromstring(svg).iter(f"{SVG}text")]


def alt(svg):
    return ET.fromstring(svg).find(f"{SVG}title").text


def slices(svg):
    """The sectors of the ring: closed paths (the windows of some themes draw open ones)."""
    return [p for p in ET.fromstring(svg).findall(f"{SVG}path") if p.get("d").endswith("Z")]


class BarsTest(unittest.TestCase):
    def test_bars_is_the_default_and_the_card_without_the_key(self):
        data = support.load_fixture("small")
        data["config"]["languages_layout"] = "bars"
        self.assertEqual(support.run_generator(data).svg("languages.svg"),
                         snapshots.result("theme-terminal").svg("languages.svg"))
        self.assertEqual(draw("bars", NINE), draw(None, NINE))

    def test_bars_has_no_slice_for_the_rest(self):
        self.assertNotIn("Other", texts(draw("bars", NINE)))


class FiguresTest(unittest.TestCase):
    def test_every_layout_names_the_same_six_with_the_same_share(self):
        expected = ["Python 50%", "TypeScript 22%", "JavaScript 12%", "Go 7%", "Rust 4%", "HTML 3%"]
        for layout in ("bars",) + NEW_LAYOUTS:
            with self.subTest(layout=layout):
                self.assertEqual(alt(draw(layout, NINE)).split(": ", 1)[1].split(", ")[:6], expected)

    def test_the_donut_adds_up_the_languages_after_the_sixth(self):
        svg = draw("donut", NINE)
        self.assertEqual(texts(svg)[-2:], ["Other", "2%"])
        self.assertTrue(alt(svg).endswith(", Other 2%"))

    def test_the_rest_is_named_in_the_language_of_the_profile(self):
        data = support.load_fixture("small")
        data["config"].update(lang="es", languages_layout="donut")
        data["rest"]["/repos/fixture-small-user/tide-notes/languages"] = {name: size for name, size in NINE.items()}
        self.assertIn("Otros", texts(support.run_generator(data).svg("languages.svg")))

    def test_the_two_columns_are_not_a_whole_and_have_no_rest(self):
        self.assertNotIn("Other", texts(draw("compact", NINE)))

    def test_up_to_six_languages_have_no_rest(self):
        self.assertNotIn("Other", texts(draw("donut", {"Python": 3, "Go": 1})))

    def test_a_tiny_share_is_never_zero_nor_the_large_one_all(self):
        for layout in NEW_LAYOUTS:
            with self.subTest(layout=layout):
                found = texts(draw(layout, {"Python": 100000, "HTML": 1}))
                self.assertIn("<1%", found)
                self.assertIn(">99%", found)
                self.assertNotIn("0%", found)
                self.assertNotIn("100%", found)

    def test_ignored_languages_are_left_out_and_said(self):
        for layout in NEW_LAYOUTS:
            with self.subTest(layout=layout):
                svg = draw(layout, {"Python": 3, "Go": 1, "HTML": 96}, languages_ignore=["HTML"])
                self.assertIn("75%", texts(svg))
                self.assertNotIn("HTML", texts(svg))
                self.assertIn("excl. HTML", svg)

    def test_each_language_has_its_name_and_share_as_text(self):
        for theme in snapshots.THEMES:
            for layout in NEW_LAYOUTS:
                with self.subTest(theme=theme, layout=layout):
                    found = texts(draw(layout, {"Python": 6, "Go": 3, "Rust": 1}, theme))
                    for text in ("Python", "60%", "Go", "30%", "Rust", "10%"):
                        self.assertIn(text, found)


class DrawingTest(unittest.TestCase):
    def test_one_language_closes_the_ring(self):
        for theme in ("macos", "editor"):
            with self.subTest(theme=theme):
                ring = slices(draw("donut", {"Python": 1}, theme))
                self.assertEqual(len(ring), 1)
                self.assertEqual(ring[0].get("fill-rule"), "evenodd")
        for theme, blocks in (("terminal", 48), ("git", 48), ("classic", 36)):
            with self.subTest(theme=theme):
                svg = draw("donut", {"Python": 1}, theme)
                self.assertEqual(len(slices(svg)), blocks)

    def test_tiny_languages_keep_a_slice(self):
        for theme in snapshots.THEMES:
            with self.subTest(theme=theme):
                svg = draw("donut", {"Python": 100000, "Go": 1}, theme)
                if theme not in ("handheld", "crt"):
                    self.assertIn('fill="#00ADD8"', "".join(ET.tostring(p, encoding="unicode") for p in slices(svg)))

    def test_the_pixel_themes_draw_the_ring_with_squares(self):
        for theme in ("handheld", "crt"):
            with self.subTest(theme=theme):
                svg = draw("donut", {"Python": 3, "Go": 1}, theme)
                self.assertEqual(slices(svg), [])
                self.assertGreater(svg.count('width="7" height="7"'), 100)

    def test_the_single_color_theme_tells_slices_apart_by_brightness(self):
        svg = draw("donut", {"Python": 3, "Go": 1}, "crt")
        self.assertIn('fill-opacity="1"', svg)
        self.assertIn('fill-opacity="0.45"', svg)

    def test_neighbors_never_share_a_tone(self):
        names = list(NINE)
        for theme, attribute in (("handheld", "fill"), ("crt", "fill-opacity")):
            for count in (2, 3, 7):
                with self.subTest(theme=theme, count=count):
                    # 7 slices: six languages and the rest
                    used = names[:count if count < 7 else 9]
                    root = ET.fromstring(draw("donut", {name: 20 - i for i, name in enumerate(used)}, theme))
                    rects = list(root.iter(f"{SVG}rect"))
                    tones = [el.get(attribute) for el in rects if el.get("width") == "10" and el.get(attribute)]
                    ring = [el.get(attribute) for el in rects if el.get("width") == "7"]
                    self.assertEqual(len(tones), count)
                    for i in range(count):
                        self.assertNotEqual(tones[i], tones[(i + 1) % count])
                    self.assertEqual([tone for tone, _ in itertools.groupby(ring)], tones)  # as in the legend

    def test_the_colors_of_the_user_win_in_the_handheld_donut(self):
        data = support.load_fixture("small")
        data["config"].update(theme="handheld", languages_layout="donut",
                              theme_overrides={"languages": {"Python": "#aa0000"}})
        self.assertIn('width="7" height="7" fill="#aa0000"', support.run_generator(data).svg("languages.svg"))

    def test_the_blank_lines_cross_the_whole_pixel_ring(self):
        cases = [[0.5, 0.5], [0.999, 0.001], [0.3, 0.29, 0.41], [0.994] + [0.001] * 6,
                 [0.3, 0.29, 0.15, 0.12, 0.08, 0.055, 0.005], [1 / 7] * 7]
        for shares in cases:
            with self.subTest(shares=shares):
                module = generator("crt")
                # the share of each slice is told apart by a name of its own
                slices_ = [(f"L{i}", share) for i, share in enumerate(shares)]
                svg = module.pixel_ring(0, 0, slices_)
                owner, order = {}, []
                for x, y, paint in re.findall(r'<rect x="(-?\d+)" y="(-?\d+)" width="7" height="7" (.*?)/>', svg):
                    owner[int(x), int(y)] = paint
                    order.append(paint)
                groups = [(paint, len(list(found))) for paint, found in itertools.groupby(order)]
                self.assertEqual(len(groups), len(shares))  # each slice has its own brightness
                self.assertGreaterEqual(min(n for _, n in groups), 3)
                for (x, y), paint in owner.items():
                    for near in ((x + 8, y), (x, y + 8)):
                        self.assertEqual(owner.get(near, paint), paint, "two languages touch")

    def test_one_language_has_no_blank_line(self):
        for theme in ("handheld", "crt"):
            with self.subTest(theme=theme):
                self.assertEqual(draw("donut", {"Python": 1}, theme).count('width="7" height="7"'), 184)

    def test_no_languages_is_said_in_words(self):
        for layout in NEW_LAYOUTS:
            for languages, ignore in (({}, []), ({"HTML": 5}, ["HTML"]), ({"Python": 0}, [])):
                with self.subTest(layout=layout, languages=languages):
                    svg = draw(layout, languages, languages_ignore=ignore)
                    self.assertIn("No languages to show", texts(svg))
                    self.assertEqual(slices(svg), [])
                    self.assertEqual(alt(svg), "Language stack: No languages to show")

    def test_long_names_stay_inside_the_card_in_every_theme(self):
        languages = {LONG: 10, LONG + " Either": 9, "Jupyter Notebook": 8, "Python": 7, "Go": 1}
        for theme in snapshots.THEMES:
            for layout in NEW_LAYOUTS:
                with self.subTest(theme=theme, layout=layout):
                    card = measure.Card(draw(layout, languages, theme), theme)
                    self.assertEqual(card.outside_the_card(), [])
                    self.assertEqual(card.collisions(), [])

    def test_the_percentages_fill_their_shares_of_the_ring(self):
        portions = generator().portions([0.999, 0.001], 360, 5)
        self.assertAlmostEqual(sum(portions), 360)
        self.assertEqual(portions[1], 5)
        counts = generator().whole_portions([0.5, 0.3, 0.2 - 0.001, 0.001], 36, 1)
        self.assertEqual(sum(counts), 36)
        self.assertEqual(counts[-1], 1)


class OptionTest(unittest.TestCase):
    def test_an_unknown_layout_stops_the_run_and_says_which_exist(self):
        data = support.load_fixture("small")
        data["config"]["languages_layout"] = "donuts"
        with self.assertRaises(SystemExit) as stopped:
            support.run_generator(data)
        message = str(stopped.exception.code)
        self.assertIn("languages_layout", message)
        for layout in ("bars", "compact", "donut"):
            self.assertIn(layout, message)
        self.assertRegex(message, re.compile("did you mean", re.I))


if __name__ == "__main__":
    unittest.main()
