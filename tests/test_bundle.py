"""generate.py is the bundle of profilestudio/, works on its own, and the card metadata can be trusted.

The rest of the suite runs generate.py, never the package, so what is tested is what users get.
"""
import ast
import datetime as dt
import importlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from profilestudio.registry import CARDS, GENERAL_OPTIONS
from profilestudio.strings import STRINGS
from tests import support
from tools import build_generator


def run(*args, cwd):
    return subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TemporaryFolderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)


class BundleTest(TemporaryFolderTest):
    def test_generate_py_is_up_to_date(self):
        diff = build_generator.difference(build_generator.bundle())
        self.assertEqual(diff, [], "Run `python tools/build_generator.py`:\n" + "\n".join(diff[:40]))

    def test_the_check_notices_a_hand_edit_and_a_build_undoes_it(self):
        script = self.tmp / "tools" / "build_generator.py"
        output = self.tmp / build_generator.OUTPUT.relative_to(build_generator.REPO_ROOT)
        script.parent.mkdir()
        output.parent.mkdir(parents=True)
        shutil.copy(build_generator.__file__, script)
        shutil.copytree(build_generator.PACKAGE, self.tmp / "profilestudio")
        original = support.GENERATOR.read_bytes().replace(b"\r\n", b"\n")

        output.write_bytes(original.replace(b"\n", b"\r\n"))  # as git may write it on Windows
        self.assertEqual(run(script, "--check", cwd=self.tmp).returncode, 0)

        output.write_bytes(original.replace(b"#0b7fa8", b"#ff0000", 1))
        check = run(script, "--check", cwd=self.tmp)
        self.assertEqual(check.returncode, 1)
        self.assertIn("#ff0000", check.stdout)
        self.assertIn("edited by hand", check.stderr)

        self.assertEqual(run(script, cwd=self.tmp).returncode, 0)
        self.assertEqual(output.read_bytes(), original)

    def test_the_file_works_alone_in_another_folder(self):
        (self.tmp / "scripts").mkdir()
        (self.tmp / "data").mkdir()
        shutil.copy(support.GENERATOR, self.tmp / "scripts" / "generate.py")
        (self.tmp / "data" / "profile.json").write_text('{"theme": "vaporwave"}', encoding="utf-8")
        # -I: neither the current folder nor PYTHONPATH can lend it a module
        self.assertIn("--root", run("-I", "scripts/generate.py", "--help", cwd=self.tmp).stdout)
        out = run("-I", "scripts/generate.py", cwd=self.tmp)  # finds the profile next to scripts/
        self.assertEqual(out.returncode, 1)
        self.assertIn("Unknown theme 'vaporwave'", out.stderr)

    def test_the_file_says_where_its_source_is(self):
        head = support.GENERATOR.read_text(encoding="utf-8").split('"""')[0]
        self.assertIn("GENERATED FILE", head)
        self.assertIn("profilestudio/", head)

    def test_the_package_can_be_imported(self):
        """In the bundle, a name imported from the wrong module would go unnoticed."""
        self.assertTrue(callable(importlib.import_module("profilestudio.main").main))


class RejectedSourceTest(TemporaryFolderTest):
    """What would mean something else in one file stops the build with the name of the module."""

    def bundle(self, **files):
        package = self.tmp / "package"
        package.mkdir(exist_ok=True)
        for name, source in files.items():
            (package / f"{name}.py").write_text(source, encoding="utf-8")
        return build_generator.bundle(package)

    def test_modules_go_after_the_ones_they_need(self):
        text = self.bundle(
            main='"""Main."""\nimport json\n\nfrom .b import two\nfrom .a import one\n\nprint(json.dumps([one, two]))\n',
            a='"""Module a."""\n# a comment\none = 1\n', b='from .a import one\n\ntwo = one + 1\n')
        self.assertLess(text.index("one = 1"), text.index("two = one + 1"))
        self.assertIn("# Module a.\n\n# a comment\none = 1\n", text)
        self.assertEqual(text.count("import json"), 1)
        self.assertFalse([n for n in ast.walk(ast.parse(text)) if isinstance(n, ast.ImportFrom)])

    def test_rejected(self):
        cases = {
            "x means one thing in a.py and another in b.py": dict(
                main="from .a import x\nfrom .b import y\n", a="x = 1\n", b="x = 2\ny = 3\n"),
            "html means one thing in a.py and another in main.py": dict(
                main="import html\nfrom .a import x\n", a="html = x = 1\n"),
            "main.py: missing used but not defined": dict(main="def f():\n    return missing\n"),
            "main.py: format would hide a Python builtin": dict(main="def format():\n    pass\n"),
            "import cycle: main.py -> a.py -> main.py": dict(main="from .a import x\n", a="from .main import y\n"),
            "spare.py: no module imports it": dict(main="x = 1\n", spare="y = 1\n"),
            "main.py:2: `global`": dict(main="def f():\n    global x\n    x = 1\n"),
            "main.py:1: the bundle is one file": dict(main="from . import a\n", a="x = 1\n"),
            "main.py:2: imports go at the top": dict(main="def f():\n    from .a import x\n    return x\n", a="x = 1\n"),
            "main.py:1: use a relative import": dict(main="from package.a import x\n", a="x = 1\n"),
            "a.py:1: invalid syntax: <<<<<<< HEAD": dict(main="from .a import x\n", a="<<<<<<< HEAD\nx = 1\n"),
            "main.py:1: write one statement per line": dict(main="import json; x = 1\n"),
        }
        if hasattr(sys, "stdlib_module_names"):  # Python 3.10
            cases["main.py:1: requests is not in the standard library"] = dict(main="import requests\n")
        for expected, files in cases.items():
            with self.subTest(expected):
                shutil.rmtree(self.tmp / "package", ignore_errors=True)
                with self.assertRaises(build_generator.BuildError) as caught:
                    self.bundle(**files)
                self.assertIn(expected, str(caught.exception))


class MetadataTest(unittest.TestCase):
    """Read from the package, as a tool that documents the options would do."""

    def test_ids_and_options_are_unique(self):
        ids = [card.id for card in CARDS]
        self.assertEqual(len(ids), len(set(ids)))
        keys = [*GENERAL_OPTIONS, *(key for card in CARDS for key in card.options)]
        self.assertEqual(len(keys), len(set(keys)))

    def test_options_are_json_and_documented(self):
        documentation = support.GENERATOR.parents[1] / "reference" / "configuration.md"
        text = documentation.read_text(encoding="utf-8")
        for key, option in {**GENERAL_OPTIONS, **{k: o for card in CARDS for k, o in card.options.items()}}.items():
            with self.subTest(key):
                self.assertEqual(json.loads(json.dumps(option)), option)
                self.assertTrue(option["description"])
                self.assertIn(f"`{key}`", text)

    def test_keys_of_the_example_are_known(self):
        example = support.GENERATOR.parents[1] / "templates" / "profile.example.json"
        keys = {key for key in json.loads(example.read_text(encoding="utf-8"))
                if key != "$schema" and not key.startswith("_")}
        self.assertEqual(keys - {*GENERAL_OPTIONS, *(key for card in CARDS for key in card.options)}, set())

    def test_sections_have_a_text_in_every_language(self):
        for lang, texts in STRINGS.items():
            self.assertEqual({card.section for card in CARDS if card.section} - set(texts), set(), lang)

    def test_the_data_of_each_card_is_described_and_fetched(self):
        fixture = support.load_fixture("small")
        generator = support.load_generator()
        support.install(generator, support.FakeGitHub(fixture), dt.date.fromisoformat(fixture["today"]))
        generator.ctx.today = dt.date.fromisoformat(fixture["today"])
        self.assertEqual(set(generator.fetch_data(fixture["config"])), set(generator.DATA))
        for card in CARDS:
            self.assertLessEqual(set(card.data), set(generator.DATA), card.id)


if __name__ == "__main__":
    unittest.main()
