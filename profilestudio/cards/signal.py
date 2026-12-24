"""Profile signal: up to four numbers from GitHub, each on its tile, and an optional level."""
import re

from ..card import Card, image
from ..drawing import IW, IX, M, PX, W, bar, esc, fmt_full, svg, t, tile
from ..hints import suggestion
from ..state import ctx
from ..styles import mono, retro
from ..window import shell, titles, window_title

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
