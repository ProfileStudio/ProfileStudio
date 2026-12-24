"""Selected work: one narrow card per featured project, drawn in pairs."""
from ..card import Card, image
from ..drawing import BAR, CARD_W, M, donut, draw_chips, fmt_date, layout_chips, svg, t, wrap
from ..langs import lang_color, lang_segments
from ..state import ctx
from ..styles import codey, mono
from ..window import shell

OY = BAR - 4  # vertical offset of the content: room for the title bar


def project_layout(p, inner):
    desc = wrap(p["desc"], 13, inner)
    chips, rows = layout_chips(p["stack"], M + 22, M + 22 + inner, quoted=codey())
    return desc, chips, rows


def card_height(max_lines, max_rows):
    chips_y = OY + M + 106 + (max_lines - 1) * 19 + 18
    sep_y = chips_y + max_rows * 30 - 6 + 16
    return sep_y + 24 + 12 + 6 + M + 4


def project_title(p):
    if ctx.theme == "browser":
        return "github.com/" + p["repo"]
    repo = p["repo"].split("/")[1]
    return {"terminal": "~/" + repo, "editor": repo + "/README.md", "ide": repo, "vim": repo + "/README.md",
            "notebook": repo + ".ipynb", "sql": f"{ctx.login}@db: {repo}", "git": "git log — " + repo,
            "handheld": repo.upper(), "crt": repo.upper()}.get(ctx.theme, p["title"])


def build_project(p, info, layout):
    desc_lines, chips, max_lines, chip_rows, h = layout
    pad = M + 22
    y0 = M + OY
    defs, body = shell(CARD_W, h, title=project_title(p))
    body += t(pad, y0 + 32, p["label"], 10.5, "ac", "700", extra='letter-spacing="1.2"')
    body += t(pad, y0 + 60, p["title"], 19, "fn" if codey() else "t1", "700", mono=mono())
    body += t(pad, y0 + 79, p["repo"], 11.5, "t2", mono=True)
    if info["bar"]:
        top_lang, _, w = info["bar"][0]
        body += donut(CARD_W - pad - 22, y0 + 46, 20, w / (CARD_W - 2 * M), lang_color(top_lang))
    y = y0 + 108
    for line in desc_lines:
        body += t(pad, y, line, 13, "t1")
        y += 19
    chips_y = y0 + 106 + (max_lines - 1) * 19 + 18  # same height on every card
    body += draw_chips(chips, chips_y)
    sep_y = chips_y + chip_rows * 30 - 6 + 16
    body += f'<line x1="{pad}" y1="{sep_y}" x2="{CARD_W - pad}" y2="{sep_y}" class="sep" stroke-width="1"/>'
    body += f'<circle cx="{pad + 4}" cy="{sep_y + 20}" r="4" class="d-{p["kind"]}"/>'
    body += t(pad + 16, sep_y + 24, p["status"], 12, "t1")
    meta = f"{info['commits']} commits · {fmt_date(info['pushed_at'])}"
    body += t(CARD_W - pad, sep_y + 24, meta, 11.5, "t2", anchor="end")
    bar_y = h - M - 5
    body += (
        '<g clip-path="url(#fc)">'
        + "".join(
            f'<rect x="{x:.2f}" y="{bar_y}" width="{w + 0.5:.2f}" height="5" fill="{lang_color(n)}"/>'
            for n, x, w in info["bar"]
        )
        + "</g>"
    )
    title = f"{p['title']} ({p['repo']}): {p['desc']} Stack: {', '.join(p['stack'])}."
    return svg(CARD_W, h, title, body, defs)


def build_projects(cfg, projects):
    infos, layouts = {}, {}
    inner = CARD_W - 2 * (M + 22)
    for p in cfg["projects"]:
        info = projects[p["repo"]]
        x, bar_segs = M, []
        for name, frac in lang_segments(info["languages"], cfg["languages_ignore"]):
            w = (CARD_W - 2 * M) * frac
            bar_segs.append((name, x, w))
            x += w
        infos[p["repo"]] = {"commits": info["commits"], "pushed_at": info["pushed_at"], "bar": bar_segs}
        layouts[p["repo"]] = project_layout(p, inner)
    max_lines = max(len(l[0]) for l in layouts.values())  # every card gets the height of the tallest
    max_rows = max(l[2] for l in layouts.values())
    card_h = card_height(max_lines, max_rows)

    files = {}
    for i, p in enumerate(cfg["projects"], 1):
        desc, chips, _ = layouts[p["repo"]]
        files[f"project-{i}.svg"] = build_project(p, infos[p["repo"]], (desc, chips, max_lines, max_rows, card_h))
    return files


def projects_readme(cfg):
    out = []
    for i, p in enumerate(cfg["projects"], 1):
        picture = image(f"project-{i}.svg", f"{p['title']}: {p['desc']}", width="49.5%")
        out.append(f'<a href="https://github.com/{p["repo"]}">{picture}</a>')
    return out


PROJECTS_CARD = Card(
    id="projects",
    name="Selected work",
    build=build_projects,
    readme=projects_readme,
    section="h_work",
    data=("projects",),
    options={
        "projects": {
            "type": "array", "minItems": 1, "description": "Featured repositories, best with exactly 4.",
            "items": {
                "type": "object",
                "required": ["repo", "title", "label", "desc", "stack", "status", "kind"],
                "properties": {
                    "repo": {"type": "string", "pattern": "^[^/]+/[^/]+$",
                             "description": "owner/name; may belong to an organization."},
                    "title": {"type": "string", "description": "Display name."},
                    "label": {"type": "string", "description": "Small caps line above the title."},
                    "desc": {"type": "string", "description": "About 150 characters."},
                    "stack": {"type": "array", "items": {"type": "string"}, "description": "4 short items."},
                    "status": {"type": "string", "description": "Footer line, under about 28 characters."},
                    "kind": {"type": "string", "enum": ["prod", "proto"],
                             "description": "Color of the status dot: prod (in production) or proto (prototype)."},
                },
            },
        },
    },
)
