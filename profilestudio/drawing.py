"""Shared drawing helpers: sizes, text, chips, tiles and bars. They return pieces of SVG as text."""
import datetime as dt
import html
import math
import unicodedata

from .icons import ICON_GAP, ICON_SIZE, icon_mark
from .state import ctx
from .strings import STRINGS
from .styles import codey, retro, style, term

W = 840          # width of every SVG, margin included
M = 6            # transparent margin around each card
CARD_W = W // 2  # width of each card in pairs (projects)
PX = M + 16      # top of the content area inside the frame
IX = PX + 24     # left edge of the content
IW = W - 2 * IX  # content width of full-width cards
BAR = 28         # height of the title bar of windowed themes


def esc(s):
    return html.escape(str(s), quote=True)


def text_width(s, size, bold=False, mono=False):
    """Estimated width in px. Conservative: fonts differ between systems."""
    mono = mono or ctx.theme in ("vim", "handheld", "crt", "sql")  # their body font is monospace too
    return len(s) * size * (0.62 if mono else 0.6 if bold else 0.55)


# Pills with a logo start their text at a fixed point, so an error of the estimate is not split between
# both sides as in centered pills. These widths, in thousandths of the size, are the wider of Segoe UI
# and Arial for each character, rounded to a few groups ("+" raised for Tahoma).
ICON_CHIP_GROUPS = {
    240: "'ijl|",
    280: ' !,.:;I[]',
    330: '()`frt{}',
    390: '"*-/\\',
    500: 'Jcksvxyz',
    560: '$0123456789?L_aehnu',
    600: '#FTZbdgopq',
    670: '<=>ABEKPSVXY^~',
    720: '+CDHNRUw',
    780: '&GOQ',
    850: 'm',
    920: '%MW',
    1000: '@',
}
ICON_CHIP_WIDTHS = {c: width for width, chars in ICON_CHIP_GROUPS.items() for c in chars}


def icon_chip_text_width(s, size, mono=False):
    """Width of the text after a logo. mono: the chip is drawn in a monospace font."""
    if ctx.theme in ("handheld", "crt"):  # Lucida Console and Courier are the widest monospace fonts
        return len(s) * size * 0.605
    if mono or ctx.theme in ("vim", "sql"):  # Consolas 0.55, Cascadia 0.59, Menlo and Liberation 0.6
        return len(s) * size * 0.58
    return sum(ICON_CHIP_WIDTHS.get(c, 1000 if unicodedata.east_asian_width(c) in "WF" else 600) for c in s) * size / 1000


def wrap(s, size, width, bold=False):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and text_width(trial, size, bold) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def fit(s, size, width, mono=False):
    """Cut s with an ellipsis so it fits width."""
    if text_width(s, size, mono=mono) <= width:
        return s
    while s and text_width(s + "…", size, mono=mono) > width:
        s = s[:-1]
    return s + "…"


def fmt_day(d):
    month = ctx.text["months"][d.month - 1]
    return f"{month} {d.day}" if ctx.text is STRINGS["en"] else f"{d.day} {month}"


def fmt_date(iso):
    return fmt_day(dt.datetime.fromisoformat(iso.replace("Z", "+00:00")))


def fmt_full(d):
    return f"{fmt_day(d)}, {d.year}" if ctx.text is STRINGS["en"] else f"{fmt_day(d)} {d.year}"


def t(x, y, s, size=13, cls="t1", weight=None, anchor=None, extra="", mono=False):
    font = "m" if mono else "f"
    attrs = f'x="{x}" y="{y}" font-size="{size}" class="{font} {cls}"'
    if weight:
        attrs += f' font-weight="{weight}"'
    if anchor:
        attrs += f' text-anchor="{anchor}"'
    return f"<text {attrs} {extra}>{esc(s)}</text>"


def svg(w, h, title, body, defs="", css=""):
    """css: rules of this card only, as style() takes them."""
    if ctx.theme == "crt":
        defs += (
            '<filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="1.4" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" fill-opacity=".35"/></pattern>'
            '<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/>'
            '<stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>'
        )
        fw, fh = w - 2 * M, h - 2 * M
        body = (f'<g filter="url(#glow)">{body}</g><g clip-path="url(#fc)" pointer-events="none">'
                f'<rect x="{M}" y="{M}" width="{fw}" height="{fh}" fill="url(#scan)"/>'
                f'<rect x="{M}" y="{M}" width="{fw}" height="{fh}" fill="url(#vig)"/></g>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>{style(css)}'
        f"<defs>{defs}</defs>{body}</svg>\n"
    )


def code(x, y, parts, size=14, weight="700"):
    """One line of syntax-colored monospace text: parts is a list of (text, css class)."""
    spans = "".join(f'<tspan class="{cls}">{esc(text)}</tspan>' for text, cls in parts)
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" class="m" xml:space="preserve">{spans}</text>'


def bevel(x, y, w, h, raised=True):
    """Classic 3D edge: light top-left and dark bottom-right (raised), or the reverse (sunken)."""
    r = lambda rx, ry, rw, rh, c: f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" class="{c}"/>'
    if raised:
        return (r(x, y, w, 1, "hi") + r(x, y, 1, h, "hi") + r(x, y + h - 1, w, 1, "dk") + r(x + w - 1, y, 1, h, "dk")
                + r(x + 1, y + h - 2, w - 2, 1, "sh") + r(x + w - 2, y + 1, 1, h - 2, "sh"))
    return (r(x, y, w, 1, "sh") + r(x, y, 1, h, "sh") + r(x + 1, y + 1, w - 2, 1, "dk") + r(x + 1, y + 1, 1, h - 2, "dk")
            + r(x, y + h - 1, w, 1, "hi") + r(x + w - 1, y, 1, h, "hi"))


def layout_chips(labels, x0, max_x, size=12, pad=9, gap=6, quoted=False, icons=None):
    """quoted: the editor theme shows stack items as "strings", two characters wider.

    icons: {label: Icon} for the chips that show a logo before the label.
    """
    x, row, out = x0, 0, []
    for label in labels:
        icon = (icons or {}).get(label)
        if icon:  # the quoted text is monospace
            text = f'"{label}"' if quoted else label
            right_pad = pad - (2 if quoted or ctx.theme in ("vim", "sql", "handheld", "crt") else 3.5)
            w = pad + ICON_SIZE + ICON_GAP + icon_chip_text_width(text, size, mono=quoted) + right_pad
        else:
            w = text_width(label, size) * 0.95 + 2 * pad + (14 if quoted else 0)
        if x + w > max_x and x > x0:
            row += 1
            x = x0
        out.append((label, x, row, w, icon, pad))
        x += w + gap
    return out, row + 1


def draw_chips(items, y0, h=24, row_gap=6, size=12, pill=False, tcls="t1"):
    parts = []
    rx = {"terminal": 4, "editor": 3, "classic": 0, "win11": 4, "macos": h / 2, "ide": 4, "vim": 2,
          "notebook": 3, "handheld": 0, "crt": 0, "browser": 6, "sql": 0, "git": 4}[ctx.theme]
    for label, x, row, w, icon, pad in items:
        y = y0 + row * (h + row_gap)
        text, cls_text = label, tcls
        if ctx.theme == "classic":  # raised buttons
            parts.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" class="chip"/>' + bevel(round(x), y, round(w), h))
            cls_text = "t1"
        else:
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{rx}" class="{"pill" if pill else "chip"}" stroke-width="1"/>')
            if codey() and not pill:
                text, cls_text = f'"{label}"', "str"
        tx, anchor = x + w / 2, "middle"
        if icon:  # the text starts after the logo, so what the estimate misses stays on the right
            parts.append(icon_mark(icon, x + pad, y + (h - ICON_SIZE) / 2, cls_text))
            tx, anchor = x + pad + ICON_SIZE + ICON_GAP, None
        parts.append(t(f"{tx:.1f}", y + h / 2 + 4.2, text, size, cls_text,
                       "600" if pill else None, anchor=anchor, mono=(codey() and not pill) or ctx.theme in ("vim", "crt", "sql")))
    return "".join(parts)


def tile(x, y, w, h):
    """Background of a stat tile."""
    if ctx.theme == "classic":
        return f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" class="tile"/>' + bevel(round(x), y, round(w), h, raised=False)
    rx = {"terminal": 6, "editor": 3, "win11": 6, "macos": 10, "ide": 6, "vim": 2, "notebook": 3, "handheld": 0, "crt": 3,
          "browser": 8, "sql": 0, "git": 6}[ctx.theme]
    sw = 2 if ctx.theme == "handheld" else 1
    return f'<rect x="{x + 0.5:.1f}" y="{y + 0.5}" width="{w:.1f}" height="{h}" rx="{rx}" class="tile" stroke-width="{sw}"/>'


def bar(x, y, w, h, frac, cls=None, color=None):
    """Progress bar: segmented blocks (terminal, classic, retro), flat (editor, vim, notebook) or rounded."""
    frac = min(1, max(frac, 0.03))
    fill = f'class="{cls}"' if cls else f'fill="{color}"'
    if ctx.theme in ("terminal", "classic", "git") or retro():
        inner = ""
        if ctx.theme == "classic":  # sunken white trough, blocks inside
            inner = f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" class="track"/>' + bevel(round(x), y, round(w), h, raised=False)
            x, y, w, h = x + 2, y + 2, w - 4, h - 4
        n, gap = 20 if ctx.theme == "classic" else 24, 2
        seg = (w - gap * (n - 1)) / n
        on = max(1, round(frac * n))
        return inner + "".join(
            f'<rect x="{x + i * (seg + gap):.1f}" y="{y}" width="{seg:.1f}" height="{h}" rx="{1 if term() else 0}" '
            + (fill if i < on else ('fill="none"' if ctx.theme == "classic" else 'class="track"')) + "/>"
            for i in range(n)
        )
    r = 0 if ctx.theme == "sql" else 1 if ctx.theme in ("editor", "vim", "notebook") else h / 2
    return (
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{r}" class="track"/>'
        f'<rect x="{x:.1f}" y="{y}" width="{w * frac:.1f}" height="{h}" rx="{r}" {fill}/>'
    )


def donut(cx, cy, r, frac, color):
    c = 2 * math.pi * r
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke-width="6" class="trk"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="6" '
        f'stroke-linecap="{"butt" if ctx.theme in ("terminal", "editor", "classic", "vim", "sql", "git") or retro() else "round"}" '
        f'stroke-dasharray="{c * frac:.1f} {c:.1f}" transform="rotate(-90 {cx} {cy})"/>'
        + t(cx, cy + 3.8, f"{frac * 100:.0f}%", 10.5, "t1", "700", "middle")
    )
