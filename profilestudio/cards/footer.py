"""Footer: a strip that closes the README, with the band of the header upside down.

Off by default. The idea of a banner and its matching footer comes from capsule-render (MIT).
See openspec/changes/add-header-styles/design.md.
"""
from ..banner import BAND_EXTENT, band, band_sides, banner_css
from ..card import Card, image
from ..drawing import IW, IX, M, W, bevel, fit, svg, t, text_width
from ..state import ctx
from ..styles import mono
from ..window import WINDOW_RADIUS

FOOTER_FILE = "footer.svg"
FOOTER_MARK = "<metadata>profilestudio:footer</metadata>"  # only a file with it is deleted
PANEL_LIFT = 4  # the rounded panel stops before the edge of the window: its text goes up half of it


def footer_texts(cfg):
    """(left, right): the text of the option, or the name; and the address of the profile."""
    text = cfg["footer"] if isinstance(cfg["footer"], str) else cfg["name"]
    return " ".join(text.split()), f"github.com/{ctx.login}"


def build_footer(cfg):
    if not cfg["footer"]:
        path = ctx.assets / FOOTER_FILE
        if path.is_file() and FOOTER_MARK.encode() in path.read_bytes():
            path.unlink()
            print(f"  removed assets/{FOOTER_FILE}")
        return {}
    left, right = footer_texts(cfg)
    size, small = 15, 13
    shown = fit(left, size, IW * 0.92)
    two_lines = text_width(shown, size, bold=True, mono=mono()) + text_width(right, small, mono=mono()) + 24 > IW
    shape = "flat" if cfg["header_style"] == "default" else cfg["header_style"]
    text_h = 72 if two_lines else 50
    air = 0 if shape == "flat" else 8 if shape == "rounded" else 12  # plain window over the band
    near = M + air + BAND_EXTENT[shape]  # the highest text stays under this line
    bottom = near + text_h
    h = bottom + M
    radius, (x0, x1) = WINDOW_RADIUS[ctx.theme], band_sides(gutter=False)
    edge_width = x0 - M
    defs = f'<clipPath id="fc"><rect x="{M}" y="{M}" width="{W - 2 * M}" height="{h - 2 * M}" rx="{radius}"/></clipPath>'
    classic = ctx.theme == "classic"
    frame = f'<rect x="{M}.5" y="{M}.5" width="{W - 2 * M - 1}" height="{h - 2 * M - 1}" rx="{radius}" class="frame" stroke-width="1"/>'
    band_defs, drawing = band(shape, x0, x1, bottom - edge_width, near)
    body = FOOTER_MARK + frame + (bevel(M, M, W - 2 * M, h - 2 * M) if classic else "")
    body += f'<g clip-path="url(#fc)">{drawing}</g><g class="bnr">'
    y = near + (28 if two_lines else 30) - (PANEL_LIFT if shape == "rounded" else 0)
    body += t(IX, y, shown, size, "t1", "700", mono=mono())
    if two_lines:
        body += t(IX, y + 22, right, small, "t1", mono=mono())
    else:
        body += t(W - IX, y, right, small, "t1", anchor="end", mono=mono())
    return {FOOTER_FILE: svg(W, h, f"{left} · {right}", body + "</g>", defs + band_defs, banner_css())}


def footer_readme(cfg):
    return [image(FOOTER_FILE, " · ".join(footer_texts(cfg)))] if cfg["footer"] else []


FOOTER_CARD = Card(
    id="footer",
    name="Footer",
    build=build_footer,
    readme=footer_readme,
    closing=True,
    options={
        "footer": {
            "default": False,
            "anyOf": [{"type": "boolean"}, {"type": "null"},
                      {"type": "string", "pattern": r"^[^\x00-\x1f]*[^\s\x00-\x1f][^\x00-\x1f]*$"}],
            "description": "Closing banner that matches header_style: true shows the name, a text shows that text. Both "
                           "add the address of the profile."},
    },
)
