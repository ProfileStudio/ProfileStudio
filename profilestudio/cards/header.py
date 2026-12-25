"""Header: name, role, bio and pills, with an image or an info panel on the right."""
import base64
import json

from ..banner import BAND_EXTENT, HEADER_STYLES, band, band_sides, banner_css
from ..card import Card, image
from ..drawing import BAR, IW, IX, M, PX, W, code, draw_chips, layout_chips, svg, t, text_width, wrap
from ..state import ctx
from ..styles import mono, phosphor, retro, term
from ..themes import HANDHELD
from ..typed import TYPING_LINES, typed_size, typed_text, typing_errors
from ..window import shell, short_hash


def image_info(raw):
    """(mime, width, height) of a JPEG, PNG or WebP, read from its header without dependencies."""
    if raw[:3] == b"\xff\xd8\xff":
        i = 2
        while i < len(raw):
            marker = raw[i + 1]
            length = int.from_bytes(raw[i + 2:i + 4], "big")
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                return "image/jpeg", int.from_bytes(raw[i + 7:i + 9], "big"), int.from_bytes(raw[i + 5:i + 7], "big")
            i += 2 + length
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png", int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        chunk = raw[12:16]
        if chunk == b"VP8X":
            return "image/webp", 1 + int.from_bytes(raw[24:27], "little"), 1 + int.from_bytes(raw[27:30], "little")
        if chunk == b"VP8L":
            bits = int.from_bytes(raw[21:25], "little")
            return "image/webp", (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if chunk == b"VP8 ":
            return "image/webp", int.from_bytes(raw[26:28], "little") & 0x3FFF, int.from_bytes(raw[28:30], "little") & 0x3FFF
    raise ValueError("portrait must be a JPEG, PNG or WebP file")


def header_columns(portrait, cutout, width, fetch):
    """(width of the right side, its left edge, width of the text on the left)."""
    if cutout:
        box_x = W - M - 12 - width
        return width, box_x, box_x - 12 - IX
    side_w = 330 if portrait else (300 if fetch else 0)
    box_x = W - PX - side_w
    return side_w, box_x, (box_x + (40 if portrait else -30) - IX) if side_w else IW


def header_errors(cfg):
    """The images of the header, which must exist before anything is requested, and the typed lines."""
    yield from portrait_errors(cfg)
    portrait, width = cfg.get("portrait"), cfg.get("portrait_width")
    room = None
    if portrait and isinstance(portrait, str) and isinstance(width, (int, float)):
        try:
            cutout = image_info((ctx.root / portrait).read_bytes())[0] != "image/jpeg"
        except (OSError, ValueError, IndexError):
            pass  # already said
        else:
            room = header_columns(portrait, cutout, width, None)[2] - 20 - 14  # the longest prompt of a theme
    yield from typing_errors(cfg.get("typing"), room)


def portrait_errors(cfg):
    portrait, frames, width = cfg.get("portrait"), cfg.get("portrait_frames"), cfg.get("portrait_width")
    if not portrait or not isinstance(portrait, str):
        return
    if not (ctx.root / portrait).is_file():
        yield "portrait", f"portrait: there is no file {portrait!r} in {ctx.root}."
    else:
        try:
            mime = image_info((ctx.root / portrait).read_bytes())[0]
        except (ValueError, IndexError):
            yield "portrait", f"portrait: {portrait!r}: portrait must be a JPEG, PNG or WebP file."
        else:
            if mime != "image/jpeg" and width is None:
                yield "portrait_width", "portrait_width: a transparent portrait needs a width; use a number or leave it out."
    if frames and isinstance(frames, str):
        if not (ctx.root / frames).is_file():
            yield "portrait_frames", f"portrait_frames: there is no file {frames!r} in {ctx.root}."
            return
        try:
            anim = json.loads((ctx.root / frames).read_text(encoding="utf-8-sig"))
            valid = anim["frame_w"] > 0 and anim["frame_h"] > 0 and sum(anim["durations"]) > 0
        except (ValueError, KeyError, TypeError):
            valid = False
        if not valid:
            yield "portrait_frames", f"portrait_frames: {frames!r} is not a JSON written by scripts/frames.py."


def header_title(cfg):
    name, handle = cfg["name"], ctx.login
    if ctx.theme == "crt":
        return name.upper()
    return {"terminal": f"{handle.lower()}@{ctx.host}: ~", "editor": "README.md", "vim": "README.md",
            "notebook": "profile.ipynb", "ide": handle.lower(), "browser": f"github.com/{handle}",
            "sql": f"{handle}@db: profile", "git": "git log — profile", "handheld": "PLAYER 1",
            "classic": f"{ctx.text['about']} {name}"}.get(ctx.theme, name)


def build_header(cfg):
    """Text on the left; on the right an illustration (portrait) or a neofetch-style panel (fetch).

    A JPEG portrait fills the right side and fades into the window. A PNG or WebP keeps its
    transparency and is drawn as a cutout standing on the bottom edge, so it suits both themes.
    """
    top, handle = PX, ctx.login
    portrait, fetch = cfg["portrait"], cfg["fetch"] or []
    pic, cutout, anim = None, False, None
    if portrait:
        raw = (ctx.root / portrait).read_bytes()
        mime, pw, phh = image_info(raw)
        if cfg["portrait_frames"]:  # sprite sheet from scripts/frames.py: one frame is the visible size
            anim = json.loads((ctx.root / cfg["portrait_frames"]).read_text(encoding="utf-8-sig"))
            pw, phh = anim["frame_w"], anim["frame_h"]
        pic, cutout = (raw, mime, pw, phh), mime != "image/jpeg"
    side_w, box_x, text_w = header_columns(portrait, cutout, cfg["portrait_width"], fetch)
    name_size = 38
    bio = wrap(cfg["bio"], 13, text_w - 20)
    pills, pill_rows = layout_chips(cfg["pills"], IX, IX + text_w - 20, size=12.5, pad=12, gap=8)
    typing, shape = cfg["typing"], cfg["header_style"]
    lift = 14 if shape != "default" and ctx.theme == "classic" else 0  # no line over the name: less air there
    typing_y = top + 138 - lift  # under the role
    bio_y = top + 140 - lift + (26 if typing else 0)
    near = bio_y - 10  # with a band: its edge, at the point closest to the text
    if shape != "default":
        bio_y = near + BAND_EXTENT[shape] + 26
    pills_y = bio_y + (len(bio) - 1) * 19 + 14
    ph = pills_y + pill_rows * 34 - 6 + 24 - top
    if fetch:
        ph = max(ph, 52 + len(fetch) * 21 + 36)
    h = top + ph + 16 + M
    band_defs = band_body = band_rules = ""
    if shape != "default":
        left, right = band_sides()
        if fetch and not pic:  # the panel keeps the plain window, where its colors can be read
            right = box_x - 14
        band_defs, band_body = band(shape, left, right, M + (23 if ctx.theme == "classic" else BAR), near)
        band_rules = banner_css()
    defs, body = shell(W, h, header_title(cfg), band_body, near + BAND_EXTENT[shape] if band_body else 0)
    defs += band_defs
    recolor = ""
    if pic and retro():  # luminance mapped to the theme's palette
        if ctx.theme == "handheld":
            chan = list(zip(*[[int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] for c in HANDHELD]))
            funcs = "".join(f'<feFunc{ch} type="discrete" tableValues="{" ".join(f"{v:.3f}" for v in chan[k])}"/>'
                            for k, ch in enumerate("RGB"))
            defs += ('<filter id="pal" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="0"/>'
                     f'<feComponentTransfer>{funcs}</feComponentTransfer></filter>')
        else:
            r, g, b = (int(phosphor()[i:i + 2], 16) / 255 for i in (1, 3, 5))
            rows = " ".join(f"{.2126 * c:.3f} {.7152 * c:.3f} {.0722 * c:.3f} 0 0" for c in (r, g, b))
            defs += (f'<filter id="pal" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" '
                     f'values="{rows} 0 0 0 1 0"/></filter>')
        recolor = ' filter="url(#pal)"'
    if cutout:
        raw, mime, pw, phh = pic
        img_w = side_w
        img_h = img_w * phh / pw
        avail = h - M - (M + BAR + 6)  # below the title bar, down to the frame edge
        if img_h > avail:
            img_h, img_w = avail, avail * pw / phh
        img_w = round(img_w)  # whole pixels, so each animation step lands exactly on a frame
        img_h = img_w * phh / pw
        x, y = W - M - 12 - img_w, h - M - img_h
        href = f"data:{mime};base64,{base64.b64encode(raw).decode()}"
        if anim:
            # The sheet slides left one frame per step inside a frame-sized window. CSS animations
            # run in SVG shown as <img>, which is how GitHub displays README images.
            durs = anim["durations"]
            total, start, keys = sum(durs), 0, []
            for i, d in enumerate(durs):
                keys.append(f"{start / total * 100:.3f}%{{transform:translateX({-i * img_w}px)}}")
                start += d
            keys.append(f"100%{{transform:translateX({-(len(durs) - 1) * img_w}px)}}")
            defs += f'<clipPath id="sc"><rect x="{x}" y="{y:.2f}" width="{img_w}" height="{img_h:.2f}"/></clipPath>'
            body += (
                f"<style>.sp{{animation:sp {total}ms steps(1,end) infinite}}@keyframes sp{{{''.join(keys)}}}"
                "@media (prefers-reduced-motion:reduce){.sp{animation:none}}</style>"
                f'<g clip-path="url(#fc)"><g clip-path="url(#sc)"{recolor}><image class="sp" href="{href}" x="{x}" y="{y:.2f}" '
                f'width="{img_w * len(durs)}" height="{img_h:.2f}" preserveAspectRatio="none"/></g></g>'
            )
        else:
            body += (
                f'<g clip-path="url(#fc)"{recolor}><image href="{href}" '
                f'x="{x}" y="{y:.0f}" width="{img_w}" height="{img_h:.0f}"/></g>'
            )
    elif pic:
        raw, mime, pw, phh = pic
        img_w, fade, shift = side_w, 130, 50
        iy, ih = M + BAR + 1, h - 2 * M - BAR - 1  # the window area under the title bar
        scaled_w = ih * pw / phh
        shift = min(shift, scaled_w - img_w - (PX - M if band_body else 0))  # a band would show at the right of a narrow image
        defs += (
            f'<clipPath id="pc"><rect x="{M}" y="{iy}" width="{W - 2 * M}" height="{ih}"/></clipPath>'
            f'<linearGradient id="pf" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset="{fade / img_w:.2f}" stop-color="#fff" stop-opacity="1"/></linearGradient>'
            f'<mask id="pm"><rect x="{box_x}" y="{iy}" width="{img_w + 40}" height="{ih}" fill="url(#pf)"/></mask>'
        )
        body += (
            f'<g clip-path="url(#fc)"{recolor}><g clip-path="url(#pc)"><image href="data:{mime};base64,{base64.b64encode(raw).decode()}" '
            f'x="{box_x - shift:.0f}" y="{iy}" width="{scaled_w:.0f}" height="{ih}" preserveAspectRatio="none" mask="url(#pm)"/></g></g>'
        )
    elif fetch:
        fx = box_x + 6
        body += f'<line x1="{box_x - 14}" y1="{top + 26}" x2="{box_x - 14}" y2="{top + ph - 18}" class="sep" stroke-width="1"/>'
        body += t(fx, top + 40, f"{handle.lower()}@{ctx.host}", 13, "ac", "700", mono=True)
        body += t(fx, top + 56, "─" * 22, 11, "t2", mono=True)
        for i, (key, value) in enumerate(fetch):
            y = top + 80 + i * 21
            body += t(fx, y, key, 12.5, "ac", "700", mono=True) + t(fx + 92, y, value, 12.5, "t1", mono=True)
        sy = top + 80 + len(fetch) * 21 - 6
        for i, cls in enumerate(("c-blue", "c-cyan", "c-green", "c-purple", "k1", "k2", "k3", "t2")):
            body += f'<rect x="{fx + i * 24}" y="{sy}" width="20" height="12" rx="2" class="{cls}"/>'
    body += '<g class="bnr">' if band_body else ""

    def sized(text, size):
        """size, or less on a band: its light text could not be read past the end of it."""
        widest = text_width(text, 1, bold=True, mono=mono())
        return min(size, max(8, int(text_w / widest * 2) / 2)) if band_body and text else size

    if term():
        body += t(IX, top + 40, "$", 13, "ac", "700", mono=True) + t(IX + 16, top + 40, "whoami", 13, "t2", "700", mono=True)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], name_size), "ac", "800", mono=True)
        cursor_x = IX + text_width(cfg["name"], sized(cfg["name"], name_size), mono=True) * 0.92 + 8
        if not typing:  # the cursor is where the text is being typed
            body += f'<rect x="{cursor_x:.0f}" y="{top + 58}" width="16" height="32" class="ac" fill-opacity=".85"/>'
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 15), "t1", "600", mono=True)
    elif ctx.theme == "editor":
        body += t(IX, top + 40, "// whoami", 13, "cm", mono=True)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], 36), "fn", "700", mono=True)
        body += t(IX, top + 112, f'"{cfg["role"]}"', sized(cfg["role"] + "  ", 14), "str", mono=True)
    elif ctx.theme == "browser":
        body += t(IX, top + 40, "@" + handle.lower(), 12.5, "t2", "600")
        nw = len(cfg["name"]) * sized(cfg["name"], 36) * 0.54
        body += f'<rect x="{IX - 5}.5" y="{top + 53}.5" width="{nw + 10:.0f}" height="40" rx="2" class="insp" stroke-width="1" stroke-dasharray="3 2"/>'
        body += t(IX, top + 84, cfg["name"], sized(cfg["name"], 36), "t1", "700")
        body += t(IX, top + 110, cfg["role"], sized(cfg["role"], 15), "ac", "600")
    elif ctx.theme == "sql":
        body += code(IX, top + 40, [("db> ", "ac"), ("SELECT ", "kw"), ("name, role ", "t1"), ("FROM ", "kw"), ("me;", "t1")], 13)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], name_size - 2), "ac", "800", mono=True)
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 15), "t1", "600", mono=True)
    elif ctx.theme == "git":
        body += code(IX, top + 40, [("commit ", "t2"), (short_hash(handle), "hash"), (" (", "ref"), ("HEAD -> ", "head"), ("main", "br"), (")", "ref")], 13)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], name_size - 2), "ac", "800", mono=True)
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 15), "t1", "600", mono=True)
    elif ctx.theme == "ide":
        body += t(IX, top + 40, "/** whoami */", 13, "cm", mono=True)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], 36), "fn", "700", mono=True)
        body += t(IX, top + 112, f'"{cfg["role"]}"', sized(cfg["role"] + "  ", 14), "str", mono=True)
    elif ctx.theme == "vim":
        body += t(IX, top + 40, ":e README.md", 13, "t2", "700", mono=True)
        body += t(IX, top + 86, cfg["name"], sized(cfg["name"], name_size), "ac", "800", mono=True)
        if not typing:  # on a band the text is as light as the cursor: only its outline
            body += f'<rect x="{IX}" y="{top + 98}" width="9" height="18" class="{"bo" if band_body else "ac"}" fill-opacity=".85"/>'
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 15), "t1", "600", mono=True)
    elif ctx.theme == "notebook":
        body += t(IX, top + 40, "[*]:", 12.5, "t2", mono=True) + t(IX + 40, top + 40, "%whoami", 12.5, "kw", "700", mono=True)
        body += t(IX, top + 84, cfg["name"], sized(cfg["name"], 36), "t1", "700")
        body += t(IX, top + 110, cfg["role"], sized(cfg["role"], 15), "ac", "600")
    elif ctx.theme == "handheld":
        body += t(IX, top + 40, "▶ START", 12.5, "t2", "700", mono=True, extra='letter-spacing="2"')
        body += t(IX, top + 84, cfg["name"], sized(cfg["name"], 32), "t1", "800", mono=True)
        body += t(IX, top + 110, cfg["role"], sized(cfg["role"], 14), "ac", "700", mono=True)
    elif ctx.theme == "crt":
        body += t(IX, top + 40, "READY.", 16, "t2", mono=True)
        # the cursor is a tspan, so it follows the name whatever font the viewer has
        name = t(IX, top + 86, cfg["name"], sized(cfg["name"], 40), "ac", "700", mono=True)
        body += name if typing else name[:-7] + '<tspan class="cur">█</tspan></text>'
        body += "" if typing else (
            "<style>.cur{animation:cur 1.1s linear infinite}"  # CSS, so reduced motion can stop it
            "@keyframes cur{0%,33.333%{fill-opacity:1}66.667%,100%{fill-opacity:0}}"
            "@media (prefers-reduced-motion:reduce){.cur{animation:none}}</style>")
        body += t(IX, top + 112, cfg["role"], sized(cfg["role"], 17), "t1", mono=True)
    elif ctx.theme == "classic":
        body += t(IX, top + 82 - lift, cfg["name"], sized(cfg["name"], 32), "t1", "700")
        body += t(IX, top + 110 - lift, cfg["role"], sized(cfg["role"], 15), "ac", "700")
    else:  # win11, macos
        body += t(IX, top + 40, "@" + handle.lower(), 12.5, "t2", "600")
        body += t(IX, top + 84, cfg["name"], sized(cfg["name"], 36), "t1", "600" if ctx.theme == "win11" else "700")
        body += t(IX, top + 110, cfg["role"], sized(cfg["role"], 15), "ac", "600")
    if typing:
        size = typed_size(typing, {"crt": 17, "handheld": 14}.get(ctx.theme, 15), text_w - 20)
        by_role = ctx.theme in ("win11", "macos", "browser", "notebook", "classic")  # their role has the accent
        body += typed_text(IX, typing_y, typing, size, "t1", None if by_role else "600")
    body += "</g>" if band_body else ""
    for i, line in enumerate(bio):
        body += t(IX, bio_y + i * 19, line, 14 if ctx.theme == "crt" else 13, "t1" if ctx.theme in ("classic", "handheld", "crt") else "t2",
                  mono=ctx.theme in ("vim", "crt", "sql"))
    body += draw_chips(pills, pills_y + 2, h=28, row_gap=6, size=12.5, pill=True, tcls="ac")
    return {"header.svg": svg(W, h, f"{cfg['name']}: {cfg['role']}", body, defs, band_rules)}


HEADER_ALT_LIMIT = 450  # characters, with the typed lines; the quality report warns over 500


def header_readme(cfg):
    alt = f"{cfg['name']}: {cfg['role']}. {cfg['bio']}"
    for i, line in enumerate(cfg["typing"]):  # as many as fit in a text that is still short to listen to
        more = (" · " if i else " ") + " ".join(line.split())
        if len(alt) + len(more) > HEADER_ALT_LIMIT:
            break
        alt += more
    return [image("header.svg", alt)]


HEADER_CARD = Card(
    id="header",
    name="Header",
    build=build_header,
    readme=header_readme,
    check=header_errors,
    options={
        "name": {"type": "string", "description": "Display name."},
        "role": {"type": "string", "description": "One line under the name."},
        "bio": {"type": "string", "description": "Two or three short sentences, about 180 characters."},
        "pills": {"type": "array", "items": {"type": "string"}, "description": "4 to 6 short tags under the bio."},
        "header_style": {"type": "string", "enum": list(HEADER_STYLES), "default": "default",
                         "description": "Band behind the name with a gradient of the theme's accent: wave, slice or "
                                        "rounded. default draws none."},
        "typing": {"type": "array", "default": [], "maxItems": TYPING_LINES,
                   "items": {"type": "string", "pattern": r"^[^\x00-\x1f]*[^\s\x00-\x1f][^\x00-\x1f]*$"},
                   "description": "Short lines, 40 characters at most, typed one at a time under the role. With reduced "
                                  "motion only the first one is shown."},
        "portrait": {"type": ["string", "null"], "default": None,
                     "description": "Image for the right side: a path from the root of the repository."},
        "portrait_frames": {"type": ["string", "null"], "default": None,
                            "description": "JSON of scripts/frames.py: animates the portrait, a sprite sheet."},
        "portrait_width": {"type": ["number", "null"], "default": 380, "description": "Width in px of a transparent portrait."},
        "fetch": {"type": ["array", "null"], "default": [],
                  "items": {"type": "array", "items": {"type": ["string", "number"]}, "minItems": 2, "maxItems": 2},
                  "description": "[key, value] rows of the info panel, used without a portrait."},
    },
)
