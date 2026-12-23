"""Contact links: the README row, the buttons in every theme, what is rejected and what is deleted."""
import functools
import unicodedata
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

from profilestudio.cards.links import LINK_MARK, LINK_SLUGS, LINK_TYPES
from tests import font_widths, snapshots, support

SVG = "{http://www.w3.org/2000/svg}"
MARGIN = 6
BRANDS = [LINK_SLUGS.get(kind, kind) for kind, (_, generic) in LINK_TYPES.items() if not generic]
EVERY_TYPE = [{"type": kind, "url": f"https://example.com/{kind}"} for kind in LINK_TYPES]
WIDE = [{"type": "link", "url": "https://example.com/w", "label": "WWWWWWWWWWWWWWWWWWWWWWWW"},
        {"type": "link", "url": "https://example.com/i", "label": "i"},
        {"type": "email", "url": "mailto:someone@example.com", "label": "Escríbeme a mi correo"}]


def run(links, theme="terminal", config=None, **kwargs):
    data = support.load_fixture("small")
    data["config"].update({"links": links, "theme": theme, "toolkit_icons": False}, **(config or {}))
    kwargs.setdefault("icons", support.FakeIcons({slug: "336699" for slug in BRANDS}))
    return support.run_generator(data, **kwargs)


@functools.lru_cache(maxsize=None)
def themed(theme):
    """Every type and the widest labels, drawn once per theme."""
    return run(EVERY_TYPE + WIDE, theme)


class Anchors(HTMLParser):
    """[(attributes of <a>, attributes of its <img>)] of the row of links, and any text inside an <a>."""

    def __init__(self, readme):
        super().__init__()
        self.open, self.found, self.text_inside = None, [], ""
        self.feed(readme)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.open = dict(attrs)
        elif tag == "img" and self.open and "assets/social-" in dict(attrs)["src"]:
            self.found.append((self.open, dict(attrs)))

    def handle_endtag(self, tag):
        if tag == "a":
            self.open = None

    def handle_data(self, data):
        if self.open and "social-" not in data:
            self.text_inside += data


def buttons(result):
    return {name: svg for name, svg in result.svgs().items() if name.startswith("social-")}


class ReadmeRowTest(unittest.TestCase):
    def test_each_link_is_its_own_image_under_the_header(self):
        readme = themed("terminal").text("README.md")
        anchors = Anchors(readme)
        self.assertEqual([a["href"] for a, _ in anchors.found], [k["url"] for k in EVERY_TYPE + WIDE])
        self.assertEqual(anchors.text_inside, "", "GitHub underlines a space inside a link")
        self.assertLess(readme.index("assets/header.svg"), readme.index("assets/social-"))
        self.assertLess(readme.index("assets/social-"), readme.index("## "))
        for a, img in anchors.found:
            self.assertEqual(a["title"], img["alt"])
            self.assertEqual(img["title"], img["alt"])
        names = {img["alt"] for _, img in anchors.found}
        self.assertIn("LinkedIn: example.com/linkedin", names)
        self.assertIn("Website: example.com/website", names)
        self.assertIn("Escríbeme a mi correo: someone@example.com", names)

    def test_repeated_types_get_their_own_file_and_spanish_names(self):
        result = run([{"type": "website", "url": "https://a.example.com"},
                      {"type": "website", "url": "https://b.example.com/x/"}], config={"lang": "es"})
        self.assertEqual(sorted(buttons(result)), ["social-website-2.svg", "social-website.svg"])
        self.assertIn('alt="Sitio web: b.example.com/x"', result.text("README.md"))

    def test_url_and_label_are_escaped(self):
        url, label = 'https://example.com/?a=1&b="><script>', 'A "b" <c> & d'
        result = run([{"type": "link", "url": url, "label": label}])
        readme = result.text("README.md")
        self.assertNotIn("<script>", readme)
        (a, img), = Anchors(readme).found
        self.assertEqual(a["href"], url)
        self.assertEqual(img["alt"], f"{label}: example.com")
        ET.fromstring(result.svg("social-link.svg"))

    def test_no_links_leaves_the_profile_as_it_was(self):
        data = support.load_fixture("small")
        data["config"].update({"theme": "terminal", "links": []})
        result = support.run_generator(data, name="fixtures/small.json")
        self.assertEqual(result.outputs, snapshots.result("theme-terminal").outputs)


class IconTest(unittest.TestCase):
    def test_generic_icons_need_no_network(self):
        icons = support.FakeIcons()
        generic = [k for k in EVERY_TYPE if LINK_TYPES[k["type"]][1]]
        result = run(generic, icons=icons)
        self.assertEqual(icons.urls, [])
        self.assertEqual(len(buttons(result)), len(generic))
        self.assertIn("si-briefcase", result.svg("social-linkedin.svg"))

    def test_brands_take_their_logo_and_keep_it_cached(self):
        result = themed("terminal")
        for kind, (_, generic) in LINK_TYPES.items():
            with self.subTest(kind):
                self.assertIn(f"si-{generic or LINK_SLUGS.get(kind, kind)}", result.svg(f"social-{kind}.svg"))
        self.assertIn("data/icons/devdotto.json", result.cache)

    def test_a_logo_that_cannot_be_had_shows_the_link_icon(self):
        result = run([{"type": "github", "url": "https://github.com/x"}], icons=support.FakeIcons(error=OSError("no")))
        self.assertIn("si-chain", result.svg("social-github.svg"))


class RejectedTest(unittest.TestCase):
    def assert_exits(self, links, *expected):
        data = support.load_fixture("small")
        data["config"]["links"] = links
        data["rest"] = {}  # any request would fail in another way
        with self.assertRaises(SystemExit) as caught:
            support.run_generator(data)
        for fragment in expected:
            self.assertIn(fragment, caught.exception.code)

    def test_unsafe_urls(self):
        for url in ("javascript:alert(1)", "JAVASCRIPT:alert(1)", " javascript:alert(1)", "java\tscript:alert(1)",
                    "\x01javascript:alert(1)", "http://example.com", "data:text/html,x", "//example.com",
                    "example.com", "https:example.com", "https://", "https:///path", "https://exa mple.com",
                    " https://example.com", "https://example.com\n", "https://example.com/\u202egpj.exe",
                    "https://[oops", "https://example.com:port", "mailto:", "mailto:nobody", "mailto:a@b.c%0d",
                    "", None, 5):
            with self.subTest(url=url):
                ok = {"type": "blog", "url": "https://example.com"}
                self.assert_exits([ok, {"type": "website", "url": url}], "links[1] (website)", "not allowed")

    def test_the_scheme_is_read_without_case(self):
        result = run([{"type": "website", "url": "HTTPS://Example.com"}, {"type": "email", "url": "MailTo:a@b.co"}])
        self.assertEqual(len(buttons(result)), 2)

    def test_unknown_type_and_shapes(self):
        self.assert_exits([{"type": "myspace", "url": "https://example.com"}], "links[0]", "unknown type 'myspace'",
                          "linkedin")
        self.assert_exits({"website": "https://example.com"}, "links: use a list")
        self.assert_exits(["https://example.com"], "links[0]")
        self.assert_exits([{"type": "blog", "url": "https://example.com", "icon": "x"}], "links[0]")
        for label in ("", "  ", "two\nlines", 7):
            with self.subTest(label=label):
                self.assert_exits([{"type": "blog", "url": "https://example.com", "label": label}], "label")


class CleanupTest(unittest.TestCase):
    def test_only_buttons_of_removed_links_are_deleted(self):
        ours = f"<svg>{LINK_MARK}</svg>".encode()
        files = {"assets/social-x.svg": ours, "assets/social-blog-2.svg": ours, "assets/social-banner.svg": b"<svg/>",
                 "assets/social-My_Photo.svg": ours, "assets/other.svg": ours}
        result = run([{"type": "blog", "url": "https://example.com"}], files=files)
        left = {name for name in result.svgs() if name.startswith(("social-", "other"))}
        self.assertEqual(left, {"social-blog.svg", "social-banner.svg", "social-My_Photo.svg", "other.svg"})
        self.assertIn("removed assets/social-x.svg", result.stdout)

    def test_removing_every_link_removes_the_buttons(self):
        result = run([], files={"assets/social-x.svg": f"<svg>{LINK_MARK}</svg>".encode()})
        self.assertEqual(buttons(result), {})


class LayoutInEveryThemeTest(unittest.TestCase):
    def test_icon_and_name_stay_inside_the_button(self):
        for theme in snapshots.THEMES:
            drawn = buttons(themed(theme))
            self.assertEqual(len(drawn), len(EVERY_TYPE) + len(WIDE))
            for file, svg in drawn.items():
                with self.subTest(theme=theme, file=file):
                    root = ET.fromstring(svg)
                    width, height = float(root.get("width")), float(root.get("height"))
                    self.assertEqual(height, 40)
                    (text,) = root.iter(SVG + "text")
                    size, x = float(text.get("font-size")), float(text.get("x"))
                    self.assertGreaterEqual(x, MARGIN + 11 + 14 + 6)  # padding, icon, gap
                    self.assertIsNone(text.get("font-weight"), "the widths are those of the regular face")
                    # editor and ide quote their toolkit in monospace, but these names use the body font
                    fonts = font_widths.PILL_FONTS["terminal" if theme in ("editor", "ide") else theme]
                    plain = unicodedata.normalize("NFD", text.text).encode("ascii", "ignore")
                    for font in fonts:
                        room = width - MARGIN - (x + font_widths.width(plain.decode(), font, size))
                        self.assertGreaterEqual(room, 4, f"{text.text!r} is {room:.1f}px from the edge")


if __name__ == "__main__":
    unittest.main()
