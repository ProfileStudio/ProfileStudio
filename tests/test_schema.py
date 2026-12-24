"""profile.json is checked against the published schema, and every mistake is reported at once.

The table of cases is read twice: by the validator of the generator and by the published
schema/profile.schema.json, which editors use. Only the standard library is available, so the
schema is read with the same small validator; a test keeps it to the keywords that one knows.
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from profilestudio.schema import SCHEMA_URL, profile_schema
from profilestudio.state import ctx
from profilestudio.validate import SCHEMA_KEYWORDS, profile_errors, schema_errors
from tests import support
from tools import build_schema

PUBLISHED = json.loads(build_schema.OUTPUT.read_text(encoding="utf-8"))
EXAMPLE = support.GENERATOR.parents[1] / "templates" / "profile.example.json"
ANNOTATIONS = {"$schema", "$id", "title", "description", "default"}


def profile(**changes):
    config = support.load_fixture("small")["config"]
    config.update(changes)
    return config


def project(**changes):
    return [dict(profile()["projects"][0], **changes)]


VALID = {
    "the fixture": {},
    "schema and notes": {"$schema": SCHEMA_URL, "_todo": "x"},
    "null where it means the default": {"accent": None, "host": None, "theme_overrides": None, "portrait": None,
                                        "portrait_frames": None, "portrait_width": None, "fetch": None},
    "empty text where it means none": {"accent": "", "host": "", "portrait": "", "portrait_frames": ""},
    "null switches": {"level": None, "made_with": None, "readme": None},
    "accent name": {"accent": "arch"},
    "accent color": {"accent": "#f60"},
    "accent function": {"accent": "rgb(10, 20, 30)"},
    "accent per mode": {"accent": {"light": "navy", "dark": " #d4d8de "}},
    "overrides": {"theme_overrides": {"_n": 1, "color_scheme": "dark", "light": {"_n": 1, "text": "#000"},
                                      "languages": {"Python": "gold"}, "css": {"both": ".a{}"}}},
    "css as text": {"theme_overrides": {"css": ".frame{stroke-width:3}"}},
    "numbers in fetch": {"fetch": [["repos", 12]]},
    "link with a null label": {"links": [{"type": "blog", "url": "HTTPS://example.com", "label": None, "_n": 1}]},
    "brand logos": {"toolkit_icons": "brand"},
    "extra keys in a project": {"projects": project(homepage="https://example.com")},
    "rest days and an offset": {"streak_skip_days": ["saturday", "sunday"], "timezone": "-03:00"},
}

INVALID = {  # name: (changes, the path its message starts with or holds)
    "unknown key": ({"tiels": []}, "tiels"),
    "missing items": ({"projects": []}, "projects"),
    "repo without owner": ({"projects": project(repo="atlas")}, "projects[0].repo"),
    "unknown kind": ({"projects": project(kind="beta")}, "projects[0].kind"),
    "stack as text": ({"projects": project(stack="Python")}, "projects[0].stack"),
    "number as a name": ({"name": 3}, "name"),
    "empty login": ({"login": ""}, "login"),
    "unknown theme": ({"theme": "vaporwave"}, "theme"),
    "null theme": ({"theme": None}, "theme"),
    "unknown language": ({"lang": "fr"}, "lang"),
    "unknown accent": ({"accent": "teal"}, "accent"),
    "bad accent color": ({"accent": "#zzz"}, "accent"),
    "half an accent": ({"accent": {"light": "#000"}}, "accent"),
    "null list": ({"credits": None}, "credits"),
    "text as a switch": ({"level": "false"}, "level"),
    "number as a switch": ({"toolkit_icons": 1}, "toolkit_icons"),
    "five tiles": ({"tiles": ["repos", "stars", "prs", "followers", "production"]}, "tiles"),
    "unknown tile": ({"tiles": ["commits"]}, "tiles"),
    "unknown role": ({"theme_overrides": {"dark": {"txt": "#000"}}}, "theme_overrides.dark"),
    "unknown override": ({"theme_overrides": {"colors": {}}}, "theme_overrides"),
    "css that closes the style": ({"theme_overrides": {"css": "</style>"}}, "theme_overrides.css"),
    "link with javascript": ({"links": [{"type": "blog", "url": "javascript:alert(1)"}]}, "links[0]"),
    "link without url": ({"links": [{"type": "blog"}]}, "links[0]"),
    "short fetch row": ({"fetch": [["os"]]}, "fetch[0]"),
    "section without html": ({"extra_sections": [{"heading": "Talks"}]}, "extra_sections[0].html"),
    "zone that is not text": ({"timezone": 5}, "timezone"),
    "unknown weekday": ({"streak_skip_days": ["funday"]}, "streak_skip_days"),
    "repeated day": ({"streak_skip_days": ["sunday", "sunday"]}, "streak_skip_days"),
    "every day excluded": ({"streak_skip_days": ["monday", "tuesday", "wednesday", "thursday", "friday",
                                                 "saturday", "sunday"]}, "streak_skip_days"),
}


class CasesTest(unittest.TestCase):
    def assert_both(self, config, valid):
        errors = profile_errors(config)
        published = list(schema_errors(config, PUBLISHED))
        self.assertEqual((not errors, not published), (valid, valid), f"{errors} / {published}")
        return errors

    def test_valid_profiles(self):
        for name, changes in VALID.items():
            with self.subTest(name):
                self.assert_both(profile(**changes), True)

    def test_invalid_profiles(self):
        for name, (changes, path) in INVALID.items():
            with self.subTest(name):
                errors = self.assert_both(profile(**changes), False)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(path, errors[0])

    def test_every_missing_key_is_named(self):
        errors = self.assert_both({}, False)
        for key in PUBLISHED["required"]:
            self.assertIn(f"{key}: missing, it is required.", errors)
        self.assertEqual(len(errors), len(PUBLISHED["required"]))

    def test_a_file_that_is_not_an_object(self):
        self.assertIn("use an object", profile_errors([])[0])

    def test_the_example_is_valid_and_names_the_schema(self):
        example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(example["$schema"], SCHEMA_URL)
        self.assertEqual(list(schema_errors(example, PUBLISHED)), [])
        with tempfile.TemporaryDirectory() as tmp:  # plus the two header files it names
            (Path(tmp) / "data").mkdir()
            (Path(tmp) / "data" / "portrait-sheet.png").write_bytes(support.png(900, 320))
            (Path(tmp) / "data" / "portrait-sheet.json").write_text(
                '{"frame_w": 300, "frame_h": 320, "durations": [1, 2, 3]}', encoding="utf-8")
            with mock.patch.object(ctx, "root", Path(tmp)):
                self.assertEqual(profile_errors(example), [])


class SuggestionTest(unittest.TestCase):
    def assert_suggests(self, changes, meant):
        errors = profile_errors(profile(**changes))
        self.assertIn(f"Did you mean {meant!r}?", "\n".join(errors))

    def test_the_closest_key_or_value(self):
        for changes, meant in (
            ({"tiels": []}, "tiles"), ({"theme": "Termial"}, "terminal"), ({"accent": "cian"}, "cyan"),
            ({"tiles": ["star"]}, "stars"), ({"projects": project(kind="production")}, "prod"),
            ({"theme_overrides": {"dark": {"backgroud": "#000"}}}, "background"),
            ({"theme_overrides": {"colour_scheme": "dark"}}, "color_scheme"),
            ({"links": [{"type": "linkedn", "url": "https://example.com"}]}, "linkedin"),
            ({"links": [{"type": "blog", "url": "https://example.com", "lable": "x"}]}, "label"),
        ):
            with self.subTest(meant):
                self.assert_suggests(changes, meant)

    def test_a_missing_key_points_at_its_typo(self):
        item = project()[0]
        item["titel"] = item.pop("title")
        self.assertEqual(profile_errors(profile(projects=[item])),
                         ["projects[0].title: missing, it is required. Is 'titel' a typo of it?"])

    def test_nothing_is_suggested_when_nothing_is_close(self):
        self.assertNotIn("Did you mean", profile_errors(profile(theme="vaporwave"))[0])


class RunTest(unittest.TestCase):
    def test_every_error_in_one_run_before_the_token(self):
        config = profile(tiels=[], level="yes", theme="vaporwave", projects=project(kind="beta"),
                         portrait="data/nope.png")
        module = support.load_generator()

        def no_token():
            raise AssertionError("the token was asked for before profile.json was checked")

        module.get_token = no_token
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "data").mkdir()
            (Path(tmp) / "data" / "profile.json").write_text(json.dumps(config), encoding="utf-8")
            with mock.patch.object(sys, "argv", ["generate.py", "--root", tmp]), \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as caught:
                module.main()
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["data"])  # nothing written
        message = caught.exception.code
        self.assertIn("data/profile.json has 5 errors:", message)
        for fragment in ("tiels: unknown key. Did you mean 'tiles'?", "level: use true or false or null",
                         "Unknown theme 'vaporwave'", "projects[0].kind", "portrait: there is no file"):
            self.assertIn(fragment, message)

    def test_header_files_that_cannot_be_read(self):
        files = {"data/sheet.webp": support.webp_vp8x(900, 320), "data/sheet.json": b"{}",
                 "data/cut.png": support.png(10, 10)}
        for changes, expected in (
            ({"portrait": "data/sheet.webp", "portrait_frames": "data/none.json"}, "portrait_frames: there is no file"),
            ({"portrait": "data/sheet.webp", "portrait_frames": "data/sheet.json"}, "is not a JSON written by"),
            ({"portrait": "data/cut.png", "portrait_width": None}, "portrait_width"),
        ):
            with self.subTest(expected):
                data = support.load_fixture("small")
                data["config"].update(changes)
                with self.assertRaises(SystemExit) as caught:
                    support.run_generator(data, files)
                self.assertIn(expected, caught.exception.code)


class PublishedSchemaTest(unittest.TestCase):
    def test_it_is_up_to_date(self):
        diff = build_schema.schema_difference(build_schema.schema_text())
        self.assertEqual(diff, [], "Run `python tools/build_schema.py`:\n" + "\n".join(diff[:40]))

    def test_repeated_items(self):
        schema = {"type": "array", "uniqueItems": True}
        self.assertEqual(list(schema_errors([1, True, "1", [1], {"a": 1}], schema, "x")), [])
        for value in (["a", "a"], [1, 1.0], [{"a": 1}, {"a": 1}]):
            with self.subTest(value=value):
                self.assertEqual([path for path, _ in schema_errors(value, schema, "x")], ["x"])

    def test_the_check_notices_a_hand_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            stored = Path(tmp) / "profile.schema.json"
            text = build_schema.schema_text()
            stored.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))  # as git may write it on Windows
            self.assertEqual(build_schema.schema_difference(text, stored), [])
            stored.write_bytes(text.replace('"proto"', '"beta"', 1).encode("utf-8"))
            self.assertTrue(build_schema.schema_difference(text, stored))

    def test_the_validator_knows_every_keyword_it_uses(self):
        def keywords(schema):
            found = set(schema)
            for key in ("properties", "patternProperties"):
                for child in schema.get(key, {}).values():
                    found |= keywords(child)
            for child in [*schema.get("anyOf", ()), schema.get("items"), schema.get("additionalProperties")]:
                if isinstance(child, dict):
                    found |= keywords(child)
            return found

        self.assertEqual(keywords(PUBLISHED) - ANNOTATIONS - set(SCHEMA_KEYWORDS), set())
        self.assertEqual(PUBLISHED, profile_schema())


if __name__ == "__main__":
    unittest.main()
