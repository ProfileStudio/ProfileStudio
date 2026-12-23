"""Generates the SVG cards and README.md of a GitHub profile repository.

Reads data/profile.json (editable texts and design choices) and calls the GitHub API for
live data (commits, languages, contribution calendar). Standard library only.

    python scripts/generate.py               # repo root = parent of scripts/
    python scripts/generate.py --root DIR    # any folder with data/profile.json

Token: GH_TOKEN / GITHUB_TOKEN, or `gh auth token` when neither is set.
Writes assets/*.svg, README.md (unless "readme": false) and preview.html (local only).
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from .state import ctx
from .clock import parse_zone
from .strings import STRINGS
from .themes import ACCENTS, DEFAULT_ACCENT, DISTRO_HOSTS, THEMES
from .styles import custom_accent, load_overrides, palette_report
from .langs import lang_segments
from .github import fetch_data, get_token
from .badge import build_badge
from .registry import CARDS, option_defaults
from .cards.links import check_links, remove_stale_links
from .cards.activity import check_skip_days
from .cards.signal import check_tiles
from .readme import build_preview, build_readme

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

    cfg = json.loads((ctx.root / "data" / "profile.json").read_text(encoding="utf-8-sig"))  # tolerates a BOM
    for key, value in option_defaults().items():
        cfg[key] = cfg.get(key, value)
    ctx.theme = cfg["theme"]
    if ctx.theme not in THEMES:
        sys.exit(f"Unknown theme {ctx.theme!r}; use one of: {', '.join(THEMES)}")
    check_tiles(cfg["tiles"])
    check_links(cfg["links"])  # before anything is requested
    check_skip_days(cfg["streak_skip_days"])
    ctx.zone = parse_zone(cfg["timezone"])
    ctx.accent = cfg["accent"] or DEFAULT_ACCENT.get(ctx.theme, "cyan")  # classic and handheld ignore it
    if isinstance(ctx.accent, dict) or (isinstance(ctx.accent, str) and ctx.accent.startswith(("#", "rgb", "hsl"))):
        ACCENTS["custom"] = custom_accent(ctx.accent)  # level 1: the user's own accent colors
        ctx.accent = "custom"
    if ctx.accent not in ACCENTS:
        sys.exit(f"Unknown accent {ctx.accent!r}; use one of: {', '.join(ACCENTS)}, a color like \"#ff6600\", "
                 'or {"light": "#...", "dark": "#..."}')
    ctx.overrides = load_overrides(cfg["theme_overrides"])  # level 2: colors of a built-in theme
    ctx.scheme = ctx.overrides.get("color_scheme", "auto")
    for warning in palette_report():
        print(f"  contrast warning: {warning}")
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
    build_preview()
    print("  preview.html")


if __name__ == "__main__":
    main()
