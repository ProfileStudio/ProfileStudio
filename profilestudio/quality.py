"""The quality report that closes a run: contrast, alt text, image size and motion. Warnings only.

The checks take data and return messages; read_images() is the only part that reads files.
See openspec/changes/archive/2026-12-24-add-accessibility-checks/design.md for the limits.
"""
import base64
import re
from html.parser import HTMLParser
from typing import NamedTuple
from urllib.parse import unquote

ALT_LIMIT = 500                      # characters
IMAGE_LIMIT = 1024 * 1024            # bytes, one image
TOTAL_LIMIT = 3 * 1024 * 1024        # bytes, all the images of the README


class ReadmeImage(NamedTuple):
    src: str
    alt: object  # None without the attribute
    lone_link: bool = False  # it is all that names a link


# ── images of the README ──
CODE = re.compile(r"^(```|~~~).*?^\1\s*?$|<[^<>]*>|`[^`\n]*`", re.M | re.S)
MD_IMAGE = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?[^)]*\)")
MD_LINKED = re.compile(r"\[\s*(<img\b[^>]*>)\s*\]\([^)]*\)")


def markdown_to_html(text):
    """Enough Markdown for the images: code is left out, ![alt](src) and links around it become HTML."""
    text = CODE.sub(lambda m: m.group(0) if m.group(0).startswith("<") else "", text)
    text = MD_IMAGE.sub(lambda m: f'<img src="{m.group(2)}" alt="{m.group(1).replace(chr(34), "&quot;")}">', text)
    return MD_LINKED.sub(r"<a>\1</a>", text)


class ImageCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images = []  # ReadmeImage
        self.sources = []  # of <source> in <picture>, which carry no alt
        self.link = None  # (named, [positions of its images]) of the open <a>

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            named = any((attrs.get(k) or "").strip() for k in ("aria-label", "title"))
            self.link = [named, []]
        elif tag == "img":
            alt = attrs["alt"] or "" if "alt" in attrs else None
            if self.link:
                self.link[1].append(len(self.images))
                if (alt or "").strip():
                    self.link[0] = True
            self.images.append(ReadmeImage(attrs.get("src") or "", alt))
        elif tag == "source":
            self.sources += [part.split()[0] for part in (attrs.get("srcset") or "").split(",") if part.split()]

    def handle_data(self, data):
        if self.link and data.strip():
            self.link[0] = True

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            named, positions = self.link
            if not named:
                for i in positions:
                    self.images[i] = self.images[i]._replace(lone_link=True)
            self.link = None


def readme_images(text):
    """(images with alt text, sources of <picture>) of a README."""
    parser = ImageCollector()
    parser.feed(markdown_to_html(text))
    parser.close()
    return parser.images, parser.sources


def local_path(src):
    """The path inside the repository that src points to, or None for remote and data: images."""
    if not src or src.startswith("//") or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", src):
        return None
    path = unquote(re.split(r"[?#]", src)[0]).lstrip("/")
    while path.startswith("./"):
        path = path[2:]
    return path or None


def read_images(root, sources):
    """{path: bytes} of the local images that exist inside root."""
    files, base = {}, root.resolve()
    for src in sources:
        path = local_path(src)
        if path is None or path in files:
            continue
        try:
            found = (base / path).resolve()
            found.relative_to(base)  # a path that leaves the repository is not part of it
            files[path] = found.read_bytes()
        except (OSError, ValueError):
            continue
    return files


# ── alt text ──
def alt_warnings(images, cards=()):
    """cards: paths of the images this run generated."""
    out = []
    for image_ in images:
        path = local_path(image_.src)
        name = path or image_.src[:60]
        if image_.alt is None:
            out.append(f"{name} has no alt text")
        elif not image_.alt.strip():
            if image_.lone_link:
                out.append(f"{name} has an empty alt text and is all its link holds: the link has no name")
            elif path in cards or image_.alt:  # only spaces is not the decorative ""
                out.append(f"{name} has an empty alt text")
        elif len(image_.alt) > ALT_LIMIT:
            out.append(f"{name} has {len(image_.alt)} characters of alt text (limit: {ALT_LIMIT})")
    return list(dict.fromkeys(out))


# ── size ──
def readable_size(size):
    return f"{size / 1024 / 1024:.2f} MB" if size >= 1024 * 1024 else f"{size / 1024:.0f} KB"


def size_warnings(files):
    """files: {path: bytes}."""
    out = [f"{path} is {readable_size(len(data))} (budget per image: {readable_size(IMAGE_LIMIT)})"
           for path, data in files.items() if len(data) > IMAGE_LIMIT]
    total = sum(map(len, files.values()))
    if total > TOTAL_LIMIT:
        largest = max(files, key=lambda path: len(files[path]))
        out.append(f"the {len(files)} images add up to {readable_size(total)} (budget: {readable_size(TOTAL_LIMIT)}); "
                   f"the largest is {largest}, {readable_size(len(files[largest]))}")
    return out


# ── motion ──
SMIL = re.compile(r"<(?:[\w-]+:)?(animate|animateTransform|animateMotion|animateColor|set)(?=[\s/>])")
DATA_IMAGE = re.compile(r"data:image/(?:gif|png|apng|webp|svg\+xml);base64,([A-Za-z0-9+/=\s]+)")


def gif_frames(data):
    """Number of frames of a GIF, counted up to 2."""
    i, frames = 13, 0
    if len(data) > 10 and data[10] & 0x80:
        i += 3 * 2 ** ((data[10] & 7) + 1)
    while i < len(data) and frames < 2:
        if data[i] == 0x2C and i + 9 < len(data):  # image
            frames += 1
            flags = data[i + 9]
            i += 10 + (3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0) + 1
        elif data[i] == 0x21:  # extension
            i += 2
        else:
            break
        while i < len(data) and data[i]:  # sub-blocks
            i += data[i] + 1
        i += 1
    return frames


def png_is_animated(data):
    """An APNG announces its frames in an acTL chunk before the first image data."""
    i = 8
    while i + 8 <= len(data):
        length, tag = int.from_bytes(data[i:i + 4], "big"), data[i + 4:i + 8]
        if tag == b"acTL":
            return int.from_bytes(data[i + 8:i + 12], "big") > 1
        if tag == b"IDAT":
            break
        i += 12 + length
    return False


def css_blocks(css):
    """(prelude, body) of each top-level block."""
    depth, start, open_at = 0, 0, 0
    for i, char in enumerate(css):
        if char == "{":
            if not depth:
                open_at = i
            depth += 1
        elif char == "}" and depth:
            depth -= 1
            if not depth:
                yield css[start:open_at].split(";")[-1].strip(), css[open_at + 1:i]
                start = i + 1


def css_animations(css, animated, stopped, reduce=False):
    """Collects the selectors that animate and those a reduced-motion block stops."""
    for prelude, body in css_blocks(css):
        if prelude.startswith("@media"):
            query = prelude.replace(" ", "")
            if "prefers-reduced-motion:no-preference" not in query:  # what is in there is safe
                css_animations(body, animated, stopped, reduce or "prefers-reduced-motion" in query)
        elif not prelude.startswith("@"):
            selectors = [s.strip() for s in prelude.split(",")]
            declarations = [d.split(":", 1) for d in body.split(";") if ":" in d]
            for name, value in ((n.strip().lower(), v.replace("!important", "").strip().lower())
                                for n, v in declarations):
                still = (name in ("animation", "animation-name") and value == "none") or \
                        (name == "animation-play-state" and value == "paused")
                if reduce and still:
                    stopped.update(selectors)
                elif not reduce and name in ("animation", "animation-name") and value != "none":
                    animated.update(selectors)


def moving_css(svg):
    """Selectors of an SVG whose CSS animation goes on under reduced motion."""
    css = "".join(re.findall(r"<style[^>]*>(.*?)</style>", svg, re.S))
    css = re.sub(r"/\*.*?\*/|<!\[CDATA\[|\]\]>", "", css, flags=re.S)
    animated, stopped = set(), set()
    css_animations(css, animated, stopped)
    for style_ in re.findall(r"""<[^>]*\sstyle\s*=\s*(?:"([^"]*)"|'([^']*)')""", svg):
        if re.search(r"(?:^|;)\s*animation(?:-name)?\s*:(?!\s*none)", "".join(style_)):
            animated.add("style attribute")
    return set() if "*" in stopped else animated - stopped


def motion_reasons(data, depth=0):
    """Why an image moves whatever the viewer asks for: a set of short texts."""
    if data[:4] == b"GIF8":
        return {"an animated GIF"} if gif_frames(data) > 1 else set()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return {"an animated PNG"} if png_is_animated(data) else set()
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return {"an animated WebP"} if data[12:16] == b"VP8X" and len(data) > 20 and data[20] & 2 else set()
    if b"<svg" not in data[:2000]:
        return set()
    svg = data.decode("utf-8", errors="replace")
    reasons = {f"SMIL <{tag}>" for tag in SMIL.findall(svg)}
    reasons |= {f"CSS animation on {selector}" for selector in moving_css(svg)}
    if depth < 2:
        for encoded in DATA_IMAGE.findall(svg):
            try:
                reasons |= motion_reasons(base64.b64decode(encoded), depth + 1)
            except ValueError:
                pass
    return reasons


def motion_warnings(files):
    """files: {path: bytes}."""
    out = []
    for path, data in files.items():
        reasons = motion_reasons(data)
        if reasons:
            hint = "; scripts/frames.py makes a header that stops" if any("animated" in r for r in reasons) else ""
            out.append(f"{path} keeps moving under reduced motion: {', '.join(sorted(reasons))}{hint}")
    return out


# ── report ──
def quality_report(readme, files, contrast_warnings=(), cards=()):
    """The lines to print. readme: its text; files: what read_images() found for it."""
    images, sources = readme_images(readme)
    remote = {src for src in [i.src for i in images] + sources if src and local_path(src) is None}
    skipped = f" ({len(remote)} remote image(s) not checked)" if remote else ""
    found = [("contrast", w) for w in contrast_warnings]
    found += [("alt text", w) for w in alt_warnings(images, cards)]
    found += [("size", w) for w in size_warnings(files)]
    found += [("motion", w) for w in motion_warnings(files)]
    if not found:
        return [f"Quality report: no problems found{skipped}."]
    count = "1 warning" if len(found) == 1 else f"{len(found)} warnings"
    return [f"Quality report: {count}{skipped}"] + [f"  - {kind}: {message}" for kind, message in found]


def printable(line, stream):
    """line with what stream cannot encode written as escapes: a Windows pipe is often cp1252."""
    encoding = getattr(stream, "encoding", None) or "utf-8"  # a replaced stdout may not say
    return line.encode(encoding, "backslashreplace").decode(encoding)


def check_quality(root, readme, contrast_warnings, cards):
    """The report of a run. It never stops it: a failure here is one more line."""
    try:
        images, sources = readme_images(readme)
        files = read_images(root, [i.src for i in images] + sources)
        return quality_report(readme, files, contrast_warnings, cards)
    except Exception as error:  # the cards are already written
        return [f"Quality report: could not be completed ({type(error).__name__}: {error})."]
