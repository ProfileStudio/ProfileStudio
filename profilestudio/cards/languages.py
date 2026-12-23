"""Language stack: the languages of the public repositories, weighted by code."""
from ..card import Card, image
from ..drawing import IX, M, PX, W, bar, svg, t
from ..langs import LANG_LABELS, lang_color, lang_segments
from ..state import ctx
from ..styles import mono
from ..window import shell, titles, window_title


def build_languages(cfg, languages):
    top_n = lang_segments(languages, cfg["languages_ignore"])[:6]
    ignored = [k for k in sorted(set(cfg["languages_ignore"])) if k in languages]
    top, ph = PX, 92 + (len(top_n) - 1) * 32 + 28
    h = top + ph + 16 + M
    defs, body = shell(W, h, title=window_title("languages", ctx.text["lang_title"], "stack — languages"))
    sub = ctx.text["lang_sub"] + (f" ({ctx.text['lang_excl']} {', '.join(ignored)})" if ignored else "")
    body += titles(top, ctx.text["lang_title"], sub, ctx.text["lang_cmd"],
                   ident="languageStack", name="languages", cell=2)
    bx = IX + 200
    for i, (name, frac) in enumerate(top_n):
        y = top + 92 + i * 32
        color = lang_color(name)
        body += f'<circle cx="{IX + 6}" cy="{y - 4}" r="5" fill="{color}"/>'
        body += t(IX + 22, y, LANG_LABELS.get(name, name), 13.5, "t1", "700", mono=mono())
        body += t(IX + 168, y, f"{frac * 100:.0f}%", 13.5, "", "800", anchor="end", extra=f'fill="{color}"', mono=mono())
        body += bar(bx, y - 10, W - IX - bx, 9, frac, color=color)
    title = f"{ctx.text['lang_title']}: " + ", ".join(f"{LANG_LABELS.get(n, n)} {f * 100:.0f}%" for n, f in top_n)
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
        "languages_ignore": {
            "type": "array", "items": {"type": "string"}, "default": [],
            "description": "Languages left out of this card and of the project bars. The card says which."},
    },
)
