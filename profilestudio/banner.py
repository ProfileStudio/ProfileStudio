"""The band of "header_style" and of the footer: its colors, its shapes and its contrast.

The band is the background of a window's content, drawn by each theme in its own way.
See openspec/changes/archive/2026-12-24-add-header-styles/design.md.
"""
import colorsys
import math

from .drawing import M, W, bevel
from .state import ctx
from .styles import contrast, css_fill, fills, hex_color, luminance, palettes, retro, rgb, viewed_css
from .themes import ACCENTS

HEADER_STYLES = ("default", "wave", "slice", "rounded")
TEXT_CONTRAST = 4.5  # below it, the report warns
BAND_CONTRAST = 4.6  # what the band is drawn with
BAND_DEPTH = {"wave": 18, "slice": 32}  # from the highest to the lowest point of the edge
BAND_EXTENT = {"wave": 30, "slice": 44, "rounded": 8, "flat": 0}  # with the layers behind it
BAND_INSET = 6  # of the rounded panel
GUTTER = {"editor": 36, "vim": 38, "ide": 33, "git": 32}  # where the content of a full-width card starts
# Themes that draw the edge in columns: (width, height of a step)
BAND_STEPS = {"terminal": (12, 3), "vim": (12, 3), "sql": (12, 3), "git": (12, 3), "classic": (4, 2), "handheld": (8, 8)}


# ── colors ──
def shaded(color, change):
    """color with another lightness and the same hue. change(lightness) -> lightness."""
    hue, light, saturation = colorsys.rgb_to_hls(*(c / 255 for c in rgb(color)))
    after = change(light)
    if after < light:  # a pastel turned dark would come out neon
        saturation = min(saturation, 0.75)
    return hex_color(c * 255 for c in colorsys.hls_to_rgb(hue, after, saturation))


def readable(color, ink, darker):
    """color, or the closest shade of it on which ink reaches BAND_CONTRAST."""
    if contrast(color, ink) >= BAND_CONTRAST:
        return color
    for step in range(1, 51):
        shade = shaded(color, lambda light: light * (1 - step / 50) if darker else light + (1 - light) * step / 50)
        if contrast(shade, ink) >= BAND_CONTRAST:
            return shade
    return "#000000" if darker else "#ffffff"


def band_colors(accent, background, text, dark):
    """(first stop, second stop, ink) of one palette. dark: whether it is the dark one."""
    if ctx.theme == "crt":  # reverse video: dark text on phosphor that dims to the right
        ink = background if background and (luminance(background) or 0) < 0.1 and rgb(background) else "#000000"
        start = readable(accent, ink, darker=False)
        for part in (0.25, 0.15, 0.05, 0):
            end = hex_color(a + (b - a) * part for a, b in zip(rgb(start), rgb(ink)))
            if contrast(end, ink) >= BAND_CONTRAST:
                break
        return start, end, ink
    known = [c for c in (background, text) if c and rgb(c)]  # a color name cannot be measured
    light_ink = max([c for c in known if luminance(c) > 0.4], key=luminance, default="#ffffff")
    dark_ink = min([c for c in known if luminance(c) < 0.1], key=luminance, default="#000000")
    if background in known:
        dark = luminance(background) < 0.18
    if dark or contrast(accent, light_ink) >= 3.5:  # near enough to keep the color
        start = readable(accent, light_ink, darker=True)
        end = start if retro() else shaded(start, lambda light: light * 0.62)
        return start, end, light_ink
    start = readable(accent, dark_ink, darker=False)
    return start, start if retro() else shaded(start, lambda light: light + (1 - light) * 0.35), dark_ink


def banner_palette():
    """{"light" and "dark", or "" when there is one palette: (first stop, second stop, ink)}."""
    accents, backgrounds, texts = fills(".ac"), fills(".frame"), fills(".t1")
    out = {}
    for mode, accent in accents.items():
        dark = mode == "dark" or ctx.scheme == "dark"
        if ctx.theme == "classic":  # the gradient and the text of its title bar
            light, _ = palettes()
            ink = css_fill(light, ".tbt")
            out[mode] = (css_fill(light, ".tb1", "stop-color"),
                         readable(css_fill(light, ".tb2", "stop-color"), ink, darker=True), ink)
            continue
        if not accent or not rgb(accent):  # changed by "theme_overrides.css" to something without numbers
            accent = ACCENTS[ctx.accent][1 if dark else 0]
        out[mode] = band_colors(accent, backgrounds[mode], texts[mode], dark)
    return out


def banner_css():
    """The rules of the band, for svg(css=...). The texts inside <g class="bnr"> take the ink."""
    def rules(start, end, ink):
        return (f".bn1{{stop-color:{start}}}.bn2{{stop-color:{end}}}"
                f".bnr text,.bnr tspan,.bnr rect{{fill:{ink};fill-opacity:1}}.bnr .insp,.bnr .bo{{fill:none;stroke:{ink}}}")

    palette = banner_palette()
    if "" in palette:
        return rules(*palette[""])
    return f"{rules(*palette['light'])}@media (prefers-color-scheme:dark){{{rules(*palette['dark'])}}}"


def banner_report():
    """Contrast of the text along the whole gradient, measured on the final CSS. Warnings only."""
    warnings = []
    for mode, css in viewed_css(banner_css()).items():
        ink, stops = css_fill(css, ".bnr text"), [css_fill(css, cls, "stop-color") for cls in (".bn1", ".bn2")]
        if any(c is None or rgb(c) is None for c in (ink, *stops)):
            continue
        start, end = map(rgb, stops)
        ratio = min(contrast(hex_color(a + (b - a) * i / 20 for a, b in zip(start, end)), ink) for i in range(21))
        if ratio < TEXT_CONTRAST:
            where = f"{mode}: " if mode else ""
            warnings.append(f"{where}text {ink} on the banner ({stops[0]} to {stops[1]}) goes down to {ratio:.1f}:1 "
                            f"(aim for {TEXT_CONTRAST}:1)")
    return warnings


# ── shapes ──
def edge(shape, u, phase=0.0):
    """How far the edge is from the text at u (0 to 1 from the left): 0 the closest, 1 the farthest."""
    if shape == "wave":
        return 0.5 + 0.5 * math.sin(u * 3.2 * math.pi + 0.5 + phase)
    return 1 - u if shape == "slice" else 0.0


def number(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


def edge_path(shape, x0, x1, straight, near, sign, gap=0, phase=0.0):
    """The band as a path: a straight side at y=straight, the shape on the other. gap: moved away from the text."""
    turned = sign < 0  # the footer is the header upside down, turned half a circle

    def y_at(x):
        u = (x - x0) / (x1 - x0)
        u = 1 - u if turned else u
        fan = shape == "slice" and ctx.theme not in BAND_STEPS
        spread = gap * (0.35 + 0.65 * edge(shape, u)) if fan else gap
        return near + sign * (edge(shape, u, phase) * BAND_DEPTH.get(shape, 0) + spread)

    start = f"M{x0} {number(straight)}H{x1}"
    if ctx.theme in BAND_STEPS:
        width, step = BAND_STEPS[ctx.theme]
        path, last = start, None
        for i in reversed(range(math.ceil((x1 - x0) / width))):
            left, right = x0 + i * width, min(x0 + (i + 1) * width, x1)
            y = near + round((y_at((left + right) / 2) - near) / step) * step
            if y != last:
                path += f"V{number(y)}"
                last = y
            path += f"H{left}"
        return path + "z"
    if shape != "wave":
        return f"{start}V{number(y_at(x1))}L{x0} {number(y_at(x0))}z"
    parts, count = [], 8  # cubic curves that follow the slope at both ends
    third = (x1 - x0) / count / 3
    slope = lambda x: y_at(x + 0.5) - y_at(x - 0.5)
    for i in range(count):
        a, b = x1 - i * 3 * third, x1 - (i + 1) * 3 * third
        points = ((a - third, y_at(a) - slope(a) * third), (b + third, y_at(b) + slope(b) * third), (b, y_at(b)))
        parts.append("C" + " ".join(f"{number(x)} {number(y)}" for x, y in points))
    return f"{start}V{number(y_at(x1))}{''.join(parts)}z"


def panel(x, y, w, h, attrs):
    """The rounded style: a panel with the corners of the theme."""
    if ctx.theme == "handheld":  # corners cut by pixels
        c = 4
        return (f'<path d="M{x + 2 * c} {y}h{w - 4 * c}v{c}h{c}v{c}h{c}v{h - 4 * c}h{-c}v{c}h{-c}v{c}h{4 * c - w}v{-c}h{-c}v{-c}'
                f'h{-c}v{4 * c - h}h{c}v{-c}h{c}z" {attrs}/>')
    rx = 0 if ctx.theme == "classic" else 6 if ctx.theme in BAND_STEPS or ctx.theme == "notebook" else 14
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" {attrs}/>'


def band(shape, x0, x1, straight, near):
    """(defs, body) of the band between two heights: its straight side and the one closest to the text."""
    sign = 1 if near > straight else -1
    layers = {"handheld": (("track", 1, 16, 0), ("t2", 1, 8, 0)), "classic": (("sh", 1, 4, 0), ("hi", 1, 2, 0)),
              }.get(ctx.theme, (("ac", 0.22, 12, 1.4), ("ac", 0.4, 6, 0.7)))
    crisp = ' shape-rendering="crispEdges"' if ctx.theme in BAND_STEPS else ""
    body = ""
    if shape == "rounded":
        x = x0 if x0 > M + BAND_INSET else x0 + BAND_INSET  # a gutter already sets it apart
        w = x1 - BAND_INSET - x
        y, h = min(straight + sign * BAND_INSET, near), abs(near - straight) - BAND_INSET
        if ctx.theme == "classic":
            body = panel(x, y, w, h, 'fill="url(#bn)"') + bevel(x, y, w, h, raised=False)
        else:  # the edge of a second panel shows behind, like a pile of cards
            cls, opacity = ("t2", 1) if ctx.theme == "handheld" else ("ac", 0.35)
            inset, moved = (0, 4) if ctx.theme == "handheld" else (12, 6)
            body = panel(x + inset, y + sign * moved, w - 2 * inset, h, f'class="{cls}" fill-opacity="{opacity}"')
            body += panel(x, y, w, h, 'fill="url(#bn)"')
    else:
        for cls, opacity, gap, phase in layers if shape != "flat" else ():
            fade = f' fill-opacity="{opacity}"' if opacity < 1 else ""
            body += f'<path d="{edge_path(shape, x0, x1, straight, near, sign, gap, phase)}" class="{cls}"{fade}{crisp}/>'
        body += f'<path d="{edge_path(shape, x0, x1, straight, near, sign)}" fill="url(#bn)"{crisp}/>'
    defs = '<linearGradient id="bn"><stop offset="0" class="bn1"/><stop offset="1" class="bn2"/></linearGradient>'
    return defs, body


def band_sides(gutter=True):
    """(left, right) of the band inside the window, after the gutter of the themes that have one."""
    edge_width = 3 if ctx.theme == "classic" else 1
    return (GUTTER.get(ctx.theme) if gutter else None) or M + edge_width, W - M - edge_width
