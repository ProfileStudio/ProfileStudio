"""Selected work: one narrow card per featured project, drawn in pairs. A featured item is a repository or a gist."""
from ..card import Card, image
from ..drawing import BAR, CARD_W, M, donut, draw_chips, fit, fmt_date, layout_chips, svg, t, text_width, wrap
from ..github import project_key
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


def project_title(p, info):
    if ctx.theme == "browser":
        return info["address"]
    repo = info["short"]
    if "gist" in p and ctx.theme in ("editor", "vim", "notebook"):
        return repo  # a gist has no repository: its first file, cut, as the title
    return {"terminal": "~/" + repo, "editor": repo + "/README.md", "ide": repo, "vim": repo + "/README.md",
            "notebook": repo + ".ipynb", "sql": f"{ctx.login}@db: {repo}", "git": "git log — " + repo,
            "handheld": repo.upper(), "crt": repo.upper()}.get(ctx.theme, p["title"])


def repo_facts(p, info):
    repo = p["repo"]
    return {"where": repo, "address": "github.com/" + repo, "short": repo.split("/")[1], "line": repo,
            "meta": f"{info['commits']} commits · {fmt_date(info['pushed_at'])}", "owner": None}


def gist_facts(p, info):
    """The lines of a gist card: its first file, and files, stars and date where a repository has commits."""
    files = info["files"]
    name = files[0]["name"] if files else p["gist"]
    items = [("files", ctx.text["gist_one"] if len(files) == 1 else ctx.text["gist_files"].format(n=len(files)))]
    if info["stars"] is not None:  # None: GitHub did not say; a zero is a real zero
        items.append(("stars", ctx.text["gist_star_one"] if info["stars"] == 1
                      else ctx.text["gist_stars"].format(n=info["stars"])))
    items.append(("date", fmt_date(info["updated_at"])))  # the date is never left out
    owner = info["owner"]
    return {"where": f"gist {p['gist']}", "short": fit(name, 12, 200, mono=True),
            "address": f"gist.github.com/{owner}/{p['gist']}" if owner else f"gist.github.com/{p['gist']}",
            "line": fit(f"gist: {name}", 11.5, CARD_W - 2 * (M + 22), mono=True),
            "meta": " · ".join(text for _, text in items), "meta_items": items, "owner": owner, "is_gist": True}


def fitted_meta(info, status):
    """The line at the right of the footer. Where the status leaves no room, a gist drops its files, then its
    stars, and keeps its date; a repository line is never changed."""
    if "meta_items" not in info:
        return info["meta"]
    room = CARD_W - 2 * (M + 22) - 16 - text_width(status, 12) - 16  # footer: status, then this line
    items = list(info["meta_items"])

    def line(kept):
        return " · ".join(text for _, text in kept)

    for drop in ("files", "stars"):
        if text_width(line(items), 11.5) <= room:
            break
        items = [item for item in items if item[0] != drop]
    return line(items)


def build_project(p, info, layout):
    desc_lines, chips, max_lines, chip_rows, h = layout
    pad = M + 22
    y0 = M + OY
    defs, body = shell(CARD_W, h, title=project_title(p, info))
    body += t(pad, y0 + 32, p["label"], 10.5, "ac", "700", extra='letter-spacing="1.2"')
    body += t(pad, y0 + 60, p["title"], 19, "fn" if codey() else "t1", "700", mono=mono())
    body += t(pad, y0 + 79, info["line"], 11.5, "t2", mono=True)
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
    body += t(CARD_W - pad, sep_y + 24, fitted_meta(info, p["status"]), 11.5, "t2", anchor="end")
    bar_y = h - M - 5
    body += (
        '<g clip-path="url(#fc)">'
        + "".join(
            f'<rect x="{x:.2f}" y="{bar_y}" width="{w + 0.5:.2f}" height="5" fill="{lang_color(n)}"/>'
            for n, x, w in info["bar"]
        )
        + "</g>"
    )
    title = f"{p['title']} ({info['where']}): {p['desc']} Stack: {', '.join(p['stack'])}."
    return svg(CARD_W, h, title, body, defs)


def build_projects(cfg, projects):
    infos, layouts = {}, {}
    inner = CARD_W - 2 * (M + 22)
    for p in cfg["projects"]:
        key = project_key(p)
        info = projects[key]
        x, bar_segs = M, []
        for name, frac in lang_segments(info["languages"], cfg["languages_ignore"]):
            w = (CARD_W - 2 * M) * frac
            bar_segs.append((name, x, w))
            x += w
        facts = repo_facts(p, info) if "repo" in p else gist_facts(p, info)
        if "gist" in p:
            ctx.gist_owners[p["gist"]] = facts["owner"]  # the README links to the owner's gist
        infos[key] = {**facts, "bar": bar_segs}
        layouts[key] = project_layout(p, inner)
    max_lines = max(len(l[0]) for l in layouts.values())  # every card gets the height of the tallest
    max_rows = max(l[2] for l in layouts.values())
    card_h = card_height(max_lines, max_rows)

    files = {}
    for i, p in enumerate(cfg["projects"], 1):
        key = project_key(p)
        desc, chips, _ = layouts[key]
        files[f"project-{i}.svg"] = build_project(p, infos[key], (desc, chips, max_lines, max_rows, card_h))
    return files


def project_link(p):
    if "repo" in p:
        return f"https://github.com/{p['repo']}"
    owner = ctx.gist_owners.get(p["gist"])
    return f"https://gist.github.com/{owner}/{p['gist']}" if owner else f"https://gist.github.com/{p['gist']}"


def projects_readme(cfg):
    out = []
    for i, p in enumerate(cfg["projects"], 1):
        picture = image(f"project-{i}.svg", f"{p['title']}: {p['desc']}", width="49.5%")
        out.append(f'<a href="{project_link(p)}">{picture}</a>')
    return out


def project_errors(cfg):
    """A featured item is a repository (repo) or a gist (gist), never both and never neither."""
    projects = cfg.get("projects")
    if not isinstance(projects, list):
        return
    for i, p in enumerate(projects):
        if not isinstance(p, dict):
            continue
        if "repo" in p and "gist" in p:
            yield f"projects[{i}].gist", f"projects[{i}]: use either repo or gist, not both."
        elif "repo" not in p and "gist" not in p:
            yield f"projects[{i}].repo", f"projects[{i}]: give a repo (owner/name) or a gist id."


PROJECTS_CARD = Card(
    id="projects",
    name="Selected work",
    build=build_projects,
    readme=projects_readme,
    section="h_work",
    data=("projects",),
    check=project_errors,
    options={
        "projects": {
            "type": "array", "minItems": 1,
            "description": "Featured repositories and gists, best with exactly 4. Each item has repo or gist.",
            "items": {
                "type": "object",
                "required": ["title", "label", "desc", "stack", "status", "kind"],
                "properties": {
                    "repo": {"type": "string", "pattern": "^[^/]+/[^/]+$",
                             "description": "owner/name; may belong to an organization. Instead of gist."},
                    "gist": {"type": "string", "pattern": "^[0-9a-fA-F]+$",
                             "description": "Id of a public gist, as in gist.github.com/<owner>/<id>. "
                                            "Instead of repo."},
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
