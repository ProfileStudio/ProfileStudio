"""The scenarios whose output is stored under tests/snapshots/, and how it is stored.

A scenario is a fixture plus changes to its profile.json. Its reference is one of two kinds:

* text: the generated files themselves. A scenario with a base only stores the files that differ
  from the base's.
* hash: one SHA-256 per file, in sha256.txt. It proves the bytes did not change at a fraction of
  the size; to see what changed, compare with the text reference of the same theme.
"""
import base64
import functools
import hashlib
import re
from pathlib import Path

from tests import support

SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"
FILE_LIST = "files.txt"
HASH_LIST = "sha256.txt"

# The themes are spelled out on purpose: a theme that appears or disappears must show up here.
ADAPTIVE_THEMES = ("terminal", "editor", "win11", "macos", "ide", "vim", "notebook", "browser", "sql", "git")
FIXED_THEMES = ("classic", "handheld", "crt")  # one palette on light and dark pages
THEMES = ADAPTIVE_THEMES + FIXED_THEMES


class Scenario:
    def __init__(self, name, fixture="small", changes=None, files=None, remove=(), base=None, kind="text"):
        self.name, self.fixture = name, fixture
        self.changes, self.files, self.remove = changes or {}, files or {}, remove
        self.base, self.kind = base, kind

    def data(self):
        data = support.load_fixture(self.fixture)
        for key in self.remove:
            del data["config"][key]
        data["config"].update(self.changes)
        return data

    def run(self):
        return support.run_generator(self.data(), self.files, name=f"fixtures/{self.fixture}.json")


def _scenarios():
    out = [Scenario(f"theme-{theme}", changes={"theme": theme}) for theme in THEMES]
    out += [Scenario(f"large-{theme}", "large", {"theme": theme}, kind="hash") for theme in THEMES]
    out += [Scenario("large-english", "large", {"lang": "en"})]

    def variant(name, theme="terminal", **kwargs):
        changes = dict(kwargs.pop("changes", {}), theme=theme)
        out.append(Scenario(name, changes=changes, base=f"theme-{theme}", **kwargs))

    overrides = {
        "light": {"background": "#fffdf7", "border": "#d0c8b0", "titlebar": "#f1ead8", "panel": "#f7f2e4",
                  "panel_border": "#d8cfb8", "text": "#201c14", "muted": "#6b6250", "lines": "#ddd5c0",
                  "track": "#e9e2d0", "heatmap_empty": "#ece5d3"},
        "dark": {"background": "#050505", "text": "#e8eaed", "data1": "#f1f3f5", "data2": "#cdd3da",
                 "data3": "#aab2bd", "data4": "#8b949e", "status_live": "#7ee787", "status_wip": "#f2cc60"},
        "languages": {"Python": "#d4d8de"},
        "css": {"both": ".frame{stroke-width:2}", "light": ".t1{letter-spacing:.2px}", "dark": ".t2{opacity:.9}"},
    }

    variant("spanish", changes={"lang": "es"})
    variant("accent-color", changes={"accent": "#ff6600"})
    variant("accent-light-dark", "win11", changes={"accent": {"light": "#4b5563", "dark": "#d4d8de"}})
    variant("accent-distro", changes={"accent": "arch"})
    variant("host", changes={"host": "workbench"})
    variant("overrides", "editor", changes={"theme_overrides": overrides})
    variant("overrides-css-string", changes={"theme_overrides": {"css": ".frame{stroke-width:3}"}})
    variant("scheme-dark", changes={"theme_overrides": {"color_scheme": "dark"}})
    variant("scheme-light", changes={"theme_overrides": {"color_scheme": "light"}})
    variant("scheme-light-overrides", "git",
            changes={"theme_overrides": {"color_scheme": "light", "light": {"background": "#fffef8"}}})

    jpg = {"data/portrait.jpg": support.jpeg(640, 480)}
    cut = {"data/portrait.png": support.png(400, 500)}
    variant("header-jpeg", changes={"portrait": "data/portrait.jpg"}, files=jpg)
    variant("header-cutout", changes={"portrait": "data/portrait.png"}, files=cut)
    variant("header-cutout-narrow", changes={"portrait": "data/portrait.png", "portrait_width": 240}, files=cut)
    variant("header-cutout-handheld", "handheld", changes={"portrait": "data/portrait.png"}, files=cut)
    variant("header-jpeg-handheld", "handheld", changes={"portrait": "data/portrait.jpg"}, files=jpg)
    variant("header-jpeg-crt", "crt", changes={"portrait": "data/portrait.jpg", "accent": "green"}, files=jpg)
    variant("header-animated", changes={"portrait": "data/sheet.webp", "portrait_frames": "data/sheet.json"},
            files={"data/sheet.webp": support.webp_vp8x(900, 320),
                   "data/sheet.json": b'{"frame_w": 300, "frame_h": 320, "durations": [120, 240, 120]}\n'})
    variant("header-fetch", changes={"fetch": [["os", "Example OS"], ["editor", "Ed"], ["shell", "sh"]]})

    variant("tiles", changes={"tiles": ["stars", "followers", "prs", "repos"]})
    variant("tiles-activity", changes={"tiles": ["reviews", "issues", "discussions_answered", "merged_pr_ratio"]})
    variant("tiles-history-level", "classic", changes={
        "tiles": ["contributed_to", "contributions_all_time", "merged_pr_ratio", "reviews"], "level": True, "lang": "es"})
    links = [{"type": "website", "url": "https://example.com"},
             {"type": "linkedin", "url": "https://www.linkedin.com/in/example"},
             {"type": "email", "url": "mailto:someone@example.com"},
             {"type": "github", "url": "https://github.com/example", "label": "Code & more"}]
    variant("links", changes={"links": links})
    variant("links-classic-es", "classic", changes={"links": links, "lang": "es"})
    variant("notable", changes={"notable_contributions": True})
    variant("notable-es-classic", "classic", changes={
        "notable_contributions": {"max": 2, "exclude": ["Sample-Labs"]}, "lang": "es"})
    variant("habits", changes={"coding_habits": True, "timezone": "-03:00"})
    variant("habits-es-classic", "classic", changes={"coding_habits": True, "timezone": "-03:00", "lang": "es"})
    variant("achievements", changes={"achievements": True})
    variant("achievements-macos", "macos", changes={"achievements": True, "accent": "#ff6600"})
    variant("achievements-locked-es-classic", "classic", changes={"achievements": {"locked": True}, "lang": "es"})
    variant("achievements-locked-handheld", "handheld", changes={"achievements": {"locked": True}})
    typing = ["I build things for the command line", "Learning Go, one bug at a time", 'Ask me about <SQL> & "tea" 🍵']
    variant("banner-wave", changes={"header_style": "wave", "typing": typing, "footer": True})
    variant("banner-slice-classic-es", "classic", changes={
        "header_style": "slice", "footer": "Gracias por la visita", "lang": "es", "fetch": [["os", "Example OS"]]})
    variant("banner-rounded", "macos", files=cut, changes={
        "header_style": "rounded", "accent": "#ff6600", "footer": True, "portrait": "data/portrait.png",
        "portrait_width": 240})
    variant("banner-wave-handheld", "handheld", changes={"header_style": "wave", "footer": True})
    variant("typing-crt", "crt", changes={"typing": ["One line, typed once"], "footer": True})
    variant("languages-compact", changes={"languages_layout": "compact"})
    variant("languages-compact-classic-es", "classic", changes={"languages_layout": "compact", "lang": "es"})
    variant("languages-donut", changes={"languages_layout": "donut"})
    variant("languages-donut-macos", "macos", changes={"languages_layout": "donut"})
    variant("languages-donut-handheld", "handheld", changes={"languages_layout": "donut"})
    # a repository and a gist of the same owner, in the order of the README; the gist answers are in the fixture
    repos = support.load_fixture("small")["config"]["projects"]
    gists = [
        {"gist": "5f2c9a1e0b7d4c3a8e6f1d2b9c0a4e71", "title": "Retry helper", "label": "GIST",
         "desc": "A small retry decorator with backoff and a test file, written as a gist.",
         "stack": ["Python", "Backoff"], "status": "Public gist", "kind": "proto"},
        {"gist": "a1b2c3d4e5f60718293a4b5c6d7e8f90", "title": "Cheat sheet", "label": "NOTES",
         "desc": "Notes with a long file name, and a file the bar does not count.",
         "stack": ["Markdown"], "status": "Reference", "kind": "prod"},
    ]
    featured = [repos[0], gists[0], repos[1], gists[1]]
    variant("gists", changes={"projects": featured})
    variant("gists-classic-es", "classic", changes={"projects": featured, "lang": "es"})
    footer = {"made_with": False, "credits": ['Art by <a href="https://example.com">an invented artist</a>.'],
              "extra_sections": [{"heading": "Talks", "html": "<ul><li>An invented talk</li></ul>\n"}]}
    variant("footer", changes=footer)
    variant("credits-old-badge",
            changes={"credits": ["Made with ProfileStudio/ProfileStudio", "An invented art credit"]})
    return {s.name: s for s in out}


SCENARIOS = _scenarios()


@functools.lru_cache(maxsize=None)
def result(name):
    """Each scenario is generated once; the tests share the result."""
    return SCENARIOS[name].run()


def _sha(data, length=None):
    return hashlib.sha256(data).hexdigest()[:length]


def normalize(run):
    """Outputs as text that is the same on every platform.

    Windows writes CRLF, which also changes the two things derived from the file bytes: the
    "?v=" hash in README.md and the inlined images of preview.html. Both are checked against the
    bytes actually written and then replaced with a platform-neutral value.
    """
    lf = {name: data.replace(b"\r\n", b"\n") for name, data in run.outputs.items()}

    def version(match):
        name, digest = match.group(1), match.group(2)
        actual = hashlib.sha1(run.outputs[name]).hexdigest()[:8]
        if digest != actual:
            raise AssertionError(f"README.md points to {name}?v={digest}, but the file hashes to {actual}.")
        return f"{name}?v={hashlib.sha1(lf[name]).hexdigest()[:8]}"

    by_content = {data: name for name, data in lf.items() if name.endswith(".svg")}

    def inlined(match):
        data = base64.b64decode(match.group(1)).replace(b"\r\n", b"\n")
        if data not in by_content:
            raise AssertionError("preview.html inlines an image that is not one of the generated cards.")
        return f'src="data:image/svg+xml;base64,{{{by_content[data]}}}"'

    texts = {}
    for name, data in lf.items():
        text = data.decode("utf-8")
        if name == "README.md":
            text = re.sub(r"(assets/[\w.-]+\.svg)\?v=([0-9a-f]+)", version, text)
        elif name == "preview.html":
            text = re.sub(r'src="data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)"', inlined, text)
        texts[name[len("assets/"):] if name.startswith("assets/") else name] = text
    return texts


def _read(path):
    return path.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def stored(name):
    """The reference of a scenario: {file name: text} for text ones, {file name: sha256} for hash ones.

    None when the scenario has no reference yet.
    """
    scenario, folder = SCENARIOS[name], SNAPSHOTS / name
    if scenario.kind == "hash":
        if not (folder / HASH_LIST).is_file():
            return None
        return {f: h for h, f in (line.split("  ", 1) for line in _read(folder / HASH_LIST).splitlines())}
    if not (folder / FILE_LIST).is_file():
        return None
    out = {}
    for file in _read(folder / FILE_LIST).splitlines():
        own = folder / file
        if not own.is_file() and scenario.base:
            own = SNAPSHOTS / scenario.base / file
        out[file] = _read(own) if own.is_file() else None
    return out


def current(name):
    """What the generator produces now, in the shape of stored()."""
    texts = normalize(result(name))
    if SCENARIOS[name].kind == "hash":
        return {f: _sha(t.encode("utf-8")) for f, t in texts.items()}
    return texts


def write(name):
    """Stores the current output of a scenario as its reference. Bases must be written first."""
    scenario, folder = SCENARIOS[name], SNAPSHOTS / name
    values = current(name)
    if scenario.kind == "hash":
        _write(folder / HASH_LIST, "".join(f"{values[f]}  {f}\n" for f in sorted(values)))
        return
    _write(folder / FILE_LIST, "".join(f"{f}\n" for f in sorted(values)))
    base = current(scenario.base) if scenario.base else {}
    for file, text in values.items():
        if base.get(file) != text:
            _write(folder / file, text)
