"""Language stack: the languages of the public repositories, weighted by code.

"languages_layout" draws the same figures as bars, in two columns or as a donut. The idea of offering
layouts comes from github-readme-stats (MIT). See openspec/changes/archive/2026-12-24-add-language-layouts/design.md.
"""
import math

from ..card import Card, image
from ..drawing import IW, IX, M, PX, W, bar, fit, svg, t, tile
from ..langs import LANG_LABELS, lang_color, lang_segments
from ..state import ctx
from ..styles import mono, retro
from ..themes import HANDHELD
from ..window import shell, titles, window_title


LANG_LAYOUTS = ("bars", "compact", "donut")
LANG_TOP = 6  # languages listed by name
DONUT_RADIUS = 82  # outer radius
DONUT_WIDTHS = {"editor": 24, "vim": 22, "sql": 22, "notebook": 24, "win11": 30, "macos": 34, "browser": 30}
DONUT_BLOCKS = {"terminal": 48, "git": 48, "classic": 36}  # block ring, like their segmented bars
DONUT_PIXEL = 8  # side of a cell of the pixel ring (handheld, crt)
DONUT_PIXEL_LEAST = 16  # degrees of the smallest slice there, so that some pixels survive the blank lines
# handheld has four greens, one of them the background: the slices take turns with the darkest and a
# light one, and the third is for a last slice that would meet the first in the same tone.
HANDHELD_SHADES = (HANDHELD[0], "#5f7f12", HANDHELD[1])
# crt has one color: neighbors differ in brightness too.
CRT_SHADES = (1, 0.45, 0.75, 0.3, 0.9, 0.55, 0.65)
SQUARE_SWATCH = ("terminal", "classic", "git", "handheld", "crt", "sql")


def share_text(frac):
    """Whole percent that never says 0% of a language that is there, nor 100% of one that has company."""
    if frac < 0.005:
        return "<1%"
    if 0.995 <= frac < 1:
        return ">99%"
    return f"{frac * 100:.0f}%"


def lang_name(name):
    """name: None for the languages after the first LANG_TOP, added up."""
    return ctx.text["lang_other"] if name is None else LANG_LABELS.get(name, name)


def handheld_shade(index, count):
    """The tone of one of count slices: never that of its neighbors, around the ring included."""
    if count % 2 and count > 1 and index == count - 1:
        return HANDHELD_SHADES[2]
    return HANDHELD_SHADES[index % 2]


def lang_paint(name, index, count=0):
    """The fill of the slice and the swatch of one language. count: the slices of the donut, 0 elsewhere."""
    shade, own = "", name in ctx.overrides.get("languages", {})
    if ctx.theme == "handheld" and count and not own:
        return f'fill="{handheld_shade(index, count)}"'
    if ctx.theme == "crt" and not own:
        shade = f' fill-opacity="{CRT_SHADES[index % len(CRT_SHADES)]}"'
    if name is None:  # the muted color of the theme
        return 'class="t2"' + shade
    return f'fill="{lang_color(name)}"{shade}'


def swatch(x, y, name, index, count=0):
    """The mark of a language, centered on x, y."""
    if ctx.theme in SQUARE_SWATCH:
        return f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" {lang_paint(name, index, count)}/>'
    return f'<circle cx="{x}" cy="{y}" r="5" {lang_paint(name, index, count)}/>'


def portions(shares, units, least):
    """Splits units in proportion to shares, none below least, so that the small ones can be seen."""
    small = set()
    while True:
        free = units - least * len(small)
        rest = sum(share for i, share in enumerate(shares) if i not in small)
        more = {i for i, share in enumerate(shares) if i not in small and share / rest * free < least}
        if not more:
            return [least if i in small else share / rest * free for i, share in enumerate(shares)]
        small |= more


def whole_portions(shares, units, least):
    """portions() in whole units that still add up to units (largest remainder)."""
    exact = portions(shares, units, least)
    counts = [int(value) for value in exact]
    for i in sorted(range(len(exact)), key=lambda i: counts[i] - exact[i])[:units - sum(counts)]:
        counts[i] += 1
    return counts


def sector(cx, cy, inner, outer, start, sweep, paint):
    """Part of a ring, filled. Angles in degrees, clockwise from 12 o'clock."""
    def point(radius, angle):
        return (f"{cx + radius * math.sin(math.radians(angle)):.2f} "
                f"{cy - radius * math.cos(math.radians(angle)):.2f}")

    large, end = int(sweep > 180), start + sweep
    return (f'<path d="M{point(outer, start)}A{outer} {outer} 0 {large} 1 {point(outer, end)}'
            f'L{point(inner, end)}A{inner} {inner} 0 {large} 0 {point(inner, start)}Z" {paint}/>')


def whole_ring(cx, cy, inner, outer, paint):
    """A sector cannot go all the way round: two circles, the inner one left empty."""
    circle = lambda r: f"M{cx - r} {cy}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"
    return f'<path d="{circle(outer)}{circle(inner)}" fill-rule="evenodd" {paint}/>'


def pixel_ring(cx, cy, slices):
    """Square pixels around the ring. Between two languages, a blank line from the inner edge to the outer."""
    step, outer, inner = DONUT_PIXEL, DONUT_RADIUS, DONUT_RADIUS - 28
    reach = outer // step + 1
    sweeps = portions([share for _, share in slices], 360, DONUT_PIXEL_LEAST)
    starts = [sum(sweeps[:i]) for i in range(len(sweeps))]
    lines = [(math.sin(math.radians(a)), -math.cos(math.radians(a))) for a in starts] if len(slices) > 1 else []
    cells = [[] for _ in slices]
    for col in range(-reach, reach):
        for row in range(-reach, reach):
            dx, dy = (col + 0.5) * step, (row + 0.5) * step
            if not inner <= math.hypot(dx, dy) <= outer:
                continue
            # within half a pixel of a boundary, and on its side of the center
            if any(dx * x + dy * y > 0 and abs(dx * y - dy * x) <= step / 2 + 1e-6 for x, y in lines):
                continue
            angle = math.degrees(math.atan2(dx, -dy)) % 360
            cells[sum(start <= angle for start in starts) - 1].append((col, row))
    return "".join(
        f'<rect x="{cx + col * step:.0f}" y="{cy + row * step:.0f}" width="{step - 1}" '
        f'height="{step - 1}" {lang_paint(name, i, len(slices))}/>'
        for i, (name, _) in enumerate(slices) for col, row in cells[i])


def ring(cx, cy, slices):
    """The donut of [(name, share)] that add up to 1: pixels, blocks or solid slices, by theme."""
    if retro():
        return pixel_ring(cx, cy, slices)
    outer = DONUT_RADIUS
    inner = outer - DONUT_WIDTHS.get(ctx.theme, 28)
    shares = [share for _, share in slices]
    alone, body, angle = len(slices) == 1, "", 0.0
    if ctx.theme in DONUT_BLOCKS:
        blocks = DONUT_BLOCKS[ctx.theme]
        step = 360 / blocks
        for i, ((name, _), count) in enumerate(zip(slices, whole_portions(shares, blocks, 1))):
            for n in range(count):
                gap = 1.6 + (3 if n == 0 and not alone else 0)  # wider between two languages
                body += sector(cx, cy, inner, outer, angle + gap, step - gap, lang_paint(name, i, len(slices)))
                angle += step
        return body
    if alone:
        return whole_ring(cx, cy, inner, outer, lang_paint(slices[0][0], 0, 1))
    for i, ((name, _), sweep) in enumerate(zip(slices, portions(shares, 360, 5))):
        body += sector(cx, cy, inner, outer, angle + 0.75, sweep - 1.5, lang_paint(name, i, len(slices)))
        angle += sweep
    return body


def bars_layout(top, items):
    body, bx = "", IX + 200
    for i, (name, frac) in enumerate(items):
        y = top + 92 + i * 32
        color = lang_color(name)
        body += f'<circle cx="{IX + 6}" cy="{y - 4}" r="5" fill="{color}"/>'
        body += t(IX + 22, y, LANG_LABELS.get(name, name), 13.5, "t1", "700", mono=mono())
        body += t(IX + 168, y, f"{frac * 100:.0f}%", 13.5, "", "800", anchor="end", extra=f'fill="{color}"', mono=mono())
        body += bar(bx, y - 10, W - IX - bx, 9, frac, color=color)
    return body


def compact_layout(top, items):
    """Two columns, read down the left one first: name and share over a bar."""
    body, gap = "", 32
    width = (IW - gap) // 2
    rows = (len(items) + 1) // 2
    for i, (name, frac) in enumerate(items):
        x = IX + (i // rows) * (width + gap)
        y = top + 92 + (i % rows) * 38
        body += swatch(x + 6, y - 4, name, 0)
        body += t(x + 22, y, fit(lang_name(name), 13.5, width - 90, mono=mono()), 13.5, "t1", "700", mono=mono())
        body += t(x + width, y, share_text(frac), 13.5, "t1", "700", anchor="end", mono=mono())
        body += bar(x, y + 8, width, 9, frac, color=lang_color(name))
    return body


def donut_layout(top, items, height):
    """The ring, with the largest language inside, and a legend in the same order, clockwise."""
    cx, cy = IX + DONUT_RADIUS + 8, top + 80 + height // 2
    body = ""
    if ctx.theme == "classic":  # sunken white panel
        side = 2 * DONUT_RADIUS + 16
        body += tile(cx - side // 2, cy - side // 2, side, side)
    body += ring(cx, cy, items)
    name, frac = items[0]
    body += t(cx, cy + 2, share_text(frac), 20, "t1", "700", "middle", mono=mono())
    body += t(cx, cy + 20, fit(lang_name(name), 11, 92, mono=mono()), 11, "t2", anchor="middle", mono=mono())
    x, right = cx + DONUT_RADIUS + 56, W - IX
    first = cy - (len(items) - 1) * 13 + 5
    for i, (name, frac) in enumerate(items):
        y = first + i * 26
        body += swatch(x + 6, y - 4, name, i, len(items))
        body += t(x + 22, y, fit(lang_name(name), 13.5, right - x - 92, mono=mono()), 13.5, "t1", "700", mono=mono())
        body += t(right, y, share_text(frac), 13.5, "t1", "700", anchor="end", mono=mono())
    return body


def build_languages(cfg, languages):
    layout = cfg["languages_layout"]
    segments = lang_segments(languages, cfg["languages_ignore"])
    ignored = [k for k in sorted(set(cfg["languages_ignore"])) if k in languages]
    items = segments[:LANG_TOP]
    if layout != "bars":
        items = [(name, frac) for name, frac in items if frac > 0]
    if layout == "donut" and items:  # the ring is a whole: what is not named has its own slice
        rest = sum(frac for _, frac in segments[LANG_TOP:])
        if rest > 0:
            items.append((None, rest))

    # ph: height of the card without its margins; bars and the two columns start at top + 92
    height = max(2 * DONUT_RADIUS + 16, len(items) * 26)
    if layout == "bars":
        ph = 92 + (len(items) - 1) * 32 + 28
    elif not items:
        ph = 110
    elif layout == "compact":
        ph = 92 + ((len(items) + 1) // 2 - 1) * 38 + 36
    else:
        ph = 80 + height + 6
    top = PX
    h = top + ph + 16 + M
    defs, body = shell(W, h, title=window_title("languages", ctx.text["lang_title"], "stack — languages"))
    sub = ctx.text["lang_sub"] + (f" ({ctx.text['lang_excl']} {', '.join(ignored)})" if ignored else "")
    body += titles(top, ctx.text["lang_title"], sub, ctx.text["lang_cmd"],
                   ident="languageStack", name="languages", cell=2)
    if layout == "bars":
        body += bars_layout(top, items)
        said = [f"{LANG_LABELS.get(n, n)} {f * 100:.0f}%" for n, f in items]
    else:
        if not items:
            body += t(IX, top + 94, ctx.text["lang_none"], 12.5, "t2", mono=mono())
        elif layout == "compact":
            body += compact_layout(top, items)
        else:
            body += donut_layout(top, items, height)
        said = [f"{lang_name(n)} {share_text(f)}" for n, f in items] or [ctx.text["lang_none"]]
    title = f"{ctx.text['lang_title']}: " + ", ".join(said)
    return {"languages.svg": svg(W, h, title, body, defs)}


def languages_readme(cfg):
    return [image("languages.svg", ctx.text["lang_title"])]


LANGUAGES_CARD = Card(
    id="languages",
    name="Language stack",
    build=build_languages,
    readme=languages_readme,
    section="h_tools",
    data=("languages",),
    options={
        "languages_layout": {
            "type": "string", "enum": list(LANG_LAYOUTS), "default": "bars",
            "description": "Drawing of the language card: \"bars\", \"compact\" (two columns) or \"donut\" "
                           "(with a legend; the languages after the first six are one slice)."},
        "languages_ignore": {
            "type": "array", "items": {"type": "string"}, "default": [],
            "description": "Languages left out of this card and of the project bars. The card says which."},
    },
)
