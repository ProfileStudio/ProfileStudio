"""README.md and preview.html."""
import base64
import re

from .badge import GENERATOR_URL
from .card import src
from .drawing import esc
from .registry import CARDS
from .state import ctx


def build_readme(cfg):
    (ctx.root / "README.md").write_text(readme_text(cfg), encoding="utf-8")


def readme_text(cfg):
    """README.md built from profile.json, so texts live in one place."""
    out, section = [], ""
    for card in CARDS:
        lines = [] if card.closing else card.readme(cfg)
        if not lines:  # a card may have nothing to show: no heading for it either
            continue
        if card.section != section:
            section = card.section
            out += [f"## {ctx.text[section]}", ""]
        out += [*lines, ""]
    for extra in cfg["extra_sections"]:  # content kept from the previous README
        if extra["heading"]:  # "" for text that had none, such as an imported introduction
            out += [f"## {extra['heading']}", ""]
        out += [extra["html"].strip(), ""]
    for card in CARDS:
        lines = card.readme(cfg) if card.closing else []
        out += [*lines, ""] if lines else []
    badge = cfg["made_with"]
    for credit in cfg["credits"]:  # attribution for third-party art, always visible
        if badge and ("github-profile-readme-generator" in credit or "ProfileStudio/ProfileStudio" in credit):
            continue  # an older text "Made with" link: the badge replaces it
        out += [f"<sub>{credit}</sub>", ""]
    if badge:
        out.append(f'<p align="right"><a href="{GENERATOR_URL}"><img src="{src("made-with.svg")}" height="26" '
                   f'alt="{esc(ctx.text["made_alt"])}" title="{esc(ctx.text["made_alt"])}"></a></p>')
    else:
        out.append(f"<sub>{ctx.text['footer']}</sub>")
    return "\n".join(out) + "\n"


def current_readme(cfg):
    """README.md as visitors see it. With "readme": false there may be none: what it would say."""
    path = ctx.root / "README.md"
    return path.read_text(encoding="utf-8") if path.is_file() else readme_text(cfg)


PREVIEW = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Profile preview</title>
<style>
:root{color-scheme:light dark;--bg:#fff;--fg:#1f2328;--bd:#d1d9e0}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--fg:#f0f6fc;--bd:#3d444d}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
main{max-width:880px;margin:0 auto;padding:32px 16px 64px}
h2{font-size:1.5em;font-weight:600;padding-bottom:.3em;border-bottom:1px solid var(--bd);margin:28px 0 12px}
img{max-width:100%;vertical-align:baseline}
a{color:inherit}
</style></head><body><main>
{{CONTENT}}
</main></body></html>
"""


# a fence, a tag (left as it is, backticks in its attributes included) or a code span
PREVIEW_CODE = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n(.*?)(?:^ {0,3}\1[`~]*[ \t]*$|\Z)"
                          r"|<[A-Za-z/!][^<>\n]*>|`([^`\n]*)`", re.M | re.S)


def shown_code(match):
    """Code of the README as GitHub shows it: as text, never as tags of the preview."""
    if match.group(1):
        return "<pre>" + esc(match.group(2)).replace("\n", "&#10;") + "</pre>"
    return match.group(0) if match.group(3) is None else f"<code>{esc(match.group(3))}</code>"


def build_preview(cfg):
    """Local page imitating GitHub's README column. Images are inlined: file:// cannot resolve them."""
    def inline(m):
        if not (ctx.root / m.group(1)).is_file():  # "readme": false, and a card that is gone
            return m.group(0)
        data = base64.b64encode((ctx.root / m.group(1)).read_bytes()).decode()
        return f'src="data:image/svg+xml;base64,{data}"'

    readme = re.sub(r'src="(assets/[^"?]+\.svg)(?:\?v=\w+)?"', inline, current_readme(cfg))
    out = []
    for line in PREVIEW_CODE.sub(shown_code, readme).splitlines():
        m = re.match(r"##\s+(.*)", line)
        # a blank line separates paragraphs on GitHub; mimic it so inline tags don't merge
        out.append(f"<h2>{m.group(1)}</h2>" if m else line if line.strip() else '<div style="height:10px"></div>')
    (ctx.root / "preview.html").write_text(PREVIEW.replace("{{CONTENT}}", "\n".join(out)), encoding="utf-8")
