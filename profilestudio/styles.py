"""The CSS of a run: theme, accent, custom colors and contrast warnings."""
import re
import sys

from .state import ctx
from .themes import ACCENTS, CRT_PHOSPHOR, STYLES

DARK_BLOCK = re.compile(r"@media \(prefers-color-scheme:dark\)\{(.*?\})\}", re.S)


def style():
    light, dark = ACCENTS.get(ctx.accent, ACCENTS["cyan"])
    css = STYLES[ctx.theme]
    extra = override_css()
    if extra:
        css = css.replace("</style>", extra + "</style>")
    css = css.replace("@AL@", light).replace("@AD@", dark).replace("@P@", phosphor())
    if ctx.scheme == "dark":  # the dark rules apply always: they come after the light ones
        css = DARK_BLOCK.sub(r"\1", css)
    elif ctx.scheme == "light":
        css = DARK_BLOCK.sub("", css)
    return css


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


def safe_css(value, where):
    """Colors and CSS must not close the <style> element or the SVG."""
    if not isinstance(value, str) or "<" in value or ">" in value:
        sys.exit(f"{where}: {value!r} is not allowed (no '<' or '>').")
    return value


def color(value, where):
    if not isinstance(value, str) or not COLOR.fullmatch(value.strip()):
        sys.exit(f"{where}: {value!r} is not a color; use #rrggbb, #rgb, rgb(...) or a CSS color name.")
    return value.strip()


def custom_accent(value):
    """'#ff6600' or {"light": "#...", "dark": "#..."} -> (light, dark)."""
    if isinstance(value, str):
        c = color(value, "accent")
        return c, c
    if isinstance(value, dict) and value.get("light") and value.get("dark"):
        return color(value["light"], "accent.light"), color(value["dark"], "accent.dark")
    sys.exit('accent: use a name, a color like "#ff6600", or {"light": "#...", "dark": "#..."}.')


def load_overrides(o):
    """Checks "theme_overrides" and returns it clean. Unknown keys stop the run with a hint."""
    if not o:
        return {}
    if not isinstance(o, dict):
        sys.exit("theme_overrides must be an object.")
    known = {"light", "dark", "color_scheme", "languages", "css"}
    if set(o) - known:
        sys.exit(f"theme_overrides: unknown keys {sorted(set(o) - known)}; use {sorted(known)}.")
    out = {"color_scheme": o.get("color_scheme", "auto")}
    if out["color_scheme"] not in ("auto", "dark", "light"):
        sys.exit('theme_overrides.color_scheme: use "auto", "dark" or "light".')
    for mode in ("light", "dark"):
        roles = o.get(mode, {})
        bad = set(roles) - set(ROLES)
        if bad:
            sys.exit(f"theme_overrides.{mode}: unknown {sorted(bad)}; use {sorted(ROLES)}.")
        out[mode] = {k: color(v, f"theme_overrides.{mode}.{k}") for k, v in roles.items()}
    out["languages"] = {k: color(v, f"theme_overrides.languages.{k}") for k, v in o.get("languages", {}).items()}
    css = o.get("css", {})
    if isinstance(css, str):
        css = {"both": css}
    if not isinstance(css, dict) or set(css) - {"both", "light", "dark"}:
        sys.exit('theme_overrides.css: a string, or {"both": "...", "light": "...", "dark": "..."}.')
    out["css"] = {k: safe_css(v, f"theme_overrides.css.{k}") for k, v in css.items()}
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


def luminance(hex_color):
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return None

    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (ch(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    if la is None or lb is None:
        return None
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def css_fill(css, cls):
    """The fill that css gives to a class, or None."""
    found = re.findall(r"(?:^|[}\s,])" + re.escape(cls) + r"(?=[{,])[^{]*\{[^}]*?(?<![-\w])fill:([^;}]+)", css)
    return found[-1].strip() if found else None


def palettes():
    """The CSS of each palette the run draws: (light or the only one, dark or "")."""
    css = re.sub(r"@media \(prefers-color-scheme:light\)\{(.*?\})\}", r"\1", style(), flags=re.S)
    return DARK_BLOCK.sub("", css), "".join(DARK_BLOCK.findall(css))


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
