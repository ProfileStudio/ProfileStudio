"""The GitHub Action: what action/refresh.py commits, against temporary git repositories."""
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests import support

ACTION = support.REPO_ROOT / "action" / "refresh.py"
spec = importlib.util.spec_from_file_location("refresh_under_test", ACTION)
action = importlib.util.module_from_spec(spec)
spec.loader.exec_module(action)

LATER = "2030-01-15"  # any day after the fixture's


def run_git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


class RepositoryTest(unittest.TestCase):
    """A profile repository with its remote, cloned as actions/checkout leaves it."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        config = self.tmp / "gitconfig"
        config.write_text("[user]\nname = Test\nemail = test@example.invalid\n[init]\ndefaultBranch = main\n",
                          encoding="utf-8")
        isolated = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1"})
        isolated.start()
        self.addCleanup(isolated.stop)
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

        self.fixture = support.load_fixture("small")
        self.origin = self.tmp / "origin.git"
        run_git(self.tmp, "init", "--quiet", "--bare", str(self.origin))
        seed = self.clone("seed")
        (seed / "data").mkdir()
        self.write_config(seed, self.fixture["config"])
        (seed / ".gitignore").write_text("preview.html\n", encoding="utf-8")
        self.publish(seed, "profile")
        self.work = self.clone("work")

    def clone(self, name):
        run_git(self.tmp, "clone", "--quiet", str(self.origin), name)
        return self.tmp / name

    def write_config(self, root, config):
        (root / "data" / "profile.json").write_text(json.dumps(config), encoding="utf-8")

    def publish(self, root, message):
        run_git(root, "add", "--all")
        run_git(root, "commit", "--quiet", "-m", message)
        run_git(root, "push", "--quiet", "origin", "HEAD:refs/heads/main")

    def generator(self, today=None, fixture=None):
        """generate(root) with the real generator, the configuration of the repository and invented data."""
        def generate(root):
            data = json.loads(json.dumps(fixture or self.fixture))
            data["config"] = json.loads((root / "data" / "profile.json").read_text(encoding="utf-8"))
            support.run_in(root, data, today)
        return generate

    def refresh(self, generate, **kwargs):
        return action.refresh(self.work, generate, **kwargs)

    def head(self):
        return run_git(self.origin, "rev-parse", "main")

    def committed(self):
        """The files of the last commit of the remote, as "status path" lines."""
        return run_git(self.origin, "show", "--name-status", "--no-renames", "--format=", "main").splitlines()

    def signal(self):
        return (self.work / "assets" / "profile-signal.svg").read_text(encoding="utf-8")


class CommitTest(RepositoryTest):
    def test_first_run_commits_only_the_outputs(self):
        (self.work / "notes.txt").write_text("mine", encoding="utf-8")
        changed, sha = self.refresh(self.generator())
        self.assertTrue(changed)
        self.assertEqual(sha, self.head())
        paths = [line.split("\t")[1] for line in self.committed()]
        self.assertIn("README.md", paths)
        self.assertIn("assets/profile-signal.svg", paths)
        self.assertTrue(any(p.startswith("data/icons/") for p in paths), paths)
        self.assertTrue(all(p == "README.md" or p.startswith(("assets/", "data/icons/")) for p in paths), paths)
        self.assertEqual(run_git(self.origin, "show", "-s", "--format=%an", "main"), "github-actions[bot]")

    def test_nothing_new_makes_no_commit(self):
        self.refresh(self.generator())
        before = self.head()
        self.assertEqual(self.refresh(self.generator()), (False, ""))
        self.assertEqual(self.head(), before)

    def test_only_the_date_changes_makes_no_commit(self):
        # A current streak ends as days pass, which is a real change of the activity card: end it first.
        weeks = self.fixture["graphql"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        for day in [d for week in weeks for d in week["contributionDays"]][-2:]:
            day["contributionCount"] = 0
        for theme, lang in (("terminal", "en"), ("sql", "es")):
            with self.subTest(theme=theme, lang=lang):
                self.write_config(self.work, dict(self.fixture["config"], theme=theme, lang=lang, level=False))
                self.publish(self.work, f"theme {theme}")
                self.refresh(self.generator())
                before, card = self.head(), self.signal()
                self.assertEqual(self.refresh(self.generator(LATER)), (False, ""))
                self.assertEqual(self.head(), before)
                self.assertEqual(self.signal(), card)
                self.assertNotIn("2030", card)

    def test_new_data_commits_and_stamps_the_day(self):
        self.refresh(self.generator())
        fixture = json.loads(json.dumps(self.fixture))
        fixture["graphql"]["user"]["contributionsCollection"]["totalPullRequestContributions"] += 1
        changed, _ = self.refresh(self.generator(LATER, fixture))
        self.assertTrue(changed)
        self.assertIn("M\tassets/profile-signal.svg", self.committed())
        self.assertIn("2030", self.signal())

    def test_new_and_deleted_cards_are_committed(self):
        def generate(files):
            def run(root):
                (root / "assets").mkdir(exist_ok=True)
                for old in (root / "assets").glob("*.svg"):
                    old.unlink()
                for name in files:
                    (root / "assets" / name).write_text("<svg/>", encoding="utf-8")
                (root / "data" / "icons").mkdir(exist_ok=True)  # empty, as when no logo could be downloaded
                (root / "preview.html").write_text("local only", encoding="utf-8")
            return run

        self.refresh(generate(["one.svg", "social-x.svg"]))
        self.refresh(generate(["one.svg", "two.svg"]))
        self.assertEqual(sorted(self.committed()), ["A\tassets/two.svg", "D\tassets/social-x.svg"])

    def test_without_commit_nothing_is_staged(self):
        before = self.head()
        self.assertEqual(self.refresh(self.generator(), commit=False), (True, ""))
        self.assertEqual(self.head(), before)
        self.assertEqual(run_git(self.work, "diff", "--cached", "--name-only"), "")


class PushTest(RepositoryTest):
    def test_a_branch_that_moved_is_generated_again(self):
        generate = self.generator()
        other = self.clone("other")
        runs = []

        def meanwhile(root):
            generate(root)
            runs.append(1)
            if len(runs) == 1:  # someone edits the profile while the Action runs
                self.write_config(other, dict(self.fixture["config"], name="Renamed Meanwhile"))
                self.publish(other, "rename")

        changed, sha = self.refresh(meanwhile)
        self.assertEqual((changed, len(runs)), (True, 2))
        self.assertEqual(sha, self.head())
        self.assertEqual(run_git(self.origin, "show", "-s", "--format=%s", "main~1"), "rename")
        self.assertIn("Renamed Meanwhile", run_git(self.origin, "show", "main:assets/header.svg"))

    def test_a_branch_that_never_stops_moving_fails_without_forcing(self):
        other = self.clone("other")
        runs = []

        def meanwhile(root):
            self.generator()(root)
            runs.append(1)
            (other / "note.txt").write_text(str(len(runs)), encoding="utf-8")
            self.publish(other, f"note {len(runs)}")

        with self.assertRaisesRegex(action.RefreshError, "kept moving"):
            self.refresh(meanwhile)
        self.assertEqual(self.head(), run_git(other, "rev-parse", "HEAD"))

    def test_a_refused_push_fails_at_once(self):
        hook = self.origin / "hooks" / "pre-receive"
        hook.write_bytes(b"#!/bin/sh\necho protected branch >&2\nexit 1\n")  # LF everywhere; no newline= in Python 3.9
        hook.chmod(0o755)
        runs = []

        def generate(root):
            runs.append(1)
            self.generator()(root)

        with self.assertRaisesRegex(action.RefreshError, "protected branch"):
            self.refresh(generate)
        self.assertEqual(len(runs), 1)

    def test_uncommitted_changes_are_never_discarded(self):
        (self.work / ".gitignore").write_text("edited", encoding="utf-8")
        with self.assertRaisesRegex(action.RefreshError, "uncommitted"):
            self.refresh(self.generator())
        self.assertEqual((self.work / ".gitignore").read_text(encoding="utf-8"), "edited")

    def test_a_detached_checkout_is_refused(self):
        run_git(self.work, "checkout", "--quiet", "--detach")
        with self.assertRaisesRegex(action.RefreshError, "No branch"):
            self.refresh(self.generator())


class MainTest(RepositoryTest):
    """main() with a stand-in generator that reports the tokens it received."""

    def run_main(self, **env):
        stub = self.tmp / "stub.py"
        seen = self.tmp / "seen.json"
        stub.write_text(
            "import json, os, pathlib, sys\n"
            f"keys = [k for k in os.environ if 'TOKEN' in k]\n"
            f"pathlib.Path({str(seen)!r}).write_text(json.dumps({{k: os.environ[k] for k in keys}}))\n"
            "root = pathlib.Path(sys.argv[2])\n"
            "(root / 'README.md').write_text('new')\n", encoding="utf-8")
        outputs = self.tmp / "outputs.txt"
        environ = {k: v for k, v in os.environ.items() if "TOKEN" not in k}
        environ.update({"REFRESH_PATH": str(self.work), "GITHUB_OUTPUT": str(outputs),
                        "REFRESH_WORKFLOW_TOKEN": "workflow-token", "GITHUB_TOKEN": "workflow-token"}, **env)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            action.main(environ, stub)
        self.assertNotIn("REFRESH_TOKEN", environ)
        values = dict(line.split("=", 1) for line in outputs.read_text(encoding="utf-8").splitlines())
        return values, out.getvalue(), json.loads(seen.read_text()) if seen.is_file() else None

    def test_without_a_token_nothing_runs(self):
        for token in ("", "workflow-token"):
            with self.subTest(token=token):
                before = self.head()
                values, log, seen = self.run_main(REFRESH_TOKEN=token)
                self.assertEqual(values["skipped"], "true")
                self.assertIn("::warning", log)
                self.assertIsNone(seen)
                self.assertEqual(self.head(), before)

    def test_the_generator_gets_the_data_token_only(self):
        values, log, seen = self.run_main(REFRESH_TOKEN="data-token")
        self.assertEqual(seen, {"GH_TOKEN": "data-token"})
        self.assertEqual(values, {"changed": "true", "skipped": "false", "commit": self.head()})
        self.assertNotIn("data-token", log)

    def test_the_workflow_token_may_generate_without_committing(self):
        before = self.head()
        values, _, seen = self.run_main(REFRESH_TOKEN="workflow-token", REFRESH_COMMIT="false")
        self.assertEqual((values["changed"], values["commit"]), ("true", ""))
        self.assertEqual(seen, {"GH_TOKEN": "workflow-token"})
        self.assertEqual(self.head(), before)


class TemplateTest(unittest.TestCase):
    def test_the_template_uses_inputs_that_exist(self):
        action_yml = (support.REPO_ROOT / "action.yml").read_text(encoding="utf-8")
        template = (support.REPO_ROOT / "plugin" / "skills" / "github-profile" / "templates"
                    / "refresh-action.yml").read_text(encoding="utf-8")
        self.assertIn("uses: ProfileStudio/ProfileStudio@v2", template)
        self.assertIn("contents: write", template)
        self.assertIn("\n  token:\n", action_yml)


if __name__ == "__main__":
    unittest.main()
