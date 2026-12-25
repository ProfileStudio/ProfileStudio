"""Brand logos from one pinned simple-icons release (CC0-1.0), cached in the profile repository.

Everything read here, downloaded or cached, is untrusted: only a checked path and color are used.
See openspec/changes/archive/2026-12-23-add-toolkit-icons/design.md.
"""
import http.client
import json
import re
import unicodedata
import urllib.request
from typing import NamedTuple

from .state import ctx
from .styles import contrast, fills

ICON_VERSION = "16.41.0"
ICON_SOURCE = f"https://cdn.jsdelivr.net/npm/simple-icons@{ICON_VERSION}"
ICON_SIZE = 12
ICON_GAP = 5
ICON_CONTRAST = 3  # a brand color below this against the background gives way to the label color
ICON_ONE_COLOR_THEMES = ("handheld", "crt")

ICON_SLUG = re.compile(r"[a-z0-9_]{1,64}")
ICON_PATH = re.compile(r"[Mm][MmZzLlHhVvCcSsQqTtAaEe0-9 ,.+-]*")
ICON_HEX = re.compile(r"[0-9A-Fa-f]{6}")
ICON_PATH_LIMIT = 100_000
ICON_RESERVED = {"con", "prn", "aux", "nul", *(f"{p}{n}" for p in ("com", "lpt") for n in range(10))}

# Common spellings whose slug is not the plain one; None: no logo (the plain slug is another brand)
ICON_ALIASES = {
    "c#": None, "f#": "fsharp", "shell": None, "make": None,
    "golang": "go", "java": "openjdk", "js": "javascript", "ts": "typescript", "html": "html5", "css3": "css",
    "scss": "sass", "bash": "gnubash", "objective-c": None,
    "node": "nodedotjs", "nodejs": "nodedotjs", "node js": "nodedotjs",
    "next": "nextdotjs", "nextjs": "nextdotjs", "nuxtjs": "nuxt", "nuxt.js": "nuxt",
    "vue": "vuedotjs", "vuejs": "vuedotjs", "react.js": "react", "reactjs": "react", "react native": "react",
    "sveltekit": "svelte", "express.js": "express", "expressjs": "express", "nest": "nestjs",
    "rails": "rubyonrails", "tailwind": "tailwindcss", "material ui": "mui", "d3.js": "d3",
    "threejs": "threedotjs",
    "asp.net": "dotnet", "asp.net core": "dotnet", ".net core": "dotnet", ".net framework": "dotnet",
    "postgres": "postgresql", "mongo": "mongodb", "elastic": "elasticsearch",
    "kafka": "apachekafka", "spark": "apachespark", "airflow": "apacheairflow", "k8s": "kubernetes",
    "argo cd": "argo", "argocd": "argo", "gcp": "googlecloud", "google cloud platform": "googlecloud",
    "arch": "archlinux", "unreal": "unrealengine", "intellij": "intellijidea", "sklearn": "scikitlearn",
    "jupyter notebook": "jupyter", "vim script": "vim",
}
ICON_TITLE_CHARS = {"+": "plus", ".": "dot", "&": "and", "đ": "d", "ħ": "h", "ı": "i", "ĸ": "k", "ŀ": "l",
                    "ł": "l", "ß": "ss", "ŧ": "t", "ø": "o"}


class Icon(NamedTuple):
    slug: str
    hex: str  # brand color, without "#"
    d: str    # path on a 24 x 24 box


def icon_slug(name):
    """The simple-icons slug of a technology name, or None."""
    key = " ".join(name.lower().split())
    if key in ICON_ALIASES:
        slug = ICON_ALIASES[key]
    elif "#" in key:  # dropping it would turn "X#" into the logo of "X"
        slug = None
    else:  # the title rules of simple-icons
        text = "".join(ICON_TITLE_CHARS.get(c, c) for c in key)
        slug = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", text))
    if slug and ICON_SLUG.fullmatch(slug) and slug not in ICON_RESERVED:
        return slug
    return None


def checked_icon(slug, color, path):
    """An Icon from untrusted values, or ValueError."""
    if not (isinstance(color, str) and ICON_HEX.fullmatch(color)):
        raise ValueError(f"{slug}: not a color")
    if not (isinstance(path, str) and len(path) <= ICON_PATH_LIMIT and ICON_PATH.fullmatch(path)):
        raise ValueError(f"{slug}: not a path")
    return Icon(slug, color, path)


def icon_download(url, limit):
    """GET from the icon host. Not request(): that one sends the GitHub token."""
    req = urllib.request.Request(url, headers={"User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = resp.read(limit + 1)
    if len(data) > limit:
        raise ValueError("answer too large")
    return data


def icon_colors(data):
    """{slug: brand color} of the release, from its data file."""
    entries = json.loads(data.decode("utf-8"))
    if isinstance(entries, dict):
        entries = entries.get("icons")
    colors = {e["slug"]: e["hex"] for e in entries or []
              if isinstance(e, dict) and isinstance(e.get("slug"), str) and isinstance(e.get("hex"), str)}
    if not colors:  # never take an unreadable index for "no icon exists"
        raise ValueError("no icons in the index")
    return colors


def icon_path_of(slug, data):
    """The path of a downloaded icon. The rest of the SVG is dropped."""
    text = data.decode("utf-8")
    paths = re.findall(r'<path d="([^"]*)"\s*/>', text)
    if len(paths) != 1 or text.count("<path") != 1:
        raise ValueError(f"{slug}: expected one path")
    return paths[0]


def read_icon(file, slug):
    """(True, Icon or None if there is no such icon) from a valid cache file, else (False, None)."""
    try:
        if file.stat().st_size > 2 * ICON_PATH_LIMIT:
            return False, None
        entry = json.loads(file.read_text(encoding="utf-8"))
        if entry["version"] != ICON_VERSION:
            return False, None
        if entry.get("absent") is True:
            return True, None
        return True, checked_icon(slug, entry["hex"], entry["d"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return False, None


def write_icon(file, entry):
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes((json.dumps({"version": ICON_VERSION, **entry}) + "\n").encode("utf-8"))
    except OSError as error:
        print(f"  warning: could not save {file.name} ({error})")


def fetch_icons(slugs, folder):
    """Downloads and caches the icons of slugs. What fails is left for a later run."""
    found = {}
    failed = (OSError, ValueError, TypeError, RecursionError, http.client.HTTPException)
    try:
        colors = icon_colors(icon_download(f"{ICON_SOURCE}/data/simple-icons.json", 4_000_000))
        for slug in slugs:
            if slug not in colors:
                write_icon(folder / f"{slug}.json", {"absent": True})
                continue
            data = icon_download(f"{ICON_SOURCE}/icons/{slug}.svg", 2 * ICON_PATH_LIMIT)
            try:
                icon = checked_icon(slug, colors[slug], icon_path_of(slug, data))
            except ValueError as error:
                print(f"  warning: icon not used, {error}")
                continue
            found[slug] = icon
            write_icon(folder / f"{slug}.json", {"hex": icon.hex, "d": icon.d})
    except failed as error:
        print(f"  warning: icons not downloaded ({error}); they show without their logo until a later run.")
    return found


def load_icons(names):
    """{name: Icon} for the names with a logo, from data/icons/ or, once, from the network."""
    folder = ctx.root / "data" / "icons"
    slugs = {name: icon_slug(name) for name in names}
    found, missing = {}, []
    for slug in dict.fromkeys(filter(None, slugs.values())):
        cached, icon = read_icon(folder / f"{slug}.json", slug)
        if cached:
            found[slug] = icon
        else:
            missing.append(slug)
    if missing:
        found.update(fetch_icons(missing, folder))
    return {name: found[slug] for name, slug in slugs.items() if found.get(slug)}


def icon_mark(icon, x, y, cls, size=ICON_SIZE):
    """The logo with its top left corner at x, y. cls gives its color; "si-<slug>" allows the brand one."""
    return (f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:g})" d="{icon.d}" '
            f'class="{cls} si-{icon.slug}"/>')


def brand_style(icons, background=".chip"):
    """<style> with the brand color of each icon, in the palettes where it can be read on background."""
    if ctx.theme in ICON_ONE_COLOR_THEMES:
        return ""
    css = ""
    unique = sorted(set(icons))
    for mode, fill in fills(background).items():
        rules = "".join(f".si-{i.slug}{{fill:#{i.hex}}}" for i in unique
                        if fill and (contrast(f"#{i.hex}", fill) or 0) >= ICON_CONTRAST)
        if rules:
            css += f"@media (prefers-color-scheme:{mode}){{{rules}}}" if mode else rules
    return f"<style>{css}</style>" if css else ""
