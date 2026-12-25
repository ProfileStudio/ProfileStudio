#!/usr/bin/env python3
# GENERATED FILE: do not edit it by hand, the next update would drop the changes. Colors and texts
# are set in data/profile.json. The source of this file is the folder profilestudio/ of
# https://github.com/ProfileStudio/ProfileStudio: edit it there and run tools/build_generator.py.
"""Generates the SVG cards and README.md of a GitHub profile repository.

Reads data/profile.json (editable texts and design choices) and calls the GitHub API for
live data (commits, languages, contribution calendar). Standard library only.

    python scripts/generate.py               # repo root = parent of scripts/
    python scripts/generate.py --root DIR    # any folder with data/profile.json

Token: GH_TOKEN / GITHUB_TOKEN, or `gh auth token` when neither is set.
Writes assets/*.svg, README.md (unless "readme": false) and preview.html (local only).
"""
import argparse
import base64
import colorsys
import datetime as dt
import difflib
import hashlib
import html
import http.client
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
import zoneinfo
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
from typing import Callable, NamedTuple
from urllib.parse import unquote, urlsplit


# ───────────────────────── profilestudio/state.py ─────────────────────────
# What the current run knows. main.py fills it in; every other module only reads it.
#
# Always read the values through ctx (`ctx.theme`): importing a value would copy it before it is set.

ctx = SimpleNamespace(
    root=None,         # folder of the profile repository
    assets=None,       # root / "assets"
    login="",          # GitHub login
    token=None,        # GitHub token
    today=None,        # date of the run, in zone
    zone=None,         # tzinfo of "timezone"
    theme="terminal",  # one of THEMES
    accent="cyan",     # key of ACCENTS: a color, a Linux distribution or a system color
    overrides={},      # "theme_overrides" from profile.json, already checked by load_overrides()
    scheme="auto",     # "auto" follows the viewer; "dark" or "light" always draws that palette
    heatmap="theme",   # "heatmap_palette"
    host="github",     # host in the terminal title bar; a distro accent sets its own
    text={},           # STRINGS of the chosen language
    lang_rank={},      # language -> position in the language stack, for the fixed-palette themes
    gist_owners={},    # gist id -> owner login, filled by the Selected work card for the README links
)


# ───────────────────────── profilestudio/clock.py ─────────────────────────
# The user's time zone: it decides which day today is.

OFFSET = re.compile(r"([+-])(\d\d):(\d\d)")
MACHINE_ZONES = ("localtime", "Factory")  # in some databases they stand for the machine or for no zone


def parse_zone(name):
    """The tzinfo of "timezone": an IANA name or a fixed offset. The zone of the machine is never used.

    Raises ValueError with the message for the user when name cannot be used.
    """
    if name == "UTC":
        return dt.timezone.utc
    usage = 'use an IANA name such as "America/Santiago" or an offset such as "-03:00"'
    if not isinstance(name, str):
        raise ValueError(f"timezone: {name!r} is not a text; {usage}.")
    offset = OFFSET.fullmatch(name)
    if offset:
        sign, hours, minutes = offset.groups()
        delta = dt.timedelta(hours=int(hours), minutes=int(minutes))
        if int(minutes) > 59 or delta > dt.timedelta(hours=14):
            raise ValueError(f"timezone: {name!r} is out of range; offsets go from -14:00 to +14:00.")
        return dt.timezone(-delta if sign == "-" else delta)
    unknown = f"timezone: unknown {name!r}; {usage}."
    if not name or name[0] in "+-" or name in MACHINE_ZONES:
        raise ValueError(unknown)
    names = zoneinfo.available_timezones()
    if not names:
        raise ValueError(f"timezone: this Python has no time zone data, so {name!r} cannot be read (usual on Windows). "
                 'Write a fixed offset such as "-03:00" in data/profile.json, or run `pip install tzdata`.')
    if name not in names:
        raise ValueError(unknown)
    return zoneinfo.ZoneInfo(name)


# ───────────────────────── profilestudio/strings.py ─────────────────────────
# Every text of the cards and README.md, by language. A new card adds its texts to each one.

STRINGS = {
    "en": {
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "sig_title": "Profile signal", "sig_sub": "Live GitHub stats", "sig_cmd": "gh profile --signal",
        "tile_repos": "Public repos", "tile_contributions": "Contributions · 12 mo",
        "tile_prs": "Pull requests · 12 mo", "tile_stars": "Stars earned", "tile_followers": "Followers",
        "tile_production": "In production", "updated": "Updated",
        "tile_reviews": "Reviews · 12 mo", "tile_issues": "Issues · 12 mo",
        "tile_discussions_answered": "Accepted answers", "tile_merged_pr_ratio": "PRs merged",
        "tile_contributed_to": "Other repos · 12 mo", "tile_contributions_all_time": "All-time contribs",
        "level": "Level {n} of 10",
        "lang_title": "Language stack", "lang_sub": "Weighted by code in public repos", "lang_excl": "excl.",
        "lang_cmd": "stack --by-bytes",
        "lang_other": "Other", "lang_none": "No languages to show",
        "tool_title": "Toolkit", "tool_sub": "What I build with", "tool_cmd": "cat ~/.toolkit",
        "act_title": "Contribution activity", "act_sub": "{n} contributions in the last year",
        "act_cmd": "git log --since='1 year ago'",
        "act_weeks": "active weeks", "act_streak": "longest streak ever", "act_current": "current streak", "act_max": "max in one day", "days": "days",
        "less": "Less", "more": "More", "about": "About",
        "h_work": "Selected work", "h_tools": "Toolkit", "h_activity": "Consistency",
        "footer": 'Cards generated by <a href="scripts/generate.py">scripts/generate.py</a> from GitHub API data.',
        "made_with": "made with", "made_alt": "Made with ProfileStudio",
        "link_website": "Website", "link_blog": "Blog", "link_email": "Email", "link_portfolio": "Portfolio",
        "link_link": "Link",
        "h_notable": "Contributions", "notable_title": "Open source contributions",
        "notable_sub": "Public repositories of others, by stars", "notable_cmd": "oss --contributions",
        "notable_pr": "{n} merged PR", "notable_prs": "{n} merged PRs", "notable_commits": "commits",
        "notable_more": "{n} more",
        "gist_one": "1 file", "gist_files": "{n} files", "gist_star_one": "1 star", "gist_stars": "{n} stars",
        "h_habits": "Habits", "hab_title": "Coding habits",
        "hab_sub": "{n} recent commits in public repos, last 12 months", "hab_cmd": "git log --date=local",
        "hab_hours": "Commits by hour of day", "hab_days": "Commits by day of week",
        "hab_langs": "Commits by main language of their repo", "hab_no_code": "No code in those repositories",
        "hab_zone": "Time zone: {zone}", "hab_peak": "Peak: {x}", "hab_no_peak": "no single peak",
        "hab_alt": "Coding habits. Busiest hour: {hour}. Busiest day: {day} ({zone})",
        "weekdays": ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
        "weekdays_full": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
        "h_achievements": "Achievements", "ach_title": "Achievements",
        "ach_sub": "Milestones from public GitHub data", "ach_cmd": "ls ~/achievements",
        "ach_level": "Level {level}", "ach_next": "Next: {n}", "ach_top": "Top level",
        "ach_locked": "Locked", "ach_unlock": "Unlocks at {n}",
        "ach_names": {
            "stars": "Stars", "followers": "Followers", "years": "Years on GitHub", "languages": "Languages",
            "merged_prs": "Merged PRs", "reviews": "PR reviews", "contributed_to": "Repos of others",
            "organizations": "Organizations"},
    },
    "es": {
        "months": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
        "sig_title": "Señal de perfil", "sig_sub": "Estadísticas en vivo de GitHub", "sig_cmd": "gh profile --signal",
        "tile_repos": "Repos públicos", "tile_contributions": "Contribuciones · 12 m",
        "tile_prs": "Pull requests · 12 m", "tile_stars": "Estrellas", "tile_followers": "Seguidores",
        "tile_production": "En producción", "updated": "Actualizado",
        "tile_reviews": "Revisiones · 12 m", "tile_issues": "Issues · 12 m",
        "tile_discussions_answered": "Resp. aceptadas", "tile_merged_pr_ratio": "PR fusionados",
        "tile_contributed_to": "Repos ajenos · 12 m", "tile_contributions_all_time": "Contrib. históricas",
        "level": "Nivel {n} de 10",
        "lang_title": "Stack de lenguajes", "lang_sub": "Ponderado por código en repos públicos", "lang_excl": "sin",
        "lang_cmd": "stack --by-bytes",
        "lang_other": "Otros", "lang_none": "No hay lenguajes que mostrar",
        "tool_title": "Herramientas", "tool_sub": "Tecnologías que uso en mis proyectos", "tool_cmd": "cat ~/.toolkit",
        "act_title": "Actividad de contribuciones", "act_sub": "{n} contribuciones en el último año",
        "act_cmd": "git log --since='1 year ago'",
        "act_weeks": "semanas activas", "act_streak": "mayor racha histórica", "act_current": "racha actual", "act_max": "máximo en un día", "days": "días",
        "less": "Menos", "more": "Más", "about": "Acerca de",
        "h_work": "Trabajo seleccionado", "h_tools": "Herramientas", "h_activity": "Señal de constancia",
        "footer": 'Las tarjetas se generan con <a href="scripts/generate.py">scripts/generate.py</a> con datos de la API de GitHub.',
        "made_with": "hecho con", "made_alt": "Hecho con ProfileStudio",
        "link_website": "Sitio web", "link_blog": "Blog", "link_email": "Correo", "link_portfolio": "Portafolio",
        "link_link": "Enlace",
        "h_notable": "Contribuciones", "notable_title": "Contribuciones open source",
        "notable_sub": "Repositorios públicos de otros, por estrellas", "notable_cmd": "oss --contributions",
        "notable_pr": "{n} PR fusionado", "notable_prs": "{n} PR fusionados", "notable_commits": "commits",
        "notable_more": "{n} más",
        "gist_one": "1 archivo", "gist_files": "{n} archivos", "gist_star_one": "1 estrella", "gist_stars": "{n} estrellas",
        "h_habits": "Hábitos", "hab_title": "Hábitos de programación",
        "hab_sub": "{n} commits recientes en repos públicos, últimos 12 meses", "hab_cmd": "git log --date=local",
        "hab_hours": "Commits por hora del día", "hab_days": "Commits por día de la semana",
        "hab_langs": "Commits según el lenguaje principal del repo", "hab_no_code": "Esos repositorios no tienen código",
        "hab_zone": "Zona horaria: {zone}", "hab_peak": "Máximo: {x}", "hab_no_peak": "sin un máximo claro",
        "hab_alt": "Hábitos de programación. Hora con más commits: {hour}. Día con más commits: {day} ({zone})",
        "weekdays": ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"],
        "weekdays_full": ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"],
        "h_achievements": "Logros", "ach_title": "Logros",
        "ach_sub": "Hitos según los datos públicos de GitHub", "ach_cmd": "ls ~/logros",
        "ach_level": "Nivel {level}", "ach_next": "Siguiente: {n}", "ach_top": "Nivel máximo",
        "ach_locked": "Bloqueado", "ach_unlock": "Se obtiene con {n}",
        "ach_names": {
            "stars": "Estrellas", "followers": "Seguidores", "years": "Años en GitHub", "languages": "Lenguajes",
            "merged_prs": "PR fusionados", "reviews": "Revisiones de PR", "contributed_to": "Repos de otros",
            "organizations": "Organizaciones"},
    },
}


# ───────────────────────── profilestudio/themes.py ─────────────────────────
# Theme data: names, CSS and accent colors.
#
# Every theme draws a window with a title bar. Light colors by default, dark ones under
# prefers-color-scheme. GitHub serves README images as <img>, so the SVG follows the viewer's theme on
# its own. @AL@ and @AD@ stand for the accent (light, dark) and @P@ for the phosphor of the crt theme.

ACCENTS = {  # (light, dark)
    "cyan": ("#0b7fa8", "#7dcfff"), "green": ("#3f7d1c", "#9ece6a"),
    "amber": ("#9a6700", "#e0af68"), "magenta": ("#7c3aed", "#bb9af7"),
    # Linux distributions: their signature color, and the host name shown in the title bar
    "ubuntu": ("#c7441a", "#f0743e"), "arch": ("#0f6ea8", "#1793d1"), "debian": ("#a80030", "#e8457a"),
    "fedora": ("#3c6eb4", "#79a8ef"), "mint": ("#4a8a1f", "#8fd14f"), "cachyos": ("#0b8c7a", "#33d6bf"),
    # System colors of the other themes
    "vscode": ("#007acc", "#3794ff"), "win": ("#005fb8", "#4cc2ff"), "mac": ("#007aff", "#0a84ff"),
    "ide": ("#3574f0", "#548af7"), "notebook": ("#d4561c", "#f0883e"),
    "browser": ("#1a73e8", "#8ab4f8"), "sql": ("#00758f", "#4fb3d9"), "git": ("#c7401b", "#f1643f"),
}
DISTRO_HOSTS = {"ubuntu": "ubuntu", "arch": "archlinux", "debian": "debian", "fedora": "fedora",
                "mint": "linuxmint", "cachyos": "cachyos"}
DEFAULT_ACCENT = {"terminal": "cyan", "editor": "vscode", "win11": "win", "macos": "mac", "ide": "ide",
                  "vim": "green", "notebook": "notebook", "crt": "amber", "browser": "browser", "sql": "sql",
                  "git": "git"}
# Phosphor colors of the crt theme; any other accent uses its dark value
CRT_PHOSPHOR = {"amber": "#ffb000", "green": "#41ff7a", "cyan": "#5ef1ff", "magenta": "#ff6ad5"}
# The handheld theme draws everything with four greens
HANDHELD = ("#0f380f", "#306230", "#8bac0f", "#9bbc0f")

# Terminal theme: windows with a title bar, monospace prompts, one accent color.
TERMINAL_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.frame{fill:#fbfbf8;stroke:#d6d3c9}.bar{fill:#efede6}
.tile{fill:#f4f2ec;stroke:#dcd8cc}
.chip{fill:#f1efe8;stroke:#d6d3c9}
.pill{fill:none;stroke:@AL@}
.track{fill:#e7e4dc}.trk{stroke:#e7e4dc}
.t1{fill:#24292f}.t2{fill:#6a6f78}.ac{fill:@AL@}
.c-blue{fill:#0b7fa8}.c-cyan{fill:#3f7d1c}.c-purple{fill:#7c3aed}.c-green{fill:#9a6700}
.sep{stroke:#dcd8cc}
.d-prod{fill:#3f7d1c}.d-proto{fill:#9a6700}
.k1{fill:#ff5f57}.k2{fill:#febc2e}.k3{fill:#28c840}
.h0{fill:#e7e4dc}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.35}.h2{fill-opacity:.6}.h3{fill-opacity:.82}
@media (prefers-color-scheme:dark){
.frame{fill:#0f1117;stroke:#2a2f3a}.bar{fill:#161a22}
.tile{fill:#131722;stroke:#262c3a}
.chip{fill:#161b26;stroke:#2a3142}
.pill{stroke:@AD@}
.track{fill:#1d2230}.trk{stroke:#1d2230}
.t1{fill:#c0caf5}.t2{fill:#7a829e}.ac{fill:@AD@}
.c-blue{fill:#7dcfff}.c-cyan{fill:#9ece6a}.c-purple{fill:#bb9af7}.c-green{fill:#e0af68}
.sep{stroke:#262c3a}
.d-prod{fill:#9ece6a}.d-proto{fill:#e0af68}
.h0{fill:#1d2230}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Editor theme: code editor window with tabs, line numbers and syntax colors (Light+ / Dark+).
EDITOR_STYLE = """<style>
.f{font-family:"Segoe UI",-apple-system,BlinkMacSystemFont,"Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:"Cascadia Code","Fira Code",ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace}
.frame{fill:#ffffff;stroke:#e5e5e5}.bar{fill:#f3f3f3}.tab{fill:#ffffff}
.tile{fill:#f8f8f8;stroke:#e5e5e5}.chip{fill:#f3f3f3;stroke:#e5e5e5}.pill{fill:none;stroke:@AL@}
.track{fill:#e8e8e8}.trk{stroke:#e8e8e8}
.t1{fill:#1f1f1f}.t2{fill:#6e7681}.ac{fill:@AL@}
.kw{fill:#0000ff}.fn{fill:#795e26}.cm{fill:#008000}.str{fill:#a31515}.ty{fill:#267f99}.ln{fill:#a8a8a8}
.c-blue{fill:#0070c1}.c-cyan{fill:#267f99}.c-purple{fill:#af00db}.c-green{fill:#795e26}
.sep{stroke:#e5e5e5}.d-prod{fill:#388a34}.d-proto{fill:#bf8803}
.k1,.k2,.k3{fill:#c5c5c5}
.h0{fill:#ececec}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#1e1e1e;stroke:#3c3c3c}.bar{fill:#252526}.tab{fill:#1e1e1e}
.tile{fill:#252526;stroke:#3c3c3c}.chip{fill:#2d2d2d;stroke:#3c3c3c}.pill{stroke:@AD@}
.track{fill:#333333}.trk{stroke:#333333}
.t1{fill:#d4d4d4}.t2{fill:#858585}.ac{fill:@AD@}
.kw{fill:#569cd6}.fn{fill:#dcdcaa}.cm{fill:#6a9955}.str{fill:#ce9178}.ty{fill:#4ec9b0}.ln{fill:#5a5a5a}
.c-blue{fill:#9cdcfe}.c-cyan{fill:#4ec9b0}.c-purple{fill:#c586c0}.c-green{fill:#dcdcaa}
.sep{stroke:#3c3c3c}.d-prod{fill:#89d185}.d-proto{fill:#cca700}
.k1,.k2,.k3{fill:#5a5a5a}
.h0{fill:#2d2d2d}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Classic theme: a 90s desktop window. Gray bevels look the same on light and dark pages.
CLASSIC_STYLE = """<style>
.f{font-family:Tahoma,"MS Sans Serif","Microsoft Sans Serif","Segoe UI",Geneva,Verdana,sans-serif}
.m{font-family:"Lucida Console","Courier New",Consolas,monospace}
.frame{fill:#c0c0c0;stroke:none}
.tile{fill:#ffffff;stroke:none}.chip{fill:#c0c0c0;stroke:none}.pill{fill:#c0c0c0;stroke:none}
.track{fill:#ffffff}.trk{stroke:#ffffff}
.t1{fill:#000000}.t2{fill:#404040}.ac{fill:#000080}
.c-blue{fill:#000080}.c-cyan{fill:#008080}.c-purple{fill:#800080}.c-green{fill:#008000}
.sep{stroke:#808080}.d-prod{fill:#008000}.d-proto{fill:#808000}
.hi{fill:#ffffff}.sh{fill:#808080}.dk{fill:#000000}.tbt{fill:#ffffff}
.tb1{stop-color:#000080}.tb2{stop-color:#1084d0}
.h0{fill:#ffffff}.h1{fill:#a6caf0}.h2{fill:#5f9bd6}.h3{fill:#1f5fbf}.h4{fill:#000080}
</style>"""

# Win11 theme: flat Mica windows, rounded corners, caption buttons, system accent.
WIN11_STYLE = """<style>
.f{font-family:"Segoe UI Variable Text","Segoe UI",-apple-system,BlinkMacSystemFont,"Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:"Cascadia Mono",Consolas,ui-monospace,SFMono-Regular,monospace}
.frame{fill:#f3f3f3;stroke:#d9d9d9}.bar{fill:#f3f3f3}
.tile{fill:#ffffff;stroke:#e5e5e5}.chip{fill:#ffffff;stroke:#e0e0e0}.pill{fill:#ffffff;stroke:#d0d0d0}
.track{fill:#d6d6d6}.trk{stroke:#d6d6d6}
.t1{fill:#1b1b1b}.t2{fill:#5f5f5f}.ac{fill:@AL@}
.c-blue{fill:#005fb8}.c-cyan{fill:#0f7b8a}.c-purple{fill:#8a3fd1}.c-green{fill:#0f7b0f}
.sep{stroke:#e5e5e5}.d-prod{fill:#0f7b0f}.d-proto{fill:#9d5d00}
.k1,.k2,.k3{fill:#5f5f5f}
.h0{fill:#e5e5e5}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#202020;stroke:#3a3a3a}.bar{fill:#202020}
.tile{fill:#2b2b2b;stroke:#3a3a3a}.chip{fill:#2d2d2d;stroke:#3d3d3d}.pill{fill:#2d2d2d;stroke:#4a4a4a}
.track{fill:#3d3d3d}.trk{stroke:#3d3d3d}
.t1{fill:#ffffff}.t2{fill:#a8a8a8}.ac{fill:@AD@}
.c-blue{fill:#4cc2ff}.c-cyan{fill:#6fd3e0}.c-purple{fill:#c7a1ff}.c-green{fill:#6ccb5f}
.sep{stroke:#333333}.d-prod{fill:#6ccb5f}.d-proto{fill:#fce100}
.k1,.k2,.k3{fill:#a8a8a8}
.h0{fill:#333333}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# macOS theme: light windows with traffic lights, unified title bar, system blue.
MACOS_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Helvetica Neue",Helvetica,Arial,sans-serif}
.m{font-family:"SF Mono",ui-monospace,Menlo,Monaco,Consolas,monospace}
.frame{fill:#ffffff;stroke:#d1d1d6}.bar{fill:#ececec}
.tile{fill:#f5f5f7;stroke:#e5e5ea}.chip{fill:#f2f2f7;stroke:#e5e5ea}.pill{fill:none;stroke:@AL@}
.track{fill:#e5e5ea}.trk{stroke:#e5e5ea}
.t1{fill:#1d1d1f}.t2{fill:#6e6e73}.ac{fill:@AL@}
.c-blue{fill:#007aff}.c-cyan{fill:#0071a4}.c-purple{fill:#af52de}.c-green{fill:#248a3d}
.sep{stroke:#e5e5ea}.d-prod{fill:#248a3d}.d-proto{fill:#c93400}
.k1{fill:#ff5f57}.k2{fill:#febc2e}.k3{fill:#28c840}
.h0{fill:#ebebf0}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#1e1e1e;stroke:#3a3a3c}.bar{fill:#2c2c2e}
.tile{fill:#2c2c2e;stroke:#3a3a3c}.chip{fill:#2c2c2e;stroke:#3a3a3c}.pill{stroke:@AD@}
.track{fill:#3a3a3c}.trk{stroke:#3a3a3c}
.t1{fill:#f5f5f7}.t2{fill:#98989d}.ac{fill:@AD@}
.c-blue{fill:#0a84ff}.c-cyan{fill:#64d2ff}.c-purple{fill:#bf5af2}.c-green{fill:#30d158}
.sep{stroke:#3a3a3c}.d-prod{fill:#30d158}.d-proto{fill:#ff9f0a}
.h0{fill:#2c2c2e}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# IDE theme: a full IDE with a main toolbar, a tool window strip and its own syntax colors.
IDE_STYLE = """<style>
.f{font-family:Inter,"Segoe UI",-apple-system,BlinkMacSystemFont,"Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:"JetBrains Mono","Fira Code",ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace}
.frame{fill:#ffffff;stroke:#dfe1e5}.bar{fill:#f7f8fa}.strip{fill:#f7f8fa}.icon{fill:none;stroke:#818594}
.tile{fill:#f7f8fa;stroke:#ebecf0}.chip{fill:#f2f3f5;stroke:#e1e3e8}.pill{fill:none;stroke:@AL@}
.track{fill:#ebecf0}.trk{stroke:#ebecf0}
.t1{fill:#1e1f22}.t2{fill:#6c707e}.ac{fill:@AL@}.mt{fill:#ffffff}
.kw{fill:#0033b3}.fn{fill:#00627a}.cm{fill:#8c8c8c;font-style:italic}.str{fill:#067d17}.ty{fill:#871094}.ln{fill:#aeb3c2}
.c-blue{fill:#0033b3}.c-cyan{fill:#00627a}.c-purple{fill:#871094}.c-green{fill:#067d17}
.sep{stroke:#ebecf0}.d-prod{fill:#208a3c}.d-proto{fill:#c27d04}
.k1{fill:#e55765}.k2{fill:#e2a53a}.k3{fill:#5fb865}
.h0{fill:#ebecf0}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#1e1f22;stroke:#393b40}.bar{fill:#2b2d30}.strip{fill:#2b2d30}.icon{stroke:#868a91}
.tile{fill:#2b2d30;stroke:#393b40}.chip{fill:#2b2d30;stroke:#43454a}.pill{stroke:@AD@}
.track{fill:#393b40}.trk{stroke:#393b40}
.t1{fill:#bcbec4}.t2{fill:#7a7e85}.ac{fill:@AD@}.mt{fill:#1e1f22}
.kw{fill:#cf8e6d}.fn{fill:#56a8f5}.cm{fill:#7a7e85}.str{fill:#6aab73}.ty{fill:#c77dbb}.ln{fill:#4b5059}
.c-blue{fill:#56a8f5}.c-cyan{fill:#2aacb8}.c-purple{fill:#c77dbb}.c-green{fill:#6aab73}
.sep{stroke:#393b40}.d-prod{fill:#5fb865}.d-proto{fill:#e2a53a}
.h0{fill:#2b2d30}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Vim theme: a modal editor, status line with the mode, relative line numbers, markdown buffer.
VIM_STYLE = """<style>
.f{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.m{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.frame{fill:#fafaf7;stroke:#d5d5cc}.bar{fill:#e9e9e2}
.tile{fill:#f2f2ec;stroke:#dcdcd2}.chip{fill:#f0f0e9;stroke:#d5d5cc}.pill{fill:none;stroke:@AL@}
.track{fill:#e4e4dc}.trk{stroke:#e4e4dc}
.t1{fill:#2b2b28}.t2{fill:#73736b}.ac{fill:@AL@}.mt{fill:#fafaf7}.ln{fill:#acaca2}
.c-blue{fill:#2f6fa8}.c-cyan{fill:#2c7f6e}.c-purple{fill:#8a4fae}.c-green{fill:#8a6a12}
.sep{stroke:#dcdcd2}.d-prod{fill:#4e8a1e}.d-proto{fill:#a86f00}
.k1{fill:#c8493f}.k2{fill:#c99a2e}.k3{fill:#5d9a3a}
.h0{fill:#e4e4dc}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.35}.h2{fill-opacity:.6}.h3{fill-opacity:.82}
@media (prefers-color-scheme:dark){
.frame{fill:#17171b;stroke:#2d2d34}.bar{fill:#25252c}
.tile{fill:#1d1d22;stroke:#2d2d34}.chip{fill:#202026;stroke:#33333b}.pill{stroke:@AD@}
.track{fill:#2a2a31}.trk{stroke:#2a2a31}
.t1{fill:#d8d8d0}.t2{fill:#8a8a82}.ac{fill:@AD@}.mt{fill:#17171b}.ln{fill:#4c4c55}
.c-blue{fill:#7fb4e6}.c-cyan{fill:#6fd0bb}.c-purple{fill:#c99ce6}.c-green{fill:#e3c16f}
.sep{stroke:#2d2d34}.d-prod{fill:#a3d977}.d-proto{fill:#e3b25a}
.h0{fill:#2a2a31}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Notebook theme: cells with execution counts, code input and output underneath.
NOTEBOOK_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:"Source Code Pro",ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}
.frame{fill:#ffffff;stroke:#e0e0e0}.bar{fill:#f5f5f5}.cell{fill:#f5f5f5;stroke:#e0e0e0}.sel{fill:#1976d2}
.tile{fill:#ffffff;stroke:#e0e0e0}.chip{fill:#f5f5f5;stroke:#e0e0e0}.pill{fill:none;stroke:@AL@}
.track{fill:#eeeeee}.trk{stroke:#eeeeee}
.t1{fill:#212121}.t2{fill:#616161}.ac{fill:@AL@}.op{fill:#d84315}
.kw{fill:#008000}.fn{fill:#0055aa}.str{fill:#ba2121}.cm{fill:#408080}
.c-blue{fill:#1976d2}.c-cyan{fill:#00838f}.c-purple{fill:#7b1fa2}.c-green{fill:#388e3c}
.sep{stroke:#e0e0e0}.d-prod{fill:#388e3c}.d-proto{fill:#f57c00}
.k1{fill:#e53935}.k2{fill:#fbc02d}.k3{fill:#43a047}
.h0{fill:#eeeeee}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#111111;stroke:#424242}.bar{fill:#212121}.cell{fill:#212121;stroke:#424242}.sel{fill:#42a5f5}
.tile{fill:#1a1a1a;stroke:#424242}.chip{fill:#212121;stroke:#424242}.pill{stroke:@AD@}
.track{fill:#303030}.trk{stroke:#303030}
.t1{fill:#e0e0e0}.t2{fill:#9e9e9e}.ac{fill:@AD@}.op{fill:#ff8a65}
.kw{fill:#81c784}.fn{fill:#64b5f6}.str{fill:#ef9a9a}.cm{fill:#80cbc4}
.c-blue{fill:#64b5f6}.c-cyan{fill:#4dd0e1}.c-purple{fill:#ce93d8}.c-green{fill:#81c784}
.sep{stroke:#424242}.d-prod{fill:#81c784}.d-proto{fill:#ffb74d}
.h0{fill:#303030}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Handheld theme: a 90s handheld console screen. Four greens, the same on light and dark pages.
HANDHELD_STYLE = """<style>
.f,.m{font-family:"Press Start 2P",ui-monospace,"Lucida Console","Courier New",Consolas,monospace}
rect{shape-rendering:crispEdges}
.frame{fill:#9bbc0f;stroke:#0f380f}.bar{fill:#0f380f}
.tile{fill:none;stroke:#0f380f}.chip{fill:#8bac0f;stroke:#306230}.pill{fill:none;stroke:#0f380f}
.track{fill:#8bac0f}.trk{stroke:#8bac0f}
.t1{fill:#0f380f}.t2{fill:#306230}.ac{fill:#0f380f}.mt{fill:#9bbc0f}
.c-blue,.c-purple{fill:#0f380f}.c-cyan,.c-green{fill:#306230}
.sep{stroke:#306230}.d-prod{fill:#0f380f}.d-proto{fill:#8bac0f;stroke:#0f380f}
.k1,.k2,.k3{fill:#0f380f}
.h0{fill:#8bac0f;fill-opacity:.55}.h1{fill:#8bac0f}.h2{fill:#306230;fill-opacity:.65}.h3{fill:#306230}.h4{fill:#0f380f}
</style>"""

# CRT theme: a phosphor screen with scan lines and glow. Dark on light and dark pages alike.
CRT_STYLE = """<style>
.f,.m{font-family:"VT323","IBM Plex Mono",ui-monospace,"Lucida Console","Courier New",Consolas,monospace}
.frame{fill:#0b0a07;stroke:#2b2618}.bar{fill:#0b0a07}
.tile{fill:@P@;fill-opacity:.05;stroke:@P@;stroke-opacity:.35}.chip{fill:@P@;fill-opacity:.06;stroke:@P@;stroke-opacity:.45}
.pill{fill:none;stroke:@P@}
.track{fill:@P@;fill-opacity:.15}.trk{stroke:@P@;stroke-opacity:.15}
.t1{fill:@P@}.t2{fill:@P@;fill-opacity:.62}.ac{fill:@P@}.mt{fill:#0b0a07}
.c-blue,.c-cyan,.c-purple,.c-green{fill:@P@}
.sep{stroke:@P@;stroke-opacity:.3}.d-prod{fill:@P@}.d-proto{fill:@P@;fill-opacity:.45}
.k1,.k2,.k3{fill:@P@}
.h0{fill:@P@;fill-opacity:.08}.h1,.h2,.h3,.h4{fill:@P@}.h1{fill-opacity:.3}.h2{fill-opacity:.52}.h3{fill-opacity:.76}
</style>"""

# Browser theme: a browser window with an address bar; headings highlighted like the element inspector.
BROWSER_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}
.frame{fill:#ffffff;stroke:#dadce0}.bar{fill:#f1f3f4}.field{fill:#ffffff;stroke:#dadce0}
.tile{fill:#f8f9fa;stroke:#e8eaed}.chip{fill:#f1f3f4;stroke:#dadce0}.pill{fill:none;stroke:@AL@}
.track{fill:#e8eaed}.trk{stroke:#e8eaed}
.t1{fill:#202124}.t2{fill:#5f6368}.ac{fill:@AL@}
.insp{fill:@AL@;fill-opacity:.08;stroke:@AL@}.tip{fill:#3c4043}.tipt{fill:#ffffff}.lk{fill:none;stroke:#5f6368}
.c-blue{fill:#1a73e8}.c-cyan{fill:#12858a}.c-purple{fill:#9334e6}.c-green{fill:#188038}
.sep{stroke:#e8eaed}.d-prod{fill:#188038}.d-proto{fill:#e37400}
.k1{fill:#ea4335}.k2{fill:#fbbc04}.k3{fill:#34a853}
.h0{fill:#ebedf0}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#202124;stroke:#3c4043}.bar{fill:#35363a}.field{fill:#202124;stroke:#5f6368}
.tile{fill:#292a2d;stroke:#3c4043}.chip{fill:#303134;stroke:#5f6368}.pill{stroke:@AD@}
.track{fill:#3c4043}.trk{stroke:#3c4043}
.t1{fill:#e8eaed}.t2{fill:#9aa0a6}.ac{fill:@AD@}
.insp{fill:@AD@;stroke:@AD@}.tip{fill:#e8eaed}.tipt{fill:#202124}.lk{stroke:#9aa0a6}
.c-blue{fill:#8ab4f8}.c-cyan{fill:#78d9ec}.c-purple{fill:#c58af9}.c-green{fill:#81c995}
.sep{stroke:#3c4043}.d-prod{fill:#81c995}.d-proto{fill:#fcad70}
.h0{fill:#303134}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# SQL theme: a database console. Headings are queries, cards are their results.
SQL_STYLE = """<style>
.f,.m{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.frame{fill:#fbfcfd;stroke:#d0d7de}.bar{fill:#eef1f4}
.tile{fill:#f6f8fa;stroke:#d0d7de}.chip{fill:#f6f8fa;stroke:#d0d7de}.pill{fill:none;stroke:@AL@}
.track{fill:#e5e8eb}.trk{stroke:#e5e8eb}.db{fill:none;stroke:@AL@}
.t1{fill:#1f2328}.t2{fill:#656d76}.ac{fill:@AL@}.kw{fill:#0550ae}.cm{fill:#6e7781}
.c-blue{fill:#0550ae}.c-cyan{fill:#1b7c83}.c-purple{fill:#8250df}.c-green{fill:#9a6700}
.sep{stroke:#d0d7de}.d-prod{fill:#1a7f37}.d-proto{fill:#9a6700}
.k1{fill:#cf222e}.k2{fill:#bf8700}.k3{fill:#1a7f37}
.h0{fill:#e5e8eb}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#0f1419;stroke:#2b3440}.bar{fill:#161d25}
.tile{fill:#131a21;stroke:#2b3440}.chip{fill:#18202a;stroke:#2b3440}.pill{stroke:@AD@}
.track{fill:#1f2731}.trk{stroke:#1f2731}.db{stroke:@AD@}
.t1{fill:#d0d7de}.t2{fill:#8b949e}.ac{fill:@AD@}.kw{fill:#79c0ff}.cm{fill:#6e7681}
.c-blue{fill:#79c0ff}.c-cyan{fill:#56d4dd}.c-purple{fill:#d2a8ff}.c-green{fill:#e3b341}
.sep{stroke:#2b3440}.d-prod{fill:#56d364}.d-proto{fill:#e3b341}
.h0{fill:#1f2731}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Git theme: commit graph lanes in the gutter, headings as commits with hash and refs.
GIT_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.frame{fill:#fdfcfb;stroke:#d8d4cf}.bar{fill:#f2efeb}
.tile{fill:#f6f4f1;stroke:#e0dcd6}.chip{fill:#f3f0ec;stroke:#dcd7d0}.pill{fill:none;stroke:@AL@}
.track{fill:#e8e4de}.trk{stroke:#e8e4de}
.t1{fill:#24292f}.t2{fill:#6a6f78}.ac{fill:@AL@}
.hash{fill:#9a6700}.ref{fill:#b08800}.head{fill:#0b7fa8}.br{fill:#1a7f37}
.l1{fill:none;stroke:@AL@}.l2{fill:none;stroke:#8250df}.dot{fill:#fdfcfb}
.c-blue{fill:#0b7fa8}.c-cyan{fill:#1a7f37}.c-purple{fill:#8250df}.c-green{fill:#9a6700}
.sep{stroke:#e0dcd6}.d-prod{fill:#1a7f37}.d-proto{fill:#9a6700}
.k1{fill:#cf222e}.k2{fill:#bf8700}.k3{fill:#1a7f37}
.h0{fill:#e8e4de}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#0f1115;stroke:#2a2e36}.bar{fill:#171a20}
.tile{fill:#14171c;stroke:#262a31}.chip{fill:#181b21;stroke:#2a2e36}.pill{stroke:@AD@}
.track{fill:#1f232a}.trk{stroke:#1f232a}
.t1{fill:#d6dae0}.t2{fill:#868c96}.ac{fill:@AD@}
.hash{fill:#e3b341}.ref{fill:#d29922}.head{fill:#56d4dd}.br{fill:#56d364}
.l1{stroke:@AD@}.l2{stroke:#d2a8ff}.dot{fill:#0f1115}
.c-blue{fill:#56d4dd}.c-cyan{fill:#56d364}.c-purple{fill:#d2a8ff}.c-green{fill:#e3b341}
.sep{stroke:#262a31}.d-prod{fill:#56d364}.d-proto{fill:#e3b341}
.h0{fill:#1f232a}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# "heatmap_palette": "colorblind". Levels 1 to 4 on light and on dark backgrounds. They differ in
# lightness, not only in hue (measurements in openspec/changes/archive/2026-12-24-add-accessibility-checks/design.md).
HEATMAP_COLORBLIND = (("#2b8fe7", "#016cc1", "#004a97", "#002472"),
                      ("#225fa6", "#3b85cb", "#4db1f0", "#8ee4ff"))

THEMES = ("terminal", "editor", "classic", "win11", "macos", "ide", "vim", "notebook", "handheld", "crt",
          "browser", "sql", "git")
STYLES = {"terminal": TERMINAL_STYLE, "editor": EDITOR_STYLE, "classic": CLASSIC_STYLE,
          "win11": WIN11_STYLE, "macos": MACOS_STYLE, "ide": IDE_STYLE, "vim": VIM_STYLE,
          "notebook": NOTEBOOK_STYLE, "handheld": HANDHELD_STYLE, "crt": CRT_STYLE, "browser": BROWSER_STYLE,
          "sql": SQL_STYLE, "git": GIT_STYLE}


# ───────────────────────── profilestudio/hints.py ─────────────────────────
# The "did you mean" of the error messages about profile.json.

def suggestion(value, options):
    """" Did you mean 'x'?" with the option closest to value, or "" when none is close."""
    if not isinstance(value, str):
        return ""
    by_lower = {o.lower(): o for o in options if isinstance(o, str) and o}
    text = value.lower()
    found = difflib.get_close_matches(text, by_lower, n=1, cutoff=0.75)  # a typo
    if not found:  # "production" means "prod", although "proto" shares more letters with it
        found = [o for o in by_lower if len(o) > 3 and text.startswith(o)]
        found = found or difflib.get_close_matches(text, by_lower, n=1, cutoff=0.5)
    return f" Did you mean {by_lower[found[0]]!r}?" if found else ""


# ───────────────────────── profilestudio/styles.py ─────────────────────────
# The CSS of a run: theme, accent, custom colors and contrast warnings.

LIGHT_BLOCK = re.compile(r"@media \(prefers-color-scheme:light\)\{(.*?\})\}", re.S)
DARK_BLOCK = re.compile(r"@media \(prefers-color-scheme:dark\)\{(.*?\})\}", re.S)


def style(card_css=""):
    """card_css: rules of one card, written like the theme's: light first, then a dark block."""
    light, dark = ACCENTS.get(ctx.accent, ACCENTS["cyan"])
    css = STYLES[ctx.theme]
    extra = card_css + heatmap_css() + override_css()  # "theme_overrides" comes last, so it wins
    if extra:
        css = css.replace("</style>", extra + "</style>")
    css = css.replace("@AL@", light).replace("@AD@", dark).replace("@P@", phosphor())
    if ctx.scheme == "dark":  # the dark rules apply always: they come after the light ones
        css = DARK_BLOCK.sub(r"\1", css)
    elif ctx.scheme == "light":
        css = DARK_BLOCK.sub("", css)
    return css


def heatmap_css():
    """CSS of "heatmap_palette": the four levels of the activity map, in place of the theme's and accent."""
    if ctx.heatmap != "colorblind":
        return ""
    light, dark = ("".join(f".h{level}{{fill:{color};fill-opacity:1}}" for level, color in enumerate(ramp, 1))
                   for ramp in HEATMAP_COLORBLIND)
    if ctx.theme == "crt":  # one palette, on a dark screen
        return dark
    if ctx.theme in ("classic", "handheld"):  # one palette, on a light or middle background
        return light
    return f"{light}@media (prefers-color-scheme:dark){{{dark}}}"


# ── custom colors: accent (level 1) and theme_overrides (level 2) ──
# Friendly names for the colors every theme shares. Each maps to (CSS class, property).
ROLES = {
    "background": [(".frame", "fill")],
    "border": [(".frame", "stroke")],
    "titlebar": [(".bar", "fill")],
    "panel": [(".tile", "fill"), (".chip", "fill")],
    "panel_border": [(".tile", "stroke"), (".chip", "stroke")],
    "text": [(".t1", "fill")],
    "muted": [(".t2", "fill")],
    "lines": [(".sep", "stroke"), (".trk", "stroke")],
    "track": [(".track", "fill")],
    "heatmap_empty": [(".h0", "fill")],
    "data1": [(".c-blue", "fill")],  # the four colors of numbers and counters, in order
    "data2": [(".c-cyan", "fill")],
    "data3": [(".c-purple", "fill")],
    "data4": [(".c-green", "fill")],
    "status_live": [(".d-prod", "fill")],  # dot of a project in production
    "status_wip": [(".d-proto", "fill")],  # dot of a prototype
}
COLOR = re.compile(r"#(?:[0-9a-fA-F]{3}){1,2}|[a-zA-Z]+|(?:rgb|hsl)a?\([0-9.,%\s]+\)")


def css_errors(value, where):
    """Colors and CSS must not close the <style> element or the SVG."""
    if not isinstance(value, str) or "<" in value or ">" in value:
        yield where, f"{where}: {value!r} is not allowed (no '<' or '>')."


def color_errors(value, where):
    if not isinstance(value, str) or not COLOR.fullmatch(value.strip()):
        yield where, f"{where}: {value!r} is not a color; use #rrggbb, #rgb, rgb(...) or a CSS color name."


def is_own_accent(value):
    """A color or {"light", "dark"}, not a key of ACCENTS."""
    return isinstance(value, dict) or (isinstance(value, str) and value.startswith(("#", "rgb", "hsl")))


def accent_errors(value):
    """What is wrong with "accent": a key of ACCENTS, a color or {"light": "#...", "dark": "#..."}."""
    if not value:
        return
    if is_own_accent(value):
        if isinstance(value, str):
            yield from color_errors(value, "accent")
        elif value.get("light") and value.get("dark"):
            yield from color_errors(value["light"], "accent.light")
            yield from color_errors(value["dark"], "accent.dark")
        else:
            yield "accent", 'accent: use a name, a color like "#ff6600", or {"light": "#...", "dark": "#..."}.'
    elif not isinstance(value, str) or value not in ACCENTS:
        yield "accent", (f"Unknown accent {value!r}; use one of: {', '.join(ACCENTS)}, a color like \"#ff6600\", "
                         f'or {{"light": "#...", "dark": "#..."}}.{suggestion(value, ACCENTS)}')


def custom_accent(value):
    """'#ff6600' or {"light": "#...", "dark": "#..."} -> (light, dark)."""
    if isinstance(value, str):
        return value.strip(), value.strip()
    return value["light"].strip(), value["dark"].strip()


OVERRIDE_KEYS = ("light", "dark", "color_scheme", "languages", "css")
SCHEMES = ("auto", "dark", "light")
CSS_MODES = ("both", "light", "dark")


def own_keys(o):
    """o without the notes, the keys that start with "_"."""
    return {k: v for k, v in o.items() if not k.startswith("_")}


def override_errors(o):
    """What is wrong with "theme_overrides", as (path, message) pairs."""
    if not o:
        return
    if not isinstance(o, dict):
        yield "theme_overrides", "theme_overrides must be an object."
        return
    o = own_keys(o)
    for key in sorted(set(o) - set(OVERRIDE_KEYS)):
        yield f"theme_overrides.{key}", (f"theme_overrides: unknown keys {[key]}; use {sorted(OVERRIDE_KEYS)}."
                                         f"{suggestion(key, OVERRIDE_KEYS)}")
    scheme = o.get("color_scheme", "auto")
    if scheme not in SCHEMES:
        yield "theme_overrides.color_scheme", ('theme_overrides.color_scheme: use "auto", "dark" or "light".'
                                               f"{suggestion(scheme, SCHEMES)}")
    for section in ("light", "dark", "languages"):
        where = f"theme_overrides.{section}"
        entries = o.get(section, {})
        if not isinstance(entries, dict):
            yield where, f"{where}: use an object, not {entries!r}."
            continue
        for key, value in own_keys(entries).items():
            if section != "languages" and key not in ROLES:
                yield f"{where}.{key}", f"{where}: unknown {[key]}; use {sorted(ROLES)}.{suggestion(key, ROLES)}"
            else:
                yield from color_errors(value, f"{where}.{key}")
    css = o.get("css", {})
    if isinstance(css, str):
        for _, message in css_errors(css, "theme_overrides.css.both"):
            yield "theme_overrides.css", message  # there is no "both" key to point at
    elif not isinstance(css, dict) or set(own_keys(css)) - set(CSS_MODES):
        yield "theme_overrides.css", 'theme_overrides.css: a string, or {"both": "...", "light": "...", "dark": "..."}.'
    else:
        for key, value in own_keys(css).items():
            yield from css_errors(value, f"theme_overrides.css.{key}")


def load_overrides(o):
    """"theme_overrides", already checked by override_errors(), in the shape override_css() reads."""
    if not o:
        return {}
    out = {"color_scheme": o.get("color_scheme", "auto")}
    for section in ("light", "dark", "languages"):
        out[section] = {k: v.strip() for k, v in own_keys(o.get(section, {})).items()}
    css = o.get("css", {})
    out["css"] = {"both": css} if isinstance(css, str) else own_keys(css)
    return out


def override_css():
    """CSS added after the theme's own, so it wins. Light rules apply only in light mode."""
    o = ctx.overrides
    if not o:
        return ""

    def rules(roles):
        by_class = {}
        for role, value in roles.items():
            for cls, prop in ROLES[role]:
                by_class.setdefault(cls, []).append(f"{prop}:{value}")
        return "".join(f"{cls}{{{';'.join(props)}}}" for cls, props in by_class.items())

    light = rules(o.get("light", {})) + o["css"].get("light", "")
    dark = rules(o.get("dark", {})) + o["css"].get("dark", "")
    out = o["css"].get("both", "")
    if light and ctx.scheme == "auto":
        out += f"@media (prefers-color-scheme:light){{{light}}}"
    elif light and ctx.scheme == "light":
        out += light
    if dark:  # written as a dark block, so color_scheme treats it like the theme's own
        out += f"@media (prefers-color-scheme:dark){{{dark}}}"
    return out


def rgb(color):
    """(r, g, b) from 0 to 255 of a #hex, rgb() or hsl() color, or None. Transparency is ignored."""
    text = color.strip().lower()
    if text.startswith("#"):
        h = text[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if re.fullmatch(r"[0-9a-f]{6}", h) else None
    found = re.fullmatch(r"(rgb|hsl)a?\(([0-9.,%\s]+)\)", text)
    parts = re.findall(r"(\d+\.?\d*|\.\d+)(%?)", found.group(2)) if found else []
    if len(parts) < 3:
        return None
    numbers = [float(n) for n, _ in parts[:3]]
    if found.group(1) == "hsl":
        hue, saturation, light = numbers
        channels = colorsys.hls_to_rgb(hue % 360 / 360, min(light, 100) / 100, min(saturation, 100) / 100)
        return tuple(c * 255 for c in channels)
    return tuple(min(n * 2.55 if percent else n, 255) for n, (_, percent) in zip(numbers, parts))


def hex_color(channels):
    return "#" + "".join(f"{round(c):02x}" for c in channels)


def luminance(color):
    channels = rgb(color)
    if channels is None:
        return None

    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = map(ch, channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    if la is None or lb is None:
        return None
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def css_fill(css, cls, prop="fill"):
    """The fill that css gives to a class, or None. prop: another property that holds a color."""
    found = re.findall(r"(?:^|[}\s,])" + re.escape(cls) + r"(?=[{,])[^{]*\{[^}]*?(?<![-\w])" + prop + ":([^;}]+)", css)
    return found[-1].strip() if found else None


def palettes():
    """The CSS of each palette the run draws: (light or the only one, dark or "")."""
    css = LIGHT_BLOCK.sub(r"\1", style())
    return DARK_BLOCK.sub("", css), "".join(DARK_BLOCK.findall(css))


def viewed_css(card_css):
    """{"light" and "dark", or "": every rule that applies in that palette, in order, so the last one wins}."""
    css = style(card_css)
    light = DARK_BLOCK.sub("", LIGHT_BLOCK.sub(r"\1", css))
    if not DARK_BLOCK.search(css):
        return {"": light}
    return {"light": light, "dark": LIGHT_BLOCK.sub("", DARK_BLOCK.sub(r"\1", css))}


def fills(cls):
    """{"light" and "dark", or "" when there is one palette: the fill of cls in it}."""
    light, dark = palettes()
    if not dark:
        return {"": css_fill(light, cls)}
    return {"light": css_fill(light, cls), "dark": css_fill(dark, cls) or css_fill(light, cls)}


def palette_report():
    """Contrast of text and accent against the card background, per mode. Warnings only."""
    light_part, dark_part = palettes()
    warnings = []
    for mode, top, base in (("light", light_part, light_part), ("dark", dark_part, light_part)):
        if ctx.scheme != "auto" and mode != ctx.scheme:
            continue
        get = lambda cls: css_fill(top, cls) or css_fill(base, cls)
        bg = get(".frame")
        for cls, name, need in ((".t1", "text", 4.5), (".t2", "muted text", 3.0), (".ac", "accent", 3.0)):
            fg = get(cls)
            ratio = contrast(fg, bg) if fg and bg else None
            if ratio is not None and ratio < need:
                warnings.append(f"{mode}: {name} {fg} on background {bg} is {ratio:.1f}:1 (aim for {need}:1)")
    return warnings


def phosphor():
    return CRT_PHOSPHOR.get(ctx.accent) or ACCENTS.get(ctx.accent, ACCENTS["amber"])[1]


def term():
    return ctx.theme == "terminal"


def codey():
    """Themes that write data as code: stack items as "strings", titles as functions."""
    return ctx.theme in ("editor", "ide")


def mono():
    """Themes whose titles, numbers and labels use the monospace font."""
    return ctx.theme in ("terminal", "editor", "ide", "vim", "handheld", "crt", "sql", "git")


def retro():
    """Fixed-palette themes drawn with square pixels and block progress bars."""
    return ctx.theme in ("handheld", "crt")


# ───────────────────────── profilestudio/langs.py ─────────────────────────
# Colors, names and shares of programming languages.

LANG_COLORS = {
    "Python": "#3572A5", "TypeScript": "#1fa7c9", "JavaScript": "#d4a72c", "C++": "#f34b7d",
    "HTML": "#e34c26", "CSS": "#7b5ea7", "PLpgSQL": "#336790", "GDScript": "#355570",
    "Rust": "#dea584", "Go": "#00ADD8", "C": "#8a8f98", "Shell": "#89e051", "QML": "#44a51c",
    "Java": "#b07219", "Kotlin": "#A97BFF", "Swift": "#F05138", "Dart": "#00B4AB", "PHP": "#4F5D95",
}
LANG_LABELS = {"PLpgSQL": "PL/pgSQL"}


def lang_segments(langs, ignore):
    """[(name, share)] sorted, without the ignored languages."""
    ignore = set(ignore)
    langs = {k: v for k, v in langs.items() if k not in ignore}
    total = sum(langs.values()) or 1
    return [(k, v / total) for k, v in sorted(langs.items(), key=lambda kv: -kv[1])]


def lang_color(name):
    if name in ctx.overrides.get("languages", {}):
        return ctx.overrides["languages"][name]
    if ctx.theme == "handheld":
        return (HANDHELD[0], HANDHELD[1], "#5f7f12")[ctx.lang_rank.get(name, len(name)) % 3]
    if ctx.theme == "crt":
        return phosphor()
    return LANG_COLORS.get(name, "#8b949e")


# ───────────────────────── profilestudio/level.py ─────────────────────────
# Overall level of a profile, from 1 to 10, computed from public activity only.

# signal: (weight, amount that earns the whole weight). The weights add up to 100.
LEVEL_SIGNALS = {
    "merged_prs": (30, 1000),
    "reviews": (20, 1000),
    "issues": (10, 500),
    "answers": (10, 100),
    "stars": (15, 5000),
    "repos": (15, 100),
}


def level_of(amounts):
    """amounts: {key of LEVEL_SIGNALS: number}. Logarithmic, so the first contributions count the most."""
    score = sum(weight * min(1, math.log1p(amounts[key]) / math.log1p(full))
                for key, (weight, full) in LEVEL_SIGNALS.items())
    return min(10, 1 + int(score / 10))


# ───────────────────────── profilestudio/github.py ─────────────────────────
# GitHub API: token, requests and the data the cards draw.

def get_token():
    for var in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(var):
            return os.environ[var]
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        sys.exit("No token: set GH_TOKEN or sign in with `gh auth login`.")


def request(url, data=None):
    headers = {"Authorization": f"Bearer {ctx.token}", "User-Agent": "profile-cards", "Accept": "application/vnd.github+json"}
    if data is not None:
        data = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode()), resp.headers
    except urllib.error.HTTPError as e:
        sys.exit(f"Error {e.code} on {url}: {e.read().decode()[:200]}")


def rest(path):
    return request("https://api.github.com" + path)


def rest_all(path):
    """GET every page of a list endpoint."""
    items, page = [], 1
    while True:
        sep = "&" if "?" in path else "?"
        body, _ = rest(f"{path}{sep}per_page=100&page={page}")
        items += body
        if len(body) < 100:
            return items
        page += 1


def graphql(query, variables, partial=False):
    """The data of a query. partial: GitHub may answer data next to errors (a missing node); then the data is
    returned and the errors are noted, instead of stopping the run."""
    body, _ = request("https://api.github.com/graphql", {"query": query, "variables": variables})
    if "errors" in body:
        if not (partial and body.get("data")):
            sys.exit(f"GraphQL error: {body['errors']}")
        print(f"  note: GraphQL answered with errors for some items: {str(body['errors'])[:200]}")
    return body["data"]


def optional_request(call, *args):
    """What call returns, or None and a note when GitHub refuses or does not answer. For data a run can go without."""
    try:
        return call(*args)
    except (SystemExit, OSError) as error:  # graphql() and rest() stop the run with SystemExit
        print(f"  note: left out of the achievements: {str(error)[:200]}")
        return None


def project_key(p):
    """Where fetch_data() files a featured item: its repository, or "gist:" and the id of its gist."""
    return f"gist:{p['gist']}" if "gist" in p else p["repo"]


def gist_info(gist_id):
    """A public gist's owner, dates, files and languages, from REST. Stars come from featured_gists()."""
    try:
        meta, _ = rest(f"/gists/{gist_id}")
    except SystemExit as error:
        code = str(error.code)
        if code.startswith("Error 404"):
            sys.exit(f"projects: the gist {gist_id} does not exist, or the token cannot see it.")
        if re.match(r"Error 5\d\d", code):
            status = code.split()[1]
            sys.exit(f"projects: GitHub could not deliver the gist {gist_id} (error {status}); try again later.")
        raise
    if not meta["public"]:  # showing a secret gist would publish its link
        sys.exit(f"projects: the gist {gist_id} is secret. Only public gists can be featured.")
    files = [{"name": f["filename"], "language": f.get("language"), "size": f.get("size") or 0}
             for f in meta["files"].values()]
    owner = (meta.get("owner") or {}).get("login")
    return {"owner": owner, "updated_at": meta["updated_at"], "files": files, "languages": gist_languages(files)}


def gist_languages(files):
    """Bytes by language. A file without a language counts for the gist, not for the bar."""
    languages = {}
    for f in files:
        if f["language"]:
            languages[f["language"]] = languages.get(f["language"], 0) + f["size"]
    return languages


GIST_FIELDS = "isPublic updatedAt stargazerCount owner{login} files(limit:300){name size language{name}}"


def gist_from_graphql(gist_id, node):
    """The same data as gist_info(), from one node of the profile's GraphQL query."""
    if not node["isPublic"]:
        sys.exit(f"projects: the gist {gist_id} is secret. Only public gists can be featured.")
    files = [{"name": f["name"], "language": (f.get("language") or {}).get("name"), "size": f.get("size") or 0}
             for f in node["files"]]
    return {"owner": (node.get("owner") or {}).get("login"), "updated_at": node["updatedAt"], "files": files,
            "languages": gist_languages(files), "stars": node["stargazerCount"]}


def gists_of_profile(login, gist_ids):
    """{gist id: node} of the gists of the profile's own query: one request. A gist of another owner is None."""
    fields = " ".join(f"g{gid}: gist(name: {json.dumps(gid)}) {{ {GIST_FIELDS} }}" for gid in gist_ids)
    query = f"query GistsOfLogin($login: String!) {{ user(login: $login) {{ {fields} }} }}"
    try:
        found = graphql(query, {"login": login}, partial=True)
    except (SystemExit, OSError) as error:  # the whole query failed: every gist is asked over REST
        print(f"  note: the gists of {login} are asked one by one: {str(error)[:200]}")
        return {}
    user = (found or {}).get("user") or {}
    return {gid: user.get(f"g{gid}") for gid in gist_ids}


def gist_stars(owner, gist_ids):
    """{gist id: stargazerCount}: one GraphQL query for all the gists of one owner. None where GitHub does not say."""
    stars = {gid: None for gid in gist_ids}
    if owner is None:  # an anonymous gist has no owner to ask
        print("  note: stars of an anonymous gist left out")
        return stars
    fields = " ".join(f"g{gid}: gist(name: {json.dumps(gid)}) {{ stargazerCount }}" for gid in gist_ids)
    query = f"query GistStars($login: String!) {{ user(login: $login) {{ {fields} }} }}"
    try:
        found = graphql(query, {"login": owner})
    except (SystemExit, OSError) as error:  # graphql() stops the run with SystemExit
        print(f"  note: stars of the gists left out: {str(error)[:200]}")
        return stars
    user = (found or {}).get("user") or {}
    for gid in gist_ids:
        node = user.get(f"g{gid}")
        if node and isinstance(node.get("stargazerCount"), int):
            stars[gid] = node["stargazerCount"]
    return stars


def featured_gists(projects, login):
    """{project_key: data} of the gists among the featured items. The profile's own gists come from one GraphQL
    query; the others, and those GraphQL does not give, from REST, with their stars from GraphQL per owner."""
    ids = list(dict.fromkeys(p["gist"] for p in projects if "gist" in p))
    if not ids:  # no request at all
        return {}
    own = gists_of_profile(login, ids)
    found, asked = {}, []
    for gid in ids:
        node = own.get(gid)
        if node:
            found[gid] = gist_from_graphql(gid, node)
        else:
            asked.append(gid)
    infos = {gid: gist_info(gid) for gid in asked}
    for owner in {info["owner"] for info in infos.values()}:
        owned_ids = [gid for gid, info in infos.items() if info["owner"] == owner]
        stars = gist_stars(owner, owned_ids)
        for gid in owned_ids:
            infos[gid]["stars"] = stars[gid]
    found.update(infos)
    return {f"gist:{gid}": info for gid, info in found.items()}


def commit_count(repo):
    body, headers = rest(f"/repos/{repo}/commits?per_page=1")
    m = re.search(r'[?&]page=(\d+)>; rel="last"', headers.get("Link", ""))
    return int(m.group(1)) if m else len(body)


# ── data that only some profiles use: asked only when a tile or the level needs it ──
def profile_query(wanted, habits=False, achievements=False):
    """The query of the profile. Some tiles add fields to it, at no extra request.

    habits: also ask the user id, which the commit history is filtered by.
    achievements: also ask when the account was created.
    """
    fields = ""
    if "reviews" in wanted:
        fields += " totalPullRequestReviewContributions"
    if "issues" in wanted:
        fields += " totalIssueContributions"
    if "contributed_to" in wanted:
        for kind in REPOSITORY_KINDS:
            fields += f" {kind}(maxRepositories:100){{repository{{nameWithOwner isPrivate owner{{login}}}}}}"
    identity = ("id " if habits else "") + ("createdAt " if achievements else "")
    return f"""query($login:String!){{user(login:$login){{{identity}followers{{totalCount}}
            contributionsCollection{{totalPullRequestContributions contributionYears{fields}
              contributionCalendar{{totalContributions weeks{{contributionDays{{date contributionCount}}}}}}}}}}}}"""


REPOSITORY_KINDS = ("commitContributionsByRepository", "issueContributionsByRepository",
                    "pullRequestContributionsByRepository", "pullRequestReviewContributionsByRepository")


def other_repositories(contrib, login):
    """Public repositories of other owners that the user contributed to in the last year."""
    return len({c["repository"]["nameWithOwner"] for kind in REPOSITORY_KINDS for c in contrib[kind]
                if not c["repository"]["isPrivate"] and c["repository"]["owner"]["login"].lower() != login.lower()})


# name: (search type, qualifiers after the login). All of them are limited to public items.
PUBLIC_SEARCHES = {
    "merged": ("ISSUE", "author:{} is:pr is:public is:merged"),
    "unmerged": ("ISSUE", "author:{} is:pr is:public is:unmerged is:closed"),
    "reviews": ("ISSUE", "reviewed-by:{0} -author:{0} is:pr is:public"),
    "issues": ("ISSUE", "author:{} is:issue is:public"),
    "answers": ("DISCUSSION", "answered-by:{} is:public"),
}


def public_counts(login, names):
    """How many public items each search finds, all of them in one query."""
    names = [n for n in PUBLIC_SEARCHES if n in names]
    params = ",".join(f"${n}:String!" for n in names)
    fields = " ".join(f'{n}:search(query:${n},type:{PUBLIC_SEARCHES[n][0]}){{'
                      f'{"discussionCount" if PUBLIC_SEARCHES[n][0] == "DISCUSSION" else "issueCount"}}}' for n in names)
    found = graphql(f"query PublicActivity({params}){{{fields}}}",
                    {n: PUBLIC_SEARCHES[n][1].format(login) for n in names})
    return {n: found[n].get("issueCount", found[n].get("discussionCount")) for n in names}


YEARS_PER_QUERY = 5


COMMIT_REPOSITORIES = (" commitContributionsByRepository(maxRepositories:100)"
                       "{repository{nameWithOwner stargazerCount isPrivate owner{login}}}")


def fetch_year_calendars(login, years, until, commit_repos=None):
    """{year: contribution calendar} for each of the years up to the day until, several years per query.

    commit_repos: a list to fill with the repositories committed to in those years, asked in the same queries.
    """
    years, calendars = sorted(y for y in years if y <= until.year), {}
    for start in range(0, len(years), YEARS_PER_QUERY):
        group = years[start:start + YEARS_PER_QUERY]
        fields = " ".join(
            f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{min(f"{y}-12-31", until.isoformat())}T23:59:59Z")'
            "{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}"
            + (COMMIT_REPOSITORIES if commit_repos is not None else "") + "}"
            for y in group)
        user = graphql(f"query YearCalendars($login:String!){{user(login:$login){{{fields}}}}}", {"login": login})["user"]
        calendars.update({y: user[f"y{y}"]["contributionCalendar"] for y in group})
        if commit_repos is not None:
            for y in group:
                commit_repos += [c["repository"] for c in user[f"y{y}"]["commitContributionsByRepository"]]
    return calendars


SEARCH_LIMIT = 1000  # results GitHub returns for one search, 100 per page
EXTERNAL_PULLS = ("query ExternalPulls($q:String!,$after:String){search(query:$q,type:ISSUE,first:100,after:$after)"
                  "{issueCount pageInfo{hasNextPage endCursor} nodes{... on PullRequest"
                  "{repository{nameWithOwner stargazerCount isPrivate owner{login}}}}}}")


def merged_elsewhere(login):
    """The repository of every merged public pull request of the user outside their account, newest first."""
    query = f"author:{login} is:pr is:public is:merged -user:{login} sort:created-desc"
    repos, after = [], None
    while True:
        found = graphql(EXTERNAL_PULLS, {"q": query, "after": after})["search"]
        repos += [(node or {}).get("repository") for node in found["nodes"]]
        if not found["pageInfo"]["hasNextPage"]:
            break
        after = found["pageInfo"]["endCursor"]
    if found["issueCount"] > SEARCH_LIMIT:
        print(f"  note: {found['issueCount']} merged pull requests elsewhere; GitHub lists only the newest "
              f"{SEARCH_LIMIT}, so their counts are a minimum")
    return repos


def external_repositories(login, merged, committed):
    """Public repositories of other owners, by stars: [{"name", "stars", "prs"}].

    merged: one repository per merged pull request. committed: repositories with commits, repeats allowed.
    A repository that GitHub no longer returns is None.
    """
    found = {}
    for repos, pull in ((merged, 1), (committed, 0)):
        for repo in repos:
            owner = ((repo or {}).get("owner") or {}).get("login")
            if not owner or repo["isPrivate"] or owner.lower() == login.lower():
                continue
            entry = found.setdefault(repo["nameWithOwner"].lower(),
                                     {"name": repo["nameWithOwner"], "stars": repo["stargazerCount"], "prs": 0})
            entry["prs"] += pull
    return sorted(found.values(), key=lambda r: (-r["stars"], -r["prs"], r["name"].lower()))


# ── achievements ──
def full_years(created):
    """Years completed today since an ISO instant, in the user's time zone."""
    first = parse_time(created).astimezone(ctx.zone).date()
    return ctx.today.year - first.year - ((ctx.today.month, ctx.today.day) < (first.month, first.day))


def public_organizations(login):
    """How many organizations show the user as a member. One page: the top level needs far fewer."""
    return len(rest(f"/users/{login}/orgs?per_page=100")[0])


def achievement_counts(login, user, public, languages, committed, counts):
    """{key of ACHIEVEMENTS: number}, from public data. What GitHub did not give is missing, not zero.

    public: the user's public repositories. languages: names found in them. counts: public_counts() or {}.
    """
    found = {
        "stars": sum(r["stargazers_count"] for r in public),
        "followers": user["followers"]["totalCount"],
        "years": full_years(user["createdAt"]) if user.get("createdAt") else None,
        "languages": len(languages),
        "merged_prs": counts.get("merged"),
        "reviews": counts.get("reviews"),
        "contributed_to": len(external_repositories(login, (), committed)),
        "organizations": optional_request(public_organizations, login),
    }
    return {key: n for key, n in found.items() if n is not None}


# ── commit history, for the coding habits card: the only data that costs several queries when it is on ──
HABIT_DAYS = 365  # the period
HABIT_REPOSITORIES = 30  # the most recently pushed ones
HABIT_BATCH = 10  # repositories per query
HABIT_QUERIES = 6  # in all: 3 for the first page of every repository, the rest for older pages
HABIT_COMMITS = 100  # per page, the most GitHub gives


def habit_repositories(owned, since):
    """Names of the public repositories with commits to read: pushed since then, most recent first."""
    found = sorted((r for r in owned if not r.get("private") and (r.get("pushed_at") or "") >= since),
                   key=lambda r: r["full_name"].lower())
    return [r["full_name"] for r in sorted(found, key=lambda r: r["pushed_at"], reverse=True)][:HABIT_REPOSITORIES]


def history_query(pages):
    """One query for the default branch history of several repositories of $owner.

    pages: [(owner/name, cursor of the page, or None for the first)].
    """
    fields = " ".join(
        f"r{i}:repository(owner:$owner,name:{json.dumps(name.split('/', 1)[1])}){{defaultBranchRef{{target{{"
        f"... on Commit{{history(first:{HABIT_COMMITS},after:{json.dumps(after)},since:$since,author:{{id:$author}})"
        "{pageInfo{hasNextPage endCursor} nodes{oid authoredDate parents{totalCount}}}}}}}"
        for i, (name, after) in enumerate(pages))
    return f"query CodingHabits($owner:String!,$author:ID!,$since:GitTimestamp!){{{fields}}}"


def parse_time(iso):
    """An ISO 8601 instant of the API. Python 3.9 does not read the final "Z"."""
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))


def fetch_commits(login, author, owned):
    """[{"date", "repo"}] of the user's commits of the period, without merges; a commit counts once.

    "date" is when it was authored, as GitHub returns it (UTC). The period is in the user's time zone.
    """
    first = ctx.today - dt.timedelta(days=HABIT_DAYS - 1)
    start = dt.datetime.combine(first, dt.time(), ctx.zone).astimezone(dt.timezone.utc)
    since = start.strftime("%Y-%m-%dT%H:%M:%SZ")
    pages = [(name, None) for name in habit_repositories(owned, since)]  # a queue: older pages go to its end
    commits, seen = [], set()
    for _ in range(HABIT_QUERIES):
        if not pages:
            break
        group, pages = pages[:HABIT_BATCH], pages[HABIT_BATCH:]
        found = graphql(history_query(group), {"owner": login, "author": author, "since": since})
        for i, (name, _) in enumerate(group):
            branch = (found.get(f"r{i}") or {}).get("defaultBranchRef") or {}  # None in an empty repository
            history = (branch.get("target") or {}).get("history") or {}
            page = history.get("pageInfo") or {}
            if page.get("hasNextPage"):
                pages.append((name, page["endCursor"]))
            for node in history.get("nodes") or ():
                if not node or node["oid"] in seen or node["parents"]["totalCount"] > 1:
                    continue
                if first <= parse_time(node["authoredDate"]).astimezone(ctx.zone).date() <= ctx.today:
                    seen.add(node["oid"])
                    commits.append({"date": node["authoredDate"], "repo": name})
    if pages:
        print(f"  note: coding habits reads at most {HABIT_QUERIES} queries of commits; older ones of "
              f"{len(pages)} repositories are left out")
    return commits


# What fetch_data() returns, for the `data` of each card.
DATA = {
    "metrics": {
        "description": "Totals of the profile: repos (own ones that are not forks, plus the featured ones), "
                       "contributions and prs of the last year, stars, followers. Only when a tile or the level "
                       "asks for it: reviews, issues and contributed_to (other owners' public repos) of the last "
                       "year, contributions_all_time, discussions_answered and merged_pr_ratio (public, all time; "
                       "a percentage, or null without pull requests) and level (1 to 10, public activity).",
        "api": ["GraphQL user.contributionsCollection", "GraphQL user.followers", "GraphQL search",
                "GET /users/{login}/repos"],
        "access": "Any personal token. Private contributions count only if the user shows them on the profile.",
    },
    "habits": {
        "description": "The user's commits of the last 365 days in the default branch of their 30 most "
                       "recently pushed public repositories (no forks, no merges, at most 6 queries): "
                       "authored date and repository, plus the languages of those repositories. "
                       "Empty unless coding_habits is on.",
        "api": ["GraphQL repository.defaultBranchRef.target.history", "GET /repos/{repo}/languages"],
        "access": "Any token. Only public repositories.",
    },
    "achievements": {
        "description": "Public numbers behind the achievements: stars, followers, full years of the account, "
                       "languages, merged_prs, reviews, contributed_to (other owners' repositories with commits, "
                       "every year) and organizations (public memberships). A number GitHub did not give is "
                       "missing. Empty unless achievements is on.",
        "api": ["GraphQL user.createdAt", "GraphQL search", "GET /users/{login}/orgs",
                "GraphQL user.contributionsCollection.commitContributionsByRepository"],
        "access": "Any token. Only public data; what the token cannot read is left out.",
    },
    "external": {
        "description": "Public repositories of other owners with merged pull requests (all time, the newest "
                       "1000) or commits (every year, 100 repositories each): name, stars and prs, by stars. "
                       "Empty unless notable_contributions is on.",
        "api": ["GraphQL search", "GraphQL user.contributionsCollection.commitContributionsByRepository"],
        "access": "Any personal token. Only public repositories.",
    },
    "calendar": {
        "description": "Contributions of the last year, by week and day.",
        "api": ["GraphQL user.contributionsCollection.contributionCalendar"],
        "access": "Any personal token. Private contributions count only if the user shows them on the profile.",
    },
    "history": {
        "description": "By year with contributions, its contribution calendar; one request per five years.",
        "api": ["GraphQL user.contributionsCollection.contributionYears",
                "GraphQL user.contributionsCollection.contributionCalendar"],
        "access": "Any personal token. Private contributions count only if the user shows them on the profile.",
    },
    "languages": {
        "description": "Bytes of code by language, over the same repositories as metrics.repos.",
        "api": ["GET /users/{login}/repos", "GET /repos/{repo}/languages"],
        "access": "Any token; a private featured repository needs one that can read it.",
    },
    "projects": {
        "description": "By featured item. Repository: commits, pushed_at and languages. Gist (by its id): "
                       "owner, updated_at, files (name, language, size), stars and languages; a secret gist stops the run.",
        "api": ["GET /repos/{repo}", "GET /repos/{repo}/languages", "GET /repos/{repo}/commits",
                "GraphQL user.gist (the profile's gists, one query)", "GET /gists/{id} (other owners' gists)",
                "GraphQL user.gist.stargazerCount (other owners' gists, one query per owner)"],
        "access": "Any token; a private featured repository needs one that can read it. Gists need a public one; stars need a token.",
    },
}


def fetch_data(cfg):
    """All the live data of a run: one value for each key of DATA."""
    login = cfg["login"]
    wanted = set(cfg.get("tiles") or ())
    level = bool(cfg.get("level"))
    habits = bool(cfg.get("coding_habits"))
    notable = cfg.get("notable_contributions") not in (None, False)  # {} turns a card on too
    achievements = cfg.get("achievements") not in (None, False)
    user = graphql(profile_query(wanted, habits, achievements), {"login": login})["user"]
    contrib = user["contributionsCollection"]
    calendar = contrib["contributionCalendar"]
    # in a zone behind UTC, the calendar already holds days after today
    last = max((d["date"] for w in calendar["weeks"] for d in w["contributionDays"]), default="")
    until = max(ctx.today, dt.date.fromisoformat(last)) if last else ctx.today
    committed = [] if notable or achievements else None
    history = fetch_year_calendars(login, contrib["contributionYears"], until, committed)
    external = external_repositories(login, merged_elsewhere(login), committed) if notable else []

    owned = [r for r in rest_all(f"/users/{login}/repos?type=owner") if not r["fork"]]
    public = [r for r in owned if not r.get("private")]
    repos = {r["full_name"] for r in owned} | {p["repo"] for p in cfg["projects"] if "repo" in p}

    languages, by_repo = {}, {}
    for repo in sorted(repos):
        langs, _ = rest(f"/repos/{repo}/languages")
        by_repo[repo] = langs
        for k, v in langs.items():
            languages[k] = languages.get(k, 0) + v

    projects = {}
    for p in cfg["projects"]:
        if "repo" not in p:
            continue
        meta, _ = rest(f"/repos/{p['repo']}")
        langs, _ = rest(f"/repos/{p['repo']}/languages")
        projects[p["repo"]] = {"commits": commit_count(p["repo"]), "pushed_at": meta["pushed_at"], "languages": langs}
    projects.update(featured_gists(cfg["projects"], login))

    metrics = {
        "repos": len(repos),
        "contributions": calendar["totalContributions"],
        "prs": contrib["totalPullRequestContributions"],
        "stars": sum(r["stargazers_count"] for r in owned),
        "followers": user["followers"]["totalCount"],
    }
    if "reviews" in wanted:
        metrics["reviews"] = contrib["totalPullRequestReviewContributions"]
    if "issues" in wanted:
        metrics["issues"] = contrib["totalIssueContributions"]
    if "contributed_to" in wanted:
        metrics["contributed_to"] = other_repositories(contrib, login)
    if "contributions_all_time" in wanted:
        metrics["contributions_all_time"] = sum(c["totalContributions"] for c in history.values())

    names = set()
    if "merged_pr_ratio" in wanted:
        names |= {"merged", "unmerged"}
    if "discussions_answered" in wanted:
        names.add("answers")
    if level:
        names |= set(PUBLIC_SEARCHES)
    asked = {"merged", "reviews"} if achievements else set()
    if names:  # a tile or the level cannot go without them
        counts = public_counts(login, names | asked)
    else:
        counts = optional_request(public_counts, login, asked) or {} if asked else {}
    if "merged_pr_ratio" in wanted:
        decided = counts["merged"] + counts["unmerged"]
        metrics["merged_pr_ratio"] = counts["merged"] * 100 // decided if decided else None
    if "discussions_answered" in wanted:
        metrics["discussions_answered"] = counts["answers"]
    if level:
        metrics["level"] = level_of({
            "merged_prs": counts["merged"], "reviews": counts["reviews"], "issues": counts["issues"],
            "answers": counts["answers"], "stars": sum(r["stargazers_count"] for r in public), "repos": len(public),
        })
    commits = fetch_commits(login, user["id"], owned) if habits else []
    habit_data = {"commits": commits, "languages": {c["repo"]: by_repo[c["repo"]] for c in commits}}

    reached = {}
    if achievements:
        used = {name for r in public for name in by_repo[r["full_name"]]} - set(cfg.get("languages_ignore") or ())
        reached = achievement_counts(login, user, public, used, committed, counts)

    return {"metrics": metrics, "calendar": calendar, "history": history, "languages": languages, "projects": projects,
            "external": external, "habits": habit_data, "achievements": reached}


# ───────────────────────── profilestudio/icons.py ─────────────────────────
# Brand logos from one pinned simple-icons release (CC0-1.0), cached in the profile repository.
#
# Everything read here, downloaded or cached, is untrusted: only a checked path and color are used.
# See openspec/changes/archive/2026-12-23-add-toolkit-icons/design.md.

ICON_VERSION = "16.41.0"
ICON_SOURCE = f"https://cdn.jsdelivr.net/npm/simple-icons@{ICON_VERSION}"
ICON_SIZE = 12
ICON_GAP = 5
ICON_CONTRAST = 3  # a brand color below this against the background gives way to the label color
ICON_ONE_COLOR_THEMES = ("handheld", "crt")

ICON_SLUG = re.compile(r"[a-z0-9_]{1,64}")
ICON_PATH = re.compile(r"[Mm][MmZzLlHhVvCcSsQqTtAaEe0-9 ,.+-]*")
ICON_HEX = re.compile(r"[0-9A-Fa-f]{6}")
ICON_PATH_LIMIT = 100_000
ICON_RESERVED = {"con", "prn", "aux", "nul", *(f"{p}{n}" for p in ("com", "lpt") for n in range(10))}

# Common spellings whose slug is not the plain one; None: no logo (the plain slug is another brand)
ICON_ALIASES = {
    "c#": None, "f#": "fsharp", "shell": None, "make": None,
    "golang": "go", "java": "openjdk", "js": "javascript", "ts": "typescript", "html": "html5", "css3": "css",
    "scss": "sass", "bash": "gnubash", "objective-c": None,
    "node": "nodedotjs", "nodejs": "nodedotjs", "node js": "nodedotjs",
    "next": "nextdotjs", "nextjs": "nextdotjs", "nuxtjs": "nuxt", "nuxt.js": "nuxt",
    "vue": "vuedotjs", "vuejs": "vuedotjs", "react.js": "react", "reactjs": "react", "react native": "react",
    "sveltekit": "svelte", "express.js": "express", "expressjs": "express", "nest": "nestjs",
    "rails": "rubyonrails", "tailwind": "tailwindcss", "material ui": "mui", "d3.js": "d3",
    "threejs": "threedotjs",
    "asp.net": "dotnet", "asp.net core": "dotnet", ".net core": "dotnet", ".net framework": "dotnet",
    "postgres": "postgresql", "mongo": "mongodb", "elastic": "elasticsearch",
    "kafka": "apachekafka", "spark": "apachespark", "airflow": "apacheairflow", "k8s": "kubernetes",
    "argo cd": "argo", "argocd": "argo", "gcp": "googlecloud", "google cloud platform": "googlecloud",
    "arch": "archlinux", "unreal": "unrealengine", "intellij": "intellijidea", "sklearn": "scikitlearn",
    "jupyter notebook": "jupyter", "vim script": "vim",
}
ICON_TITLE_CHARS = {"+": "plus", ".": "dot", "&": "and", "đ": "d", "ħ": "h", "ı": "i", "ĸ": "k", "ŀ": "l",
                    "ł": "l", "ß": "ss", "ŧ": "t", "ø": "o"}


class Icon(NamedTuple):
    slug: str
    hex: str  # brand color, without "#"
    d: str    # path on a 24 x 24 box


def icon_slug(name):
    """The simple-icons slug of a technology name, or None."""
    key = " ".join(name.lower().split())
    if key in ICON_ALIASES:
        slug = ICON_ALIASES[key]
    elif "#" in key:  # dropping it would turn "X#" into the logo of "X"
        slug = None
    else:  # the title rules of simple-icons
        text = "".join(ICON_TITLE_CHARS.get(c, c) for c in key)
        slug = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", text))
    if slug and ICON_SLUG.fullmatch(slug) and slug not in ICON_RESERVED:
        return slug
    return None


def checked_icon(slug, color, path):
    """An Icon from untrusted values, or ValueError."""
    if not (isinstance(color, str) and ICON_HEX.fullmatch(color)):
        raise ValueError(f"{slug}: not a color")
    if not (isinstance(path, str) and len(path) <= ICON_PATH_LIMIT and ICON_PATH.fullmatch(path)):
        raise ValueError(f"{slug}: not a path")
    return Icon(slug, color, path)


def icon_download(url, limit):
    """GET from the icon host. Not request(): that one sends the GitHub token."""
    req = urllib.request.Request(url, headers={"User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = resp.read(limit + 1)
    if len(data) > limit:
        raise ValueError("answer too large")
    return data


def icon_colors(data):
    """{slug: brand color} of the release, from its data file."""
    entries = json.loads(data.decode("utf-8"))
    if isinstance(entries, dict):
        entries = entries.get("icons")
    colors = {e["slug"]: e["hex"] for e in entries or []
              if isinstance(e, dict) and isinstance(e.get("slug"), str) and isinstance(e.get("hex"), str)}
    if not colors:  # never take an unreadable index for "no icon exists"
        raise ValueError("no icons in the index")
    return colors


def icon_path_of(slug, data):
    """The path of a downloaded icon. The rest of the SVG is dropped."""
    text = data.decode("utf-8")
    paths = re.findall(r'<path d="([^"]*)"\s*/>', text)
    if len(paths) != 1 or text.count("<path") != 1:
        raise ValueError(f"{slug}: expected one path")
    return paths[0]


def read_icon(file, slug):
    """(True, Icon or None if there is no such icon) from a valid cache file, else (False, None)."""
    try:
        if file.stat().st_size > 2 * ICON_PATH_LIMIT:
            return False, None
        entry = json.loads(file.read_text(encoding="utf-8"))
        if entry["version"] != ICON_VERSION:
            return False, None
        if entry.get("absent") is True:
            return True, None
        return True, checked_icon(slug, entry["hex"], entry["d"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return False, None


def write_icon(file, entry):
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes((json.dumps({"version": ICON_VERSION, **entry}) + "\n").encode("utf-8"))
    except OSError as error:
        print(f"  warning: could not save {file.name} ({error})")


def fetch_icons(slugs, folder):
    """Downloads and caches the icons of slugs. What fails is left for a later run."""
    found = {}
    failed = (OSError, ValueError, TypeError, RecursionError, http.client.HTTPException)
    try:
        colors = icon_colors(icon_download(f"{ICON_SOURCE}/data/simple-icons.json", 4_000_000))
        for slug in slugs:
            if slug not in colors:
                write_icon(folder / f"{slug}.json", {"absent": True})
                continue
            data = icon_download(f"{ICON_SOURCE}/icons/{slug}.svg", 2 * ICON_PATH_LIMIT)
            try:
                icon = checked_icon(slug, colors[slug], icon_path_of(slug, data))
            except ValueError as error:
                print(f"  warning: icon not used, {error}")
                continue
            found[slug] = icon
            write_icon(folder / f"{slug}.json", {"hex": icon.hex, "d": icon.d})
    except failed as error:
        print(f"  warning: icons not downloaded ({error}); they show without their logo until a later run.")
    return found


def load_icons(names):
    """{name: Icon} for the names with a logo, from data/icons/ or, once, from the network."""
    folder = ctx.root / "data" / "icons"
    slugs = {name: icon_slug(name) for name in names}
    found, missing = {}, []
    for slug in dict.fromkeys(filter(None, slugs.values())):
        cached, icon = read_icon(folder / f"{slug}.json", slug)
        if cached:
            found[slug] = icon
        else:
            missing.append(slug)
    if missing:
        found.update(fetch_icons(missing, folder))
    return {name: found[slug] for name, slug in slugs.items() if found.get(slug)}


def icon_mark(icon, x, y, cls, size=ICON_SIZE):
    """The logo with its top left corner at x, y. cls gives its color; "si-<slug>" allows the brand one."""
    return (f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:g})" d="{icon.d}" '
            f'class="{cls} si-{icon.slug}"/>')


def brand_style(icons, background=".chip"):
    """<style> with the brand color of each icon, in the palettes where it can be read on background."""
    if ctx.theme in ICON_ONE_COLOR_THEMES:
        return ""
    css = ""
    unique = sorted(set(icons))
    for mode, fill in fills(background).items():
        rules = "".join(f".si-{i.slug}{{fill:#{i.hex}}}" for i in unique
                        if fill and (contrast(f"#{i.hex}", fill) or 0) >= ICON_CONTRAST)
        if rules:
            css += f"@media (prefers-color-scheme:{mode}){{{rules}}}" if mode else rules
    return f"<style>{css}</style>" if css else ""


# ───────────────────────── profilestudio/drawing.py ─────────────────────────
# Shared drawing helpers: sizes, text, chips, tiles and bars. They return pieces of SVG as text.

W = 840          # width of every SVG, margin included
M = 6            # transparent margin around each card
CARD_W = W // 2  # width of each card in pairs (projects)
PX = M + 16      # top of the content area inside the frame
IX = PX + 24     # left edge of the content
IW = W - 2 * IX  # content width of full-width cards
BAR = 28         # height of the title bar of windowed themes


def esc(s):
    return html.escape(str(s), quote=True)


def text_width(s, size, bold=False, mono=False):
    """Estimated width in px. Conservative: fonts differ between systems."""
    mono = mono or ctx.theme in ("vim", "handheld", "crt", "sql")  # their body font is monospace too
    return len(s) * size * (0.62 if mono else 0.6 if bold else 0.55)


# Pills with a logo start their text at a fixed point, so an error of the estimate is not split between
# both sides as in centered pills. These widths, in thousandths of the size, are the wider of Segoe UI
# and Arial for each character, rounded to a few groups ("+" raised for Tahoma).
ICON_CHIP_GROUPS = {
    240: "'ijl|",
    280: ' !,.:;I[]',
    330: '()`frt{}',
    390: '"*-/\\',
    500: 'Jcksvxyz',
    560: '$0123456789?L_aehnu',
    600: '#FTZbdgopq',
    670: '<=>ABEKPSVXY^~',
    720: '+CDHNRUw',
    780: '&GOQ',
    850: 'm',
    920: '%MW',
    1000: '@',
}
ICON_CHIP_WIDTHS = {c: width for width, chars in ICON_CHIP_GROUPS.items() for c in chars}


def icon_chip_text_width(s, size, mono=False):
    """Width of the text after a logo. mono: the chip is drawn in a monospace font."""
    if ctx.theme in ("handheld", "crt"):  # Lucida Console and Courier are the widest monospace fonts
        return len(s) * size * 0.605
    if mono or ctx.theme in ("vim", "sql"):  # Consolas 0.55, Cascadia 0.59, Menlo and Liberation 0.6
        return len(s) * size * 0.58
    return sum(ICON_CHIP_WIDTHS.get(c, 1000 if unicodedata.east_asian_width(c) in "WF" else 600) for c in s) * size / 1000


def wrap(s, size, width, bold=False):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and text_width(trial, size, bold) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def fit(s, size, width, mono=False):
    """Cut s with an ellipsis so it fits width."""
    if text_width(s, size, mono=mono) <= width:
        return s
    while s and text_width(s + "…", size, mono=mono) > width:
        s = s[:-1]
    return s + "…"


def fmt_day(d):
    month = ctx.text["months"][d.month - 1]
    return f"{month} {d.day}" if ctx.text is STRINGS["en"] else f"{d.day} {month}"


def fmt_date(iso):
    return fmt_day(dt.datetime.fromisoformat(iso.replace("Z", "+00:00")))


def fmt_full(d):
    return f"{fmt_day(d)}, {d.year}" if ctx.text is STRINGS["en"] else f"{fmt_day(d)} {d.year}"


def t(x, y, s, size=13, cls="t1", weight=None, anchor=None, extra="", mono=False):
    font = "m" if mono else "f"
    attrs = f'x="{x}" y="{y}" font-size="{size}" class="{font} {cls}"'
    if weight:
        attrs += f' font-weight="{weight}"'
    if anchor:
        attrs += f' text-anchor="{anchor}"'
    return f"<text {attrs} {extra}>{esc(s)}</text>"


def svg(w, h, title, body, defs="", css=""):
    """css: rules of this card only, as style() takes them."""
    if ctx.theme == "crt":
        defs += (
            '<filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="1.4" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" fill-opacity=".35"/></pattern>'
            '<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/>'
            '<stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>'
        )
        fw, fh = w - 2 * M, h - 2 * M
        body = (f'<g filter="url(#glow)">{body}</g><g clip-path="url(#fc)" pointer-events="none">'
                f'<rect x="{M}" y="{M}" width="{fw}" height="{fh}" fill="url(#scan)"/>'
                f'<rect x="{M}" y="{M}" width="{fw}" height="{fh}" fill="url(#vig)"/></g>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>{style(css)}'
        f"<defs>{defs}</defs>{body}</svg>\n"
    )


def code(x, y, parts, size=14, weight="700"):
    """One line of syntax-colored monospace text: parts is a list of (text, css class)."""
    spans = "".join(f'<tspan class="{cls}">{esc(text)}</tspan>' for text, cls in parts)
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" class="m" xml:space="preserve">{spans}</text>'


def bevel(x, y, w, h, raised=True):
    """Classic 3D edge: light top-left and dark bottom-right (raised), or the reverse (sunken)."""
    r = lambda rx, ry, rw, rh, c: f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" class="{c}"/>'
    if raised:
        return (r(x, y, w, 1, "hi") + r(x, y, 1, h, "hi") + r(x, y + h - 1, w, 1, "dk") + r(x + w - 1, y, 1, h, "dk")
                + r(x + 1, y + h - 2, w - 2, 1, "sh") + r(x + w - 2, y + 1, 1, h - 2, "sh"))
    return (r(x, y, w, 1, "sh") + r(x, y, 1, h, "sh") + r(x + 1, y + 1, w - 2, 1, "dk") + r(x + 1, y + 1, 1, h - 2, "dk")
            + r(x, y + h - 1, w, 1, "hi") + r(x + w - 1, y, 1, h, "hi"))


def layout_chips(labels, x0, max_x, size=12, pad=9, gap=6, quoted=False, icons=None):
    """quoted: the editor theme shows stack items as "strings", two characters wider.

    icons: {label: Icon} for the chips that show a logo before the label.
    """
    x, row, out = x0, 0, []
    for label in labels:
        icon = (icons or {}).get(label)
        if icon:  # the quoted text is monospace
            text = f'"{label}"' if quoted else label
            right_pad = pad - (2 if quoted or ctx.theme in ("vim", "sql", "handheld", "crt") else 3.5)
            w = pad + ICON_SIZE + ICON_GAP + icon_chip_text_width(text, size, mono=quoted) + right_pad
        else:
            w = text_width(label, size) * 0.95 + 2 * pad + (14 if quoted else 0)
        if x + w > max_x and x > x0:
            row += 1
            x = x0
        out.append((label, x, row, w, icon, pad))
        x += w + gap
    return out, row + 1


def draw_chips(items, y0, h=24, row_gap=6, size=12, pill=False, tcls="t1"):
    parts = []
    rx = {"terminal": 4, "editor": 3, "classic": 0, "win11": 4, "macos": h / 2, "ide": 4, "vim": 2,
          "notebook": 3, "handheld": 0, "crt": 0, "browser": 6, "sql": 0, "git": 4}[ctx.theme]
    for label, x, row, w, icon, pad in items:
        y = y0 + row * (h + row_gap)
        text, cls_text = label, tcls
        if ctx.theme == "classic":  # raised buttons
            parts.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" class="chip"/>' + bevel(round(x), y, round(w), h))
            cls_text = "t1"
        else:
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{rx}" class="{"pill" if pill else "chip"}" stroke-width="1"/>')
            if codey() and not pill:
                text, cls_text = f'"{label}"', "str"
        tx, anchor = x + w / 2, "middle"
        if icon:  # the text starts after the logo, so what the estimate misses stays on the right
            parts.append(icon_mark(icon, x + pad, y + (h - ICON_SIZE) / 2, cls_text))
            tx, anchor = x + pad + ICON_SIZE + ICON_GAP, None
        parts.append(t(f"{tx:.1f}", y + h / 2 + 4.2, text, size, cls_text,
                       "600" if pill else None, anchor=anchor, mono=(codey() and not pill) or ctx.theme in ("vim", "crt", "sql")))
    return "".join(parts)


def tile(x, y, w, h):
    """Background of a stat tile."""
    if ctx.theme == "classic":
        return f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" class="tile"/>' + bevel(round(x), y, round(w), h, raised=False)
    rx = {"terminal": 6, "editor": 3, "win11": 6, "macos": 10, "ide": 6, "vim": 2, "notebook": 3, "handheld": 0, "crt": 3,
          "browser": 8, "sql": 0, "git": 6}[ctx.theme]
    sw = 2 if ctx.theme == "handheld" else 1
    return f'<rect x="{x + 0.5:.1f}" y="{y + 0.5}" width="{w:.1f}" height="{h}" rx="{rx}" class="tile" stroke-width="{sw}"/>'


def bar(x, y, w, h, frac, cls=None, color=None):
    """Progress bar: segmented blocks (terminal, classic, retro), flat (editor, vim, notebook) or rounded."""
    frac = min(1, max(frac, 0.03))
    fill = f'class="{cls}"' if cls else f'fill="{color}"'
    if ctx.theme in ("terminal", "classic", "git") or retro():
        inner = ""
        if ctx.theme == "classic":  # sunken white trough, blocks inside
            inner = f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" class="track"/>' + bevel(round(x), y, round(w), h, raised=False)
            x, y, w, h = x + 2, y + 2, w - 4, h - 4
        n, gap = 20 if ctx.theme == "classic" else 24, 2
        seg = (w - gap * (n - 1)) / n
        on = max(1, round(frac * n))
        return inner + "".join(
            f'<rect x="{x + i * (seg + gap):.1f}" y="{y}" width="{seg:.1f}" height="{h}" rx="{1 if term() else 0}" '
            + (fill if i < on else ('fill="none"' if ctx.theme == "classic" else 'class="track"')) + "/>"
            for i in range(n)
        )
    r = 0 if ctx.theme == "sql" else 1 if ctx.theme in ("editor", "vim", "notebook") else h / 2
    return (
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{r}" class="track"/>'
        f'<rect x="{x:.1f}" y="{y}" width="{w * frac:.1f}" height="{h}" rx="{r}" {fill}/>'
    )


def donut(cx, cy, r, frac, color):
    c = 2 * math.pi * r
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke-width="6" class="trk"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="6" '
        f'stroke-linecap="{"butt" if ctx.theme in ("terminal", "editor", "classic", "vim", "sql", "git") or retro() else "round"}" '
        f'stroke-dasharray="{c * frac:.1f} {c:.1f}" transform="rotate(-90 {cx} {cy})"/>'
        + t(cx, cy + 3.8, f"{frac * 100:.0f}%", 10.5, "t1", "700", "middle")
    )


# ───────────────────────── profilestudio/badge.py ─────────────────────────
# The "made with" badge that closes README.md.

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


# ───────────────────────── profilestudio/banner.py ─────────────────────────
# The band of "header_style" and of the footer: its colors, its shapes and its contrast.
#
# The band is the background of a window's content, drawn by each theme in its own way.
# See openspec/changes/archive/2026-12-24-add-header-styles/design.md.

HEADER_STYLES = ("default", "wave", "slice", "rounded")
TEXT_CONTRAST = 4.5  # below it, the report warns
BAND_CONTRAST = 4.6  # what the band is drawn with
BAND_DEPTH = {"wave": 18, "slice": 32}  # from the highest to the lowest point of the edge
BAND_EXTENT = {"wave": 30, "slice": 44, "rounded": 8, "flat": 0}  # with the layers behind it
BAND_INSET = 6  # of the rounded panel
GUTTER = {"editor": 36, "vim": 38, "ide": 33, "git": 32}  # where the content of a full-width card starts
# Themes that draw the edge in columns: (width, height of a step)
BAND_STEPS = {"terminal": (12, 3), "vim": (12, 3), "sql": (12, 3), "git": (12, 3), "classic": (4, 2), "handheld": (8, 8)}


# ── colors ──
def shaded(color, change):
    """color with another lightness and the same hue. change(lightness) -> lightness."""
    hue, light, saturation = colorsys.rgb_to_hls(*(c / 255 for c in rgb(color)))
    after = change(light)
    if after < light:  # a pastel turned dark would come out neon
        saturation = min(saturation, 0.75)
    return hex_color(c * 255 for c in colorsys.hls_to_rgb(hue, after, saturation))


def readable(color, ink, darker):
    """color, or the closest shade of it on which ink reaches BAND_CONTRAST."""
    if contrast(color, ink) >= BAND_CONTRAST:
        return color
    for step in range(1, 51):
        shade = shaded(color, lambda light: light * (1 - step / 50) if darker else light + (1 - light) * step / 50)
        if contrast(shade, ink) >= BAND_CONTRAST:
            return shade
    return "#000000" if darker else "#ffffff"


def band_colors(accent, background, text, dark):
    """(first stop, second stop, ink) of one palette. dark: whether it is the dark one."""
    if ctx.theme == "crt":  # reverse video: dark text on phosphor that dims to the right
        ink = background if background and (luminance(background) or 0) < 0.1 and rgb(background) else "#000000"
        start = readable(accent, ink, darker=False)
        for part in (0.25, 0.15, 0.05, 0):
            end = hex_color(a + (b - a) * part for a, b in zip(rgb(start), rgb(ink)))
            if contrast(end, ink) >= BAND_CONTRAST:
                break
        return start, end, ink
    known = [c for c in (background, text) if c and rgb(c)]  # a color name cannot be measured
    light_ink = max([c for c in known if luminance(c) > 0.4], key=luminance, default="#ffffff")
    dark_ink = min([c for c in known if luminance(c) < 0.1], key=luminance, default="#000000")
    if background in known:
        dark = luminance(background) < 0.18
    if dark or contrast(accent, light_ink) >= 3.5:  # near enough to keep the color
        start = readable(accent, light_ink, darker=True)
        end = start if retro() else shaded(start, lambda light: light * 0.62)
        return start, end, light_ink
    start = readable(accent, dark_ink, darker=False)
    return start, start if retro() else shaded(start, lambda light: light + (1 - light) * 0.35), dark_ink


def banner_palette():
    """{"light" and "dark", or "" when there is one palette: (first stop, second stop, ink)}."""
    accents, backgrounds, texts = fills(".ac"), fills(".frame"), fills(".t1")
    out = {}
    for mode, accent in accents.items():
        dark = mode == "dark" or ctx.scheme == "dark"
        if ctx.theme == "classic":  # the gradient and the text of its title bar
            light, _ = palettes()
            ink = css_fill(light, ".tbt")
            out[mode] = (css_fill(light, ".tb1", "stop-color"),
                         readable(css_fill(light, ".tb2", "stop-color"), ink, darker=True), ink)
            continue
        if not accent or not rgb(accent):  # changed by "theme_overrides.css" to something without numbers
            accent = ACCENTS[ctx.accent][1 if dark else 0]
        out[mode] = band_colors(accent, backgrounds[mode], texts[mode], dark)
    return out


def banner_css():
    """The rules of the band, for svg(css=...). The texts inside <g class="bnr"> take the ink."""
    def rules(start, end, ink):
        return (f".bn1{{stop-color:{start}}}.bn2{{stop-color:{end}}}"
                f".bnr text,.bnr tspan,.bnr rect{{fill:{ink};fill-opacity:1}}.bnr .insp,.bnr .bo{{fill:none;stroke:{ink}}}")

    palette = banner_palette()
    if "" in palette:
        return rules(*palette[""])
    return f"{rules(*palette['light'])}@media (prefers-color-scheme:dark){{{rules(*palette['dark'])}}}"


def banner_report():
    """Contrast of the text along the whole gradient, measured on the final CSS. Warnings only."""
    warnings = []
    for mode, css in viewed_css(banner_css()).items():
        ink, stops = css_fill(css, ".bnr text"), [css_fill(css, cls, "stop-color") for cls in (".bn1", ".bn2")]
        if any(c is None or rgb(c) is None for c in (ink, *stops)):
            continue
        start, end = map(rgb, stops)
        ratio = min(contrast(hex_color(a + (b - a) * i / 20 for a, b in zip(start, end)), ink) for i in range(21))
        if ratio < TEXT_CONTRAST:
            where = f"{mode}: " if mode else ""
            warnings.append(f"{where}text {ink} on the banner ({stops[0]} to {stops[1]}) goes down to {ratio:.1f}:1 "
                            f"(aim for {TEXT_CONTRAST}:1)")
    return warnings


# ── shapes ──
def edge(shape, u, phase=0.0):
    """How far the edge is from the text at u (0 to 1 from the left): 0 the closest, 1 the farthest."""
    if shape == "wave":
        return 0.5 + 0.5 * math.sin(u * 3.2 * math.pi + 0.5 + phase)
    return 1 - u if shape == "slice" else 0.0


def number(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


def edge_path(shape, x0, x1, straight, near, sign, gap=0, phase=0.0):
    """The band as a path: a straight side at y=straight, the shape on the other. gap: moved away from the text."""
    turned = sign < 0  # the footer is the header upside down, turned half a circle

    def y_at(x):
        u = (x - x0) / (x1 - x0)
        u = 1 - u if turned else u
        fan = shape == "slice" and ctx.theme not in BAND_STEPS
        spread = gap * (0.35 + 0.65 * edge(shape, u)) if fan else gap
        return near + sign * (edge(shape, u, phase) * BAND_DEPTH.get(shape, 0) + spread)

    start = f"M{x0} {number(straight)}H{x1}"
    if ctx.theme in BAND_STEPS:
        width, step = BAND_STEPS[ctx.theme]
        path, last = start, None
        for i in reversed(range(math.ceil((x1 - x0) / width))):
            left, right = x0 + i * width, min(x0 + (i + 1) * width, x1)
            y = near + round((y_at((left + right) / 2) - near) / step) * step
            if y != last:
                path += f"V{number(y)}"
                last = y
            path += f"H{left}"
        return path + "z"
    if shape != "wave":
        return f"{start}V{number(y_at(x1))}L{x0} {number(y_at(x0))}z"
    parts, count = [], 8  # cubic curves that follow the slope at both ends
    third = (x1 - x0) / count / 3
    slope = lambda x: y_at(x + 0.5) - y_at(x - 0.5)
    for i in range(count):
        a, b = x1 - i * 3 * third, x1 - (i + 1) * 3 * third
        points = ((a - third, y_at(a) - slope(a) * third), (b + third, y_at(b) + slope(b) * third), (b, y_at(b)))
        parts.append("C" + " ".join(f"{number(x)} {number(y)}" for x, y in points))
    return f"{start}V{number(y_at(x1))}{''.join(parts)}z"


def panel(x, y, w, h, attrs):
    """The rounded style: a panel with the corners of the theme."""
    if ctx.theme == "handheld":  # corners cut by pixels
        c = 4
        return (f'<path d="M{x + 2 * c} {y}h{w - 4 * c}v{c}h{c}v{c}h{c}v{h - 4 * c}h{-c}v{c}h{-c}v{c}h{4 * c - w}v{-c}h{-c}v{-c}'
                f'h{-c}v{4 * c - h}h{c}v{-c}h{c}z" {attrs}/>')
    rx = 0 if ctx.theme == "classic" else 6 if ctx.theme in BAND_STEPS or ctx.theme == "notebook" else 14
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" {attrs}/>'


def band(shape, x0, x1, straight, near):
    """(defs, body) of the band between two heights: its straight side and the one closest to the text."""
    sign = 1 if near > straight else -1
    layers = {"handheld": (("track", 1, 16, 0), ("t2", 1, 8, 0)), "classic": (("sh", 1, 4, 0), ("hi", 1, 2, 0)),
              }.get(ctx.theme, (("ac", 0.22, 12, 1.4), ("ac", 0.4, 6, 0.7)))
    crisp = ' shape-rendering="crispEdges"' if ctx.theme in BAND_STEPS else ""
    body = ""
    if shape == "rounded":
        x = x0 if x0 > M + BAND_INSET else x0 + BAND_INSET  # a gutter already sets it apart
        w = x1 - BAND_INSET - x
        y, h = min(straight + sign * BAND_INSET, near), abs(near - straight) - BAND_INSET
        if ctx.theme == "classic":
            body = panel(x, y, w, h, 'fill="url(#bn)"') + bevel(x, y, w, h, raised=False)
        else:  # the edge of a second panel shows behind, like a pile of cards
            cls, opacity = ("t2", 1) if ctx.theme == "handheld" else ("ac", 0.35)
            inset, moved = (0, 4) if ctx.theme == "handheld" else (12, 6)
            body = panel(x + inset, y + sign * moved, w - 2 * inset, h, f'class="{cls}" fill-opacity="{opacity}"')
            body += panel(x, y, w, h, 'fill="url(#bn)"')
    else:
        for cls, opacity, gap, phase in layers if shape != "flat" else ():
            fade = f' fill-opacity="{opacity}"' if opacity < 1 else ""
            body += f'<path d="{edge_path(shape, x0, x1, straight, near, sign, gap, phase)}" class="{cls}"{fade}{crisp}/>'
        body += f'<path d="{edge_path(shape, x0, x1, straight, near, sign)}" fill="url(#bn)"{crisp}/>'
    defs = '<linearGradient id="bn"><stop offset="0" class="bn1"/><stop offset="1" class="bn2"/></linearGradient>'
    return defs, body


def band_sides(gutter=True):
    """(left, right) of the band inside the window, after the gutter of the themes that have one."""
    edge_width = 3 if ctx.theme == "classic" else 1
    return (GUTTER.get(ctx.theme) if gutter else None) or M + edge_width, W - M - edge_width


# ───────────────────────── profilestudio/card.py ─────────────────────────
# What a card is, and the helpers that place its image in README.md.

class Card(NamedTuple):
    """A card and its metadata. Each module in cards/ defines one, and registry.py lists it."""

    id: str
    name: str
    build: Callable     # build(cfg, **data) -> {file name: svg}
    readme: Callable    # readme(cfg) -> lines of README.md
    section: str = ""   # STRINGS key of the heading it goes under; neighbors with the same one share it
    data: tuple = ()    # keys of DATA (github.py): what build() receives besides cfg
    options: dict = {}  # its profile.json keys, as JSON Schema; without a "default", the key is required
    closing: bool = False  # after extra_sections, at the end of README.md
    check: Callable = None  # check(cfg) -> (path, message) pairs for what the schema of options cannot say


def src(name):
    """Image path with a content hash, so GitHub's image cache never shows an old card."""
    digest = hashlib.sha1((ctx.assets / name).read_bytes()).hexdigest()[:8]
    return f"assets/{name}?v={digest}"


def image(name, alt, width="100%"):
    return f'<img src="{src(name)}" width="{width}" alt="{esc(alt)}">'


# ── cards that may have nothing to show ──
# Such a card writes a <metadata> mark in its SVG. Only a file that carries it is deleted or shown,
# so an image of the user's with the same name stays as it is.
def made_here(name, mark):
    path = ctx.assets / name
    return path.is_file() and mark.encode() in path.read_bytes()


def remove_own(name, mark):
    """Deletes the image of an earlier run, when the card has nothing to show now."""
    if made_here(name, mark):
        (ctx.assets / name).unlink()
        print(f"  removed assets/{name}")


def own_image(name, mark):
    """The README line of the card, with the title of the SVG as alternative text; none without the file."""
    if not made_here(name, mark):
        return []
    title = re.search(r"<title>(.*?)</title>", (ctx.assets / name).read_text(encoding="utf-8"), re.S)
    return [image(name, html.unescape(title.group(1)))]


# ───────────────────────── profilestudio/typed.py ─────────────────────────
# The typed line of the header ("typing"): lines written and erased one at a time, in CSS only.
#
# Every character is a <tspan> whose font size goes between 0 and its own. At 0 it takes no room, so the
# browser places the cursor after the last visible one, whatever font the viewer has: nothing is measured
# or clipped. The still state is the first line; reduced motion removes the animation and leaves that.

TYPING_LINES = 5
TYPING_LENGTH = 40  # characters of a line
TYPING_MIN_SIZE = 11  # font size
TYPE_MS, ERASE_MS, HOLD_MS, GAP_MS = 70, 35, 1800, 400
# What the theme writes before the line: (text, class)
TYPING_PROMPTS = {"terminal": ("$ ", "ac"), "vim": (":", "t2"), "sql": ("db> ", "ac"), "git": ("$ ", "ac"),
                  "editor": ("// ", "cm"), "ide": ("// ", "cm"), "crt": ("> ", "t2"), "handheld": ("> ", "t2")}


def characters(text):
    """text split where a person would: an emoji sequence, a flag or a letter with its accents is one."""
    out = []
    for c in " ".join(text.split()):
        code = ord(c)
        joins = (unicodedata.combining(c) or unicodedata.category(c) in ("Mn", "Me", "Mc")
                 or code == 0x200D or 0xFE00 <= code <= 0xFE0F or 0x1F3FB <= code <= 0x1F3FF or 0xE0020 <= code <= 0xE007F)
        flag = 0x1F1E6 <= code <= 0x1F1FF and out and len(out[-1]) == 1 and 0x1F1E6 <= ord(out[-1]) <= 0x1F1FF
        if out and (joins or flag or out[-1][-1] == "\u200d"):
            out[-1] += c
        else:
            out.append(c)
    return out


def typed_width(text, size):
    """Estimated width in px, prompt and cursor included. Emoji and CJK take more than a letter."""
    prompt = TYPING_PROMPTS.get(ctx.theme, ("", ""))[0]
    wide = sum(len(c) > 1 or unicodedata.east_asian_width(c) in "WF" for c in characters(text))
    letters = len(characters(text)) - wide + len(prompt) + 1
    return (letters * (0.62 if mono() else 0.58) + wide * 1.4) * size


def typed_size(lines, size, width):
    """The font size, at most size, with which every line fits width."""
    widest = max(typed_width(line, 1) for line in lines)
    return min(size, int(width / widest * 2) / 2)


def typing_errors(value, width):
    """What is wrong with "typing". width: px of the text column, or None when it is not known."""
    if not isinstance(value, list):
        return
    for i, line in enumerate(value):
        if not isinstance(line, str):
            continue
        where, length = f"typing[{i}]", len(characters(line))
        if length > TYPING_LENGTH:
            yield where, f"{where}: it has {length} characters; use at most {TYPING_LENGTH}, so it is read before it changes."
        elif width and line.strip() and typed_size([line], TYPING_MIN_SIZE, width) < TYPING_MIN_SIZE:
            fits = length
            while fits > 1 and typed_width("".join(characters(line)[:fits]), TYPING_MIN_SIZE) > width:
                fits -= 1
            yield where, (f"{where}: it does not fit beside the portrait; write at most {fits} characters "
                          f"(it has {length}) or lower portrait_width.")


def seconds(ms):
    return f"{ms / 1000:.3f}".rstrip("0").rstrip(".") + "s"


def typed_text(x, y, lines, size, cls, weight=None):
    """The <text> with every line and the cursor, and its <style>. Classes: w0.. lines, i1.. positions, wc."""
    lines = [characters(line) for line in lines]
    prompt, prompt_cls = TYPING_PROMPTS.get(ctx.theme, ("", ""))
    body = f'<tspan class="{prompt_cls}">{esc(prompt)}</tspan>' if prompt else ""
    alone = len(lines) == 1  # typed once, and it stays
    for n, line in enumerate(lines):
        chars = "".join(f'<tspan{f" class={chr(34)}i{i}{chr(34)}" if i else ""}>'
                        + (esc(c) if alone else f"<tspan>{esc(c)}</tspan>") + "</tspan>" for i, c in enumerate(line))
        body += f'<tspan class="w{n}">{chars}</tspan>'
    cursor = "█" if ctx.theme in ("terminal", "vim", "sql", "git", "crt", "handheld") else "|"
    body += f'<tspan class="wc ac">{cursor}</tspan>'
    font = "m" if mono() else "f"
    bold = f' font-weight="{weight}"' if weight else ""
    text = f'<text x="{x}" y="{y}" font-size="{size:g}" class="{font} {cls}"{bold} xml:space="preserve">{body}</text>'
    return typing_css([len(line) for line in lines]) + text


def typing_css(lengths):
    """One @keyframes per line: visible during its turn. Characters use it with a delay by position."""
    longest = max(lengths)
    if len(lengths) == 1:
        css = "@keyframes w0{from{font-size:0}}.w0 tspan{animation:w0 1ms step-end backwards}"
        css += "".join(f"tspan.i{i}{{animation-delay:{seconds(i * TYPE_MS)}}}" for i in range(1, longest))
        still = ".w0 tspan"
    else:
        busy = [n * (TYPE_MS + ERASE_MS) for n in lengths]
        # A character shows when its two copies of the turn overlap: the one moved later by typing and
        # the one moved earlier by erasing. They must not meet again on the other side of the loop.
        others = len(lengths) - 1
        hold = max([HOLD_MS] + [math.ceil((busy[i] - sum(busy) + busy[i] - (others + 1) * GAP_MS) / others) + 50
                                for i in range(len(lengths))])
        total = sum(busy) + len(lengths) * (hold + GAP_MS)
        css, start = "", 0
        share = lambda ms: f"{ms / total * 100:.3f}".rstrip("0").rstrip(".") + "%"
        for n, length in enumerate(busy):
            end = start + length + hold
            before = f"0%{{font-size:0}}{share(start)}{{font-size:1em}}" if start else "0%{font-size:1em}"
            css += f"@keyframes w{n}{{{before}{share(end)}{{font-size:0}}}}.w{n} tspan{{animation:w{n} {total}ms step-end infinite}}"
            start = end + GAP_MS
        css += ",".join(f".w{n} tspan tspan" for n in range(1, len(lengths))) + "{font-size:0}"  # still state
        for i in range(1, longest):  # "tspan.i1" and not ".i1": it has to win over the shorthand of its line
            css += f"tspan.i{i}{{animation-delay:{seconds(i * TYPE_MS - total)}}}.i{i} tspan{{animation-delay:{seconds(-i * ERASE_MS)}}}"
        still = ",".join(f".w{n} tspan" for n in range(len(lengths)))
    return (f"<style>{css}.wc{{animation:wc 1.1s step-end infinite}}@keyframes wc{{50%{{fill-opacity:0}}}}"
            f"@media (prefers-reduced-motion:reduce){{{still},.wc{{animation:none}}}}</style>")


# ───────────────────────── profilestudio/window.py ─────────────────────────
# The window of each theme: frame with title bar, and section headings.

def short_hash(seed):
    return hashlib.sha1(seed.encode()).hexdigest()[:7]


def window_title(name, human, command=None):
    """Title of a full-width card in each theme.

    name: the card as a file, a tab or a table, such as "signal". human: its title in the profile's
    language. command: what the terminal theme shows, when it is not the name.
    """
    if ctx.theme == "terminal":
        return command or name
    if ctx.theme == "editor":
        return name + ".ts"
    if ctx.theme == "ide":
        return name.capitalize() + ".kt"
    if ctx.theme == "vim":
        return name + ".md"
    if ctx.theme == "notebook":
        return name + ".ipynb"
    if ctx.theme == "browser":
        return f"github.com/{ctx.login}?tab={name}"
    if ctx.theme == "sql":
        return f"{ctx.login}@db: {name}"
    if ctx.theme == "git":
        return "git log — " + name
    if retro():
        return human.upper()
    return human


WINDOW_RADIUS = {"terminal": 10, "editor": 6, "classic": 0, "win11": 8, "macos": 10, "ide": 8, "vim": 6,
                 "notebook": 4, "handheld": 4, "crt": 18, "browser": 8, "sql": 8, "git": 8}


def shell(w, h, title="", band="", band_end=0):
    """Window frame of the active theme, with its title bar. Returns (defs, body).

    band: a drawing between the window background and everything else; band_end: where it ends.
    """
    fw, fh = w - 2 * M, h - 2 * M
    rx = WINDOW_RADIUS[ctx.theme]
    defs = f'<clipPath id="fc"><rect x="{M}" y="{M}" width="{fw}" height="{fh}" rx="{rx}"/></clipPath>'
    frame = f'<rect x="{M}.5" y="{M}.5" width="{fw - 1}" height="{fh - 1}" rx="{rx}" class="frame" stroke-width="1"/>' + band
    cy = M + BAR // 2
    bar_bg = f'<g clip-path="url(#fc)"><rect x="{M}" y="{M}" width="{fw}" height="{BAR}" class="bar"/></g>'
    bar_line = f'<line x1="{M}" y1="{M + BAR}.5" x2="{w - M}" y2="{M + BAR}.5" class="sep" stroke-width="1"/>'
    lights = "".join(f'<circle cx="{M + 18 + i * 16}" cy="{cy}" r="5" class="k{i + 1}"/>' for i in range(3))

    if ctx.theme in ("terminal", "macos"):
        label = t(w // 2, cy + 4, title, 11.5 if term() else 12, "t2", None if term() else "600",
                  anchor="middle", mono=term()) if title else ""
        return defs, frame + bar_bg + bar_line + lights + label

    if ctx.theme == "editor":
        tab_w = text_width(title, 11.5, mono=True) + 44
        body = frame + bar_bg + bar_line
        body += f'<rect x="{M + 1}" y="{M + 1}" width="{tab_w:.0f}" height="{BAR}" class="tab"/>'
        body += f'<rect x="{M + 1}" y="{M + 1}" width="{tab_w:.0f}" height="2" class="ac"/>'
        body += t(M + 14, cy + 4, title, 11.5, "t1", mono=True) + t(M + tab_w - 14, cy + 4, "×", 12, "t2", anchor="end")
        if w == W:  # line numbers in the gutter of full-width cards
            for n, y in enumerate(range(M + BAR + 26, h - M - 8, 21), 1):
                body += t(M + 24, y, str(n), 10, "ln", anchor="end", mono=True)
        return defs, body

    if ctx.theme == "browser":  # navigation buttons, address field with a padlock, menu
        body = frame + bar_bg + bar_line
        for i, glyph in enumerate(("←", "→", "↻")):
            body += t(M + 16 + i * 20, cy + 4.5, glyph, 13, "t2", anchor="middle")
        fx, fw2 = M + 72, w - M - 104
        body += f'<rect x="{fx}.5" y="{cy - 10}.5" width="{fw2}" height="19" rx="9.5" class="field" stroke-width="1"/>'
        body += (f'<rect x="{fx + 11}" y="{cy - 1}" width="8" height="6" rx="1" class="t2"/>'
                 f'<path d="M{fx + 12.5} {cy - 1}v-2a2.5 2.5 0 0 1 5 0v2" fill="none" class="lk" stroke-width="1.4"/>')
        body += t(fx + 26, cy + 4, fit(title, 11.5, fw2 - 40), 11.5, "t1")
        body += t(w - M - 16, cy + 4.5, "⋮", 14, "t2", "700", anchor="middle")
        return defs, body

    if ctx.theme == "sql":  # database icon, connection, status
        body = frame + bar_bg + bar_line
        x0 = M + 14
        body += (f'<path d="M{x0} {cy - 5}v10a6 2.4 0 0 0 12 0v-10" class="db" stroke-width="1.4"/>'
                 f'<ellipse cx="{x0 + 6}" cy="{cy - 5}" rx="6" ry="2.4" class="db" stroke-width="1.4"/>')
        status = w == W  # the narrow project cards keep only the dot
        body += t(M + 34, cy + 4, fit(title, 11.5, w - 2 * M - (150 if status else 60), mono=True), 11.5, "t1", "600", mono=True)
        dot_x = w - M - (92 if status else 18)
        body += f'<circle cx="{dot_x}" cy="{cy}" r="3.5" class="d-prod"/>'
        body += t(w - M - 82, cy + 4, "connected", 11, "t2", mono=True) if status else ""
        return defs, body

    if ctx.theme == "git":  # branch, title, commit graph in the gutter
        body = frame + bar_bg + bar_line
        body += t(M + 14, cy + 4, "⎇ main", 11.5, "ac", "700", mono=True)
        body += t(w // 2, cy + 4, title, 11.5, "t2", anchor="middle", mono=True)
        y1, y2 = M + BAR + 10, h - M - 10
        if w == W:
            a, b = M + 16, M + 30
            yb, ym = max(M + BAR + 70, band_end), h - M - 46
            body += f'<line x1="{a}" y1="{y1}" x2="{a}" y2="{y2}" class="l1" stroke-width="2"/>'
            if ym - yb > 50:
                body += (f'<path d="M{a} {yb}c0 12 {b - a} 8 {b - a} 22V{ym - 22}c0 14 {a - b} 10 {a - b} 22" '
                         'class="l2" stroke-width="2"/>')
                body += "".join(f'<circle cx="{b}" cy="{y}" r="3.5" class="dot l2" stroke-width="2"/>'
                                for y in range(yb + 44, ym - 22, 52))
            body += f'<circle cx="{a}" cy="{M + PX + 36 - M}" r="4.5" class="ac"/>'
            body += "".join(f'<circle cx="{a}" cy="{y}" r="3.5" class="dot l1" stroke-width="2"/>'
                            for y in range(M + PX + 90 - M, y2 - 6, 60))
        else:
            a = M + 11
            body += f'<line x1="{a}" y1="{y1}" x2="{a}" y2="{y2}" class="l1" stroke-width="2"/>'
            body += f'<circle cx="{a}" cy="{M + BAR + 28}" r="4" class="ac"/>'
        return defs, body

    if ctx.theme == "ide":  # main toolbar: project, branch, run, window buttons; tool window strip
        body = frame + bar_bg + bar_line
        initials = "".join(word[0] for word in title.split()[:2]).upper() or "P"
        body += f'<rect x="{M + 12}" y="{cy - 8}" width="16" height="16" rx="4" class="ac"/>'
        body += t(M + 20, cy + 3.5, initials, 8, "mt", "700", anchor="middle")
        body += t(M + 36, cy + 4, title, 12, "t1", "600")
        body += t(M + 44 + text_width(title, 12, bold=True), cy + 4, "⎇ main", 11.5, "t2")
        body += f'<path d="M{w - M - 152} {cy - 5}l8 5-8 5z" class="d-prod"/>'
        for i, glyph in enumerate(("✕", "▢", "—")):
            body += t(w - M - 18 - i * 36, cy + 4, glyph, 11, "t2", anchor="middle")
        if w == W:
            body += (f'<g clip-path="url(#fc)"><rect x="{M}" y="{M + BAR + 1}" width="26" height="{fh - BAR - 1}" class="strip"/></g>'
                     f'<line x1="{M + 26}.5" y1="{M + BAR + 1}" x2="{M + 26}.5" y2="{h - M}" class="sep" stroke-width="1"/>')
            for i in range(3):
                body += f'<rect x="{M + 7}" y="{M + BAR + 12 + i * 26}" width="12" height="12" rx="3" class="icon" stroke-width="1.3"/>'
        return defs, body

    if ctx.theme == "vim":  # status line on top: mode, file name, encoding; relative line numbers
        body = frame + bar_bg + bar_line
        body += (f'<g clip-path="url(#fc)"><rect x="{M}" y="{M}" width="74" height="{BAR}" class="ac"/></g>'
                 + t(M + 37, cy + 4, "NORMAL", 11, "mt", "700", anchor="middle", mono=True))
        body += t(M + 86, cy + 4, title, 11.5, "t1", "600", mono=True)
        body += t(w - M - 12, cy + 4, "utf-8 · unix", 11, "t2", anchor="end", mono=True)
        if w == W:
            cur = 3
            for n, y in enumerate(range(M + BAR + 26, h - M - 8, 21), 1):
                num, cls = (str(n), "ac") if n == cur else (str(abs(n - cur)), "ln")
                body += t(M + 26, y, num, 10, cls, "700" if n == cur else None, anchor="end", mono=True)
        return defs, body

    if ctx.theme == "notebook":  # file name, toolbar glyphs, kernel status
        body = frame + bar_bg + bar_line
        body += t(M + 14, cy + 4, title, 11.5, "t1", "600", mono=True)
        x = M + 26 + text_width(title, 11.5, mono=True)
        for glyph in ("+", "✂", "⧉", "▶", "■", "↻") if w == W else ():
            body += t(x, cy + 4, glyph, 12, "t2", anchor="middle")
            x += 22
        body += t(w - M - 30, cy + 4, "Python 3", 11, "t2", anchor="end")
        body += f'<circle cx="{w - M - 18}" cy="{cy}" r="5" fill="none" class="sep" stroke-width="1.6"/>'
        return defs, body

    if ctx.theme == "handheld":  # dark screen label, power light and two buttons
        body = frame.replace('stroke-width="1"', 'stroke-width="2"')
        body += f'<g clip-path="url(#fc)"><rect x="{M}" y="{M}" width="{fw}" height="{BAR}" class="bar"/></g>'
        body += f'<rect x="{M + 12}" y="{cy - 4}" width="8" height="8" class="mt"/>'
        body += t(M + 30, cy + 4, title, 11, "mt", "700", mono=True, extra='letter-spacing="1.5"')
        for i, glyph in enumerate(("A", "B")):
            bx = w - M - 20 - i * 24
            body += f'<circle cx="{bx}" cy="{cy}" r="8" class="mt"/>' + t(bx, cy + 3.5, glyph, 9, "t1", "700", anchor="middle", mono=True)
        return defs, body

    if ctx.theme == "crt":  # screen label and a terminal number
        body = frame + bar_line
        body += t(M + 18, cy + 5, "▌" + title, 14, "ac", "700", mono=True, extra='letter-spacing="1"')
        body += t(w - M - 18, cy + 5, "TTY1", 14, "t2", anchor="end", mono=True)
        return defs, body

    if ctx.theme == "classic":
        defs += '<linearGradient id="tb" x1="0" x2="1"><stop offset="0" class="tb1"/><stop offset="1" class="tb2"/></linearGradient>'
        body = f'<rect x="{M}" y="{M}" width="{fw}" height="{fh}" class="frame"/>' + bevel(M, M, fw, fh) + band
        body += f'<rect x="{M + 3}" y="{M + 3}" width="{fw - 6}" height="20" fill="url(#tb)"/>'
        body += t(M + 9, M + 17, title, 12, "tbt", "700")
        for i, glyph in enumerate(("×", "□", "_")):
            bx = w - M - 5 - 16 - i * 16 - (2 if i else 0)
            body += f'<rect x="{bx}" y="{M + 6}" width="16" height="14" class="frame"/>' + bevel(bx, M + 6, 16, 14)
            body += t(bx + 8, M + 17, glyph, 11, "t1", "700", anchor="middle")
        return defs, body

    # win11
    body = frame + f'<rect x="{M + 14}" y="{cy - 7}" width="14" height="14" rx="3" class="ac"/>'
    body += t(M + 38, cy + 4, title, 12, "t1") if title else ""
    for i, glyph in enumerate(("✕", "▢", "—")):
        body += t(w - M - 24 - i * 44, cy + 4, glyph, 11, "t2", anchor="middle")
    return defs, body


def titles(top, title, subtitle, cmd, ident, name, cell):
    """Section heading of a full-width card.

    cmd: the shell command (terminal). ident: the function name (editor, ide, notebook). name: the
    table (sql), the same as in window_title(). cell: the number of the cell (notebook).
    """
    if term():
        return (
            t(IX, top + 40, "$", 14, "ac", "700", mono=True)
            + t(IX + 18, top + 40, cmd, 14, "t1", "700", mono=True)
            + t(IX, top + 62, f"# {title} · {subtitle}", 12, "t2", mono=True)
        )
    if ctx.theme == "editor":
        return (
            code(IX, top + 40, [("export function ", "kw"), (ident, "fn"), ("() {", "t1")])
            + t(IX, top + 62, f"// {title} · {subtitle}", 12, "cm", mono=True)
        )
    if ctx.theme == "browser":
        tw = len(title) * 22 * 0.54  # the box hugs the text, so a closer estimate than text_width
        tip = f"h2.title  {tw:.0f}×30"
        tip_w = text_width(tip, 10.5, mono=True) + 12
        return (
            f'<rect x="{IX - 5}.5" y="{top + 15}.5" width="{tw + 10:.0f}" height="30" rx="2" class="insp" stroke-width="1" stroke-dasharray="3 2"/>'
            + t(IX, top + 38, title, 22, "t1", "700")
            + f'<rect x="{IX + tw + 14:.0f}" y="{top + 20}" width="{tip_w:.0f}" height="20" rx="3" class="tip"/>'
            + t(IX + tw + 20, top + 34, tip, 10.5, "tipt", mono=True)
            + t(IX, top + 62, subtitle, 12.5, "t2", "600")
        )
    if ctx.theme == "sql":
        return (
            code(IX, top + 40, [("db> ", "ac"), ("SELECT * FROM ", "kw"), (name, "t1"), (";", "t2")])
            + t(IX, top + 62, f"-- {title} · {subtitle}", 12, "cm", mono=True)
        )
    if ctx.theme == "git":
        return (
            code(IX, top + 40, [(short_hash(ident) + " ", "hash"), ("(", "ref"), ("HEAD -> ", "head"), ("main", "br"),
                                (") ", "ref"), (title, "t1")], 14)
            + t(IX, top + 62, subtitle, 12, "t2", mono=True)
        )
    if ctx.theme == "ide":
        return (
            code(IX, top + 40, [("fun ", "kw"), (ident, "fn"), ("() {", "t1")])
            + t(IX, top + 62, f"// {title} · {subtitle}", 12, "cm", mono=True)
        )
    if ctx.theme == "vim":
        return (
            t(IX, top + 40, "##", 14, "ac", "700", mono=True) + t(IX + 26, top + 40, title, 14, "t1", "700", mono=True)
            + t(IX, top + 62, f"> {subtitle}", 12, "t2", mono=True)
        )
    if ctx.theme == "notebook":
        cx = IX + 44
        return (
            f'<rect x="{IX - 14}" y="{top + 21}" width="3" height="50" class="sel"/>'
            + t(IX, top + 40, f"[{cell}]:", 12, "t2", mono=True)
            + f'<rect x="{cx}.5" y="{top + 23}.5" width="{W - IX - cx - 1}" height="25" rx="2" class="cell" stroke-width="1"/>'
            + code(cx + 10, top + 40, [("profile", "t1"), (".", "t1"), (ident, "fn"), ("()", "t1")], 12.5, "400")
            + t(IX, top + 66, f"[{cell}]:", 12, "op", mono=True)
            + t(cx + 10, top + 66, f"{title} · {subtitle}", 12.5, "t2", "600")
        )
    if retro():
        return (
            t(IX, top + 40, ("▶ " if ctx.theme == "handheld" else "> ") + title.upper(), 15 if ctx.theme == "handheld" else 17,
              "ac", "700", mono=True, extra='letter-spacing="1"')
            + t(IX, top + 62, subtitle, 12 if ctx.theme == "handheld" else 15, "t2", mono=True)
        )
    if ctx.theme == "classic":
        return t(IX, top + 40, title, 16, "t1", "700") + t(IX, top + 60, subtitle, 12, "t2")
    weight = "600" if ctx.theme == "win11" else "700"
    return t(IX, top + 38, title, 22, "t1", weight) + t(IX, top + 60, subtitle, 12.5, "t2", "600")


# ───────────────────────── profilestudio/cards/header.py ─────────────────────────
# Header: name, role, bio and pills, with an image or an info panel on the right.

def image_info(raw):
    """(mime, width, height) of a JPEG, PNG or WebP, read from its header without dependencies."""
    if raw[:3] == b"\xff\xd8\xff":
        i = 2
        while i < len(raw):
            marker = raw[i + 1]
            length = int.from_bytes(raw[i + 2:i + 4], "big")
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                return "image/jpeg", int.from_bytes(raw[i + 7:i + 9], "big"), int.from_bytes(raw[i + 5:i + 7], "big")
            i += 2 + length
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png", int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        chunk = raw[12:16]
        if chunk == b"VP8X":
            return "image/webp", 1 + int.from_bytes(raw[24:27], "little"), 1 + int.from_bytes(raw[27:30], "little")
        if chunk == b"VP8L":
            bits = int.from_bytes(raw[21:25], "little")
            return "image/webp", (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if chunk == b"VP8 ":
            return "image/webp", int.from_bytes(raw[26:28], "little") & 0x3FFF, int.from_bytes(raw[28:30], "little") & 0x3FFF
    raise ValueError("portrait must be a JPEG, PNG or WebP file")


def header_columns(portrait, cutout, width, fetch):
    """(width of the right side, its left edge, width of the text on the left)."""
    if cutout:
        box_x = W - M - 12 - width
        return width, box_x, box_x - 12 - IX
    side_w = 330 if portrait else (300 if fetch else 0)
    box_x = W - PX - side_w
    return side_w, box_x, (box_x + (40 if portrait else -30) - IX) if side_w else IW


def header_errors(cfg):
    """The images of the header, which must exist before anything is requested, and the typed lines."""
    yield from portrait_errors(cfg)
    portrait, width = cfg.get("portrait"), cfg.get("portrait_width")
    room = None
    if portrait and isinstance(portrait, str) and isinstance(width, (int, float)):
        try:
            cutout = image_info((ctx.root / portrait).read_bytes())[0] != "image/jpeg"
        except (OSError, ValueError, IndexError):
            pass  # already said
        else:
            room = header_columns(portrait, cutout, width, None)[2] - 20 - 14  # the longest prompt of a theme
    yield from typing_errors(cfg.get("typing"), room)


def portrait_errors(cfg):
    portrait, frames, width = cfg.get("portrait"), cfg.get("portrait_frames"), cfg.get("portrait_width")
    if not portrait or not isinstance(portrait, str):
        return
    if not (ctx.root / portrait).is_file():
        yield "portrait", f"portrait: there is no file {portrait!r} in {ctx.root}."
    else:
        try:
            mime = image_info((ctx.root / portrait).read_bytes())[0]
        except (ValueError, IndexError):
            yield "portrait", f"portrait: {portrait!r}: portrait must be a JPEG, PNG or WebP file."
        else:
            if mime != "image/jpeg" and width is None:
                yield "portrait_width", "portrait_width: a transparent portrait needs a width; use a number or leave it out."
    if frames and isinstance(frames, str):
        if not (ctx.root / frames).is_file():
            yield "portrait_frames", f"portrait_frames: there is no file {frames!r} in {ctx.root}."
            return
        try:
            anim = json.loads((ctx.root / frames).read_text(encoding="utf-8-sig"))
            valid = anim["frame_w"] > 0 and anim["frame_h"] > 0 and sum(anim["durations"]) > 0
        except (ValueError, KeyError, TypeError):
            valid = False
        if not valid:
            yield "portrait_frames", f"portrait_frames: {frames!r} is not a JSON written by scripts/frames.py."


def header_title(cfg):
    name, handle = cfg["name"], ctx.login
    if ctx.theme == "crt":
        return name.upper()
    return {"terminal": f"{handle.lower()}@{ctx.host}: ~", "editor": "README.md", "vim": "README.md",
            "notebook": "profile.ipynb", "ide": handle.lower(), "browser": f"github.com/{handle}",
            "sql": f"{handle}@db: profile", "git": "git log — profile", "handheld": "PLAYER 1",
            "classic": f"{ctx.text['about']} {name}"}.get(ctx.theme, name)


def build_header(cfg):
    """Text on the left; on the right an illustration (portrait) or a neofetch-style panel (fetch).

    A JPEG portrait fills the right side and fades into the window. A PNG or WebP keeps its
    transparency and is drawn as a cutout standing on the bottom edge, so it suits both themes.
    """
    top, handle = PX, ctx.login
    portrait, fetch = cfg["portrait"], cfg["fetch"] or []
    pic, cutout, anim = None, False, None
    if portrait:
        raw = (ctx.root / portrait).read_bytes()
        mime, pw, phh = image_info(raw)
        if cfg["portrait_frames"]:  # sprite sheet from scripts/frames.py: one frame is the visible size
            anim = json.loads((ctx.root / cfg["portrait_frames"]).read_text(encoding="utf-8-sig"))
            pw, phh = anim["frame_w"], anim["frame_h"]
        pic, cutout = (raw, mime, pw, phh), mime != "image/jpeg"
    side_w, box_x, text_w = header_columns(portrait, cutout, cfg["portrait_width"], fetch)
    name_size = 38
    bio = wrap(cfg["bio"], 13, text_w - 20)
    pills, pill_rows = layout_chips(cfg["pills"], IX, IX + text_w - 20, size=12.5, pad=12, gap=8)
    typing, shape = cfg["typing"], cfg["header_style"]
    lift = 14 if shape != "default" and ctx.theme == "classic" else 0  # no line over the name: less air there
    typing_y = top + 138 - lift  # under the role
    bio_y = top + 140 - lift + (26 if typing else 0)
    near = bio_y - 10  # with a band: its edge, at the point closest to the text
    if shape != "default":
        bio_y = near + BAND_EXTENT[shape] + 26
    pills_y = bio_y + (len(bio) - 1) * 19 + 14
    ph = pills_y + pill_rows * 34 - 6 + 24 - top
    if fetch:
        ph = max(ph, 52 + len(fetch) * 21 + 36)
    h = top + ph + 16 + M
    band_defs = band_body = band_rules = ""
    if shape != "default":
        left, right = band_sides()
        if fetch and not pic:  # the panel keeps the plain window, where its colors can be read
            right = box_x - 14
        band_defs, band_body = band(shape, left, right, M + (23 if ctx.theme == "classic" else BAR), near)
        band_rules = banner_css()
    defs, body = shell(W, h, header_title(cfg), band_body, near + BAND_EXTENT[shape] if band_body else 0)
    defs += band_defs
    recolor = ""
    if pic and retro():  # luminance mapped to the theme's palette
        if ctx.theme == "handheld":
            chan = list(zip(*[[int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] for c in HANDHELD]))
            funcs = "".join(f'<feFunc{ch} type="discrete" tableValues="{" ".join(f"{v:.3f}" for v in chan[k])}"/>'
                            for k, ch in enumerate("RGB"))
            defs += ('<filter id="pal" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="0"/>'
                     f'<feComponentTransfer>{funcs}</feComponentTransfer></filter>')
        else:
            r, g, b = (int(phosphor()[i:i + 2], 16) / 255 for i in (1, 3, 5))
            rows = " ".join(f"{.2126 * c:.3f} {.7152 * c:.3f} {.0722 * c:.3f} 0 0" for c in (r, g, b))
            defs += (f'<filter id="pal" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" '
                     f'values="{rows} 0 0 0 1 0"/></filter>')
        recolor = ' filter="url(#pal)"'
    if cutout:
        raw, mime, pw, phh = pic
        img_w = side_w
        img_h = img_w * phh / pw
        avail = h - M - (M + BAR + 6)  # below the title bar, down to the frame edge
        if img_h > avail:
            img_h, img_w = avail, avail * pw / phh
        img_w = round(img_w)  # whole pixels, so each animation step lands exactly on a frame
        img_h = img_w * phh / pw
        x, y = W - M - 12 - img_w, h - M - img_h
        href = f"data:{mime};base64,{base64.b64encode(raw).decode()}"
        if anim:
            # The sheet slides left one frame per step inside a frame-sized window. CSS animations
            # run in SVG shown as <img>, which is how GitHub displays README images.
            durs = anim["durations"]
            total, start, keys = sum(durs), 0, []
            for i, d in enumerate(durs):
                keys.append(f"{start / total * 100:.3f}%{{transform:translateX({-i * img_w}px)}}")
                start += d
            keys.append(f"100%{{transform:translateX({-(len(durs) - 1) * img_w}px)}}")
            defs += f'<clipPath id="sc"><rect x="{x}" y="{y:.2f}" width="{img_w}" height="{img_h:.2f}"/></clipPath>'
            body += (
                f"<style>.sp{{animation:sp {total}ms steps(1,end) infinite}}@keyframes sp{{{''.join(keys)}}}"
                "@media (prefers-reduced-motion:reduce){.sp{animation:none}}</style>"
                f'<g clip-path="url(#fc)"><g clip-path="url(#sc)"{recolor}><image class="sp" href="{href}" x="{x}" y="{y:.2f}" '
                f'width="{img_w * len(durs)}" height="{img_h:.2f}" preserveAspectRatio="none"/></g></g>'
            )
        else:
            body += (
                f'<g clip-path="url(#fc)"{recolor}><image href="{href}" '
                f'x="{x}" y="{y:.0f}" width="{img_w}" height="{img_h:.0f}"/></g>'
            )
    elif pic:
        raw, mime, pw, phh = pic
        img_w, fade, shift = side_w, 130, 50
        iy, ih = M + BAR + 1, h - 2 * M - BAR - 1  # the window area under the title bar
        scaled_w = ih * pw / phh
        shift = min(shift, scaled_w - img_w - (PX - M if band_body else 0))  # a band would show at the right of a narrow image
        defs += (
            f'<clipPath id="pc"><rect x="{M}" y="{iy}" width="{W - 2 * M}" height="{ih}"/></clipPath>'
            f'<linearGradient id="pf" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset="{fade / img_w:.2f}" stop-color="#fff" stop-opacity="1"/></linearGradient>'
            f'<mask id="pm"><rect x="{box_x}" y="{iy}" width="{img_w + 40}" height="{ih}" fill="url(#pf)"/></mask>'
        )
        body += (
            f'<g clip-path="url(#fc)"{recolor}><g clip-path="url(#pc)"><image href="data:{mime};base64,{base64.b64encode(raw).decode()}" '
            f'x="{box_x - shift:.0f}" y="{iy}" width="{scaled_w:.0f}" height="{ih}" preserveAspectRatio="none" mask="url(#pm)"/></g></g>'
        )
    elif fetch:
        fx = box_x + 6
        body += f'<line x1="{box_x - 14}" y1="{top + 26}" x2="{box_x - 14}" y2="{top + ph - 18}" class="sep" stroke-width="1"/>'
        body += t(fx, top + 40, f"{handle.lower()}@{ctx.host}", 13, "ac", "700", mono=True)
        body += t(fx, top + 56, "─" * 22, 11, "t2", mono=True)
        for i, (key, value) in enumerate(fetch):
            y = top + 80 + i * 21
            body += t(fx, y, key, 12.5, "ac", "700", mono=True) + t(fx + 92, y, value, 12.5, "t1", mono=True)
        sy = top + 80 + len(fetch) * 21 - 6
        for i, cls in enumerate(("c-blue", "c-cyan", "c-green", "c-purple", "k1", "k2", "k3", "t2")):
            body += f'<rect x="{fx + i * 24}" y="{sy}" width="20" height="12" rx="2" class="{cls}"/>'
    body += '<g class="bnr">' if band_body else ""

    def sized(text, size):
        """size, or less on a band: its light text could not be read past the end of it."""
        widest = text_width(text, 1, bold=True, mono=mono())
        return min(size, max(8, int(text_w / widest * 2) / 2)) if band_body and text else size

    if term():
        body += t(IX, top + 40, "$", 13, "ac", "700", mono=True) + t(IX + 16, top + 40, "whoami", 13, "t2", "700", mono=True)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], name_size), "ac", "800", mono=True)
        cursor_x = IX + text_width(cfg["name"], sized(cfg["name"], name_size), mono=True) * 0.92 + 8
        if not typing:  # the cursor is where the text is being typed
            body += f'<rect x="{cursor_x:.0f}" y="{top + 58}" width="16" height="32" class="ac" fill-opacity=".85"/>'
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 15), "t1", "600", mono=True)
    elif ctx.theme == "editor":
        body += t(IX, top + 40, "// whoami", 13, "cm", mono=True)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], 36), "fn", "700", mono=True)
        body += t(IX, top + 112, f'"{cfg["role"]}"', sized(cfg["role"] + "  ", 14), "str", mono=True)
    elif ctx.theme == "browser":
        body += t(IX, top + 40, "@" + handle.lower(), 12.5, "t2", "600")
        nw = len(cfg["name"]) * sized(cfg["name"], 36) * 0.54
        body += f'<rect x="{IX - 5}.5" y="{top + 53}.5" width="{nw + 10:.0f}" height="40" rx="2" class="insp" stroke-width="1" stroke-dasharray="3 2"/>'
        body += t(IX, top + 84, cfg["name"], sized(cfg["name"], 36), "t1", "700")
        body += t(IX, top + 110, cfg["role"], sized(cfg["role"], 15), "ac", "600")
    elif ctx.theme == "sql":
        body += code(IX, top + 40, [("db> ", "ac"), ("SELECT ", "kw"), ("name, role ", "t1"), ("FROM ", "kw"), ("me;", "t1")], 13)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], name_size - 2), "ac", "800", mono=True)
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 15), "t1", "600", mono=True)
    elif ctx.theme == "git":
        body += code(IX, top + 40, [("commit ", "t2"), (short_hash(handle), "hash"), (" (", "ref"), ("HEAD -> ", "head"), ("main", "br"), (")", "ref")], 13)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], name_size - 2), "ac", "800", mono=True)
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 15), "t1", "600", mono=True)
    elif ctx.theme == "ide":
        body += t(IX, top + 40, "/** whoami */", 13, "cm", mono=True)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], 36), "fn", "700", mono=True)
        body += t(IX, top + 112, f'"{cfg["role"]}"', sized(cfg["role"] + "  ", 14), "str", mono=True)
    elif ctx.theme == "vim":
        body += t(IX, top + 40, ":e README.md", 13, "t2", "700", mono=True)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], name_size), "ac", "800", mono=True)
        if not typing:  # on a band the text is as light as the cursor: only its outline
            body += f'<rect x="{IX}" y="{top + 98}" width="9" height="18" class="{"bo" if band_body else "ac"}" fill-opacity=".85"/>'
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 15), "t1", "600", mono=True)
    elif ctx.theme == "notebook":
        body += t(IX, top + 40, "[*]:", 12.5, "t2", mono=True) + t(IX + 40, top + 40, "%whoami", 12.5, "kw", "700", mono=True)
        body += t(IX, top + 84, cfg["name"], sized(cfg["name"], 36), "t1", "700")
        body += t(IX, top + 110, cfg["role"], sized(cfg["role"], 15), "ac", "600")
    elif ctx.theme == "handheld":
        body += t(IX, top + 40, "▶ START", 12.5, "t2", "700", mono=True, extra='letter-spacing="2"')
        body += t(IX, top + 84, cfg["name"], sized(cfg["name"], 32), "t1", "800", mono=True)
        body += t(IX, top + 110, cfg["role"], sized(cfg["role"], 14), "ac", "700", mono=True)
    elif ctx.theme == "crt":
        body += t(IX, top + 40, "READY.", 16, "t2", mono=True)
        # the cursor is a tspan, so it follows the name whatever font the viewer has
        name = t(IX, top + 86, cfg["name"], sized(cfg["name"], 40), "ac", "700", mono=True)
        body += name if typing else name[:-7] + '<tspan class="cur">█</tspan></text>'
        body += "" if typing else (
            "<style>.cur{animation:cur 1.1s linear infinite}"  # CSS, so reduced motion can stop it
            "@keyframes cur{0%,33.333%{fill-opacity:1}66.667%,100%{fill-opacity:0}}"
            "@media (prefers-reduced-motion:reduce){.cur{animation:none}}</style>")
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 17), "t1", mono=True)
    elif ctx.theme == "classic":
        body += t(IX, top + 82 - lift, cfg["name"], sized(cfg["name"], 32), "t1", "700")
        body += t(IX, top + 110 - lift, cfg["role"], sized(cfg["role"], 15), "ac", "700")
    else:  # win11, macos
        body += t(IX, top + 40, "@" + handle.lower(), 12.5, "t2", "600")
        body += t(IX, top + 84, cfg["name"], sized(cfg["name"], 36), "t1", "600" if ctx.theme == "win11" else "700")
        body += t(IX, top + 110, cfg["role"], sized(cfg["role"], 15), "ac", "600")
    if typing:
        size = typed_size(typing, {"crt": 17, "handheld": 14}.get(ctx.theme, 15), text_w - 20)
        by_role = ctx.theme in ("win11", "macos", "browser", "notebook", "classic")  # their role has the accent
        body += typed_text(IX, typing_y, typing, size, "t1", None if by_role else "600")
    body += "</g>" if band_body else ""
    for i, line in enumerate(bio):
        body += t(IX, bio_y + i * 19, line, 14 if ctx.theme == "crt" else 13, "t1" if ctx.theme in ("classic", "handheld", "crt") else "t2",
                  mono=ctx.theme in ("vim", "crt", "sql"))
    body += draw_chips(pills, pills_y + 2, h=28, row_gap=6, size=12.5, pill=True, tcls="ac")
    return {"header.svg": svg(W, h, f"{cfg['name']}: {cfg['role']}", body, defs, band_rules)}


HEADER_ALT_LIMIT = 450  # characters, with the typed lines; the quality report warns over 500


def header_readme(cfg):
    alt = f"{cfg['name']}: {cfg['role']}. {cfg['bio']}"
    for i, line in enumerate(cfg["typing"]):  # as many as fit in a text that is still short to listen to
        more = (" · " if i else " ") + " ".join(line.split())
        if len(alt) + len(more) > HEADER_ALT_LIMIT:
            break
        alt += more
    return [image("header.svg", alt)]


HEADER_CARD = Card(
    id="header",
    name="Header",
    build=build_header,
    readme=header_readme,
    check=header_errors,
    options={
        "name": {"type": "string", "description": "Display name."},
        "role": {"type": "string", "description": "One line under the name."},
        "bio": {"type": "string", "description": "Two or three short sentences, about 180 characters."},
        "pills": {"type": "array", "items": {"type": "string"}, "description": "4 to 6 short tags under the bio."},
        "header_style": {"type": "string", "enum": list(HEADER_STYLES), "default": "default",
                         "description": "Band behind the name with a gradient of the theme's accent: wave, slice or "
                                        "rounded. default draws none."},
        "typing": {"type": "array", "default": [], "maxItems": TYPING_LINES,
                   "items": {"type": "string", "pattern": r"^[^\x00-\x1f]*[^\s\x00-\x1f][^\x00-\x1f]*$"},
                   "description": "Short lines, 40 characters at most, typed one at a time under the role. With reduced "
                                  "motion only the first one is shown."},
        "portrait": {"type": ["string", "null"], "default": None,
                     "description": "Image for the right side: a path from the root of the repository."},
        "portrait_frames": {"type": ["string", "null"], "default": None,
                            "description": "JSON of scripts/frames.py: animates the portrait, a sprite sheet."},
        "portrait_width": {"type": ["number", "null"], "default": 380, "description": "Width in px of a transparent portrait."},
        "fetch": {"type": ["array", "null"], "default": [],
                  "items": {"type": "array", "items": {"type": ["string", "number"]}, "minItems": 2, "maxItems": 2},
                  "description": "[key, value] rows of the info panel, used without a portrait."},
    },
)


# ───────────────────────── profilestudio/cards/links.py ─────────────────────────
# Contact and social links: a row of small buttons under the header, one image per link.
#
# GitHub shows an SVG as <img>, where links do nothing, so README.md wraps each image in its own <a>.
# The generic icons are original drawings. See openspec/changes/archive/2026-12-23-add-social-links/design.md.

# type -> (name of the service, or None when STRINGS has it as link_<type>; generic icon or None)
LINK_TYPES = {
    "website": (None, "globe"), "blog": (None, "page"), "email": (None, "mail"), "rss": ("RSS", "rss"),
    "portfolio": (None, "briefcase"), "link": (None, "chain"),
    "linkedin": ("LinkedIn", "briefcase"),  # simple-icons removed its logo: never imitate it
    "github": ("GitHub", None), "gitlab": ("GitLab", None), "codeberg": ("Codeberg", None), "x": ("X", None),
    "bluesky": ("Bluesky", None), "mastodon": ("Mastodon", None), "threads": ("Threads", None),
    "facebook": ("Facebook", None), "instagram": ("Instagram", None), "tiktok": ("TikTok", None),
    "youtube": ("YouTube", None), "twitch": ("Twitch", None), "discord": ("Discord", None),
    "telegram": ("Telegram", None), "whatsapp": ("WhatsApp", None), "reddit": ("Reddit", None),
    "stackoverflow": ("Stack Overflow", None), "devto": ("DEV", None), "medium": ("Medium", None),
    "hashnode": ("Hashnode", None), "substack": ("Substack", None), "kaggle": ("Kaggle", None),
    "orcid": ("ORCID", None), "npm": ("npm", None), "nuget": ("NuGet", None), "kofi": ("Ko-fi", None),
    "patreon": ("Patreon", None), "buymeacoffee": ("Buy Me a Coffee", None),
}
LINK_SLUGS = {"devto": "devdotto"}  # where the simple-icons slug is not the type

# Original drawings on a 24 x 24 box. Solid parts go clockwise and holes the other way.
LINK_ICONS = {
    "globe": "M12 2a10 10 0 1 1 0 20a10 10 0 1 1 0-20zM12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16z"
             "M12 2a5 10 0 1 1 0 20a5 10 0 1 1 0-20zM12 4a3 8 0 1 0 0 16a3 8 0 1 0 0-16zM3 11h18v2H3z",
    "page": "M5 2h10l5 5v15H5zM8 6v2h5V6zM8 10v2h8v-2zM8 14v2h8v-2z",
    "mail": "M2 4h20v16H2zM4 8v10h16V8l-8 5zM5.2 6L12 10.2L18.8 6z",
    "rss": "M6 15a3 3 0 1 1 0 6a3 3 0 1 1 0-6zM3 9c6.6 0 12 5.4 12 12h-3.5c0-4.7-3.8-8.5-8.5-8.5z"
           "M3 2.5c10.2 0 18.5 8.3 18.5 18.5H18c0-8.3-6.7-15-15-15z",
    "briefcase": "M8 7V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v3h-2V4h-4v3zM4 7h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4"
                 "a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2zM2 12.5V14h20v-1.5z",
    "chain": "M10 6H7a6 6 0 0 0 0 12h3v-2.6H7a3.4 3.4 0 0 1 0-6.8h3zM14 6h3a6 6 0 0 1 0 12h-3v-2.6h3"
             "a3.4 3.4 0 0 0 0-6.8h-3zM8 10.7h8v2.6H8z",
}

LINK_MARK = "<metadata>profilestudio:link</metadata>"  # only files with it are ever deleted
LINK_FILE = re.compile(r"social-[a-z]+(-\d+)?\.svg")
LINK_HEIGHT = 28  # of the button; the image adds the margin of every card
LINK_ICON_SIZE = 14
LINK_FONT_SIZE = 12
LINK_LABEL_WIDTH = 180  # longer labels are cut


class Link(NamedTuple):
    kind: str
    url: str
    label: str  # "" when profile.json gives none
    file: str


def link_character_allowed(c, spaces):
    """No control, separator, surrogate or unassigned character; with spaces, a plain space passes."""
    if c == " ":
        return spaces
    category = unicodedata.category(c)
    return category[0] not in "CZ" or (spaces and c in "\u200c\u200d")  # joiners of emoji and scripts


def link_destination(url):
    """What the URL opens, for people: the address of a mailto:, else host and path. None if unsafe."""
    if not all(link_character_allowed(c, False) for c in url):
        return None  # browsers drop some of them before reading the scheme
    try:
        parts = urlsplit(url)
        host = parts.hostname
        parts.port  # raises on a port that is not a number
    except ValueError:
        return None
    if parts.scheme == "mailto":  # urlsplit writes the scheme in lower case
        address = unquote(parts.path)
        return address if re.fullmatch(r"[^@\s]+@[^@\s]+", address) else None
    if parts.scheme == "https" and url[6:8] == "//" and host:
        return (parts.netloc.rsplit("@", 1)[-1] + parts.path).rstrip("/")
    return None


def link_errors(cfg):
    """What is wrong with "links", as (path, message) pairs."""
    links = cfg.get("links")
    if not isinstance(links, list):
        yield "links", 'links: use a list, such as [{"type": "website", "url": "https://example.com"}].'
        return
    for i, entry in enumerate(links):
        where = f"links[{i}]"
        shape = f'{where}: use {{"type": ..., "url": ..., "label": ...}} (label is optional), not {entry!r}.'
        if not isinstance(entry, dict):
            yield where, shape
            continue
        kind, url, label = entry.get("type"), entry.get("url"), entry.get("label")
        for key in entry:
            if key not in ("type", "url", "label") and not key.startswith("_"):
                yield f"{where}.{key}", shape + suggestion(key, ("type", "url", "label"))
        if not isinstance(kind, str) or kind not in LINK_TYPES:
            yield f"{where}.type", (f"{where}: unknown type {kind!r}; use one of: {', '.join(LINK_TYPES)}."
                                    f"{suggestion(kind, LINK_TYPES)}")
        else:
            where += f" ({kind})"
        if not isinstance(url, str) or link_destination(url) is None:
            yield f"links[{i}].url", (f"{where}: {url!r} is not allowed; use an https:// URL or "
                                      "mailto:you@example.com, without spaces.")
        if label is not None and not (isinstance(label, str) and label.strip()
                                      and all(link_character_allowed(c, True) for c in label)):
            yield f"links[{i}].label", f"{where}: the label must be one line of text, not {label!r}."


def profile_links(links):
    """The links of profile.json, already checked by link_errors(), with the file of each."""
    out, seen = [], {}
    for entry in links:
        kind, label = entry["type"], entry.get("label")
        seen[kind] = seen.get(kind, 0) + 1
        number = f"-{seen[kind]}" if seen[kind] > 1 else ""
        out.append(Link(kind, entry["url"], (label or "").strip(), f"social-{kind}{number}.svg"))
    return out


def link_name(link):
    return link.label or LINK_TYPES[link.kind][0] or ctx.text[f"link_{link.kind}"]


def link_alt(link):
    return f"{link_name(link)}: {link_destination(link.url)}"


def link_text_width(text):
    return icon_chip_text_width(text, LINK_FONT_SIZE, mono=ctx.theme in ("vim", "crt", "sql"))


def link_button(link, icon):
    """One button in the window colors of the theme."""
    text = link_name(link)
    if link_text_width(text) > LINK_LABEL_WIDTH:
        # three dots, not "…": its width differs too much between fonts to be estimated
        while text and link_text_width(text + "...") > LINK_LABEL_WIDTH:
            text = text[:-1]
        text = text.rstrip() + "..."
    mono = ctx.theme in ("vim", "crt", "sql")
    pad, gap, h = 11, 7, LINK_HEIGHT
    # proportional widths are the widest of the theme's fonts, so less padding goes after the text
    right = pad if mono or ctx.theme == "handheld" else pad - 2
    w = round(pad + LINK_ICON_SIZE + gap + link_text_width(text) + right)
    rx = {"terminal": 6, "editor": 3, "classic": 0, "win11": 6, "macos": h // 2, "ide": 6, "vim": 3,
          "notebook": 3, "handheld": 2, "crt": 4, "browser": 8, "sql": 0, "git": 6}[ctx.theme]
    defs = f'<clipPath id="fc"><rect x="{M}" y="{M}" width="{w}" height="{h}" rx="{rx}"/></clipPath>'
    if ctx.theme == "classic":  # a raised button
        body = f'<rect x="{M}" y="{M}" width="{w}" height="{h}" class="frame"/>' + bevel(M, M, w, h)
    else:
        sw = 2 if ctx.theme == "handheld" else 1
        body = (f'<rect x="{M + 0.5}" y="{M + 0.5}" width="{w - 1}" height="{h - 1}" rx="{rx}" class="frame" '
                f'stroke-width="{sw}"/>')
    body += icon_mark(icon, M + pad, M + (h - LINK_ICON_SIZE) / 2, "ac", LINK_ICON_SIZE)
    body += t(M + pad + LINK_ICON_SIZE + gap, M + h / 2 + 4.2, text, LINK_FONT_SIZE, "t1", mono=mono)
    return svg(w + 2 * M, h + 2 * M, link_alt(link), LINK_MARK + body, defs)


def build_links(cfg):
    links = profile_links(cfg["links"])
    brands = [LINK_SLUGS.get(k.kind, k.kind) for k in links if not LINK_TYPES[k.kind][1]]
    logos = load_icons(brands) if brands else {}  # generic icons need no network
    out = {}
    for link in links:
        generic = LINK_TYPES[link.kind][1]
        slug = LINK_SLUGS.get(link.kind, link.kind)
        icon = None if generic else logos.get(slug)
        if not icon:  # also a logo that could not be had
            drawing = generic or "chain"
            icon = Icon(drawing, "", LINK_ICONS[drawing])
        out[link.file] = link_button(link, icon)
    return out


def links_readme(cfg):
    """One <a> per line, with nothing but the image inside: GitHub would underline a space there."""
    links = profile_links(cfg["links"])
    if not links:
        return []
    height = LINK_HEIGHT + 2 * M
    row = [f'<a href="{esc(k.url)}" title="{esc(link_alt(k))}"><img src="{src(k.file)}" height="{height}" '
           f'alt="{esc(link_alt(k))}" title="{esc(link_alt(k))}"></a>' for k in links]
    return ['<p align="center">', *row, "</p>"]


def remove_stale_links(written):
    """Deletes the buttons of links that are gone: only files that carry the mark of this card."""
    for file in ctx.assets.glob("social-*.svg"):
        if file.name in written or not LINK_FILE.fullmatch(file.name) or not file.is_file():
            continue
        if LINK_MARK.encode() in file.read_bytes():
            file.unlink()
            print(f"  removed assets/{file.name}")


LINKS_CARD = Card(
    id="links",
    name="Links",
    build=build_links,
    readme=links_readme,
    check=link_errors,
    options={
        "links": {
            "type": "array", "default": [],
            "description": "Contact and social links, shown as buttons under the header. An email "
                           "address written here is public.",
            "items": {"type": "object", "required": ["type", "url"], "additionalProperties": False,
                      "patternProperties": {"^_": {}},
                      "properties": {
                          "type": {"type": "string", "enum": list(LINK_TYPES),
                                   "description": "The service; it chooses the icon and the default name."},
                          "url": {"type": "string", "pattern": r"^([Hh][Tt][Tt][Pp][Ss]://|[Mm][Aa][Ii][Ll][Tt][Oo]:)\S+$",
                                  "description": "https:// or mailto: only."},
                          "label": {"type": ["string", "null"], "description": "Name on the button."}}},
        },
    },
)


# ───────────────────────── profilestudio/cards/signal.py ─────────────────────────
# Profile signal: up to four numbers from GitHub, each on its tile, and an optional level.

TILE_COLORS = ("c-blue", "c-cyan", "c-purple", "c-green")
TILE_METRICS = ("repos", "contributions", "prs", "stars", "followers", "production", "reviews", "issues",
                "discussions_answered", "merged_pr_ratio", "contributed_to", "contributions_all_time")


def tile_errors(cfg):
    """What is wrong with "tiles", as (path, message) pairs."""
    tiles = cfg.get("tiles")
    if not isinstance(tiles, list):
        return
    for i, tile_key in enumerate(tiles):
        if tile_key not in TILE_METRICS:
            yield f"tiles[{i}]", (f"tiles: unknown {[tile_key]}; use {', '.join(TILE_METRICS)}."
                                  f"{suggestion(tile_key, TILE_METRICS)}")
    if len(tiles) > len(TILE_COLORS):
        yield "tiles", f"tiles: {len(tiles)} were given, at most {len(TILE_COLORS)} fit."


def tile_value(key, value):
    """(text of the tile, fraction of its bar or None for no bar)."""
    if key == "merged_pr_ratio":
        return ("—", None) if value is None else (f"{value}%", value / 100)
    text = f"{value // 100000 / 10}M" if value >= 1_000_000 else str(value)
    return text, value / milestone(value)


def milestone(v):
    for m in (10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000, 250000, 500000, 1000000):
        if v <= m:
            return m
    return v


def keep_date(name, content):
    """content, or the stored card when only the date differs: "Updated" is the day the card last
    changed, so a run that finds the same numbers leaves the repository as it is."""
    path = ctx.assets / name
    if not path.is_file():
        return content
    stored = path.read_text(encoding="utf-8")
    date = re.compile(re.escape(esc(ctx.text["updated"])) + " [^<]*")
    return stored if date.sub("", stored) == date.sub("", content) else content


def build_signal(cfg, metrics):
    metrics = dict(metrics, production=sum(1 for p in cfg["projects"] if p["kind"] == "prod"))
    tiles = [(ctx.text[f"tile_{k}"], *tile_value(k, metrics[k]), TILE_COLORS[i]) for i, k in enumerate(cfg["tiles"])]
    top, ph = PX, 218
    h = top + ph + 16 + M
    defs, body = shell(W, h, title=window_title("signal", ctx.text["sig_title"], "profile — signal"))
    body += titles(top, ctx.text["sig_title"], ctx.text["sig_sub"], ctx.text["sig_cmd"],
                   ident="profileSignal", name="signal", cell=1)
    gap = 14
    tw = (IW - 3 * gap) / 4
    for i, (label, value, frac, color) in enumerate(tiles):
        x, y = IX + i * (tw + gap), top + 78
        body += tile(x, y, tw, 104)
        body += t(x + 18, y + 28, label.upper(), 10.5 if retro() else 11, "t2", "700",
                  extra=f'letter-spacing="{0.4 if mono() else 1}"', mono=mono())
        weight = "700" if ctx.theme in ("win11", "macos") else "800"
        body += t(x + 18, y + 70, value, 36, color, weight, mono=mono())
        if frac is not None:
            body += bar(x + 18, y + 84, tw - 36, 8, frac, cls=color)
    updated = f"{ctx.text['updated']} {fmt_full(ctx.today)}"
    if ctx.theme == "sql":
        updated = f"{len(tiles)} rows in set (0.01 sec) · {updated}"
    body += t(W - IX, top + ph - 10, updated, 10.5, "t2", anchor="end", mono=mono())
    title = f"{ctx.text['sig_title']}: " + ", ".join(f"{v} {k}" for k, v, *_ in tiles)
    if cfg["level"]:
        level = ctx.text["level"].format(n=metrics["level"])
        body += t(IX, top + ph - 10, level, 12, "ac", "700", mono=mono())
        title += f", {level}"
    return {"profile-signal.svg": keep_date("profile-signal.svg", svg(W, h, title, body, defs))}


def signal_readme(cfg):
    return [image("profile-signal.svg", ctx.text["sig_title"])]


SIGNAL_CARD = Card(
    id="signal",
    name="Profile signal",
    build=build_signal,
    readme=signal_readme,
    data=("metrics",),
    check=tile_errors,
    options={
        "tiles": {"type": "array", "maxItems": 4,
                  "items": {"type": "string", "enum": list(TILE_METRICS)},
                  "default": ["repos", "contributions", "prs", "production"],
                  "description": "The four numbers. production counts the projects whose kind is prod."},
        "level": {"type": ["boolean", "null"], "default": False,
                  "description": "true adds an overall level from 1 to 10, computed from public activity."},
    },
)


# ───────────────────────── profilestudio/cards/projects.py ─────────────────────────
# Selected work: one narrow card per featured project, drawn in pairs. A featured item is a repository or a gist.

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


# ───────────────────────── profilestudio/cards/notable.py ─────────────────────────
# Notable contributions: public repositories of other owners the user contributed to, by stars.
#
# Off by default. The idea comes from the notable plugin of metrics (MIT).
# See openspec/changes/archive/2026-12-24-add-notable-contributions-card/design.md.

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


def build_notable(cfg, external):
    rows = notable_rows(cfg, external)
    if not rows:  # no contributions elsewhere, or turned off: the image of an earlier run goes
        remove_own(NOTABLE_FILE, NOTABLE_MARK)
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
    if cfg["notable_contributions"] in (None, False):
        return []
    return own_image(NOTABLE_FILE, NOTABLE_MARK)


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


# ───────────────────────── profilestudio/cards/languages.py ─────────────────────────
# Language stack: the languages of the public repositories, weighted by code.
#
# "languages_layout" draws the same figures as bars, in two columns or as a donut. The idea of offering
# layouts comes from github-readme-stats (MIT). See openspec/changes/archive/2026-12-24-add-language-layouts/design.md.

LANG_LAYOUTS = ("bars", "compact", "donut")
LANG_TOP = 6  # languages listed by name
DONUT_RADIUS = 82  # outer radius
DONUT_WIDTHS = {"editor": 24, "vim": 22, "sql": 22, "notebook": 24, "win11": 30, "macos": 34, "browser": 30}
DONUT_BLOCKS = {"terminal": 48, "git": 48, "classic": 36}  # block ring, like their segmented bars
DONUT_PIXEL = 8  # side of a cell of the pixel ring (handheld, crt)
DONUT_PIXEL_LEAST = 16  # degrees of the smallest slice there, so that some pixels survive the blank lines
# handheld has four greens, one of them the background: the slices take turns with the darkest and a
# light one, and the third is for a last slice that would meet the first in the same tone.
HANDHELD_SHADES = (HANDHELD[0], "#5f7f12", HANDHELD[1])
# crt has one color: neighbors differ in brightness too.
CRT_SHADES = (1, 0.45, 0.75, 0.3, 0.9, 0.55, 0.65)
SQUARE_SWATCH = ("terminal", "classic", "git", "handheld", "crt", "sql")


def share_text(frac):
    """Whole percent that never says 0% of a language that is there, nor 100% of one that has company."""
    if frac < 0.005:
        return "<1%"
    if 0.995 <= frac < 1:
        return ">99%"
    return f"{frac * 100:.0f}%"


def lang_name(name):
    """name: None for the languages after the first LANG_TOP, added up."""
    return ctx.text["lang_other"] if name is None else LANG_LABELS.get(name, name)


def handheld_shade(index, count):
    """The tone of one of count slices: never that of its neighbors, around the ring included."""
    if count % 2 and count > 1 and index == count - 1:
        return HANDHELD_SHADES[2]
    return HANDHELD_SHADES[index % 2]


def lang_paint(name, index, count=0):
    """The fill of the slice and the swatch of one language. count: the slices of the donut, 0 elsewhere."""
    shade, own = "", name in ctx.overrides.get("languages", {})
    if ctx.theme == "handheld" and count and not own:
        return f'fill="{handheld_shade(index, count)}"'
    if ctx.theme == "crt" and not own:
        shade = f' fill-opacity="{CRT_SHADES[index % len(CRT_SHADES)]}"'
    if name is None:  # the muted color of the theme
        return 'class="t2"' + shade
    return f'fill="{lang_color(name)}"{shade}'


def swatch(x, y, name, index, count=0):
    """The mark of a language, centered on x, y."""
    if ctx.theme in SQUARE_SWATCH:
        return f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" {lang_paint(name, index, count)}/>'
    return f'<circle cx="{x}" cy="{y}" r="5" {lang_paint(name, index, count)}/>'


def portions(shares, units, least):
    """Splits units in proportion to shares, none below least, so that the small ones can be seen."""
    small = set()
    while True:
        free = units - least * len(small)
        rest = sum(share for i, share in enumerate(shares) if i not in small)
        more = {i for i, share in enumerate(shares) if i not in small and share / rest * free < least}
        if not more:
            return [least if i in small else share / rest * free for i, share in enumerate(shares)]
        small |= more


def whole_portions(shares, units, least):
    """portions() in whole units that still add up to units (largest remainder)."""
    exact = portions(shares, units, least)
    counts = [int(value) for value in exact]
    for i in sorted(range(len(exact)), key=lambda i: counts[i] - exact[i])[:units - sum(counts)]:
        counts[i] += 1
    return counts


def sector(cx, cy, inner, outer, start, sweep, paint):
    """Part of a ring, filled. Angles in degrees, clockwise from 12 o'clock."""
    def point(radius, angle):
        return (f"{cx + radius * math.sin(math.radians(angle)):.2f} "
                f"{cy - radius * math.cos(math.radians(angle)):.2f}")

    large, end = int(sweep > 180), start + sweep
    return (f'<path d="M{point(outer, start)}A{outer} {outer} 0 {large} 1 {point(outer, end)}'
            f'L{point(inner, end)}A{inner} {inner} 0 {large} 0 {point(inner, start)}Z" {paint}/>')


def whole_ring(cx, cy, inner, outer, paint):
    """A sector cannot go all the way round: two circles, the inner one left empty."""
    circle = lambda r: f"M{cx - r} {cy}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"
    return f'<path d="{circle(outer)}{circle(inner)}" fill-rule="evenodd" {paint}/>'


def pixel_ring(cx, cy, slices):
    """Square pixels around the ring. Between two languages, a blank line from the inner edge to the outer."""
    step, outer, inner = DONUT_PIXEL, DONUT_RADIUS, DONUT_RADIUS - 28
    reach = outer // step + 1
    sweeps = portions([share for _, share in slices], 360, DONUT_PIXEL_LEAST)
    starts = [sum(sweeps[:i]) for i in range(len(sweeps))]
    lines = [(math.sin(math.radians(a)), -math.cos(math.radians(a))) for a in starts] if len(slices) > 1 else []
    cells = [[] for _ in slices]
    for col in range(-reach, reach):
        for row in range(-reach, reach):
            dx, dy = (col + 0.5) * step, (row + 0.5) * step
            if not inner <= math.hypot(dx, dy) <= outer:
                continue
            # within half a pixel of a boundary, and on its side of the center
            if any(dx * x + dy * y > 0 and abs(dx * y - dy * x) <= step / 2 + 1e-6 for x, y in lines):
                continue
            angle = math.degrees(math.atan2(dx, -dy)) % 360
            cells[sum(start <= angle for start in starts) - 1].append((col, row))
    return "".join(
        f'<rect x="{cx + col * step:.0f}" y="{cy + row * step:.0f}" width="{step - 1}" '
        f'height="{step - 1}" {lang_paint(name, i, len(slices))}/>'
        for i, (name, _) in enumerate(slices) for col, row in cells[i])


def ring(cx, cy, slices):
    """The donut of [(name, share)] that add up to 1: pixels, blocks or solid slices, by theme."""
    if retro():
        return pixel_ring(cx, cy, slices)
    outer = DONUT_RADIUS
    inner = outer - DONUT_WIDTHS.get(ctx.theme, 28)
    shares = [share for _, share in slices]
    alone, body, angle = len(slices) == 1, "", 0.0
    if ctx.theme in DONUT_BLOCKS:
        blocks = DONUT_BLOCKS[ctx.theme]
        step = 360 / blocks
        for i, ((name, _), count) in enumerate(zip(slices, whole_portions(shares, blocks, 1))):
            for n in range(count):
                gap = 1.6 + (3 if n == 0 and not alone else 0)  # wider between two languages
                body += sector(cx, cy, inner, outer, angle + gap, step - gap, lang_paint(name, i, len(slices)))
                angle += step
        return body
    if alone:
        return whole_ring(cx, cy, inner, outer, lang_paint(slices[0][0], 0, 1))
    for i, ((name, _), sweep) in enumerate(zip(slices, portions(shares, 360, 5))):
        body += sector(cx, cy, inner, outer, angle + 0.75, sweep - 1.5, lang_paint(name, i, len(slices)))
        angle += sweep
    return body


def bars_layout(top, items):
    body, bx = "", IX + 200
    for i, (name, frac) in enumerate(items):
        y = top + 92 + i * 32
        color = lang_color(name)
        body += f'<circle cx="{IX + 6}" cy="{y - 4}" r="5" fill="{color}"/>'
        body += t(IX + 22, y, LANG_LABELS.get(name, name), 13.5, "t1", "700", mono=mono())
        body += t(IX + 168, y, f"{frac * 100:.0f}%", 13.5, "", "800", anchor="end", extra=f'fill="{color}"', mono=mono())
        body += bar(bx, y - 10, W - IX - bx, 9, frac, color=color)
    return body


def compact_layout(top, items):
    """Two columns, read down the left one first: name and share over a bar."""
    body, gap = "", 32
    width = (IW - gap) // 2
    rows = (len(items) + 1) // 2
    for i, (name, frac) in enumerate(items):
        x = IX + (i // rows) * (width + gap)
        y = top + 92 + (i % rows) * 38
        body += swatch(x + 6, y - 4, name, 0)
        body += t(x + 22, y, fit(lang_name(name), 13.5, width - 90, mono=mono()), 13.5, "t1", "700", mono=mono())
        body += t(x + width, y, share_text(frac), 13.5, "t1", "700", anchor="end", mono=mono())
        body += bar(x, y + 8, width, 9, frac, color=lang_color(name))
    return body


def donut_layout(top, items, height):
    """The ring, with the largest language inside, and a legend in the same order, clockwise."""
    cx, cy = IX + DONUT_RADIUS + 8, top + 80 + height // 2
    body = ""
    if ctx.theme == "classic":  # sunken white panel
        side = 2 * DONUT_RADIUS + 16
        body += tile(cx - side // 2, cy - side // 2, side, side)
    body += ring(cx, cy, items)
    name, frac = items[0]
    body += t(cx, cy + 2, share_text(frac), 20, "t1", "700", "middle", mono=mono())
    body += t(cx, cy + 20, fit(lang_name(name), 11, 92, mono=mono()), 11, "t2", anchor="middle", mono=mono())
    x, right = cx + DONUT_RADIUS + 56, W - IX
    first = cy - (len(items) - 1) * 13 + 5
    for i, (name, frac) in enumerate(items):
        y = first + i * 26
        body += swatch(x + 6, y - 4, name, i, len(items))
        body += t(x + 22, y, fit(lang_name(name), 13.5, right - x - 92, mono=mono()), 13.5, "t1", "700", mono=mono())
        body += t(right, y, share_text(frac), 13.5, "t1", "700", anchor="end", mono=mono())
    return body


def build_languages(cfg, languages):
    layout = cfg["languages_layout"]
    segments = lang_segments(languages, cfg["languages_ignore"])
    ignored = [k for k in sorted(set(cfg["languages_ignore"])) if k in languages]
    items = segments[:LANG_TOP]
    if layout != "bars":
        items = [(name, frac) for name, frac in items if frac > 0]
    if layout == "donut" and items:  # the ring is a whole: what is not named has its own slice
        rest = sum(frac for _, frac in segments[LANG_TOP:])
        if rest > 0:
            items.append((None, rest))

    # ph: height of the card without its margins; bars and the two columns start at top + 92
    height = max(2 * DONUT_RADIUS + 16, len(items) * 26)
    if layout == "bars":
        ph = 92 + (len(items) - 1) * 32 + 28
    elif not items:
        ph = 110
    elif layout == "compact":
        ph = 92 + ((len(items) + 1) // 2 - 1) * 38 + 36
    else:
        ph = 80 + height + 6
    top = PX
    h = top + ph + 16 + M
    defs, body = shell(W, h, title=window_title("languages", ctx.text["lang_title"], "stack — languages"))
    sub = ctx.text["lang_sub"] + (f" ({ctx.text['lang_excl']} {', '.join(ignored)})" if ignored else "")
    body += titles(top, ctx.text["lang_title"], sub, ctx.text["lang_cmd"],
                   ident="languageStack", name="languages", cell=2)
    if layout == "bars":
        body += bars_layout(top, items)
        said = [f"{LANG_LABELS.get(n, n)} {f * 100:.0f}%" for n, f in items]
    else:
        if not items:
            body += t(IX, top + 94, ctx.text["lang_none"], 12.5, "t2", mono=mono())
        elif layout == "compact":
            body += compact_layout(top, items)
        else:
            body += donut_layout(top, items, height)
        said = [f"{lang_name(n)} {share_text(f)}" for n, f in items] or [ctx.text["lang_none"]]
    title = f"{ctx.text['lang_title']}: " + ", ".join(said)
    return {"languages.svg": svg(W, h, title, body, defs)}


def languages_readme(cfg):
    return [image("languages.svg", ctx.text["lang_title"])]


LANGUAGES_CARD = Card(
    id="languages",
    name="Language stack",
    build=build_languages,
    readme=languages_readme,
    section="h_tools",
    data=("languages",),
    options={
        "languages_layout": {
            "type": "string", "enum": list(LANG_LAYOUTS), "default": "bars",
            "description": "Drawing of the language card: \"bars\", \"compact\" (two columns) or \"donut\" "
                           "(with a legend; the languages after the first six are one slice)."},
        "languages_ignore": {
            "type": "array", "items": {"type": "string"}, "default": [],
            "description": "Languages left out of this card and of the project bars. The card says which."},
    },
)


# ───────────────────────── profilestudio/cards/toolkit.py ─────────────────────────
# Toolkit: groups of tools as chips.

def toolkit_errors(cfg):
    mode = cfg.get("toolkit_icons")
    if not (isinstance(mode, bool) or mode == "brand"):
        yield "toolkit_icons", f'toolkit_icons: {mode!r} is not true, false or "brand".{suggestion(mode, ["brand"])}'


def build_toolkit(cfg):
    groups = cfg["toolkit"]
    mode = cfg["toolkit_icons"]
    icons = load_icons([item for g in groups for item in g["items"]]) if mode else {}
    label_w, x0, right = 128, IX, W - IX
    top = PX
    y = top + 84
    rows = []
    for g in groups:
        chips, n = layout_chips(g["items"], x0 + label_w, right, quoted=codey(), icons=icons)
        block_h = n * 30 - 6
        rows.append((g["label"], chips, y, block_h))
        y += block_h + 18
    ph = y - 18 + 16 - top
    h = top + ph + 16 + M
    defs, body = shell(W, h, title=window_title("toolkit", ctx.text["tool_title"]))
    body += titles(top, ctx.text["tool_title"], ctx.text["tool_sub"], ctx.text["tool_cmd"],
                   ident="toolkit", name="toolkit", cell=3)
    for i, (label, chips, ytop, block_h) in enumerate(rows):
        label_cls = {"classic": "t1", "editor": "ty", "ide": "ty"}.get(ctx.theme, "ac")
        body += t(x0, ytop + 16, label, 12.5, label_cls, "700", mono=mono())
        body += draw_chips(chips, ytop)
        if i < len(rows) - 1:
            sy = ytop + block_h + 9
            body += f'<line x1="{x0}" y1="{sy}" x2="{right}" y2="{sy}" class="sep" stroke-width="1" stroke-opacity="0.7"/>'
    if mode == "brand":
        defs += brand_style(icons.values())
    title = f"{ctx.text['tool_title']}: " + "; ".join(f"{g['label']}: {', '.join(g['items'])}" for g in groups)
    return {"toolkit.svg": svg(W, h, title, body, defs)}


def toolkit_readme(cfg):
    return [image("toolkit.svg", "; ".join(g["label"] + ": " + ", ".join(g["items"]) for g in cfg["toolkit"]))]


TOOLKIT_CARD = Card(
    id="toolkit",
    name="Toolkit",
    build=build_toolkit,
    readme=toolkit_readme,
    section="h_tools",
    check=toolkit_errors,
    options={
        "toolkit": {
            "type": "array", "description": "4 to 6 groups of tools.",
            "items": {"type": "object", "required": ["label", "items"],
                      "properties": {
                          "label": {"type": "string", "description": "Name of the group, such as Backend."},
                          "items": {"type": "array", "items": {"type": "string"},
                                    "description": "Tools of the group; each shows its logo when it has one."}}},
        },
        "toolkit_icons": {
            "type": ["boolean", "string"], "enum": [True, False, "brand"], "default": True,
            "description": 'Logo before each tool: true in the color of the text, "brand" in the '
                           "brand color, false for text only.",
        },
    },
)


# ───────────────────────── profilestudio/cards/activity.py ─────────────────────────
# Contribution activity: a year of contributions as a heatmap, with streaks.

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


# ───────────────────────── profilestudio/cards/habits.py ─────────────────────────
# Coding habits: commits by hour and weekday in the user's time zone, and the languages behind them.
#
# Off by default. The idea comes from the habits plugin of metrics (MIT).
# See openspec/changes/archive/2026-12-24-add-habits-card/design.md.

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


# ───────────────────────── profilestudio/cards/achievements.py ─────────────────────────
# Achievements: milestones from public data, each with a level from I to V and a badge per theme.
#
# Off by default. The idea comes from github-profile-trophy and the achievements plugin of metrics (both
# MIT); the artwork, the thresholds and the names are original.
# See openspec/changes/archive/2026-12-24-add-achievements-card/design.md.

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


# ───────────────────────── profilestudio/cards/footer.py ─────────────────────────
# Footer: a strip that closes the README, with the band of the header upside down.
#
# Off by default. The idea of a banner and its matching footer comes from capsule-render (MIT).
# See openspec/changes/archive/2026-12-24-add-header-styles/design.md.

FOOTER_FILE = "footer.svg"
FOOTER_MARK = "<metadata>profilestudio:footer</metadata>"  # only a file with it is deleted
PANEL_LIFT = 4  # the rounded panel stops before the edge of the window: its text goes up half of it


def footer_texts(cfg):
    """(left, right): the text of the option, or the name; and the address of the profile."""
    text = cfg["footer"] if isinstance(cfg["footer"], str) else cfg["name"]
    return " ".join(text.split()), f"github.com/{ctx.login}"


def build_footer(cfg):
    if not cfg["footer"]:
        remove_own(FOOTER_FILE, FOOTER_MARK)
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


# ───────────────────────── profilestudio/registry.py ─────────────────────────
# The cards of a profile, in the order of README.md, and the options that belong to no card.

CARDS = (
    HEADER_CARD,
    LINKS_CARD,
    SIGNAL_CARD,
    PROJECTS_CARD,
    NOTABLE_CARD,
    LANGUAGES_CARD,
    TOOLKIT_CARD,
    ACTIVITY_CARD,
    HABITS_CARD,
    ACHIEVEMENTS_CARD,
    FOOTER_CARD,
)

COLOR_PATTERN = rf"^\s*(?:{COLOR.pattern})\s*$"
COLOR_VALUE = {"type": "string", "pattern": COLOR_PATTERN}
OWN_ACCENT_PATTERN = rf"^(?=#|rgb|hsl)(?:{COLOR.pattern})\s*$"  # as is_own_accent() tells them apart
NOTES = {"^_": {}}  # keys that start with "_" are ignored
COLOR_ROLES = {"type": "object", "additionalProperties": False, "patternProperties": NOTES,
               "properties": {role: COLOR_VALUE for role in ROLES}}
CSS_VALUE = {"type": "string", "pattern": "^[^<>]*$"}


def general_errors(cfg):
    """What the schema of the general options cannot say, or says with less detail."""
    theme = cfg["theme"]
    if theme not in THEMES:
        yield "theme", f"Unknown theme {theme!r}; use one of: {', '.join(THEMES)}.{suggestion(theme, THEMES)}"
    yield from accent_errors(cfg["accent"])
    yield from override_errors(cfg["theme_overrides"])
    try:
        parse_zone(cfg["timezone"])
    except ValueError as error:
        yield "timezone", str(error)


GENERAL_CHECK = general_errors
GENERAL_OPTIONS = {  # written like Card.options
    "login": {"type": "string", "minLength": 1,
              "description": "GitHub username; all live data is fetched for it."},
    "theme": {"type": "string", "enum": list(THEMES), "default": "terminal", "description": "Look of every card."},
    "accent": {
        "default": None,
        "anyOf": [
            {"type": "string", "enum": [*ACCENTS, ""]},
            {"type": "string", "pattern": OWN_ACCENT_PATTERN},
            {"type": "object", "required": ["light", "dark"],
             "properties": {"light": COLOR_VALUE, "dark": COLOR_VALUE}},
            {"type": "null"},
        ],
        "description": 'An accent name, a color like "#ff6600", or {"light", "dark"}. Default: the one of the theme.'},
    "host": {"type": ["string", "null"], "default": None,
             "description": "Host of the terminal title bar. Default: the distribution of the accent, or github."},
    "lang": {"type": "string", "enum": list(STRINGS), "default": "en", "description": "Language of the cards."},
    "timezone": {"type": "string", "default": "UTC",
                 "description": 'Zone that decides which day is today: an IANA name ("America/Santiago") or a '
                                'fixed offset ("-03:00").'},
    "theme_overrides": {
        "type": ["object", "null"], "default": None, "description": "Changes to the colors of the theme.",
        "additionalProperties": False, "patternProperties": NOTES,
        "properties": {
            "color_scheme": {"type": "string", "enum": list(SCHEMES), "default": "auto",
                             "description": "auto follows the viewer; dark or light always draws that palette."},
            "light": {**COLOR_ROLES, "description": "Colors of the light palette, by role."},
            "dark": {**COLOR_ROLES, "description": "Colors of the dark palette, by role."},
            "languages": {"type": "object", "additionalProperties": COLOR_VALUE, "patternProperties": NOTES,
                          "description": "Color of a language, such as {\"Python\": \"#d4d8de\"}."},
            "css": {"anyOf": [CSS_VALUE, {"type": "object", "additionalProperties": False, "patternProperties": NOTES,
                                          "properties": {m: CSS_VALUE for m in ("both", "light", "dark")}}],
                    "description": "Extra CSS for the cards, without < or >."},
        },
    },
    "extra_sections": {
        "type": "array", "default": [], "description": "Sections added to README.md after the cards.",
        "items": {"type": "object", "required": ["heading", "html"],
                  "properties": {"heading": {"type": "string", "description": 'Title of the section; "" for none.'},
                                 "html": {"type": "string", "description": "Its content, written as it is."}}},
    },
    "credits": {"type": "array", "items": {"type": "string"}, "default": [],
                "description": "HTML lines at the bottom, such as art credits."},
    "made_with": {"type": ["boolean", "null"], "default": True,
                  "description": "Badge that links to the generator; false brings the footer line back."},
    "readme": {"type": ["boolean", "null"], "default": True, "description": "false leaves README.md as it is."},
}


def option_defaults():
    """{profile.json key: value when it is missing}, for the keys that may be missing."""
    options = dict(GENERAL_OPTIONS)
    for card in CARDS:
        options.update(card.options)
    return {key: option["default"] for key, option in options.items() if "default" in option}


# ───────────────────────── profilestudio/schema.py ─────────────────────────
# The JSON Schema of profile.json, built from the options of the cards and the general ones.
#
# tools/build_schema.py publishes it as schema/profile.schema.json and validate.py checks against it.

SCHEMA_URL = "https://raw.githubusercontent.com/ProfileStudio/ProfileStudio/main/schema/profile.schema.json"


def profile_options():
    """{profile.json key: its schema}, for every option."""
    options = dict(GENERAL_OPTIONS)
    for card in CARDS:
        options.update(card.options)
    return options


def profile_schema():
    """A key without a "default" is required."""
    options = profile_options()
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "$id": SCHEMA_URL,
        "title": "ProfileStudio profile.json",
        "description": "Texts and design choices of a GitHub profile made with ProfileStudio.",
        "type": "object",
        "required": [key for key, option in options.items() if "default" not in option],
        "additionalProperties": False,
        "patternProperties": {"^_": {"description": "A note: keys starting with _ are ignored."}},
        "properties": {"$schema": {"type": "string", "description": "Address of this schema, for editors."},
                       **options},
    }


# ───────────────────────── profilestudio/validate.py ─────────────────────────
# Checks profile.json before anything is requested and reports every mistake at once.
#
# The rules are the published schema (schema.py), read by a validator that knows only the keywords it
# uses, plus the checks of the cards for what a schema cannot say.

SCHEMA_KEYWORDS = ("type", "enum", "anyOf", "properties", "patternProperties", "additionalProperties",
                   "required", "items", "minItems", "maxItems", "uniqueItems", "minLength", "pattern")
TYPE_NAMES = {"string": "text", "number": "a number", "boolean": "true or false", "array": "a list",
              "object": "an object", "null": "null"}


def json_type(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    return {str: "string", list: "array", dict: "object"}[type(value)]


def allows_type(schema, value):
    types = schema.get("type")
    if types is None:
        return True
    return json_type(value) in ([types] if isinstance(types, str) else types)


def type_names(types):
    return " or ".join(TYPE_NAMES[name] for name in ([types] if isinstance(types, str) else types))


def shown(value):
    """A value as it is written in the file, cut when long."""
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 60 else text[:57] + "..."


def same_value(a, b):
    return json_type(a) == json_type(b) and a == b  # true == 1 in Python, but not in JSON


def schema_errors(value, schema, path=""):
    """Yields (path, message) for every way value breaks schema."""
    where = path or "profile.json"
    if "anyOf" in schema:
        if any(next(schema_errors(value, option, path), None) is None for option in schema["anyOf"]):
            return
        fitting = [option for option in schema["anyOf"] if allows_type(option, value)]
        if len(fitting) == 1:
            yield from schema_errors(value, fitting[0], path)
        else:
            yield path, f"{where}: {shown(value)} is not a valid value."
        return
    if not allows_type(schema, value):
        yield path, f"{where}: use {type_names(schema['type'])}, not {shown(value)}."
        return
    if "enum" in schema and not any(same_value(value, o) for o in schema["enum"]):
        options = [o for o in schema["enum"] if o != ""]
        listed = ", ".join(o if isinstance(o, str) else json.dumps(o) for o in options)
        yield path, f"{where}: unknown value {value!r}; use one of: {listed}.{suggestion(value, options)}"
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            yield path, f"{where}: it cannot be empty."
        elif "pattern" in schema and not re.search(schema["pattern"], value):
            yield path, f"{where}: {shown(value)} does not have the expected format."
    elif isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            yield path, f"{where}: it needs at least {schema['minItems']} item(s), it has {len(value)}."
        if len(value) > schema.get("maxItems", len(value)):
            yield path, f"{where}: at most {schema['maxItems']} item(s) fit, it has {len(value)}."
        if schema.get("uniqueItems") and any(same_value(a, b) for i, a in enumerate(value) for b in value[:i]):
            yield path, f"{where}: {shown(value)} repeats an item."
        for i, item in enumerate(value):
            yield from schema_errors(item, schema.get("items", {}), f"{path}[{i}]")
    elif isinstance(value, dict):
        yield from object_errors(value, schema, path)


def object_errors(value, schema, path):
    properties = schema.get("properties", {})
    prefix = f"{path}." if path else ""
    unknown = [key for key in value if key not in properties
               and not any(re.search(p, key) for p in schema.get("patternProperties", {}))]
    for key in schema.get("required", ()):
        if key not in value:
            near = suggestion(key, unknown)[len(" Did you mean "):-1]
            found = f" Is {near} a typo of it?" if near else ""
            yield prefix + key, f"{prefix}{key}: missing, it is required.{found}"
    extra = schema.get("additionalProperties", True)
    for key, item in value.items():
        if key in properties:
            yield from schema_errors(item, properties[key], prefix + key)
        elif key in unknown:
            if extra is False:
                yield prefix + key, f"{prefix}{key}: unknown key.{suggestion(key, properties)}"
            elif isinstance(extra, dict):
                yield from schema_errors(item, extra, prefix + key)


def covered(path, reported):
    """Whether path is one a check reported, or is inside one."""
    return any(path == other or path.startswith((other + ".", other + "[")) for other in reported)


def profile_errors(profile):
    """Every message about the content of profile.json, in the order of its keys."""
    if not isinstance(profile, dict):
        return [f"profile.json: use an object, {{...}}, not {shown(profile)}."]
    checks = [GENERAL_CHECK] + [card.check for card in CARDS if card.check]
    schema = profile_schema()
    defaults = {key: option["default"] for key, option in schema["properties"].items() if "default" in option}
    cfg = {**defaults, **profile}
    errors = [error for check in checks for error in check(cfg)]
    reported = [path for path, _ in errors]
    errors += [error for error in schema_errors(profile, schema) if not covered(error[0], reported)]
    order = {key: i for i, key in enumerate(profile)}  # missing keys first
    errors.sort(key=lambda error: order.get(re.split(r"[.\[]", error[0])[0], -1))
    return [message for _, message in errors]


def load_profile(path):
    """The content of profile.json, or the end of the run with everything that is wrong in it."""
    try:
        profile = json.loads(path.read_text(encoding="utf-8-sig"))  # tolerates a BOM
    except FileNotFoundError:
        sys.exit(f"{path} does not exist. Start from templates/profile.example.json of the skill, "
                 "or point --root to the folder that holds data/profile.json.")
    except UnicodeDecodeError:
        sys.exit(f"{path} is not UTF-8 text; save it as UTF-8.")
    except json.JSONDecodeError as error:
        sys.exit(f"{path} is not valid JSON: line {error.lineno}, column {error.colno}: {error.msg}.")
    errors = profile_errors(profile)
    if errors:
        count = "1 error" if len(errors) == 1 else f"{len(errors)} errors"
        sys.exit(f"data/profile.json has {count}:\n" + "\n".join(f"  - {message}" for message in errors))
    return profile


# ───────────────────────── profilestudio/preview_markdown.py ─────────────────────────
# The Markdown of README.md as HTML, for preview.html only. GitHub renders the real README.
#
# An approximation of the common parts: images, links (also by reference), bold, italics, headings,
# lists, quotes, simple tables and rules. What it does not recognize stays as it is, and so does HTML.
# Code is turned into text before this (see readme.py). Every pattern is linear or bounded.

# a line that starts one of these tags, or is one tag alone, is HTML until the next blank line
MD_HTML_BLOCK = re.compile(
    r" {0,3}<(?:!--|/?(?:address|article|aside|blockquote|body|caption|center|col|colgroup|dd|details|dialog|div|dl|"
    r"dt|fieldset|figcaption|figure|footer|form|h[1-6]|head|header|hr|html|li|main|menu|nav|ol|p|picture|pre|"
    r"script|section|source|style|summary|table|tbody|td|textarea|tfoot|th|thead|tr|track|ul)(?=[\s/>]|$))", re.I)
MD_LONE_TAG = re.compile(r" {0,3}</?[A-Za-z][A-Za-z0-9-]*(?:[^<>\"']|\"[^\"<]*\"|'[^'<]*')*>[ \t]*")
MD_PROTECTED = re.compile(
    r"<(code|pre)\b[^<>]*>[^<]*</\1>"  # code, already text
    r"|<((?:https?://|mailto:)[^\s<>]*)>"  # an autolink
    r"|</?[A-Za-z!](?:[^<>\"']|\"[^\"<]*\"|'[^'<]*')*>"  # any other tag, attributes included
    r"|\\([\\`*_{}\[\]()#+\-.!|>~])")  # an escaped character
MD_TARGET = (r"(?:\([ \t]{0,20}<?((?:[^\s()<>]|\([^\s()<>]{0,500}\)){0,2000})>?(?:[ \t]{1,20}\"[^\"\n]{0,300}\")?"
             r"[ \t]{0,20}\)|\[([^\[\]]{0,200})\])")
MD_IMG = re.compile(r"!\[([^\[\]]{0,500})\]" + MD_TARGET)
MD_A = re.compile(r"\[([^\[\]]{0,1000})\]" + MD_TARGET)
MD_URL = re.compile(r"\bhttps?://[^\s<>\x00]+")
MD_EMPHASIS = (  # nothing inside holds the mark itself, so each scan stops at the next one
    (re.compile(r"\*\*(?=[^\s*])([^*\n]+)(?<=\S)\*\*"), "strong"),
    (re.compile(r"(?<!\w)__(?=[^\s_])([^_\n]+)(?<=\S)__(?!\w)"), "strong"),
    (re.compile(r"(?<![\w*])\*(?=[^\s*])([^*\n]+)(?<=\S)\*(?![\w*])"), "em"),
    (re.compile(r"(?<!\w)_(?=[^\s_])([^_\n]+)(?<=\S)_(?!\w)"), "em"),
)
MD_HELD = re.compile("\x00(\\d+)\x00")
MD_DEFINITION = re.compile(r" {0,3}\[([^\[\]\n]{1,200})\]:[ \t]*<?([^\s<>]+)>?(?:[ \t].*)?")
MD_ITEM = re.compile(r"([ \t]*)([-*+]|\d{1,9}[.)])(?:[ \t]+|$)")
MD_GAP = '<div style="height:10px"></div>'  # a blank line separates paragraphs on GitHub
MD_CELL = "border:1px solid var(--bd);padding:6px 13px"
MD_QUOTE = "margin:0;padding:0 1em;border-left:.25em solid var(--bd);opacity:.75"


def md_url(url):
    """The address, escaped for an attribute, or None: only web, mail and relative ones are converted."""
    url = html.unescape(url)
    scheme = re.match(r"([a-z][a-z0-9+.-]*):", re.sub(r"[\x00-\x20]", "", url).lower())
    if "\x00" in url or not url or scheme and scheme.group(1) not in ("http", "https", "mailto"):
        return None
    return esc(url)


def md_inline(text, refs):
    """One line of Markdown. Tags and code are set aside, so nothing inside them is touched."""
    held = []  # (what goes back, what it was)

    def hold(out, was):
        held.append((out, was))
        return f"\x00{len(held) - 1}\x00"

    def original(value):  # for an attribute: what was set aside returns as text, never as a tag
        return esc(html.unescape(MD_HELD.sub(lambda m: held[int(m.group(1))][1], value)))

    def whole(value):
        return MD_HELD.sub(lambda m: held[int(m.group(1))][0], value)

    def protected(m):
        if m.group(2) is not None:
            url = md_url(m.group(2))
            return hold(f'<a href="{url}">{url}</a>', m.group(0)) if url else m.group(0)
        return hold(m.group(3) if m.group(3) is not None else m.group(0), m.group(0))

    def target(m):
        found = m.group(2) if m.group(2) is not None else refs.get((m.group(3) or m.group(1)).lower(), "")
        return md_url(found)

    def image(m):
        url = target(m)
        return hold(f'<img src="{url}" alt="{original(m.group(1))}">', m.group(0)) if url else m.group(0)

    def link(m):
        url = target(m)
        return hold(f'<a href="{url}">{whole(emphasis(m.group(1)))}</a>', m.group(0)) if url else m.group(0)

    def emphasis(part):
        for pattern, tag in MD_EMPHASIS:
            part = pattern.sub(rf"<{tag}>\1</{tag}>", part)
        return part

    text = MD_PROTECTED.sub(protected, text.replace("\x00", ""))
    text = MD_A.sub(link, MD_IMG.sub(image, text))
    text = MD_URL.sub(lambda m: hold(m.group(0), m.group(0)), text)  # its "_" are not italics
    return whole(emphasis(text))


def md_heading(line):
    """(level, text) of an ATX heading, or None."""
    text = line.lstrip(" ")
    level = len(text) - len(text.lstrip("#"))
    if len(line) - len(text) > 3 or not 1 <= level <= 6 or text[level:level + 1] not in (" ", "\t"):
        return None
    title = text[level:].strip()
    closed = title.rstrip("#")
    return level, closed.rstrip() if closed.endswith((" ", "\t")) else title


def md_rule(line):
    marks = line.replace(" ", "").replace("\t", "")
    return len(marks) >= 3 and marks[0] in "-*_" and marks == marks[0] * len(marks) and not line.startswith("    ")


def md_separator(line):
    """The line under the header of a table, such as |---|:--:|."""
    return "|" in line and "-" in line and not line.strip(" \t|:-")


def md_cells(line):
    line = MD_PROTECTED.sub(lambda m: m.group(0).replace("|", "&#124;"), line.strip())
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") else line
    return [cell.strip() for cell in line.split("|")]


def md_table(rows, refs):
    out = ['<table style="border-collapse:collapse">']
    for i, row in enumerate(rows):
        tag = "th" if not i else "td"
        cells = "".join(f'<{tag} style="{MD_CELL}">{md_inline(c, refs)}</{tag}>' for c in md_cells(row))
        out.append(f"<tr>{cells}</tr>")
    return out + ["</table>"]


def md_list(lines, refs):
    """Items, nested by their indentation; a line that is no item continues the one before."""
    out, open_lists = [], []  # (indent, tag)
    for line in lines:
        item = MD_ITEM.match(line)
        if not item:
            if line.strip():
                out.append(md_inline(line.strip(), refs))
            continue
        indent, mark = len(item.group(1).expandtabs(4)), item.group(2)
        tag = "ol" if mark[0].isdigit() else "ul"
        while open_lists and (indent < open_lists[-1][0] or indent == open_lists[-1][0] and tag != open_lists[-1][1]):
            out.append(f"</li></{open_lists.pop()[1]}>")
        if open_lists and (indent < open_lists[-1][0] + 2 or len(open_lists) >= 8):
            out.append("</li>")
        else:
            start = f' start="{int(mark[:-1])}"' if tag == "ol" and int(mark[:-1]) != 1 else ""
            out.append(f"<{tag}{start}>")
            open_lists.append((indent, tag))
        out.append("<li>" + md_inline(line[item.end():], refs))
    while open_lists:
        out.append(f"</li></{open_lists.pop()[1]}>")
    return out


def md_blocks(lines, refs, depth=0):
    out, i, raw, text_above = [], 0, False, False
    while i < len(lines):
        line = lines[i]
        above, text_above = text_above, False
        if not line.strip():
            out.append(MD_GAP)
            raw = False
            i += 1
            continue
        raw = raw or bool(MD_HTML_BLOCK.match(line) or not above and MD_LONE_TAG.fullmatch(line))
        heading = md_heading(line)
        if raw:
            out.append(line)
        elif heading:
            out.append(f"<h{heading[0]}>{md_inline(heading[1], refs)}</h{heading[0]}>")
        elif above and line.strip(" \t") and not line.strip(" \t").strip("=") or above and line.strip() == "---":
            level = 1 if "=" in line else 2
            out[-1] = f"<h{level}>{out[-1]}</h{level}>"
        elif md_rule(line):
            out.append("<hr>")
        elif line.lstrip().startswith(">") and depth < 5:
            quoted = []
            while i < len(lines) and lines[i].strip():
                each = lines[i].lstrip()
                quoted.append(each[2:] if each.startswith("> ") else each[1:] if each.startswith(">") else each)
                i += 1
            out += [f'<blockquote style="{MD_QUOTE}">', *md_blocks(quoted, refs, depth + 1), "</blockquote>"]
            continue
        elif MD_ITEM.match(line) and not line.startswith("    "):
            items = []
            while i < len(lines) and lines[i].strip() and (MD_ITEM.match(lines[i]) or lines[i][:1] in " \t"):
                items.append(lines[i])
                i += 1
            out += md_list(items, refs)
            continue
        elif "|" in line and i + 1 < len(lines) and md_separator(lines[i + 1]):
            rows = [line]
            i += 2
            while i < len(lines) and "|" in lines[i]:
                rows.append(lines[i])
                i += 1
            out += md_table(rows, refs)
            continue
        else:
            broken = line.endswith(("  ", "\\"))
            out.append(md_inline(line[:-1] if line.endswith("\\") else line, refs) + ("<br>" if broken else ""))
            text_above = True
        i += 1
    return out


def markdown_preview(text):
    """The HTML lines of preview.html for the Markdown of README.md."""
    refs, lines = {}, []
    for line in text.splitlines():
        found = MD_DEFINITION.fullmatch(line)
        if found:
            refs.setdefault(found.group(1).lower(), found.group(2))
        else:
            lines.append(line)
    return md_blocks(lines, refs)


# ───────────────────────── profilestudio/readme.py ─────────────────────────
# README.md and preview.html.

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
        return '<pre style="overflow-x:auto">' + esc(match.group(2)).replace("\n", "&#10;") + "</pre>"
    return match.group(0) if match.group(3) is None else f"<code>{esc(match.group(3))}</code>"


def build_preview(cfg):
    """Local page imitating GitHub's README column. Images are inlined: file:// cannot resolve them."""
    def inline(m):
        if not (ctx.root / m.group(1)).is_file():  # "readme": false, and a card that is gone
            return m.group(0)
        data = base64.b64encode((ctx.root / m.group(1)).read_bytes()).decode()
        return f'src="data:image/svg+xml;base64,{data}"'

    # Markdown first: base64 makes the tags huge. Code is escaped by then, so no src of it matches.
    page = "\n".join(markdown_preview(PREVIEW_CODE.sub(shown_code, current_readme(cfg))))
    page = re.sub(r'src="(assets/[^"?]+\.svg)(?:\?v=\w+)?"', inline, page)
    (ctx.root / "preview.html").write_text(PREVIEW.replace("{{CONTENT}}", page), encoding="utf-8")


# ───────────────────────── profilestudio/quality.py ─────────────────────────
# The quality report that closes a run: contrast, alt text, image size and motion. Warnings only.
#
# The checks take data and return messages; read_images() is the only part that reads files.
# See openspec/changes/archive/2026-12-24-add-accessibility-checks/design.md for the limits.

ALT_LIMIT = 500                      # characters
IMAGE_LIMIT = 1024 * 1024            # bytes, one image
TOTAL_LIMIT = 3 * 1024 * 1024        # bytes, all the images of the README


class ReadmeImage(NamedTuple):
    src: str
    alt: object  # None without the attribute
    lone_link: bool = False  # it is all that names a link


# ── images of the README ──
CODE = re.compile(r"^(```|~~~).*?^\1\s*?$|<[^<>]*>|`[^`\n]*`", re.M | re.S)
MD_IMAGE = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?[^)]*\)")
MD_LINKED = re.compile(r"\[\s*(<img\b[^>]*>)\s*\]\([^)]*\)")


def markdown_to_html(text):
    """Enough Markdown for the images: code is left out, ![alt](src) and links around it become HTML."""
    text = CODE.sub(lambda m: m.group(0) if m.group(0).startswith("<") else "", text)
    text = MD_IMAGE.sub(lambda m: f'<img src="{m.group(2)}" alt="{m.group(1).replace(chr(34), "&quot;")}">', text)
    return MD_LINKED.sub(r"<a>\1</a>", text)


class ImageCollector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images = []  # ReadmeImage
        self.sources = []  # of <source> in <picture>, which carry no alt
        self.link = None  # (named, [positions of its images]) of the open <a>

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            named = any((attrs.get(k) or "").strip() for k in ("aria-label", "title"))
            self.link = [named, []]
        elif tag == "img":
            alt = attrs["alt"] or "" if "alt" in attrs else None
            if self.link:
                self.link[1].append(len(self.images))
                if (alt or "").strip():
                    self.link[0] = True
            self.images.append(ReadmeImage(attrs.get("src") or "", alt))
        elif tag == "source":
            self.sources += [part.split()[0] for part in (attrs.get("srcset") or "").split(",") if part.split()]

    def handle_data(self, data):
        if self.link and data.strip():
            self.link[0] = True

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            named, positions = self.link
            if not named:
                for i in positions:
                    self.images[i] = self.images[i]._replace(lone_link=True)
            self.link = None


def readme_images(text):
    """(images with alt text, sources of <picture>) of a README."""
    parser = ImageCollector()
    parser.feed(markdown_to_html(text))
    parser.close()
    return parser.images, parser.sources


def local_path(src):
    """The path inside the repository that src points to, or None for remote and data: images."""
    if not src or src.startswith("//") or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", src):
        return None
    path = unquote(re.split(r"[?#]", src)[0]).lstrip("/")
    while path.startswith("./"):
        path = path[2:]
    return path or None


def read_images(root, sources):
    """{path: bytes} of the local images that exist inside root."""
    files, base = {}, root.resolve()
    for src in sources:
        path = local_path(src)
        if path is None or path in files:
            continue
        try:
            found = (base / path).resolve()
            found.relative_to(base)  # a path that leaves the repository is not part of it
            files[path] = found.read_bytes()
        except (OSError, ValueError):
            continue
    return files


# ── alt text ──
def alt_warnings(images, cards=()):
    """cards: paths of the images this run generated."""
    out = []
    for image_ in images:
        path = local_path(image_.src)
        name = path or image_.src[:60]
        if image_.alt is None:
            out.append(f"{name} has no alt text")
        elif not image_.alt.strip():
            if image_.lone_link:
                out.append(f"{name} has an empty alt text and is all its link holds: the link has no name")
            elif path in cards or image_.alt:  # only spaces is not the decorative ""
                out.append(f"{name} has an empty alt text")
        elif len(image_.alt) > ALT_LIMIT:
            out.append(f"{name} has {len(image_.alt)} characters of alt text (limit: {ALT_LIMIT})")
    return list(dict.fromkeys(out))


# ── size ──
def readable_size(size):
    return f"{size / 1024 / 1024:.2f} MB" if size >= 1024 * 1024 else f"{size / 1024:.0f} KB"


def size_warnings(files):
    """files: {path: bytes}."""
    out = [f"{path} is {readable_size(len(data))} (budget per image: {readable_size(IMAGE_LIMIT)})"
           for path, data in files.items() if len(data) > IMAGE_LIMIT]
    total = sum(map(len, files.values()))
    if total > TOTAL_LIMIT:
        largest = max(files, key=lambda path: len(files[path]))
        out.append(f"the {len(files)} images add up to {readable_size(total)} (budget: {readable_size(TOTAL_LIMIT)}); "
                   f"the largest is {largest}, {readable_size(len(files[largest]))}")
    return out


# ── motion ──
SMIL = re.compile(r"<(?:[\w-]+:)?(animate|animateTransform|animateMotion|animateColor|set)(?=[\s/>])")
DATA_IMAGE = re.compile(r"data:image/(?:gif|png|apng|webp|svg\+xml);base64,([A-Za-z0-9+/=\s]+)")


def gif_frames(data):
    """Number of frames of a GIF, counted up to 2."""
    i, frames = 13, 0
    if len(data) > 10 and data[10] & 0x80:
        i += 3 * 2 ** ((data[10] & 7) + 1)
    while i < len(data) and frames < 2:
        if data[i] == 0x2C and i + 9 < len(data):  # image
            frames += 1
            flags = data[i + 9]
            i += 10 + (3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0) + 1
        elif data[i] == 0x21:  # extension
            i += 2
        else:
            break
        while i < len(data) and data[i]:  # sub-blocks
            i += data[i] + 1
        i += 1
    return frames


def png_is_animated(data):
    """An APNG announces its frames in an acTL chunk before the first image data."""
    i = 8
    while i + 8 <= len(data):
        length, tag = int.from_bytes(data[i:i + 4], "big"), data[i + 4:i + 8]
        if tag == b"acTL":
            return int.from_bytes(data[i + 8:i + 12], "big") > 1
        if tag == b"IDAT":
            break
        i += 12 + length
    return False


def css_blocks(css):
    """(prelude, body) of each top-level block."""
    depth, start, open_at = 0, 0, 0
    for i, char in enumerate(css):
        if char == "{":
            if not depth:
                open_at = i
            depth += 1
        elif char == "}" and depth:
            depth -= 1
            if not depth:
                yield css[start:open_at].split(";")[-1].strip(), css[open_at + 1:i]
                start = i + 1


def css_animations(css, animated, stopped, reduce=False):
    """Collects the selectors that animate and those a reduced-motion block stops."""
    for prelude, body in css_blocks(css):
        if prelude.startswith("@media"):
            query = prelude.replace(" ", "")
            if "prefers-reduced-motion:no-preference" not in query:  # what is in there is safe
                css_animations(body, animated, stopped, reduce or "prefers-reduced-motion" in query)
        elif not prelude.startswith("@"):
            selectors = [s.strip() for s in prelude.split(",")]
            declarations = [d.split(":", 1) for d in body.split(";") if ":" in d]
            for name, value in ((n.strip().lower(), v.replace("!important", "").strip().lower())
                                for n, v in declarations):
                still = (name in ("animation", "animation-name") and value == "none") or \
                        (name == "animation-play-state" and value == "paused")
                if reduce and still:
                    stopped.update(selectors)
                elif not reduce and name in ("animation", "animation-name") and value != "none":
                    animated.update(selectors)


def moving_css(svg):
    """Selectors of an SVG whose CSS animation goes on under reduced motion."""
    css = "".join(re.findall(r"<style[^>]*>(.*?)</style>", svg, re.S))
    css = re.sub(r"/\*.*?\*/|<!\[CDATA\[|\]\]>", "", css, flags=re.S)
    animated, stopped = set(), set()
    css_animations(css, animated, stopped)
    for style_ in re.findall(r"""<[^>]*\sstyle\s*=\s*(?:"([^"]*)"|'([^']*)')""", svg):
        if re.search(r"(?:^|;)\s*animation(?:-name)?\s*:(?!\s*none)", "".join(style_)):
            animated.add("style attribute")
    return set() if "*" in stopped else animated - stopped


def motion_reasons(data, depth=0):
    """Why an image moves whatever the viewer asks for: a set of short texts."""
    if data[:4] == b"GIF8":
        return {"an animated GIF"} if gif_frames(data) > 1 else set()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return {"an animated PNG"} if png_is_animated(data) else set()
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return {"an animated WebP"} if data[12:16] == b"VP8X" and len(data) > 20 and data[20] & 2 else set()
    if b"<svg" not in data[:2000]:
        return set()
    svg = data.decode("utf-8", errors="replace")
    reasons = {f"SMIL <{tag}>" for tag in SMIL.findall(svg)}
    reasons |= {f"CSS animation on {selector}" for selector in moving_css(svg)}
    if depth < 2:
        for encoded in DATA_IMAGE.findall(svg):
            try:
                reasons |= motion_reasons(base64.b64decode(encoded), depth + 1)
            except ValueError:
                pass
    return reasons


def motion_warnings(files):
    """files: {path: bytes}."""
    out = []
    for path, data in files.items():
        reasons = motion_reasons(data)
        if reasons:
            hint = "; scripts/frames.py makes a header that stops" if any("animated" in r for r in reasons) else ""
            out.append(f"{path} keeps moving under reduced motion: {', '.join(sorted(reasons))}{hint}")
    return out


# ── report ──
def quality_report(readme, files, contrast_warnings=(), cards=()):
    """The lines to print. readme: its text; files: what read_images() found for it."""
    images, sources = readme_images(readme)
    remote = {src for src in [i.src for i in images] + sources if src and local_path(src) is None}
    skipped = f" ({len(remote)} remote image(s) not checked)" if remote else ""
    found = [("contrast", w) for w in contrast_warnings]
    found += [("alt text", w) for w in alt_warnings(images, cards)]
    found += [("size", w) for w in size_warnings(files)]
    found += [("motion", w) for w in motion_warnings(files)]
    if not found:
        return [f"Quality report: no problems found{skipped}."]
    count = "1 warning" if len(found) == 1 else f"{len(found)} warnings"
    return [f"Quality report: {count}{skipped}"] + [f"  - {kind}: {message}" for kind, message in found]


def printable(line, stream):
    """line with what stream cannot encode written as escapes: a Windows pipe is often cp1252."""
    encoding = getattr(stream, "encoding", None) or "utf-8"  # a replaced stdout may not say
    return line.encode(encoding, "backslashreplace").decode(encoding)


def check_quality(root, readme, contrast_warnings, cards):
    """The report of a run. It never stops it: a failure here is one more line."""
    try:
        images, sources = readme_images(readme)
        files = read_images(root, [i.src for i in images] + sources)
        return quality_report(readme, files, contrast_warnings, cards)
    except Exception as error:  # the cards are already written
        return [f"Quality report: could not be completed ({type(error).__name__}: {error})."]


# ───────────────────────── profilestudio/main.py ─────────────────────────

LISTED_LAST = ("signal", "activity")  # these are drawn, and listed in the console, after the other cards


def utc_now():
    """The only reading of the clock. The test suite replaces it with a fixed one."""
    return dt.datetime.now(dt.timezone.utc)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", help="folder with data/profile.json (default: parent of scripts/)")
    args = parser.parse_args()
    ctx.root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    ctx.assets = ctx.root / "assets"

    cfg = load_profile(ctx.root / "data" / "profile.json")  # every mistake stops here, before any request
    for key, value in option_defaults().items():
        cfg[key] = cfg.get(key, value)
    ctx.theme = cfg["theme"]
    ctx.zone = parse_zone(cfg["timezone"])  # load_profile has checked it
    ctx.accent = cfg["accent"] or DEFAULT_ACCENT.get(ctx.theme, "cyan")  # classic and handheld ignore it
    if is_own_accent(ctx.accent):
        ACCENTS["custom"] = custom_accent(ctx.accent)  # level 1: the user's own accent colors
        ctx.accent = "custom"
    ctx.overrides = load_overrides(cfg["theme_overrides"])  # level 2: colors of a built-in theme
    ctx.scheme = ctx.overrides.get("color_scheme", "auto")
    ctx.heatmap = cfg["heatmap_palette"]
    ctx.host = cfg["host"] or DISTRO_HOSTS.get(ctx.accent, "github")
    ctx.text = STRINGS[cfg["lang"]]
    ctx.token = get_token()
    ctx.login = cfg["login"]
    ignore = set(cfg["languages_ignore"])
    ctx.today = utc_now().astimezone(ctx.zone).date()
    ctx.assets.mkdir(exist_ok=True)

    data = fetch_data(cfg)
    segments = lang_segments(data["languages"], ignore)
    ctx.lang_rank = {name: i for i, (name, _) in enumerate(segments)}

    files = {}
    for card in sorted(CARDS, key=lambda card: card.id in LISTED_LAST):
        files.update(card.build(cfg, **{key: data[key] for key in card.data}))
    if cfg["made_with"]:
        files["made-with.svg"] = build_badge()

    for name, content in files.items():
        (ctx.assets / name).write_text(content, encoding="utf-8")
        print(f"  assets/{name}  ({len(content) // 1024 or 1} KB)")
    remove_stale_links(files)
    if cfg["readme"]:
        build_readme(cfg)
        print("  README.md")
    build_preview(cfg)
    print("  preview.html")
    contrast_warnings = palette_report()
    if cfg["header_style"] != "default" or cfg["footer"]:
        contrast_warnings += banner_report()
    report = check_quality(ctx.root, current_readme(cfg), contrast_warnings, {f"assets/{name}" for name in files})
    print(printable("\n".join(report), sys.stdout))


if __name__ == "__main__":
    main()
