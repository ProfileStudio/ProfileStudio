"""Runs the generator against invented GitHub responses, with no network and no token.

This is the only module that knows how the generator is put together: what gets loaded and which
functions are replaced. A change to the generator's structure should only need changes here.
"""
import contextlib
import datetime as dt
import functools
import io
import itertools
import json
import re
import struct
import sys
import tempfile
import types
import urllib.request
import zlib
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERATOR = REPO_ROOT / "plugin" / "skills" / "github-profile" / "scripts" / "generate.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
FAKE_TOKEN = "fake-token-for-tests"

_counter = itertools.count()


class MissingFixture(AssertionError):
    """The generator asked for something the fixture does not hold."""


@functools.lru_cache(maxsize=None)
def _generator_code():
    return compile(GENERATOR.read_bytes(), str(GENERATOR), "exec")  # once: it is run many times


def load_generator():
    """A fresh copy of generate.py, so the globals that main() sets never leak between runs."""
    module = types.ModuleType(f"generate_under_test_{next(_counter)}")
    module.__file__ = str(GENERATOR)
    exec(_generator_code(), module.__dict__)
    return module


def load_fixture(name):
    """A new dict on every call, so a test may change it freely."""
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class FakeGitHub:
    """Stands in for rest(), graphql() and commit_count(). Every answer comes from a fixture."""

    def __init__(self, fixture, name="fixture"):
        self.fixture, self.name = fixture, name
        self.calls = []
        self.queries = []  # (query, variables) of every GraphQL request

    def _find(self, kind, key):
        self.calls.append((kind, key))
        try:
            return json.loads(json.dumps(self.fixture[kind][key]))  # a copy, like a parsed response
        except KeyError:
            raise MissingFixture(
                f"No fixture for {kind} {key!r} in {self.name}. Add it under \"{kind}\" in the fixture."
            ) from None

    def rest(self, path):
        return self._find("rest", path), {}

    def graphql(self, query, variables):
        """A query without a name gets fixture["graphql"]; "query Name" gets fixture["graphql_ops"]["Name"]."""
        self.queries.append((query, dict(variables)))
        named = re.match(r"\s*query\s+(\w+)", query)
        expected = self.fixture["config"]["login"]
        if named:
            self.calls.append(("graphql", named.group(1)))
            if not any(expected in str(value) for value in variables.values()):
                raise MissingFixture(f"The query {named.group(1)} does not ask about {expected!r}.")
            try:
                return json.loads(json.dumps(self.fixture["graphql_ops"][named.group(1)]))
            except KeyError:
                raise MissingFixture(
                    f"No fixture for the GraphQL query {named.group(1)!r} in {self.name}. "
                    'Add it under "graphql_ops" in the fixture.'
                ) from None
        self.calls.append(("graphql", variables.get("login")))
        if variables.get("login") != expected:
            raise MissingFixture(
                f"No fixture for the GraphQL query of {variables.get('login')!r} in {self.name}; "
                f"it only holds {expected!r}."
            )
        return json.loads(json.dumps(self.fixture["graphql"]))

    def commit_count(self, repo):
        return self._find("commits", repo)


def _no_network(*args, **kwargs):
    raise AssertionError(f"A test tried to use the network: {args[0] if args else kwargs}")


def install(module, fake, today):
    """Replaces everything in the generator that reads the network, the token or the clock."""
    module.rest = fake.rest
    module.graphql = fake.graphql
    module.commit_count = fake.commit_count
    module.get_token = lambda: FAKE_TOKEN
    module.utc_today = lambda: today


class Result:
    def __init__(self, outputs, stdout, module, fake):
        self.outputs = outputs  # {"assets/header.svg" | "README.md" | "preview.html": bytes}
        self.stdout = stdout
        self.module = module
        self.fake = fake

    def svg(self, name):
        return self.outputs[f"assets/{name}"].decode("utf-8").replace("\r\n", "\n")

    def svgs(self):
        return {k[len("assets/"):]: self.svg(k[len("assets/"):]) for k in self.outputs if k.endswith(".svg")}

    def text(self, name):
        return self.outputs[name].decode("utf-8").replace("\r\n", "\n")


def run_generator(fixture, files=None, profile_text=None, name="fixture"):
    """Runs main() in a temporary profile folder and returns everything it wrote.

    fixture: a dict as load_fixture() returns it; its "config" becomes data/profile.json.
    files: {relative path: bytes} to add to the folder, such as a header image.
    profile_text: written as data/profile.json instead of the config (False writes no file).
    Errors of the generator, SystemExit included, reach the caller.
    """
    module = load_generator()
    fake = FakeGitHub(fixture, name)
    install(module, fake, dt.date.fromisoformat(fixture["today"]))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "data").mkdir()
        if profile_text is None:
            profile_text = json.dumps(fixture["config"], ensure_ascii=False)
        if profile_text is not False:
            (root / "data" / "profile.json").write_bytes(profile_text.encode("utf-8"))
        for path, content in (files or {}).items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes(content)

        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["generate.py", "--root", str(root)]), \
                mock.patch.object(urllib.request, "urlopen", _no_network), \
                contextlib.redirect_stdout(out):
            module.main()

        written = sorted((root / "assets").glob("*.svg")) + [root / "README.md", root / "preview.html"]
        outputs = {path.relative_to(root).as_posix(): path.read_bytes() for path in written if path.is_file()}
    return Result(outputs, out.getvalue(), module, fake)


# ───────────────────────── header images ─────────────────────────
# The generator only reads the size from the file header and inlines the bytes, so these are the
# smallest files with a valid header. Built here to keep binary files out of the repository.

def png(width, height):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) + chunk(b"IEND", b"")


def jpeg(width, height):
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof0 = b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, height, width, 1) + b"\x01\x11\x00"
    return b"\xff\xd8" + app0 + sof0 + b"\xff\xd9"


def webp_vp8x(width, height):
    body = b"WEBPVP8X" + struct.pack("<I", 10) + b"\x10\x00\x00\x00" + (width - 1).to_bytes(3, "little") \
        + (height - 1).to_bytes(3, "little")
    return b"RIFF" + struct.pack("<I", len(body)) + body
