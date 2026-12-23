"""Contribution activity: a year of contributions as a heatmap, with streaks."""
import datetime as dt

from ..card import Card, image
from ..drawing import IW, IX, M, PX, W, svg, t
from ..state import ctx
from ..styles import mono
from ..window import shell, titles, window_title

CELL_RX = {"terminal": 1.5, "editor": 1.5, "classic": 0, "vim": 1, "ide": 2, "handheld": 0, "crt": 0, "sql": 0, "git": 1.5}  # heatmap cell corners


def level(n, mx):
    if n <= 0:
        return 0
    r = n / mx
    return 1 if r <= 0.25 else 2 if r <= 0.5 else 3 if r <= 0.75 else 4


def current_streak(counts):
    """Days in a row with contributions up to today. Today without any yet does not break it."""
    days = list(counts)
    if days and days[-1] == 0:  # the day is not over
        days.pop()
    n = 0
    for c in reversed(days):
        if c == 0:
            break
        n += 1
    return n


def build_activity(cfg, calendar):
    weeks, total = calendar["weeks"][-52:], calendar["totalContributions"]
    top, ph = PX, 258
    h = top + ph + 16 + M
    defs, body = shell(W, h, title=window_title("activity", ctx.text["act_title"], "git log — activity"))
    counts = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    body += titles(top, ctx.text["act_title"], ctx.text["act_sub"].format(n=total), ctx.text["act_cmd"],
                   ident="contributions", name="activity", cell=4)
    mx = max(counts + [1])
    lx = W - IX
    body += t(lx, top + 40, ctx.text["more"], 11.5, "t2", anchor="end")
    for lv in range(4, -1, -1):
        lx -= 14 + (len(ctx.text["more"]) * 7 if lv == 4 else 0)
        body += f'<rect x="{lx}" y="{top + 31}" width="11" height="11" rx="{CELL_RX.get(ctx.theme, 2.5)}" class="h{lv}"/>'
    body += t(lx - 6, top + 40, ctx.text["less"], 11.5, "t2", anchor="end")
    cell, gap, y0 = 11, 3, top + 82
    x0 = IX + (IW - (len(weeks) * (cell + gap) - gap)) // 2
    for ci, w in enumerate(weeks):
        for d in w["contributionDays"]:
            row = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7  # Sunday = 0
            body += (
                f'<rect x="{x0 + ci * (cell + gap)}" y="{y0 + row * (cell + gap)}" width="{cell}" height="{cell}" '
                f'rx="{CELL_RX.get(ctx.theme, 2.5)}" class="h{level(d["contributionCount"], mx)}">'
                f'<title>{d["date"]}: {d["contributionCount"]}</title></rect>'
            )
    active = sum(1 for w in weeks if sum(d["contributionCount"] for d in w["contributionDays"]) > 0)
    streak = best = 0
    for n in counts:
        streak = streak + 1 if n > 0 else 0
        best = max(best, streak)
    current = current_streak(counts)
    col = IW // 4
    sy = y0 + 7 * (cell + gap) + 36
    stats = [
        (f"{active}/{len(weeks)}", ctx.text["act_weeks"], "c-blue"),
        (f"{current} {ctx.text['days']}", ctx.text["act_current"], "c-cyan"),
        (f"{best} {ctx.text['days']}", ctx.text["act_streak"], "c-purple"),
        (str(max(counts + [0])), ctx.text["act_max"], "c-green"),
    ]
    for i, (num, label, color) in enumerate(stats):
        body += t(IX + 2 + i * col, sy, num, 24, color, "800", mono=mono()) + t(IX + 2 + i * col, sy + 18, label, 12, "t2", "600")
    title = (f"{ctx.text['act_title']}: {ctx.text['act_sub'].format(n=total)}, "
             f"{active}/{len(weeks)} {ctx.text['act_weeks']}")
    return {"consistency-signal.svg": svg(W, h, title, body, defs)}


def activity_readme(cfg):
    return [image("consistency-signal.svg", ctx.text["act_title"])]


ACTIVITY_CARD = Card(
    id="activity",
    name="Contribution activity",
    build=build_activity,
    readme=activity_readme,
    section="h_activity",
    data=("calendar",),
)
