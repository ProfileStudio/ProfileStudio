"""Toolkit logos: names, cache, untrusted content, the token, colors and pill widths. No network."""
import html
import io
import json
import re
import unittest
import urllib.error
from unittest import mock

from profilestudio.icons import ICON_VERSION, icon_slug
from tests import font_widths, measure, snapshots, support

TOOLKIT = [{"label": "Tools", "items": ["Python", "MyInternalTool", "Django", "Next.js"]}]
KNOWN = ("python", "django", "nextdotjs")


def run(mode=True, theme="terminal", items=None, **kwargs):
    data = support.load_fixture("small")
    groups = [{"label": "Tools", "items": items}] if items else TOOLKIT
    data["config"].update(toolkit=groups, toolkit_icons=mode, theme=theme)
    return support.run_generator(data, **kwargs)


def logos(result):
    return re.findall(r'<path transform="[^"]*" d="([^"]*)" class="[\w-]+ si-([a-z0-9_]+)"/>',
                      result.svg("toolkit.svg"))


def cached(result, slug):
    return json.loads(result.cache[f"data/icons/{slug}.json"])


def entry(path="M1 1h2z", color="123456", version=ICON_VERSION):
    return json.dumps({"version": version, "hex": color, "d": path}).encode()


class NameTest(unittest.TestCase):
    def test_common_spellings(self):
        for name, slug in {
            "Node.js": "nodedotjs", "node": "nodedotjs", "C++": "cplusplus", "PostgreSQL": "postgresql",
            "Postgres": "postgresql", "Tailwind CSS": "tailwindcss", "GitHub Actions": "githubactions",
            "ASP.NET Core": "dotnet", "Java": "openjdk", "  Apache   Kafka ": "apachekafka", ".NET": "dotnet",
            "VS Code": "vscode",  # not in the release: the pill stays as text
        }.items():
            with self.subTest(name):
                self.assertEqual(icon_slug(name), slug)

    def test_names_that_would_show_another_brand_have_none(self):
        for name in ("C#", "Shell", "Make", "Q#"):
            with self.subTest(name):
                self.assertIsNone(icon_slug(name))

    def test_a_slug_cannot_leave_the_cache_folder(self):
        for name in ("../../x", "a/b", "a\\b", "C:", "~", "con", "NUL", "com1", "x" * 65, "", "✨"):
            with self.subTest(name):
                self.assertRegex(icon_slug(name) or "none", r"^[a-z0-9_]{1,64}$")
                self.assertNotIn(icon_slug(name), ("con", "nul", "com1"))


class CacheTest(unittest.TestCase):
    def test_known_names_show_a_logo_and_unknown_ones_text(self):
        result = run()
        self.assertEqual([slug for _, slug in logos(result)], list(KNOWN))
        self.assertIn(">MyInternalTool</text>", result.svg("toolkit.svg"))
        self.assertEqual(cached(result, "python"), {"version": ICON_VERSION, "hex": "3776AB",
                                                    "d": support.fake_path("python")})
        self.assertEqual(cached(result, "myinternaltool"), {"version": ICON_VERSION, "absent": True})

    def test_only_the_icons_of_the_profile_are_downloaded(self):
        fake = support.FakeIcons()
        run(icons=fake)
        self.assertEqual([u.rsplit("/", 1)[1] for u in fake.urls],
                         ["simple-icons.json", "python.svg", "django.svg", "nextdotjs.svg"])
        self.assertTrue(all(f"/simple-icons@{ICON_VERSION}/" in u for u in fake.urls))

    def test_the_second_run_needs_no_network(self):
        first = run()
        offline = support.FakeIcons(error=urllib.error.URLError("offline"))
        second = run(files=first.cache, icons=offline)
        self.assertEqual(offline.urls, [])
        self.assertEqual(second.outputs["assets/toolkit.svg"], first.outputs["assets/toolkit.svg"])
        self.assertNotIn("warning", second.stdout)

    def test_a_network_failure_keeps_the_text_and_is_not_remembered(self):
        errors = (urllib.error.URLError("offline"), TimeoutError(),
                  urllib.error.HTTPError("u", 503, "down", {}, None))
        for error in errors:
            with self.subTest(error=type(error).__name__):
                fake = support.FakeIcons(error=error)
                result = run(icons=fake)
                self.assertEqual((logos(result), result.cache), ([], {}))
                self.assertIn("icons not downloaded", result.stdout)
                self.assertEqual(len(fake.urls), 1)

    def test_an_unreadable_index_is_not_taken_for_no_icons(self):
        for body in (b"not json", b"[]", b"{}", b"3"):
            with self.subTest(body):
                result = run(icons=lambda url, limit: body)
                self.assertEqual((logos(result), result.cache), ([], {}))

    def test_another_version_is_downloaded_again(self):
        result = run(files={"data/icons/python.json": entry(version="1.0.0")})
        self.assertEqual(cached(result, "python")["version"], ICON_VERSION)
        self.assertEqual(logos(result)[0], (support.fake_path("python"), "python"))


class UntrustedContentTest(unittest.TestCase):
    HOSTILE = ('M0 0"/><script>alert(1)</script>', 'M0 0" onload="x', "url(#a)", "", "M" + "1" * 100_001)

    def test_a_tampered_cache_file_is_replaced(self):
        bad = [entry(path) for path in self.HOSTILE] + [
            entry(color='red"/><script>'), entry(color="12345"), b"\xff\xfe", b"[1]", b"{}", b"[" * 100_000,
            json.dumps({"version": ICON_VERSION, "hex": "123456", "d": 5}).encode()]
        for content in bad:
            with self.subTest(content[:60]):
                result = run(files={"data/icons/python.json": content})
                self.assertEqual(logos(result)[0], (support.fake_path("python"), "python"))
                self.assertNotIn("script", result.svg("toolkit.svg"))

    def test_a_hostile_download_is_not_used_or_saved(self):
        wrap = '<svg xmlns="http://www.w3.org/2000/svg">{}</svg>'.format
        cases = [wrap(f'<path d="{path}"/>') for path in self.HOSTILE[1:]] + [
            wrap('<path d="M0 0z"/><path d="M1 1z"/>'), wrap('<path onload="x" d="M0 0z"/>'),
            wrap("<script>alert(1)</script>")]
        for svg in cases:
            with self.subTest(svg[:80]):
                result = run(icons=support.FakeIcons(svg=lambda slug: svg))
                self.assertEqual(logos(result), [])
                self.assertEqual(list(result.cache), ["data/icons/myinternaltool.json"])
                self.assertIn("warning: icon not used", result.stdout)

    def test_only_the_path_of_the_svg_is_kept(self):
        svg = '<svg onload="evil()"><script>evil()</script><path d="M2 2h3z"/></svg>'
        result = run(icons=support.FakeIcons(svg=lambda slug: svg))
        self.assertEqual(logos(result)[0], ("M2 2h3z", "python"))
        self.assertNotIn("evil", result.svg("toolkit.svg"))


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class TokenTest(unittest.TestCase):
    def test_icon_requests_do_not_carry_the_token(self):
        fake = support.FakeIcons()
        requests = []

        def urlopen(req, timeout=None):
            requests.append(req)
            return _Response(fake(req.full_url, 0))

        result = run(icons=False, urlopen=urlopen)
        self.assertEqual(len(logos(result)), len(KNOWN))
        self.assertEqual(len(requests), 4)
        for req in requests:
            with self.subTest(req.full_url):
                self.assertTrue(req.full_url.startswith("https://cdn.jsdelivr.net/npm/simple-icons@"))
                self.assertEqual(dict(req.header_items()), {"User-agent": "profile-cards"})
                self.assertNotIn(support.FAKE_TOKEN, repr(vars(req)))

    def test_an_oversized_answer_is_refused(self):
        result = run(icons=False, urlopen=lambda req, timeout=None: _Response(b" " * 5_000_000))
        self.assertEqual(logos(result), [])
        self.assertIn("answer too large", result.stdout)


class OptionTest(unittest.TestCase):
    def test_false_draws_text_only_and_downloads_nothing(self):
        fake = support.FakeIcons()
        result = run(False, icons=fake)
        self.assertEqual((logos(result), fake.urls, result.cache), ([], [], {}))

    def test_other_values_stop_the_run(self):
        for value in ("yes", 1, None, "Brand"):
            with self.subTest(value=value), mock.patch("sys.stdout", io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    run(value)
                self.assertIn("toolkit_icons", caught.exception.code)

    def test_monochrome_logos_have_the_color_of_their_label(self):
        for theme in snapshots.THEMES:
            with self.subTest(theme=theme):
                svg = run(theme=theme).svg("toolkit.svg")
                label = re.search(r'class="[mf] (\w+)"[^>]*>(?:&quot;)?Python(?:&quot;)?<', svg).group(1)
                self.assertIn(f'class="{label} si-python"', svg)
                self.assertNotRegex(svg, r"\.si-\w")


class BrandTest(unittest.TestCase):
    def rules(self, svg, scheme):
        block = re.search(r"@media \(prefers-color-scheme:%s\)\{((?:\.si-\w+\{[^}]*\})+)\}" % scheme, svg)
        return set(re.findall(r"\.si-(\w+)", block.group(1))) if block else set()

    def test_colors_that_cannot_be_read_give_way_to_the_text_color(self):
        items = ["Django", "Next.js", "Linux", "Python", "White"]
        svg = run("brand", items=items).svg("toolkit.svg")
        light, dark = self.rules(svg, "light"), self.rules(svg, "dark")
        self.assertEqual(light, {"django", "nextdotjs", "python"})  # not yellow or white on a light pill
        self.assertEqual(dark, {"linux", "python", "white"})        # not dark green or black on a dark one
        self.assertIn(".si-python{fill:#3776AB}", svg)

    def test_every_theme(self):
        for theme in snapshots.THEMES:
            with self.subTest(theme=theme):
                svg = run("brand", theme).svg("toolkit.svg")
                self.assertEqual(bool(re.search(r"\.si-\w", svg)), theme not in ("handheld", "crt"))

    def test_a_forced_scheme_has_unconditional_rules(self):
        data = support.load_fixture("small")
        data["config"].update(toolkit=TOOLKIT, toolkit_icons="brand",
                              theme_overrides={"color_scheme": "dark"})
        svg = support.run_generator(data).svg("toolkit.svg")
        self.assertNotIn("prefers-color-scheme", svg)
        self.assertIn(".si-python{", svg)
        self.assertNotIn(".si-nextdotjs{", svg)


class WidthTest(unittest.TestCase):
    ITEMS = ["Python", "Google Cloud Platform", "Elasticsearch", "PostgreSQL", "GitHub Actions", "Go",
             "Spring Boot", "ASP.NET Core", "Kubernetes", "Tailwind CSS", "Docker", "React"]

    def test_logo_and_label_fit_in_every_theme(self):
        for theme in snapshots.THEMES:
            with self.subTest(theme=theme):
                svg = run(theme=theme, items=self.ITEMS).svg("toolkit.svg")
                card = measure.Card(svg, theme)
                chips = [tuple(map(float, found)) for found in re.findall(
                    r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="(24)"[^>]*class="chip"', svg)]
                self.assertEqual(len(chips), len(self.ITEMS))
                self.assertEqual((card.outside_the_card(), card.outside_their_box(), card.collisions()), ([], [], []))
                for x, y, w, h in chips:
                    self.assertLessEqual(x + w, card.width - 6)

    COMMON = ["MongoDB", "MQTT", "MySQL", "C++", "PostgreSQL", "JavaScript", "TypeScript", "GitHub Actions",
              "Tailwind CSS", "Next.js", "NumPy", "Kubernetes", "WordPress", ".NET", "Illustrator"]

    def test_the_text_after_a_logo_ends_near_the_right_edge(self):
        """Measured with real font widths: 9 px on the left, about as much on the right."""
        icons = support.FakeIcons({icon_slug(name): "123456" for name in self.COMMON})
        for theme in snapshots.THEMES:
            svg = run(theme=theme, items=self.COMMON, icons=icons).svg("toolkit.svg")
            pills = re.findall(r'<rect x="[\d.]+" y="[\d.]+" width="([\d.]+)" height="24"[^>]*class="chip"'
                               r'.*?<path transform="translate\(([\d.]+) [^>]*/><text x="([\d.]+)"[^>]*>([^<]*)<', svg)
            starts = [float(x) for x in re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="[\d.]+" height="24"'
                                                   r'[^>]*class="chip"', svg)]
            self.assertEqual((len(pills), len(starts)), (len(self.COMMON), len(self.COMMON)), theme)
            windows, elsewhere = font_widths.PILL_FONTS[theme]
            for left, (width, _, text_x, text) in zip(starts, pills):
                text = html.unescape(text)
                with self.subTest(theme=theme, text=text):
                    end = lambda font: left + float(width) - float(text_x) - font_widths.width(text, font)
                    self.assertGreaterEqual(end(windows), 5)
                    self.assertLessEqual(end(windows), 13.5)
                    self.assertGreaterEqual(end(elsewhere), 2)

    def test_pills_with_a_logo_are_wider(self):
        def widths(mode):
            svg = run(mode, items=["Python"]).svg("toolkit.svg")
            return float(re.search(r'width="([\d.]+)" height="24" rx="4" class="chip"', svg).group(1))

        self.assertGreater(widths(True) - widths(False), 10)


if __name__ == "__main__":
    unittest.main()
