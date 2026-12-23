"""The "made with" badge that closes README.md."""
from .drawing import M, svg, t, text_width
from .state import ctx
from .styles import mono, retro

GENERATOR_URL = "https://github.com/ProfileStudio/ProfileStudio"
BADGE_NAME = "ProfileStudio"


def build_badge():
    """Small link back to the generator, drawn with the active theme's colors (light and dark)."""
    lead = ctx.text["made_with"].upper() if retro() else ctx.text["made_with"]
    name = BADGE_NAME.upper() if retro() else BADGE_NAME
    size, h, rx = 11, 26, {"classic": 0, "handheld": 2, "notebook": 3}.get(ctx.theme, 6)
    x = M + 30  # after the icon
    lead_w = text_width(lead, size, mono=mono())
    w = int(x + lead_w + 6 + text_width(name, size, bold=True, mono=mono()) + 12 + M)
    fw, fh = w - 2 * M, h - 2 * M
    defs = f'<clipPath id="fc"><rect x="{M}" y="{M}" width="{fw}" height="{fh}" rx="{rx}"/></clipPath>'
    body = f'<rect x="{M}.5" y="{M}.5" width="{fw - 1}" height="{fh - 1}" rx="{rx}" class="frame" stroke-width="1"/>'
    # mark: two stacked cards, the front one in the accent color
    ix, iy = M + 9, M + 4
    body += f'<rect x="{ix + 4}" y="{iy}" width="12" height="8" rx="{min(rx, 2)}" class="tile" stroke-width="1"/>'
    body += f'<rect x="{ix}" y="{iy + 4}" width="12" height="8" rx="{min(rx, 2)}" class="ac"/>'
    ty = h // 2 + 4
    body += t(x, ty, lead, size, "t2", mono=mono())
    body += t(x + lead_w + 6, ty, name, size, "t1", "700", mono=mono())
    return svg(w, h, ctx.text["made_alt"], body, defs)
