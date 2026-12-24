"""Notable contributions: public repositories of other owners the user contributed to, by stars.

Off by default. The idea comes from the notable plugin of metrics (MIT).
See openspec/changes/archive/2026-12-24-add-notable-contributions-card/design.md.
"""
import html
import re

from ..card import Card, image
from ..drawing import IX, M, PX, W, icon_chip_text_width, svg, t
from ..state import ctx
from ..styles import mono
from ..window import shell, titles, window_title

NOTABLE_FILE = "notable-contributions.svg"
NOTABLE_MARK = "<metadata>profilestudio:notable</metadata>"  # only a file with it is deleted or shown
NOTABLE_ROWS = 5  # by default
NOTABLE_MAX_ROWS = 10
NOTABLE_SIZE = 13.5  # font size of the rows


def notable_label(prs):
    if not prs:
        return ctx.text["notable_commits"]  # counted by commits: "0 merged PRs" would read as a failure
    return ctx.text["notable_pr" if prs == 1 else "notable_prs"].format(n=prs)


def notable_width(text):
    if mono() or ctx.theme in ("vim", "handheld", "crt", "sql"):  # the widest monospace estimate
        return len(text) * NOTABLE_SIZE * 0.62
    return icon_chip_text_width(text, NOTABLE_SIZE)


def notable_cut(text, width):
    """text, or its start and three dots, no wider than width ("…" differs too much between fonts)."""
    if notable_width(text) <= width:
        return text
    while text and notable_width(text + "...") > width:
        text = text[:-1]
    return text + "..."


def notable_name(name, width):
    """owner/repository within width: a long owner gives way first, so the repository stays readable."""
    if notable_width(name) <= width:
        return name
    owner, repo = name.split("/", 1)
    short = notable_cut(owner, max(width - notable_width("/" + repo), notable_width("abcdefgh...")))
    return notable_cut(f"{short}/{repo}", width)


def notable_rows(cfg, external):
    option = cfg["notable_contributions"]
    if option in (None, False):  # {} turns the card on too
        return []
    option = option if isinstance(option, dict) else {}
    out = {name.lower() for name in option.get("exclude", ())}
    rows = [r for r in external if r["name"].lower() not in out and r["name"].split("/")[0].lower() not in out]
    return rows[:int(option.get("max", NOTABLE_ROWS))]


def notable_alt(rows):
    """Short text for screen readers: the first three repositories."""
    names = ", ".join(r["name"] for r in rows[:3])
    if len(rows) > 3:
        names += ", " + ctx.text["notable_more"].format(n=len(rows) - 3)
    return f"{ctx.text['notable_title']}: {names}"


def notable_file_is_ours():
    path = ctx.assets / NOTABLE_FILE
    return path.is_file() and NOTABLE_MARK.encode() in path.read_bytes()


def build_notable(cfg, external):
    rows = notable_rows(cfg, external)
    if not rows:  # no contributions elsewhere, or turned off: the image of an earlier run goes
        if notable_file_is_ours():
            (ctx.assets / NOTABLE_FILE).unlink()
            print(f"  removed assets/{NOTABLE_FILE}")
        return {}
    top, step = PX, 32
    ph = 92 + (len(rows) - 1) * step + 28
    h = top + ph + 16 + M
    defs, body = shell(W, h, title=window_title("contributions", ctx.text["notable_title"], "oss — contributions"))
    body += titles(top, ctx.text["notable_title"], ctx.text["notable_sub"], ctx.text["notable_cmd"],
                   ident="notableContributions", name="contributions", cell=3)
    labels = [notable_label(r["prs"]) for r in rows]
    right = W - IX
    stars_right = right - max(notable_width(x) for x in labels) - 28
    name_x = IX + 20
    # "★" is wider in some fonts than the estimate of a character: one more em for it
    stars_left = stars_right - max(notable_width(str(r["stars"])) for r in rows) - 2 * NOTABLE_SIZE
    for i, (row, label) in enumerate(zip(rows, labels)):
        y = top + 92 + i * step
        if i:
            body += f'<line x1="{IX}" y1="{y - 20}.5" x2="{right}" y2="{y - 20}.5" class="sep" stroke-width="1"/>'
        body += f'<circle cx="{IX + 6}" cy="{y - 4}" r="4" class="ac"/>'
        body += t(name_x, y, notable_name(row["name"], stars_left - name_x - 16), NOTABLE_SIZE, "t1", mono=mono())
        body += t(stars_right, y, f"★ {row['stars']}", NOTABLE_SIZE, "t1", anchor="end", mono=mono())
        body += t(right, y, label, NOTABLE_SIZE, "t2", anchor="end", mono=mono())
    return {NOTABLE_FILE: svg(W, h, notable_alt(rows), NOTABLE_MARK + body, defs)}


def notable_readme(cfg):
    if cfg["notable_contributions"] in (None, False) or not notable_file_is_ours():
        return []
    title = re.search(r"<title>(.*?)</title>", (ctx.assets / NOTABLE_FILE).read_text(encoding="utf-8"), re.S)
    return [image(NOTABLE_FILE, html.unescape(title.group(1)))]


NOTABLE_CARD = Card(
    id="notable",
    name="Notable contributions",
    build=build_notable,
    readme=notable_readme,
    section="h_notable",
    data=("external",),
    options={
        "notable_contributions": {
            "type": ["boolean", "object", "null"], "default": False,
            "description": "Card with the public repositories of other owners where you have merged pull "
                           "requests or commits, by stars. true or {} turns it on.",
            "additionalProperties": False, "patternProperties": {"^_": {}},
            "properties": {
                "max": {"type": "number", "enum": list(range(1, NOTABLE_MAX_ROWS + 1)), "default": NOTABLE_ROWS,
                        "description": "Repositories shown at most."},
                "exclude": {"type": "array", "default": [],
                            "items": {"type": "string", "pattern": r"^[^/\s]+(/[^/\s]+)?$"},
                            "description": "Owners or owner/name to leave out, such as an organization of yours."},
            },
        },
    },
)
