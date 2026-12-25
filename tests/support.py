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

    def graphql(self, query, variables, partial=False):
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


# Invented logos: slug -> brand color. The colors cover both sides of the contrast rule.
FAKE_ICONS = {
    "python": "3776AB", "go": "00ADD8", "git": "F05032", "docker": "2496ED", "linux": "FCC624",
    "django": "092E20", "fastapi": "009688", "nodedotjs": "5FA04E", "graphql": "E10098", "rabbitmq": "FF6600",
    "apachekafka": "231F20", "react": "61DAFB", "nextdotjs": "000000", "svelte": "FF3E00",
    "tailwindcss": "06B6D4", "vite": "9135FF", "postgresql": "4169E1", "redis": "FF4438", "sqlite": "003B57",
    "kubernetes": "326CE5", "terraform": "844FBA", "githubactions": "2088FF", "prometheus": "E6522C",
    "grafana": "F46800", "kotlin": "7F52FF", "flutter": "02569B", "pytest": "0A9EDC", "googlecloud": "4285F4",
    "elasticsearch": "005571", "sentry": "362D59", "springboot": "6DB33F", "dotnet": "512BD4",
    "white": "FFFFFF",
}


def fake_path(slug):
    """A small invented shape, different for each slug."""
    n = sum(map(ord, slug)) % 9
    return f"M12 {n}L22 22H2z"


class FakeIcons:
    """Stands in for icon_download(): an index and one SVG per slug of icons."""

    def __init__(self, icons=FAKE_ICONS, error=None, svg=None):
        self.icons, self.error = icons, error
        self.svg = svg or (lambda slug: (f'<svg role="img" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">'
                                         f'<title>{slug}</title><path d="{fake_path(slug)}"/></svg>'))
        self.urls = []

    def __call__(self, url, limit):
        self.urls.append(url)
        if self.error:
            raise self.error
        if url.endswith("/data/simple-icons.json"):
            return json.dumps([{"slug": slug, "hex": color} for slug, color in self.icons.items()]).encode()
        return self.svg(url.rsplit("/", 1)[1][:-len(".svg")]).encode()


def _no_network(*args, **kwargs):
    raise AssertionError(f"A test tried to use the network: {args[0] if args else kwargs}")


def install(module, fake, today):
    """Replaces everything in the generator that reads the network, the token or the clock."""
    module.rest = fake.rest
    module.graphql = fake.graphql
    module.commit_count = fake.commit_count
    module.get_token = lambda: FAKE_TOKEN
    now = today if isinstance(today, dt.datetime) else dt.datetime.combine(today, dt.time(12), dt.timezone.utc)
    module.utc_now = lambda: now
    module.icon_download = FakeIcons()


class Result:
    def __init__(self, outputs, stdout, module, fake, cache):
        self.cache = cache  # {"data/icons/<slug>.json": bytes} left in the profile folder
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


def run_generator(fixture, files=None, profile_text=None, name="fixture", icons=None, urlopen=_no_network, out=None):
    """Runs main() in a temporary profile folder and returns everything it wrote.

    fixture: a dict as load_fixture() returns it; its "config" becomes data/profile.json.
    files: {relative path: bytes} to add to the folder, such as a header image.
    profile_text: written as data/profile.json instead of the config (False writes no file).
    icons: replaces the icon download (a FakeIcons); False leaves it, with urlopen answering.
    out: the stream that stands for the console; without one, Result.stdout holds what was printed.
    Errors of the generator, SystemExit included, reach the caller.
    """
    module = load_generator()
    fake = FakeGitHub(fixture, name)
    real_download = module.icon_download
    install(module, fake, dt.date.fromisoformat(fixture["today"]))
    if icons is not None:  # False keeps the real download, for tests that watch urlopen
        module.icon_download = icons or real_download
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

        console = io.StringIO() if out is None else out
        with mock.patch.object(sys, "argv", ["generate.py", "--root", str(root)]), \
                mock.patch.object(urllib.request, "urlopen", urlopen), \
                contextlib.redirect_stdout(console):
            module.main()

        written = sorted((root / "assets").glob("*.svg")) + [root / "README.md", root / "preview.html"]
        outputs = {path.relative_to(root).as_posix(): path.read_bytes() for path in written if path.is_file()}
        cache = {path.relative_to(root).as_posix(): path.read_bytes()
                 for path in sorted((root / "data" / "icons").glob("*.json"))}
    return Result(outputs, console.getvalue() if out is None else None, module, fake, cache)


def run_in(root, fixture, today=None):
    """Runs main() on an existing profile folder, on a given day (default: the fixture's)."""
    module = load_generator()
    install(module, FakeGitHub(fixture), dt.date.fromisoformat(today or fixture["today"]))
    with mock.patch.object(sys, "argv", ["generate.py", "--root", str(root)]), \
            mock.patch.object(urllib.request, "urlopen", _no_network), \
            contextlib.redirect_stdout(io.StringIO()):
        module.main()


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
