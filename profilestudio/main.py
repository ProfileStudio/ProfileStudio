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
import sys
from pathlib import Path

from .state import ctx
from .clock import parse_zone
from .strings import STRINGS
from .themes import ACCENTS, DEFAULT_ACCENT, DISTRO_HOSTS
from .styles import custom_accent, is_own_accent, load_overrides, palette_report
from .langs import lang_segments
from .github import fetch_data, get_token
from .badge import build_badge
from .banner import banner_report
from .registry import CARDS, option_defaults
from .validate import load_profile
from .cards.links import remove_stale_links
from .readme import build_preview, build_readme, current_readme
from .quality import check_quality, printable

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
