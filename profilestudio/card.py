"""What a card is, and the helpers that place its image in README.md."""
import hashlib
import html
import re
from typing import Callable, NamedTuple

from .drawing import esc
from .state import ctx


class Card(NamedTuple):
    """A card and its metadata. Each module in cards/ defines one, and registry.py lists it."""

    id: str
    name: str
    build: Callable     # build(cfg, **data) -> {file name: svg}
    readme: Callable    # readme(cfg) -> lines of README.md
    section: str = ""   # STRINGS key of the heading it goes under; neighbors with the same one share it
    data: tuple = ()    # keys of DATA (github.py): what build() receives besides cfg
    options: dict = {}  # its profile.json keys, as JSON Schema; without a "default", the key is required
    closing: bool = False  # after extra_sections, at the end of README.md
    check: Callable = None  # check(cfg) -> (path, message) pairs for what the schema of options cannot say


def src(name):
    """Image path with a content hash, so GitHub's image cache never shows an old card."""
    digest = hashlib.sha1((ctx.assets / name).read_bytes()).hexdigest()[:8]
    return f"assets/{name}?v={digest}"


def image(name, alt, width="100%"):
    return f'<img src="{src(name)}" width="{width}" alt="{esc(alt)}">'


# ── cards that may have nothing to show ──
# Such a card writes a <metadata> mark in its SVG. Only a file that carries it is deleted or shown,
# so an image of the user's with the same name stays as it is.
def made_here(name, mark):
    path = ctx.assets / name
    return path.is_file() and mark.encode() in path.read_bytes()


def remove_own(name, mark):
    """Deletes the image of an earlier run, when the card has nothing to show now."""
    if made_here(name, mark):
        (ctx.assets / name).unlink()
        print(f"  removed assets/{name}")


def own_image(name, mark):
    """The README line of the card, with the title of the SVG as alternative text; none without the file."""
    if not made_here(name, mark):
        return []
    title = re.search(r"<title>(.*?)</title>", (ctx.assets / name).read_text(encoding="utf-8"), re.S)
    return [image(name, html.unescape(title.group(1)))]
