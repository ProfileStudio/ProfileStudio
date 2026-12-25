"""Coding habits: commits by hour and weekday in the user's time zone, and the languages behind them.

Off by default. The idea comes from the habits plugin of metrics (MIT).
See openspec/changes/archive/2026-12-24-add-habits-card/design.md.
"""
from ..card import Card, own_image, remove_own
from ..drawing import IW, IX, M, PX, W, bar, bevel, fit, svg, t
from ..github import parse_time
from ..langs import LANG_LABELS, lang_color, lang_segments
from ..state import ctx
from ..styles import mono
from ..window import shell, titles, window_title

HABITS_FILE = "coding-habits.svg"
HABITS_MARK = "<metadata>profilestudio:habits</metadata>"
# Fewer commits, or all of them on a few days, and the charts would show noise as a habit.
HABIT_MIN_COMMITS = 50
HABIT_MIN_DAYS = 10
HABIT_LANGUAGES = 4  # rows at most
HABIT_TIES = 3  # with more hours or days tied at the top there is no peak to name
HABIT_SEGMENTED = ("terminal", "classic", "git", "handheld", "crt")  # block bars, like their progress bars
HABIT_RX = {"editor": 1.5, "win11": 3, "macos": 5, "ide": 2.5, "vim": 1, "notebook": 1, "browser": 3, "sql": 0}


def main_language(languages, ignore):
    """The largest language of a repository that is not ignored, or None."""
    kept = [(size, name) for name, size in languages.items() if name not in ignore]
    return max(kept)[1] if kept else None


def habit_summary(cfg, habits):
    """(commits by hour, by weekday from Sunday, total, days with commits, [(language, share)])."""
    hours, weekdays, days, languages = [0] * 24, [0] * 7, set(), {}
    ignore = set(cfg["languages_ignore"])
    main = {repo: main_language(found, ignore) for repo, found in habits["languages"].items()}
    for commit in habits["commits"]:
        local = parse_time(commit["date"]).astimezone(ctx.zone)  # the offset of that date, not of today
        hours[local.hour] += 1
        weekdays[(local.weekday() + 1) % 7] += 1  # Sunday first, as the activity map
        days.add(local.date())
        language = main.get(commit["repo"])
        if language:
            languages[language] = languages.get(language, 0) + 1
    return hours, weekdays, sum(hours), len(days), lang_segments(languages, ())[:HABIT_LANGUAGES]


def busiest(counts):
    """Positions of the largest count."""
    return [i for i, n in enumerate(counts) if n == max(counts)]


def busiest_names(counts, names):
    found = busiest(counts)
    return ", ".join(names[i] for i in found) if len(found) <= HABIT_TIES else ctx.text["hab_no_peak"]


def zone_label(name):
    return f"UTC{name}" if name[0] in "+-" else name


def habit_bar(x, base, width, height, peak):
    """A bar standing on base. The peak is solid; its height and number already tell it apart."""
    fill = 'class="ac"' + ("" if peak else ' fill-opacity=".6"')
    if ctx.theme in HABIT_SEGMENTED:
        out, done = "", 0
        while done < height - 0.5:
            part = min(4, height - done)
            out += f'<rect x="{x:.1f}" y="{base - done - part:.1f}" width="{width}" height="{part:.1f}" {fill}/>'
            done += 5
        return out
    rx = min(HABIT_RX.get(ctx.theme, 3), height / 2)
    return f'<rect x="{x:.1f}" y="{base - height:.1f}" width="{width}" height="{height:.1f}" rx="{rx:.1f}" {fill}/>'


def habit_chart(x, width, base, height, counts, labels, bar_width, numbered):
    """A column chart. numbered: positions whose count is written above the bar."""
    body, top, slot = "", max(counts), width / len(counts)
    if ctx.theme == "classic":  # sunken white panel
        y = base - height - 18
        body += (f'<rect x="{x}" y="{y}" width="{width}" height="{base - y}" class="track"/>'
                 + bevel(x, y, width, base - y, raised=False))
    body += f'<line x1="{x}" y1="{base}.5" x2="{x + width}" y2="{base}.5" class="sep" stroke-width="1"/>'
    for i, (n, label) in enumerate(zip(counts, labels)):
        center = x + (i + 0.5) * slot
        tall = max(2, height * n / top) if n else 0
        if n:
            body += habit_bar(center - bar_width / 2, base, bar_width, tall, n == top)
        if i in numbered:
            body += t(f"{center:.1f}", f"{base - tall - 5:.1f}", str(n), 10.5, "t1" if n == top else "t2",
                      "700" if n == top else None, anchor="middle", mono=mono())
        body += t(f"{center:.1f}", base + 15, label, 10.5, "t1" if n == top else "t2",
                  "700" if n == top else None, anchor="middle", mono=mono())
    return body


def habit_languages(x, right, y, languages):
    """Name, bar and share of each language, from the baseline y down."""
    if not languages:
        return t(x, y, ctx.text["hab_no_code"], 12, "t2", mono=mono())
    body, bar_x = "", x + 140
    for i, (name, share) in enumerate(languages):
        row = y + i * 22
        body += t(x, row, fit(LANG_LABELS.get(name, name), 12.5, 128, mono=mono()), 12.5, "t1", mono=mono())
        body += bar(bar_x, row - 9, right - 48 - bar_x, 10, share, color=lang_color(name))
        body += t(right, row, f"{share:.0%}" if share >= 0.005 else "<1%", 12, "t2", anchor="end", mono=mono())
    return body


def build_habits(cfg, habits):
    if not cfg["coding_habits"]:
        remove_own(HABITS_FILE, HABITS_MARK)
        return {}
    hours, weekdays, total, days, languages = habit_summary(cfg, habits)
    if total < HABIT_MIN_COMMITS or days < HABIT_MIN_DAYS:
        print(f"  note: no coding habits card: it needs {HABIT_MIN_COMMITS} commits on {HABIT_MIN_DAYS} different "
              f"days, found {total} on {days}")
        remove_own(HABITS_FILE, HABITS_MARK)
        return {}

    top, right = PX, W - IX
    second = top + 258  # headings of the lower row
    h = second + 111 + 30 + M
    defs, body = shell(W, h, title=window_title("habits", ctx.text["hab_title"], "git log — habits"))
    body += titles(top, ctx.text["hab_title"], ctx.text["hab_sub"].format(n=total), ctx.text["hab_cmd"],
                   ident="codingHabits", name="habits", cell=5)

    hour_names = [f"{hour:02d}:00" for hour in range(24)]
    peaks = busiest(hours)
    peak = busiest_names(hours, hour_names)
    body += t(IX, top + 94, ctx.text["hab_hours"], 13, "t1", "600", mono=mono())
    body += t(right, top + 94, ctx.text["hab_peak"].format(x=peak) if len(peaks) <= HABIT_TIES else peak, 12, "t2",
              anchor="end", mono=mono())
    body += habit_chart(IX, IW, top + 188, 66, hours, [f"{hour:02d}" for hour in range(24)], 20,
                        peaks if len(peaks) <= HABIT_TIES else peaks[:1])
    zone = zone_label(cfg["timezone"])
    body += t(IX, top + 224, ctx.text["hab_zone"].format(zone=zone), 11.5, "t2", mono=mono())

    column = IX + 388
    body += t(IX, second, ctx.text["hab_days"], 13, "t1", "600", mono=mono())
    body += habit_chart(IX, 340, second + 96, 60, weekdays, ctx.text["weekdays"], 26, range(7))
    body += t(column, second, ctx.text["hab_langs"], 13, "t1", "600", mono=mono())
    body += habit_languages(column, right, second + 30, languages)

    title = ctx.text["hab_alt"].format(hour=peak, day=busiest_names(weekdays, ctx.text["weekdays_full"]), zone=zone)
    return {HABITS_FILE: svg(W, h, title, HABITS_MARK + body, defs)}


def habits_readme(cfg):
    if not cfg["coding_habits"]:
        return []
    return own_image(HABITS_FILE, HABITS_MARK)


HABITS_CARD = Card(
    id="habits",
    name="Coding habits",
    build=build_habits,
    readme=habits_readme,
    section="h_habits",
    data=("habits",),
    options={
        "coding_habits": {
            "type": ["boolean", "null"], "default": False,
            "description": "Card with your commits by hour and weekday, in \"timezone\", and the main languages of "
                           "those repositories. From your public repositories. It shows when you usually work.",
        },
    },
)
