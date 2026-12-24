"""Contact and social links: a row of small buttons under the header, one image per link.

GitHub shows an SVG as <img>, where links do nothing, so README.md wraps each image in its own <a>.
The generic icons are original drawings. See openspec/changes/archive/2026-12-23-add-social-links/design.md.
"""
import re
import unicodedata
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

from ..card import Card, src
from ..drawing import M, bevel, esc, icon_chip_text_width, svg, t
from ..hints import suggestion
from ..icons import Icon, icon_mark, load_icons
from ..state import ctx

# type -> (name of the service, or None when STRINGS has it as link_<type>; generic icon or None)
LINK_TYPES = {
    "website": (None, "globe"), "blog": (None, "page"), "email": (None, "mail"), "rss": ("RSS", "rss"),
    "portfolio": (None, "briefcase"), "link": (None, "chain"),
    "linkedin": ("LinkedIn", "briefcase"),  # simple-icons removed its logo: never imitate it
    "github": ("GitHub", None), "gitlab": ("GitLab", None), "codeberg": ("Codeberg", None), "x": ("X", None),
    "bluesky": ("Bluesky", None), "mastodon": ("Mastodon", None), "threads": ("Threads", None),
    "facebook": ("Facebook", None), "instagram": ("Instagram", None), "tiktok": ("TikTok", None),
    "youtube": ("YouTube", None), "twitch": ("Twitch", None), "discord": ("Discord", None),
    "telegram": ("Telegram", None), "whatsapp": ("WhatsApp", None), "reddit": ("Reddit", None),
    "stackoverflow": ("Stack Overflow", None), "devto": ("DEV", None), "medium": ("Medium", None),
    "hashnode": ("Hashnode", None), "substack": ("Substack", None), "kaggle": ("Kaggle", None),
    "orcid": ("ORCID", None), "npm": ("npm", None), "nuget": ("NuGet", None), "kofi": ("Ko-fi", None),
    "patreon": ("Patreon", None), "buymeacoffee": ("Buy Me a Coffee", None),
}
LINK_SLUGS = {"devto": "devdotto"}  # where the simple-icons slug is not the type

# Original drawings on a 24 x 24 box. Solid parts go clockwise and holes the other way.
LINK_ICONS = {
    "globe": "M12 2a10 10 0 1 1 0 20a10 10 0 1 1 0-20zM12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16z"
             "M12 2a5 10 0 1 1 0 20a5 10 0 1 1 0-20zM12 4a3 8 0 1 0 0 16a3 8 0 1 0 0-16zM3 11h18v2H3z",
    "page": "M5 2h10l5 5v15H5zM8 6v2h5V6zM8 10v2h8v-2zM8 14v2h8v-2z",
    "mail": "M2 4h20v16H2zM4 8v10h16V8l-8 5zM5.2 6L12 10.2L18.8 6z",
    "rss": "M6 15a3 3 0 1 1 0 6a3 3 0 1 1 0-6zM3 9c6.6 0 12 5.4 12 12h-3.5c0-4.7-3.8-8.5-8.5-8.5z"
           "M3 2.5c10.2 0 18.5 8.3 18.5 18.5H18c0-8.3-6.7-15-15-15z",
    "briefcase": "M8 7V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v3h-2V4h-4v3zM4 7h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4"
                 "a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2zM2 12.5V14h20v-1.5z",
    "chain": "M10 6H7a6 6 0 0 0 0 12h3v-2.6H7a3.4 3.4 0 0 1 0-6.8h3zM14 6h3a6 6 0 0 1 0 12h-3v-2.6h3"
             "a3.4 3.4 0 0 0 0-6.8h-3zM8 10.7h8v2.6H8z",
}

LINK_MARK = "<metadata>profilestudio:link</metadata>"  # only files with it are ever deleted
LINK_FILE = re.compile(r"social-[a-z]+(-\d+)?\.svg")
LINK_HEIGHT = 28  # of the button; the image adds the margin of every card
LINK_ICON_SIZE = 14
LINK_FONT_SIZE = 12
LINK_LABEL_WIDTH = 180  # longer labels are cut


class Link(NamedTuple):
    kind: str
    url: str
    label: str  # "" when profile.json gives none
    file: str


def link_character_allowed(c, spaces):
    """No control, separator, surrogate or unassigned character; with spaces, a plain space passes."""
    if c == " ":
        return spaces
    category = unicodedata.category(c)
    return category[0] not in "CZ" or (spaces and c in "\u200c\u200d")  # joiners of emoji and scripts


def link_destination(url):
    """What the URL opens, for people: the address of a mailto:, else host and path. None if unsafe."""
    if not all(link_character_allowed(c, False) for c in url):
        return None  # browsers drop some of them before reading the scheme
    try:
        parts = urlsplit(url)
        host = parts.hostname
        parts.port  # raises on a port that is not a number
    except ValueError:
        return None
    if parts.scheme == "mailto":  # urlsplit writes the scheme in lower case
        address = unquote(parts.path)
        return address if re.fullmatch(r"[^@\s]+@[^@\s]+", address) else None
    if parts.scheme == "https" and url[6:8] == "//" and host:
        return (parts.netloc.rsplit("@", 1)[-1] + parts.path).rstrip("/")
    return None


def link_errors(cfg):
    """What is wrong with "links", as (path, message) pairs."""
    links = cfg.get("links")
    if not isinstance(links, list):
        yield "links", 'links: use a list, such as [{"type": "website", "url": "https://example.com"}].'
        return
    for i, entry in enumerate(links):
        where = f"links[{i}]"
        shape = f'{where}: use {{"type": ..., "url": ..., "label": ...}} (label is optional), not {entry!r}.'
        if not isinstance(entry, dict):
            yield where, shape
            continue
        kind, url, label = entry.get("type"), entry.get("url"), entry.get("label")
        for key in entry:
            if key not in ("type", "url", "label") and not key.startswith("_"):
                yield f"{where}.{key}", shape + suggestion(key, ("type", "url", "label"))
        if not isinstance(kind, str) or kind not in LINK_TYPES:
            yield f"{where}.type", (f"{where}: unknown type {kind!r}; use one of: {', '.join(LINK_TYPES)}."
                                    f"{suggestion(kind, LINK_TYPES)}")
        else:
            where += f" ({kind})"
        if not isinstance(url, str) or link_destination(url) is None:
            yield f"links[{i}].url", (f"{where}: {url!r} is not allowed; use an https:// URL or "
                                      "mailto:you@example.com, without spaces.")
        if label is not None and not (isinstance(label, str) and label.strip()
                                      and all(link_character_allowed(c, True) for c in label)):
            yield f"links[{i}].label", f"{where}: the label must be one line of text, not {label!r}."


def profile_links(links):
    """The links of profile.json, already checked by link_errors(), with the file of each."""
    out, seen = [], {}
    for entry in links:
        kind, label = entry["type"], entry.get("label")
        seen[kind] = seen.get(kind, 0) + 1
        number = f"-{seen[kind]}" if seen[kind] > 1 else ""
        out.append(Link(kind, entry["url"], (label or "").strip(), f"social-{kind}{number}.svg"))
    return out


def link_name(link):
    return link.label or LINK_TYPES[link.kind][0] or ctx.text[f"link_{link.kind}"]


def link_alt(link):
    return f"{link_name(link)}: {link_destination(link.url)}"


def link_text_width(text):
    return icon_chip_text_width(text, LINK_FONT_SIZE, mono=ctx.theme in ("vim", "crt", "sql"))


def link_button(link, icon):
    """One button in the window colors of the theme."""
    text = link_name(link)
    if link_text_width(text) > LINK_LABEL_WIDTH:
        # three dots, not "…": its width differs too much between fonts to be estimated
        while text and link_text_width(text + "...") > LINK_LABEL_WIDTH:
            text = text[:-1]
        text = text.rstrip() + "..."
    mono = ctx.theme in ("vim", "crt", "sql")
    pad, gap, h = 11, 7, LINK_HEIGHT
    # proportional widths are the widest of the theme's fonts, so less padding goes after the text
    right = pad if mono or ctx.theme == "handheld" else pad - 2
    w = round(pad + LINK_ICON_SIZE + gap + link_text_width(text) + right)
    rx = {"terminal": 6, "editor": 3, "classic": 0, "win11": 6, "macos": h // 2, "ide": 6, "vim": 3,
          "notebook": 3, "handheld": 2, "crt": 4, "browser": 8, "sql": 0, "git": 6}[ctx.theme]
    defs = f'<clipPath id="fc"><rect x="{M}" y="{M}" width="{w}" height="{h}" rx="{rx}"/></clipPath>'
    if ctx.theme == "classic":  # a raised button
        body = f'<rect x="{M}" y="{M}" width="{w}" height="{h}" class="frame"/>' + bevel(M, M, w, h)
    else:
        sw = 2 if ctx.theme == "handheld" else 1
        body = (f'<rect x="{M + 0.5}" y="{M + 0.5}" width="{w - 1}" height="{h - 1}" rx="{rx}" class="frame" '
                f'stroke-width="{sw}"/>')
    body += icon_mark(icon, M + pad, M + (h - LINK_ICON_SIZE) / 2, "ac", LINK_ICON_SIZE)
    body += t(M + pad + LINK_ICON_SIZE + gap, M + h / 2 + 4.2, text, LINK_FONT_SIZE, "t1", mono=mono)
    return svg(w + 2 * M, h + 2 * M, link_alt(link), LINK_MARK + body, defs)


def build_links(cfg):
    links = profile_links(cfg["links"])
    brands = [LINK_SLUGS.get(k.kind, k.kind) for k in links if not LINK_TYPES[k.kind][1]]
    logos = load_icons(brands) if brands else {}  # generic icons need no network
    out = {}
    for link in links:
        generic = LINK_TYPES[link.kind][1]
        slug = LINK_SLUGS.get(link.kind, link.kind)
        icon = None if generic else logos.get(slug)
        if not icon:  # also a logo that could not be had
            drawing = generic or "chain"
            icon = Icon(drawing, "", LINK_ICONS[drawing])
        out[link.file] = link_button(link, icon)
    return out


def links_readme(cfg):
    """One <a> per line, with nothing but the image inside: GitHub would underline a space there."""
    links = profile_links(cfg["links"])
    if not links:
        return []
    height = LINK_HEIGHT + 2 * M
    row = [f'<a href="{esc(k.url)}" title="{esc(link_alt(k))}"><img src="{src(k.file)}" height="{height}" '
           f'alt="{esc(link_alt(k))}" title="{esc(link_alt(k))}"></a>' for k in links]
    return ['<p align="center">', *row, "</p>"]


def remove_stale_links(written):
    """Deletes the buttons of links that are gone: only files that carry the mark of this card."""
    for file in ctx.assets.glob("social-*.svg"):
        if file.name in written or not LINK_FILE.fullmatch(file.name) or not file.is_file():
            continue
        if LINK_MARK.encode() in file.read_bytes():
            file.unlink()
            print(f"  removed assets/{file.name}")


LINKS_CARD = Card(
    id="links",
    name="Links",
    build=build_links,
    readme=links_readme,
    check=link_errors,
    options={
        "links": {
            "type": "array", "default": [],
            "description": "Contact and social links, shown as buttons under the header. An email "
                           "address written here is public.",
            "items": {"type": "object", "required": ["type", "url"], "additionalProperties": False,
                      "patternProperties": {"^_": {}},
                      "properties": {
                          "type": {"type": "string", "enum": list(LINK_TYPES),
                                   "description": "The service; it chooses the icon and the default name."},
                          "url": {"type": "string", "pattern": r"^([Hh][Tt][Tt][Pp][Ss]://|[Mm][Aa][Ii][Ll][Tt][Oo]:)\S+$",
                                  "description": "https:// or mailto: only."},
                          "label": {"type": ["string", "null"], "description": "Name on the button."}}},
        },
    },
)
