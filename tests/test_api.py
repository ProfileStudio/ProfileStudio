"""The GitHub API layer and the stand-in the other tests use for it. Nothing here goes online."""
import os
import subprocess
import unittest
import urllib.request
from unittest import mock

from tests import support


class FakeGitHubTest(unittest.TestCase):
    def test_a_path_without_a_fixture_fails_with_its_name(self):
        data = support.load_fixture("small")
        del data["rest"]["/repos/fixture-small-user/tide-notes"]
        with self.assertRaisesRegex(support.MissingFixture,
                                    r"No fixture for rest '/repos/fixture-small-user/tide-notes' in small\.json"):
            support.run_generator(data, name="small.json")

    def test_missing_commit_counts_and_other_users_fail_too(self):
        fake = support.FakeGitHub(support.load_fixture("small"))
        with self.assertRaisesRegex(support.MissingFixture, "commits 'someone/else'"):
            fake.commit_count("someone/else")
        with self.assertRaisesRegex(support.MissingFixture, "'someone'"):
            fake.graphql("query", {"login": "someone"})

    def test_a_run_cannot_reach_the_network(self):
        data = support.load_fixture("small")
        real_install = support.install

        def leaky_install(module, fake, today):
            original = module.rest
            real_install(module, fake, today)
            module.rest = original  # as if one call had been left unreplaced

        with mock.patch.object(support, "install", leaky_install):
            with self.assertRaisesRegex(AssertionError, "tried to use the network"):
                support.run_generator(data)

    def test_a_run_needs_no_token(self):
        with mock.patch.dict(os.environ, clear=True), \
                mock.patch.object(subprocess, "run", side_effect=AssertionError("gh was called")):
            self.assertIn("assets/header.svg", support.run_generator(support.load_fixture("small")).outputs)


class GetTokenTest(unittest.TestCase):
    def setUp(self):
        self.generator = support.load_generator()

    def test_environment_variables_come_first(self):
        with mock.patch.object(self.generator.subprocess, "run", side_effect=AssertionError("gh was called")):
            with mock.patch.dict(os.environ, {"GH_TOKEN": "fake-a", "GITHUB_TOKEN": "fake-b"}, clear=True):
                self.assertEqual(self.generator.get_token(), "fake-a")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "fake-b"}, clear=True):
                self.assertEqual(self.generator.get_token(), "fake-b")

    def test_gh_is_asked_when_no_variable_is_set(self):
        answer = subprocess.CompletedProcess([], 0, stdout="fake-c\n", stderr="")
        with mock.patch.dict(os.environ, clear=True), \
                mock.patch.object(self.generator.subprocess, "run", return_value=answer) as run:
            self.assertEqual(self.generator.get_token(), "fake-c")
        self.assertEqual(run.call_args[0][0], ["gh", "auth", "token"])

    def test_without_gh_or_variables_it_says_what_to_do(self):
        for error in (OSError("no gh"), subprocess.CalledProcessError(1, "gh")):
            with self.subTest(error=type(error).__name__), mock.patch.dict(os.environ, clear=True), \
                    mock.patch.object(self.generator.subprocess, "run", side_effect=error):
                with self.assertRaises(SystemExit) as caught:
                    self.generator.get_token()
                self.assertIn("gh auth login", caught.exception.code)


class ResponseHandlingTest(unittest.TestCase):
    def setUp(self):
        self.generator = support.load_generator()
        patcher = mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("network"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_commit_count_reads_the_last_page_number(self):
        link = ('<https://api.github.com/repositories/1/commits?per_page=1&page=2>; rel="next", '
                '<https://api.github.com/repositories/1/commits?per_page=1&page=348>; rel="last"')
        self.generator.rest = lambda path: ([{}], {"Link": link})
        self.assertEqual(self.generator.commit_count("owner/name"), 348)
        self.generator.rest = lambda path: ([{}], {})  # one commit: GitHub sends no Link header
        self.assertEqual(self.generator.commit_count("owner/name"), 1)

    def test_rest_all_stops_after_a_short_page(self):
        asked = []

        def rest(path):
            asked.append(path)
            return list(range(100 if len(asked) < 3 else 5)), {}

        self.generator.rest = rest
        self.assertEqual(len(self.generator.rest_all("/users/x/repos?type=owner")), 205)
        self.assertEqual(asked[-1], "/users/x/repos?type=owner&per_page=100&page=3")

    def test_graphql_errors_stop_the_run(self):
        self.generator.request = lambda url, data=None: ({"errors": [{"message": "Bad credentials"}]}, {})
        with self.assertRaises(SystemExit) as caught:
            self.generator.graphql("query", {})
        self.assertIn("Bad credentials", caught.exception.code)


class HeaderImageTest(unittest.TestCase):
    """image_info() reads the size from the header of the file, without any image library."""

    def test_formats(self):
        info = support.load_generator().image_info
        self.assertEqual(info(support.png(400, 500)), ("image/png", 400, 500))
        self.assertEqual(info(support.jpeg(640, 480)), ("image/jpeg", 640, 480))
        self.assertEqual(info(support.webp_vp8x(900, 320)), ("image/webp", 900, 320))
        lossless = b"RIFF\x00\x00\x00\x00WEBPVP8L\x00\x00\x00\x00\x2f" + (299 | 199 << 14).to_bytes(4, "little")
        self.assertEqual(info(lossless), ("image/webp", 300, 200))
        lossy = b"RIFF\x00\x00\x00\x00WEBPVP8 " + bytes(10) + (320).to_bytes(2, "little") + (240).to_bytes(2, "little")
        self.assertEqual(info(lossy), ("image/webp", 320, 240))


if __name__ == "__main__":
    unittest.main()
