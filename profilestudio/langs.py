"""Colors, names and shares of programming languages."""
from .state import ctx
from .styles import phosphor
from .themes import HANDHELD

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
