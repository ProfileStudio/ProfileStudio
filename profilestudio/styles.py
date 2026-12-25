"""The CSS of a run: theme, accent, custom colors and contrast warnings."""
import colorsys
import re

from .hints import suggestion
from .state import ctx
from .themes import ACCENTS, CRT_PHOSPHOR, HEATMAP_COLORBLIND, STYLES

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
