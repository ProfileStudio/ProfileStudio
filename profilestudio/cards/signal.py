"""Profile signal: four numbers from GitHub, each on its tile."""
from ..card import Card, image
from ..drawing import IW, IX, M, PX, W, bar, fmt_full, svg, t, tile
from ..state import ctx
from ..styles import mono, retro
from ..window import shell, titles, window_title

TILE_COLORS = ("c-blue", "c-cyan", "c-purple", "c-green")


def milestone(v):
    for m in (10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000):
        if v <= m:
            return m
    return v


def build_signal(cfg, metrics):
    metrics = dict(metrics, production=sum(1 for p in cfg["projects"] if p["kind"] == "prod"))
    tiles = [(ctx.text[f"tile_{k}"], metrics[k], TILE_COLORS[i]) for i, k in enumerate(cfg["tiles"])]
    top, ph = PX, 218
    h = top + ph + 16 + M
    defs, body = shell(W, h, title=window_title("signal", ctx.text["sig_title"], "profile — signal"))
    body += titles(top, ctx.text["sig_title"], ctx.text["sig_sub"], ctx.text["sig_cmd"],
                   ident="profileSignal", name="signal", cell=1)
    gap = 14
    tw = (IW - 3 * gap) / 4
    for i, (label, value, color) in enumerate(tiles):
        x, y = IX + i * (tw + gap), top + 78
        body += tile(x, y, tw, 104)
        body += t(x + 18, y + 28, label.upper(), 10.5 if retro() else 11, "t2", "700",
                  extra=f'letter-spacing="{0.4 if mono() else 1}"', mono=mono())
        weight = "700" if ctx.theme in ("win11", "macos") else "800"
        body += t(x + 18, y + 70, str(value), 36, color, weight, mono=mono())
        body += bar(x + 18, y + 84, tw - 36, 8, value / milestone(value), cls=color)
    updated = f"{ctx.text['updated']} {fmt_full(ctx.today)}"
    if ctx.theme == "sql":
        updated = f"{len(tiles)} rows in set (0.01 sec) · {updated}"
    body += t(W - IX, top + ph - 10, updated, 10.5, "t2", anchor="end", mono=mono())
    title = f"{ctx.text['sig_title']}: " + ", ".join(f"{v} {k}" for k, v, _ in tiles)
    return {"profile-signal.svg": svg(W, h, title, body, defs)}


def signal_readme(cfg):
    return [image("profile-signal.svg", ctx.text["sig_title"])]


SIGNAL_CARD = Card(
    id="signal",
    name="Profile signal",
    build=build_signal,
    readme=signal_readme,
    data=("metrics",),
    options={
        "tiles": {"type": "array", "maxItems": 4,
                  "items": {"enum": ["repos", "contributions", "prs", "stars", "followers", "production"]},
                  "default": ["repos", "contributions", "prs", "production"],
                  "description": "The four numbers. production counts the projects whose kind is prod."},
    },
)
