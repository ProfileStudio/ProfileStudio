"""Toolkit: groups of tools as chips."""
from ..card import Card, image
from ..drawing import IX, M, PX, W, draw_chips, layout_chips, svg, t
from ..hints import suggestion
from ..icons import brand_style, load_icons
from ..state import ctx
from ..styles import codey, mono
from ..window import shell, titles, window_title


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
