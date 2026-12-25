"""Header bands ("header_style"), the typed line ("typing") and the footer.

The cards of the 13 themes are drawn by calling the builders of an already generated run, with other
options: one full run per theme is enough for every combination.
"""
import functools
import html
import itertools
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from tests import long_profile, measure, snapshots, support

SHAPES = ("wave", "slice", "rounded")
LINES = ["I build things for the command line", "Learning Go, one bug at a time", "x" * 40]
FETCH = [["os", "Example OS"], ["editor", "Ed"], ["shell", "sh"]]
DARK = "@media (prefers-color-scheme:dark){.bn1"
SVG = measure.SVG


@functools.lru_cache(maxsize=None)
def generator(theme):
    """The module of a finished run: its ctx keeps the theme, the texts and the colors."""
    return snapshots.result(f"theme-{theme}").module


def config(theme, **changes):
    cfg = {**generator(theme).option_defaults(), **support.load_fixture("small")["config"], "theme": theme}
    cfg.update(changes)
    return cfg


def header(theme, **changes):
    return generator(theme).build_header(config(theme, **changes))["header.svg"]


def footer(theme, **changes):
    return generator(theme).build_footer(config(theme, **{"footer": True, **changes}))["footer.svg"]


def run_small(files=None, **changes):
    data = support.load_fixture("small")
    data["config"].update(changes)
    return support.run_generator(data, files)


def stopped_by(**changes):
    """The message of a run that profile.json stops."""
    files = changes.pop("files", None)
    try:
        run_small(files, **changes)
    except SystemExit as error:
        return str(error.code)
    raise AssertionError("the run did not stop")


# ── colors, measured apart from the generator ──
def luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def contrast(a, b):
    low, high = sorted((luminance(a), luminance(b)))
    return (high + 0.05) / (low + 0.05)


def band_palettes(svg):
    """[(first stop, second stop, ink)] of a card: light and dark, or the only one."""
    number = r"(#[0-9a-f]{6})"
    return re.findall(rf"\.bn1\{{stop-color:{number}\}}\.bn2\{{stop-color:{number}\}}\.bnr text[^{{]*\{{fill:{number}", svg)


def lowest_contrast(start, end, ink):
    """Along the gradient, at 101 points."""
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (start, end))
    return min(contrast("#" + "".join(f"{round(x + (y - x) * i / 100):02x}" for x, y in zip(a, b)), ink)
               for i in range(101))


# ── geometry of the band ──
def path_points(d):
    """The points of an absolute path of the generator (M, H, V, L, C) or of a panel with cut corners."""
    x = y = 0.0
    points = []
    for command, rest in re.findall(r"([MHVLChv])([^A-Za-z]*)", d):
        values = [float(v) for v in re.findall(r"-?[\d.]+", rest)]
        if command in "HVhv":
            base = (x if command == "h" else y) if command in "hv" else 0
            x, y = (base + values[0], y) if command in "Hh" else (x, base + values[0])
            points.append((x, y))
        else:
            for x, y in zip(values[::2], values[1::2]):
                points.append((x, y))
    return points


def band_boxes(svg):
    """(x0, y0, x1, y1) of each layer of the band; the last one is the front."""
    out = []
    for e in ET.fromstring(svg).iter():
        if e.tag == SVG + "path" and "M" in e.get("d", "") and (e.get("fill") == "url(#bn)" or e.get("class") in ("ac", "t2", "track", "hi", "sh")):
            xs, ys = zip(*path_points(e.get("d")))
            out.append((min(xs), min(ys), max(xs), max(ys)))
        elif e.tag == SVG + "rect" and e.get("fill") == "url(#bn)":
            x, y, w, h = (float(e.get(k)) for k in ("x", "y", "width", "height"))
            out.append((x, y, x + w, y + h))
    return out


def front_edge(svg):
    """The points of the front layer."""
    for e in ET.fromstring(svg).iter():
        if e.get("fill") == "url(#bn)":
            if e.tag == SVG + "path":
                return path_points(e.get("d"))
            x, y, w, h = (float(e.get(k)) for k in ("x", "y", "width", "height"))
            return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    raise AssertionError("no band")


def texts(svg, theme, inside):
    """measure.Text of the texts inside the band group, or outside it."""
    root = ET.fromstring(svg)
    group = next(e for e in root.iter(SVG + "g") if e.get("class") == "bnr")
    held = set(group.iter(SVG + "text"))
    return [measure.Text(e, theme) for e in root.iter(SVG + "text") if (e in held) == inside]


class DefaultTest(unittest.TestCase):
    def test_nothing_changes_without_the_options(self):
        """The references of the other scenarios prove the bytes; this one says why."""
        for theme in snapshots.THEMES:
            run = snapshots.result(f"theme-{theme}")
            self.assertNotIn("assets/footer.svg", run.outputs)
            self.assertNotRegex(run.svg("header.svg"), r'\.bn1|class="bnr"|url\(#bn\)|@keyframes w')
            self.assertEqual(header(theme), run.svg("header.svg"))


class ColorTest(unittest.TestCase):
    def test_text_can_be_read_on_the_whole_gradient_in_every_theme(self):
        for theme in snapshots.THEMES:
            for svg in (header(theme, header_style="wave"), footer(theme)):
                palettes = band_palettes(svg)
                self.assertEqual(len(palettes), 1 if theme in snapshots.FIXED_THEMES else 2, theme)
                for palette in palettes:
                    self.assertGreaterEqual(lowest_contrast(*palette), 4.5, (theme, palette))

    def test_text_can_be_read_with_any_accent(self):
        """Hues all around, from almost black to almost white, on light, dark and middle windows."""
        module = generator("terminal")
        colors = ["#%02x%02x%02x" % c for c in itertools.product((0, 64, 128, 192, 255), repeat=3)]
        windows = [("#ffffff", "#24292f", False), ("#0d1117", "#e6edf3", True), ("#808080", "#777777", False),
                   (None, "rebeccapurple", False), ("gold", None, True)]
        for color, (background, text, dark) in itertools.product(colors, windows):
            palette = module.band_colors(color, background, text, dark)
            self.assertGreaterEqual(lowest_contrast(*palette), 4.5, (color, background, text, palette))

    def test_a_custom_accent_colors_the_gradient(self):
        """Scenario "Custom accent" of the spec."""
        svg = run_small(header_style="wave", accent={"light": "#b01060", "dark": "#7a1fa2"}).svg("header.svg")
        (light, *_), (dark, *_) = band_palettes(svg)
        self.assertEqual((light, dark), ("#b01060", "#7a1fa2"))
        self.assertIn(".ac{fill:#b01060}", svg)
        self.assertRegex(svg, r'<path d="[^"]+" class="ac" fill-opacity')  # and the layers behind it

    def test_an_accent_without_enough_contrast_keeps_its_hue(self):
        module = generator("terminal")
        start, _, ink = module.band_colors("#7dcfff", "#0f1117", "#c0caf5", True)
        self.assertNotEqual(start, "#7dcfff")
        red, green, blue = module.rgb(start)
        self.assertTrue(red < green < blue, start)
        self.assertEqual(ink, "#c0caf5")
        for color in ("#ffd400", "#ff6600"):  # bright on a light window: the ink turns dark instead
            self.assertEqual(module.band_colors(color, "#ffffff", "#24292f", False)[::2], (color, "#24292f"))

    def test_rgb_and_hsl(self):
        rgb = generator("terminal").rgb
        for value, expected in {"#f60": (255, 102, 0), "#FF6600": (255, 102, 0), "rgb(255, 102, 0)": (255, 102, 0),
                                "rgba(100%, 40%, 0%, .5)": (255, 102, 0), "hsl(24, 100%, 50%)": (255, 102, 0),
                                "hsl(0, 0%, 0%)": (0, 0, 0)}.items():
            self.assertEqual(tuple(round(c) for c in rgb(value)), expected, value)
        for value in ("gold", "rgb(1)", "#12345", ""):
            self.assertIsNone(rgb(value), value)

    def test_fixed_palettes(self):
        self.assertEqual(band_palettes(header("classic", header_style="slice"))[0][0], "#000080")
        start, end, ink = band_palettes(header("handheld", header_style="wave"))[0]
        self.assertEqual((start, end, ink), ("#0f380f", "#0f380f", "#9bbc0f"))  # no gradient, only its greens
        self.assertEqual(band_palettes(header("crt", header_style="wave"))[0][0], "#ffb000")

    def test_overrides_and_color_scheme(self):
        run = run_small(header_style="wave", theme_overrides={
            "color_scheme": "dark", "dark": {"background": "#000000", "text": "#fafafa"}})
        svg = run.svg("header.svg")
        self.assertNotIn("prefers-color-scheme", svg)
        self.assertEqual([ink for _, _, ink in band_palettes(svg)], ["#fafafa"])
        svg = run_small(header_style="wave", theme_overrides={"color_scheme": "light"}).svg("header.svg")
        self.assertNotIn("prefers-color-scheme", svg)
        self.assertEqual([ink for _, _, ink in band_palettes(svg)], ["#fbfbf8"])
        self.assertIn(DARK, snapshots.result("banner-wave").svg("header.svg"))

    def test_the_report_measures_the_gradient_after_the_css_of_the_user(self):
        report = run_small(header_style="wave", theme_overrides={"css": ".bn2{stop-color:#eeeeee}"}).stdout
        self.assertRegex(report, r"contrast: light: text #fbfbf8 on the banner \(#[0-9a-f]{6} to #eeeeee\) goes down to 1\.\d:1")
        self.assertIn("contrast: dark: text", report)
        self.assertIn("no problems found", snapshots.result("banner-wave").stdout)
        self.assertNotIn("banner", run_small(theme_overrides={"css": ".bn2{stop-color:#eeeeee}"}).stdout)


class ShapeTest(unittest.TestCase):
    def cases(self):
        for theme, shape in itertools.product(snapshots.THEMES, SHAPES):
            for lang, extra in (("en", {}), ("es", {"fetch": FETCH, "typing": LINES})):
                with self.subTest(theme=theme, shape=shape, extra=sorted(extra)):
                    yield theme, shape, dict(extra, lang=lang)

    def check(self, svg, theme, shape, up=False):
        card = measure.Card(svg, theme)
        self.assertEqual((card.outside_the_card(), card.outside_their_box(), card.collisions()), ([], [], []))
        x0, y0, x1, y1 = band_boxes(svg)[-1]
        layers = band_boxes(svg)
        for left, top, right, bottom in layers:
            self.assertGreaterEqual(left, measure.MARGIN)
            self.assertLessEqual(right, card.width - measure.MARGIN)
            self.assertGreaterEqual(top, measure.MARGIN)
            self.assertLessEqual(bottom, card.height - measure.MARGIN)
        shaped = [y for x, y in front_edge(svg) if y != (y1 if up else y0)]
        if shape == "rounded":
            shaped = [y0 if up else y1]
        near = max(shaped) if up else min(shaped)  # the part of the edge closest to the texts
        for text in texts(svg, theme, inside=True):
            where = f"{theme} {shape} {text}"
            self.assertGreaterEqual(text.left, x0 + 4, where)
            self.assertLessEqual(text.right, x1 - 4, where)
            self.assertGreaterEqual(text.y - 0.75 * text.size, near if up else y0, where)
            self.assertLessEqual(text.y + 0.25 * text.size, y1 if up else near, where)
        return layers

    def test_header_texts_stay_on_the_band_and_the_rest_off_it(self):
        for theme, shape, changes in self.cases():
            svg = header(theme, header_style=shape, **changes)
            layers = self.check(svg, theme, shape)
            lowest, right = max(box[3] for box in layers), max(box[2] for box in layers)
            for text in texts(svg, theme, inside=False):
                if text.y > measure.MARGIN + 28 and text.left < right and text.left > 40:  # not the title or the gutter
                    self.assertGreater(text.y - 0.8 * text.size, lowest, text)

    def test_long_names_and_roles_do_not_leave_the_band(self):
        for theme, shape in itertools.product(snapshots.THEMES, SHAPES):
            with self.subTest(theme=theme, shape=shape):
                svg = header(theme, header_style=shape, name=long_profile.NAME, role=long_profile.ROLE, fetch=FETCH)
                self.check(svg, theme, shape)

    def test_footer(self):
        for theme, shape in itertools.product(snapshots.THEMES, SHAPES + ("default",)):
            for name in ("Nova Testfield", long_profile.NAME + " & Company, of the far north"):
                with self.subTest(theme=theme, shape=shape, name=name):
                    self.check(footer(theme, header_style=shape, name=name), theme, shape, up=True)

    def test_a_portrait_is_drawn_over_the_band(self):
        svg = snapshots.result("banner-rounded").svg("header.svg")
        self.assertLess(svg.index("url(#bn)"), svg.index("<image"))
        self.assertLess(svg.index("<image"), svg.index('class="bnr"'))

    def test_the_fetch_panel_stays_off_the_band(self):
        for theme in snapshots.THEMES:
            svg = header(theme, header_style="wave", fetch=FETCH)
            right = max(box[2] for box in band_boxes(svg))
            panel = [t for t in texts(svg, theme, inside=False) if t.text in ("os", "editor", "shell")]
            self.assertEqual(len(panel), 3)
            self.assertTrue(all(t.left > right for t in panel), theme)

    def test_size(self):
        for theme, shape in itertools.product(snapshots.THEMES, SHAPES):
            self.assertLess(len(header(theme, header_style=shape)) - len(header(theme)), 6000, (theme, shape))
        many = header("terminal", typing=[c * 40 for c in "abcde"])
        self.assertLess(len(many), 24000)


class TypingTest(unittest.TestCase):
    def test_one_line_at_a_time_and_the_first_one_when_still(self):
        """Scenario "Reduced motion" of the spec, and viewers that run no animation."""
        for theme in snapshots.THEMES:
            svg = header(theme, typing=LINES)
            with self.subTest(theme):
                self.assertNotRegex(svg, r"<animate|<set|<script")
                plain = re.sub(r"@media \(prefers-reduced-motion:reduce\)\{.*?\}\}|@keyframes \w+\{(?:[^{}]*\{[^{}]*\})*\}", "", svg)
                hidden = re.search(r"([^{}]*)\{font-size:0\}", plain).group(1)  # without any animation
                self.assertEqual(hidden, ".w1 tspan tspan,.w2 tspan tspan")
                stop = re.search(r"@media \(prefers-reduced-motion:reduce\)\{([^{}]*)\{animation:none\}\}", svg).group(1)
                self.assertEqual(stop, ".w0 tspan,.w1 tspan,.w2 tspan,.wc")
                self.assertEqual(generator(theme).motion_reasons(svg.encode()), set())

    def timeline(self, svg):
        """Reads the CSS back: at(ms) gives the visible text of each line."""
        turns = {}
        for name, body in re.findall(r"@keyframes w(\d+)\{((?:[^{}]*\{[^{}]*\})*)\}", svg):
            total = int(re.search(rf"animation:w{name} (\d+)ms step-end infinite", svg).group(1))
            turns[int(name)] = [(float(p) / 100 * total, size != "0") for p, size in re.findall(r"([\d.]+)%\{font-size:(\w+)\}", body)]
        delays = {int(i): (float(a) * 1000, float(b) * 1000) for i, a, b in re.findall(
            r"tspan\.i(\d+)\{animation-delay:(-?[\d.]+)s\}\.i\1 tspan\{animation-delay:(-?[\d.]+)s\}", svg)}
        lines = [["".join(c.itertext()) for c in e] for e in ET.fromstring(svg).iter(SVG + "tspan")
                 if re.fullmatch(r"w\d+", e.get("class", ""))]

        def on(n, ms):
            return [state for start, state in turns[n] if start <= ms % total][-1]

        def at(ms):
            return ["".join(c for i, c in enumerate(line)
                            if all(on(n, ms - delay) for delay in delays.get(i, (0, 0)))) for n, line in enumerate(lines)]

        return total, lines, at

    def test_the_animation_types_and_erases_each_line_in_turn(self):
        for typing in (LINES, ["y" * 40, "z"], ["ab", "cd"], [c * 40 for c in "abcde"], ["Hi 👋🏽", "José", "🇨🇱 🍵"]):
            total, lines, at = self.timeline(header("terminal", typing=typing))
            full = ["".join(line) for line in lines]
            self.assertEqual(full, typing)
            complete = dict.fromkeys(full, 0)
            for ms in range(3, total, 35):
                seen = at(ms)
                shown = [text for text in seen if text]
                self.assertLessEqual(len(shown), 1, (ms, seen))
                for text, whole in zip(seen, full):
                    self.assertTrue(whole.startswith(text), (ms, text))
                    complete[whole] += 35 if text == whole else 0
            for whole, ms in complete.items():
                self.assertGreaterEqual(ms, 1750, f"{whole} is complete for {ms} ms only")

    def test_a_single_line_is_typed_once(self):
        svg = snapshots.result("typing-crt").svg("header.svg")
        self.assertIn("@keyframes w0{from{font-size:0}}", svg)
        self.assertNotRegex(svg, r"animation:w0[^;}]*infinite")
        self.assertIn("(prefers-reduced-motion:reduce){.w0 tspan,.wc{animation:none}}", svg)

    def test_there_is_one_cursor(self):
        for theme in snapshots.THEMES:
            svg = header(theme, typing=LINES)
            self.assertEqual(svg.count('class="wc ac"'), 1)
            self.assertNotRegex(svg, r'class="cur"|<rect[^>]*fill-opacity="\.85"', theme)

    def test_characters_a_person_would_type_at_once(self):
        split = generator("terminal").characters
        self.assertEqual(split(" a  é\n👩‍💻👋🏽🇨🇱🇵🇪☕️"), ["a", " ", "é", " ", "👩‍💻", "👋🏽", "🇨🇱", "🇵🇪", "☕️"])
        self.assertEqual(split("e\u0301x"), ["e\u0301", "x"])

    def test_text_is_escaped(self):
        nasty = ['</style><b>"&amp;\'', "{} @media }}", "日本語 🎉"]
        run = run_small(header_style="wave", typing=nasty, footer='<i> & "you"')
        for name in ("header.svg", "footer.svg"):
            root = ET.fromstring(run.svg(name))
            self.assertFalse([e for e in root.iter() if e.tag in (SVG + "b", SVG + "i")])
        text = "".join(ET.fromstring(run.svg("header.svg")).itertext())
        for line in nasty:
            self.assertIn(line, text)
        readme = run.text("README.md")
        self.assertIn(html.escape(nasty[0], quote=True), readme)
        self.assertIn('alt="&lt;i&gt; &amp; &quot;you&quot; · github.com/fixture-small-user"', readme)

    def test_alt_text(self):
        readme = snapshots.result("banner-wave").text("README.md")
        self.assertIn("breaks along the way. I build things for the command line · Learning Go, one bug at a time · Ask me", readme)
        run = run_small(typing=[c * 40 for c in "abcde"], bio="word " * 70)
        alt = re.search(r'header\.svg[^>]*alt="([^"]*)"', run.text("README.md")).group(1)
        self.assertLessEqual(len(alt), 450)
        self.assertTrue(alt.endswith("a" * 40), alt)

    def test_limits(self):
        self.assertIn("typing: at most 5 item(s) fit, it has 6.", stopped_by(typing=["a"] * 6))
        self.assertIn("typing[1]: it has 41 characters; use at most 40", stopped_by(typing=["ok", "a" * 41]))
        for bad in ("", "   ", "two\nlines", "bell\u0007"):
            self.assertIn('typing[0]: ', stopped_by(typing=[bad]))
        self.assertIn("typing[0]: use text", stopped_by(typing=[3]))
        self.assertIn("typing: use a list", stopped_by(typing="a line"))
        self.assertIn("header_style: unknown value 'wabe'; use one of: default, wave, slice, rounded. Did you mean 'wave'",
                      stopped_by(header_style="wabe"))
        self.assertEqual(len(ET.fromstring(run_small(typing=["👩‍💻" * 40]).svg("header.svg"))) > 0, True)

    def test_a_line_that_does_not_fit_beside_the_portrait(self):
        files = {"data/p.png": support.png(400, 500)}
        message = stopped_by(files=files, portrait="data/p.png", portrait_width=600, typing=["ok", "a" * 40])
        self.assertRegex(message, r"typing\[1\]: it does not fit beside the portrait; write at most \d+ characters \(it has 40\)")
        fits = int(re.search(r"at most (\d+)", message).group(1))
        for theme in snapshots.THEMES:
            message = stopped_by(files=files, portrait="data/p.png", portrait_width=600, typing=["a" * 40], theme=theme)
            self.assertIn("at most", message)
            size = generator(theme).typed_size(["a" * fits], 15, 840 - 6 - 12 - 600 - 12 - 46 - 20)
            self.assertGreaterEqual(size, 11, theme)
        svg = run_small(files, portrait="data/p.png", portrait_width=600, typing=["a" * fits]).svg("header.svg")
        line = next(t for t in measure.Card(svg, "terminal").texts if "aaa" in t.text)
        self.assertLess(line.right, 840 - 6 - 12 - 600)

    def test_a_broken_portrait_is_reported_once(self):
        message = stopped_by(portrait="data/none.png", typing=["a" * 40])
        self.assertIn("has 1 error", message)


class FooterTest(unittest.TestCase):
    def test_place_and_texts(self):
        readme = run_small(footer=True, credits=["Art by someone"],
                           extra_sections=[{"heading": "Talks", "html": "<p>one</p>"}]).text("README.md")
        order = [readme.index(piece) for piece in ("<p>one</p>", "assets/footer.svg", "Art by someone", "made-with.svg")]
        self.assertEqual(order, sorted(order))
        self.assertIn('alt="Nova Testfield · github.com/fixture-small-user"', readme)
        self.assertIn('alt="Gracias por la visita · github.com/fixture-small-user"',
                      snapshots.result("banner-slice-classic-es").text("README.md"))

    def test_with_the_habits_card_the_footer_closes(self):
        run = run_small(coding_habits=True, timezone="-03:00", header_style="wave", typing=LINES, footer=True)
        readme = run.text("README.md")
        order = [readme.index(f"assets/{name}") for name in ("header.svg", "consistency-signal.svg", "coding-habits.svg",
                                                             "footer.svg", "made-with.svg")]
        self.assertEqual(order, sorted(order))
        for name, svg in run.svgs().items():
            with self.subTest(name):
                ET.fromstring(svg)
        self.assertIn("no problems found", run.stdout)

    def test_an_empty_text_stops(self):
        for bad in ("", "  ", 3, ["x"]):
            self.assertIn("footer", stopped_by(footer=bad))

    def test_turned_off_the_image_goes_only_if_it_is_ours(self):
        data = support.load_fixture("small")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data").mkdir()
            image = root / "assets" / "footer.svg"

            def run(value):
                data["config"]["footer"] = value
                (root / "data" / "profile.json").write_text(support.json.dumps(data["config"]), encoding="utf-8")
                support.run_in(root, data)
                return (root / "README.md").read_text(encoding="utf-8")

            self.assertIn("footer.svg", run(True))
            self.assertTrue(image.is_file())
            for off in (False, None):
                self.assertNotIn("footer.svg", run(off))
                self.assertFalse(image.exists())
            image.write_text("<svg>mine</svg>", encoding="utf-8")
            self.assertNotIn("footer.svg", run(False))
            self.assertEqual(image.read_text(encoding="utf-8"), "<svg>mine</svg>")


if __name__ == "__main__":
    unittest.main()
