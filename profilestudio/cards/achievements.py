"""Achievements: milestones from public data, each with a level from I to V and a badge per theme.

Off by default. The idea comes from github-profile-trophy and the achievements plugin of metrics (both
MIT); the artwork, the thresholds and the names are original.
See openspec/changes/archive/2026-12-24-add-achievements-card/design.md.
"""
import math

from ..card import Card, own_image, remove_own
from ..drawing import IW, IX, M, PX, W, bar, bevel, svg, t, tile
from ..state import ctx
from ..styles import mono
from ..window import shell, titles, window_title

ACHIEVEMENTS_FILE = "achievements.svg"
ACHIEVEMENTS_MARK = "<metadata>profilestudio:achievements</metadata>"
# The number that earns each level, I to V. reference/configuration.md has the same table.
ACHIEVEMENTS = {
    "stars": (10, 50, 250, 1000, 5000),
    "followers": (10, 50, 250, 1000, 5000),
    "years": (1, 3, 5, 10, 15),
    "languages": (3, 6, 10, 15, 25),
    "merged_prs": (5, 25, 100, 400, 1000),
    "reviews": (5, 25, 100, 400, 1000),
    "contributed_to": (1, 5, 15, 40, 100),
    "organizations": (1, 2, 3, 5, 10),
}
ROMAN = ("", "I", "II", "III", "IV", "V")
ACHIEVEMENT_ALMOST = 0.95  # the longest bar of a level not reached yet: 249 of 250 must not look finished

# ── badges, in a box of BADGE x BADGE ──
BADGE = 56
BADGE_FAMILY = {"win11": "medal", "macos": "medal", "browser": "medal", "git": "commit", "notebook": "cell",
                "classic": "button", "handheld": "pixel", "crt": "pixel"}  # the others: hexagon

# One filled path per symbol, in a box of 24 x 24. Holes come from fill-rule="evenodd".
SYMBOLS = {
    "stars": "M12 1.5L15.1 8.7L22.9 9.4L17 14.6L18.8 22.2L12 18.2L5.2 22.2L7 14.6L1.1 9.4L8.9 8.7Z",
    "followers": "M9 3.5a4 4 0 1 1 0 8a4 4 0 1 1 0-8ZM1.5 21v-2.5a5.5 5.5 0 0 1 5.5-5.5h4a5.5 5.5 0 0 1 5.5 5.5V21Z"
                 "M17.5 6a3 3 0 1 1 0 6a3 3 0 1 1 0-6ZM18.5 21v-3a7 7 0 0 0-1.4-4.2a4.6 4.6 0 0 1 5.4 4.5V21Z",
    "years": "M4.5 1.5h15v3H18c0 4-2.4 5.9-4.2 7.5c1.8 1.6 4.2 3.5 4.2 7.5h1.5v3h-15v-3H6c0-4 2.4-5.9 4.2-7.5"
             "C8.4 10.4 6 8.5 6 4.5H4.5ZM8.7 19.5h6.6c-.3-2-1.7-3.2-3.3-4.4c-1.6 1.2-3 2.4-3.3 4.4Z",
    "languages": "M7.5 6L9.3 7.8L5.1 12L9.3 16.2L7.5 18L1.5 12ZM16.5 6L22.5 12L16.5 18L14.7 16.2L18.9 12"
                 "L14.7 7.8ZM12.6 4H15L11.4 20H9Z",
    "merged_prs": "M3 2h3.6v3.5c0 2.5 2.9 4 5.4 6c2.5-2 5.4-3.5 5.4-6V2H21v3.5c0 4.4-4.2 6-7.2 8.5v2.5h4L12 22.5"
                  "L6.2 16.5h4V14C7.2 11.5 3 9.9 3 5.5Z",
    "reviews": "M2 3h20v14.5H11.5L6 22.5V17.5H2ZM6.6 10.3L10.7 14.4L17.7 7.4L16 5.7L10.7 11L8.3 8.6Z",
    "contributed_to": "M12 1.5L18.5 8.5H14v8h-4v-8H5.5ZM2 13h3.2v6.3h13.6V13H22v9.5H2Z",
    "organizations": "M4 1.5h16v21h-5.5V17.5h-5v5H4ZM7 5v2.5h2.5V5ZM14.5 5v2.5H17V5ZM7 10v2.5h2.5V10ZM14.5 10v2.5H17V10Z",
}
# The same symbols in 11 x 11 pixels, for the themes of the big pixels.
PIXEL_SYMBOLS = {
    "stars": (".....#.....", ".....#.....", "....###....", "....###....", "###########", ".#########.",
              "..#######..", "..#######..", "..###.###..", ".###...###.", ".#.......#."),
    "followers": ("..###......", ".#####..##.", ".#####.####", ".#####.####", "..###...##.", "...........",
                  ".#####.###.", "#######.###", "#######.###", "#######.###", "#######.###"),
    "years": (".#########.", "..#.....#..", "..#.....#..", "..#######..", "...#####...", "....###....",
              "....#.#....", "...#.#.#...", "..#.###.#..", "..#######..", ".#########."),
    "languages": ("...........", "......#....", "..#...#.#..", ".##..##.##.", "##...#...##", "#....#....#",
                  "##..##..##.", ".##.#..##..", "..#.#..#...", "....#......", "..........."),
    "merged_prs": ("##.......##", "##.......##", ".##.....##.", "..##...##..", "...##.##...", "....###....",
                   "....###....", "..#######..", "...#####...", "....###....", ".....#....."),
    "reviews": ("###########", "#.........#", "#.......#.#", "#......##.#", "#.#...##..#", "#.##.##...#",
                "#..###....#", "#...#.....#", "###########", "..##.......", "..#........"),
    "contributed_to": (".....#.....", "....###....", "...#####...", "..#######..", "....###....", "....###....",
                       "##..###..##", "##.......##", "##.......##", "###########", "###########"),
    "organizations": (".#########.", ".#..###..#.", ".#..###..#.", ".#########.", ".#..###..#.", ".#..###..#.",
                      ".#########.", ".###...###.", ".###...###.", ".###...###.", "###########"),
}
PADLOCK = "M1 5V3.5a3 3 0 0 1 6 0V5h1v6H0V5ZM2.5 5h3V3.5a1.5 1.5 0 0 0-3 0Z"  # 8 x 11
PIXEL_PADLOCK = (".######.", ".##..##.", ".##..##.", "########", "########", "###..###", "########", "########")


def pixel_path(rows, x, y, size):
    """The # of rows as one path of squares of that size."""
    out = ""
    for i, row in enumerate(rows):
        start = None
        for j, cell in enumerate(row + "."):
            if cell == "#" and start is None:
                start = j
            elif cell != "#" and start is not None:
                out += f"M{x + start * size} {y + i * size}h{(j - start) * size}v{size}h{(start - j) * size}z"
                start = None
    return out


def outline(family, inset):
    """The frame of a badge as a closed path, that many px inside its box."""
    a, b, c = inset, BADGE - inset, BADGE / 2
    if family in ("medal", "commit"):
        r = c - inset - (4 if family == "commit" else 1)
        return f"M{c - r:g} {c:g}a{r:g} {r:g} 0 1 1 {2 * r:g} 0a{r:g} {r:g} 0 1 1 {-2 * r:g} 0z"
    if family == "pixel":  # corners in steps of 4 px
        steps = [(12, 0), (12, 4), (4, 4), (4, 12), (0, 12)]
        corner = [(a + x, a + y) for x, y in steps]
        points = (corner + [(x, BADGE - y) for x, y in reversed(corner)]
                  + [(BADGE - x, BADGE - y) for x, y in corner] + [(BADGE - x, y) for x, y in reversed(corner)])
    elif family == "hexagon":
        r = c - inset * 2 / math.sqrt(3)  # the sides move inset px, the corners a bit more
        points = [(c + r * math.sin(math.radians(k * 60)), c - r * math.cos(math.radians(k * 60))) for k in range(6)]
    else:
        points = [(a, a), (b, a), (b, b), (a, b)]
    return "M" + "L".join(f"{x:.1f} {y:.1f}".replace(".0", "") for x, y in points) + "z"


def badge_frame(family, locked):
    """The frame and its background. A locked one is a thin line."""
    if family == "button":
        return f'<rect x="2" y="2" width="{BADGE - 4}" height="{BADGE - 4}" class="frame"/>' + bevel(
            2, 2, BADGE - 4, BADGE - 4, raised=not locked)
    ink, thick = ("t2", 1.5 if family != "pixel" else 2) if locked else ("ac", 3)
    body = "" if locked else f'<path d="{outline(family, thick)}" class="ac" fill-opacity=".12"/>'
    body += f'<path d="{outline(family, 0)}{outline(family, thick)}" fill-rule="evenodd" class="{ink}"/>'
    if family == "commit":  # the line of the graph, above and below the node
        body += "".join(f'<rect x="{BADGE / 2 - thick / 2:g}" y="{y}" width="{thick}" height="5" class="{ink}"/>'
                        for y in (0, BADGE - 5))
    if family == "cell":
        body += f'<rect x="0" y="0" width="6" height="{BADGE}" class="{ink}"/>'
    return body


def achievement_badge(key, level, x, y):
    """The badge of an achievement, with one solid mark per level. Level 0 is locked."""
    family = BADGE_FAMILY.get(ctx.theme, "hexagon")
    pixels = family in ("button", "pixel")
    ink = "t1" if level else "t2"
    left = BADGE // 2 + (2 if family == "cell" else 0)  # the thick edge moves the center
    body = badge_frame(family, not level)
    if pixels:
        body += f'<path d="{pixel_path(PIXEL_SYMBOLS[key], left - 11, 12, 2)}" class="{ink}"/>'
    else:
        body += (f'<path d="{SYMBOLS[key]}" transform="translate({left - 11} 11.500) scale(.92)" fill-rule="evenodd" '
                 f'class="{ink}"/>')
    if not level and pixels:
        body += f'<path d="{pixel_path(PIXEL_PADLOCK, left - 4, 38, 1)}" class="t2"/>'
    elif not level:
        body += f'<path d="{PADLOCK}" transform="translate({left - 4} 36)" fill-rule="evenodd" class="t2"/>'
    else:
        for i in range(5):
            px, py = left - 14 + i * 6, 39
            hole = "" if i < level else f"M{px + 1} {py + 1}v2h2v-2z"
            body += f'<path d="M{px} {py}h4v4h-4z{hole}" class="{"ac" if i < level else "t2"}"/>'
    crisp = ' shape-rendering="crispEdges"' if pixels else ""
    return f'<g transform="translate({x} {y})"{crisp}>{body}</g>'


# ── levels ──
def achievement_level(key, n):
    """0 to 5: how many thresholds n has reached."""
    return sum(n >= threshold for threshold in ACHIEVEMENTS[key])


def achievement_rows(cfg, reached):
    """[(key, number, level)] to show, the highest levels first. Empty with nothing earned."""
    option = cfg["achievements"]
    rows = [(key, reached[key], achievement_level(key, reached[key])) for key in ACHIEVEMENTS if key in reached]
    if option in (None, False) or not any(level for _, _, level in rows):
        return []
    locked = isinstance(option, dict) and option.get("locked")
    return sorted((row for row in rows if row[2] or locked), key=lambda row: -row[2])


def achievement_tile(x, y, width, height, key, n, level):
    left, right = x + 14 + BADGE + 16, x + width - 16
    body = tile(x, y, width, height) + achievement_badge(key, level, x + 14, y + (height - BADGE) // 2)
    body += t(left, y + 29, ctx.text["ach_names"][key], 14, "t1" if level else "t2", "700", mono=mono())
    body += t(right, y + 29, str(n), 14, "t1" if level else "t2", "700", anchor="end", mono=mono())
    top = level == len(ACHIEVEMENTS[key])
    goal = None if top else ACHIEVEMENTS[key][level]
    # an empty bar has nothing to fill: bar() would draw its minimum
    thick = 12 if ctx.theme == "classic" else 8  # its bevel takes four of them
    body += bar(left, y + 43 - thick // 2, right - left, thick, 1 if top else min(n / goal, ACHIEVEMENT_ALMOST),
                cls=("ac" if level else "t2") if n else "track")
    status = ctx.text["ach_level"].format(level=ROMAN[level]) if level else ctx.text["ach_locked"]
    hint = ctx.text["ach_top"] if top else ctx.text["ach_next" if level else "ach_unlock"].format(n=goal)
    body += t(left, y + 65, status, 12, "ac" if level else "t2", "700", mono=mono())
    return body + t(right, y + 65, hint, 12, "t2", anchor="end", mono=mono())


def achievements_alt(rows):
    names = ctx.text["ach_names"]
    text = ", ".join(f"{names[key]} {ROMAN[level]}" for key, _, level in rows if level)
    locked = ", ".join(names[key] for key, _, level in rows if not level)
    return f"{ctx.text['ach_title']}: {text}" + (f". {ctx.text['ach_locked']}: {locked}" if locked else "")


def build_achievements(cfg, achievements):
    rows = achievement_rows(cfg, achievements)
    if not rows:  # turned off, or nothing earned: the image of an earlier run goes
        if cfg["achievements"] not in (None, False):
            print("  note: no achievements card: no threshold has been reached yet")
        remove_own(ACHIEVEMENTS_FILE, ACHIEVEMENTS_MARK)
        return {}
    top, gap, height = PX, 14, 84
    width = (IW - gap) // 2
    lines = (len(rows) + 1) // 2
    h = top + 78 + lines * (height + gap) - gap + 24 + M
    defs, body = shell(W, h, title=window_title("achievements", ctx.text["ach_title"]))
    body += titles(top, ctx.text["ach_title"], ctx.text["ach_sub"], ctx.text["ach_cmd"],
                   ident="achievements", name="achievements", cell=6)
    for i, (key, n, level) in enumerate(rows):
        body += achievement_tile(IX + i % 2 * (width + gap), top + 78 + i // 2 * (height + gap), width, height,
                                 key, n, level)
    return {ACHIEVEMENTS_FILE: svg(W, h, achievements_alt(rows), ACHIEVEMENTS_MARK + body, defs)}


def achievements_readme(cfg):
    if cfg["achievements"] in (None, False):
        return []
    return own_image(ACHIEVEMENTS_FILE, ACHIEVEMENTS_MARK)


ACHIEVEMENTS_CARD = Card(
    id="achievements",
    name="Achievements",
    build=build_achievements,
    readme=achievements_readme,
    section="h_achievements",
    data=("achievements",),
    options={
        "achievements": {
            "type": ["boolean", "object", "null"], "default": False,
            "description": "Card with the milestones reached in public data, each with a level from I to V. "
                           "true or {} turns it on.",
            "additionalProperties": False, "patternProperties": {"^_": {}},
            "properties": {
                "locked": {"type": "boolean", "default": False,
                           "description": "true also shows the ones not reached yet."},
            },
        },
    },
)
