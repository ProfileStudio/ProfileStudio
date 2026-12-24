"""What a card is, and the helpers that place its image in README.md."""
import hashlib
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
