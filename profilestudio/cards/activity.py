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


WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")  # as date.weekday()


def skip_day_errors(cfg):
    """What is wrong with "streak_skip_days", as (path, message) pairs."""
    days = cfg.get("streak_skip_days")
    path = "streak_skip_days"
    if not isinstance(days, list) or any(d not in WEEKDAYS for d in days):
        yield path, f"{path}: {days!r} must be a list of: {', '.join(WEEKDAYS)}."
    elif len(set(days)) != len(days):
        yield path, f"{path}: {days!r} repeats a day."
    elif len(days) == len(WEEKDAYS):
        yield path, f"{path}: all seven days are excluded; leave at least one."


def daily_counts(*calendars):
    """{date: contributions} of the calendars together. A day in two of them counts once."""
    counts = {}
    for calendar in calendars:
        for week in calendar["weeks"]:
            for d in week["contributionDays"]:
                day = dt.date.fromisoformat(d["date"])
                counts[day] = max(counts.get(day, 0), d["contributionCount"])
    return counts


def streaks(counts, today, skip=()):
    """(current, longest) streak, in days with contributions up to today.

    A day without any ends the streak, unless it is today, which is not over, or its weekday is in
    skip (0 is Monday). Days missing from counts have none; days after today are left out.
    """
    run = longest = 0
    day = min((d for d, n in counts.items() if n > 0), default=today + dt.timedelta(days=1))
    while day <= today:
        if counts.get(day, 0) > 0:
            run += 1
            longest = max(longest, run)
        elif day != today and day.weekday() not in skip:
            run = 0
        day += dt.timedelta(days=1)
    return run, longest


def build_activity(cfg, calendar, history):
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
    current, best = streaks(daily_counts(*history.values(), calendar), ctx.today,
                            {WEEKDAYS.index(d) for d in cfg["streak_skip_days"]})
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
    data=("calendar", "history"),
    check=skip_day_errors,
    options={
        "heatmap_palette": {"type": "string", "enum": ["theme", "colorblind"], "default": "theme",
                            "description": "Colors of the activity map: the theme's own, or a color-blind "
                                           "friendly blue ramp that replaces them and the accent."},
        "streak_skip_days": {"type": "array", "items": {"enum": list(WEEKDAYS)}, "uniqueItems": True,
                             "maxItems": 6, "default": [],
                             "description": "Weekdays that do not break a streak when they have no contributions."},
    },
)
