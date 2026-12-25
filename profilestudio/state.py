"""What the current run knows. main.py fills it in; every other module only reads it.

Always read the values through ctx (`ctx.theme`): importing a value would copy it before it is set.
"""
from types import SimpleNamespace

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
