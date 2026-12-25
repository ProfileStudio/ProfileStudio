"""The window of each theme: frame with title bar, and section headings."""
import hashlib

from .drawing import BAR, IX, M, PX, W, bevel, code, fit, t, text_width
from .state import ctx
from .styles import retro, term


def short_hash(seed):
    return hashlib.sha1(seed.encode()).hexdigest()[:7]


def window_title(name, human, command=None):
    """Title of a full-width card in each theme.

    name: the card as a file, a tab or a table, such as "signal". human: its title in the profile's
    language. command: what the terminal theme shows, when it is not the name.
    """
    if ctx.theme == "terminal":
        return command or name
    if ctx.theme == "editor":
        return name + ".ts"
    if ctx.theme == "ide":
        return name.capitalize() + ".kt"
    if ctx.theme == "vim":
        return name + ".md"
    if ctx.theme == "notebook":
        return name + ".ipynb"
    if ctx.theme == "browser":
        return f"github.com/{ctx.login}?tab={name}"
    if ctx.theme == "sql":
        return f"{ctx.login}@db: {name}"
    if ctx.theme == "git":
        return "git log — " + name
    if retro():
        return human.upper()
    return human


WINDOW_RADIUS = {"terminal": 10, "editor": 6, "classic": 0, "win11": 8, "macos": 10, "ide": 8, "vim": 6,
                 "notebook": 4, "handheld": 4, "crt": 18, "browser": 8, "sql": 8, "git": 8}


def shell(w, h, title="", band="", band_end=0):
    """Window frame of the active theme, with its title bar. Returns (defs, body).

    band: a drawing between the window background and everything else; band_end: where it ends.
    """
    fw, fh = w - 2 * M, h - 2 * M
    rx = WINDOW_RADIUS[ctx.theme]
    defs = f'<clipPath id="fc"><rect x="{M}" y="{M}" width="{fw}" height="{fh}" rx="{rx}"/></clipPath>'
    frame = f'<rect x="{M}.5" y="{M}.5" width="{fw - 1}" height="{fh - 1}" rx="{rx}" class="frame" stroke-width="1"/>' + band
    cy = M + BAR // 2
    bar_bg = f'<g clip-path="url(#fc)"><rect x="{M}" y="{M}" width="{fw}" height="{BAR}" class="bar"/></g>'
    bar_line = f'<line x1="{M}" y1="{M + BAR}.5" x2="{w - M}" y2="{M + BAR}.5" class="sep" stroke-width="1"/>'
    lights = "".join(f'<circle cx="{M + 18 + i * 16}" cy="{cy}" r="5" class="k{i + 1}"/>' for i in range(3))

    if ctx.theme in ("terminal", "macos"):
        label = t(w // 2, cy + 4, title, 11.5 if term() else 12, "t2", None if term() else "600",
                  anchor="middle", mono=term()) if title else ""
        return defs, frame + bar_bg + bar_line + lights + label

    if ctx.theme == "editor":
        tab_w = text_width(title, 11.5, mono=True) + 44
        body = frame + bar_bg + bar_line
        body += f'<rect x="{M + 1}" y="{M + 1}" width="{tab_w:.0f}" height="{BAR}" class="tab"/>'
        body += f'<rect x="{M + 1}" y="{M + 1}" width="{tab_w:.0f}" height="2" class="ac"/>'
        body += t(M + 14, cy + 4, title, 11.5, "t1", mono=True) + t(M + tab_w - 14, cy + 4, "×", 12, "t2", anchor="end")
        if w == W:  # line numbers in the gutter of full-width cards
            for n, y in enumerate(range(M + BAR + 26, h - M - 8, 21), 1):
                body += t(M + 24, y, str(n), 10, "ln", anchor="end", mono=True)
        return defs, body

    if ctx.theme == "browser":  # navigation buttons, address field with a padlock, menu
        body = frame + bar_bg + bar_line
        for i, glyph in enumerate(("←", "→", "↻")):
            body += t(M + 16 + i * 20, cy + 4.5, glyph, 13, "t2", anchor="middle")
        fx, fw2 = M + 72, w - M - 104
        body += f'<rect x="{fx}.5" y="{cy - 10}.5" width="{fw2}" height="19" rx="9.5" class="field" stroke-width="1"/>'
        body += (f'<rect x="{fx + 11}" y="{cy - 1}" width="8" height="6" rx="1" class="t2"/>'
                 f'<path d="M{fx + 12.5} {cy - 1}v-2a2.5 2.5 0 0 1 5 0v2" fill="none" class="lk" stroke-width="1.4"/>')
        body += t(fx + 26, cy + 4, fit(title, 11.5, fw2 - 40), 11.5, "t1")
        body += t(w - M - 16, cy + 4.5, "⋮", 14, "t2", "700", anchor="middle")
        return defs, body

    if ctx.theme == "sql":  # database icon, connection, status
        body = frame + bar_bg + bar_line
        x0 = M + 14
        body += (f'<path d="M{x0} {cy - 5}v10a6 2.4 0 0 0 12 0v-10" class="db" stroke-width="1.4"/>'
                 f'<ellipse cx="{x0 + 6}" cy="{cy - 5}" rx="6" ry="2.4" class="db" stroke-width="1.4"/>')
        status = w == W  # the narrow project cards keep only the dot
        body += t(M + 34, cy + 4, fit(title, 11.5, w - 2 * M - (150 if status else 60), mono=True), 11.5, "t1", "600", mono=True)
        dot_x = w - M - (92 if status else 18)
        body += f'<circle cx="{dot_x}" cy="{cy}" r="3.5" class="d-prod"/>'
        body += t(w - M - 82, cy + 4, "connected", 11, "t2", mono=True) if status else ""
        return defs, body

    if ctx.theme == "git":  # branch, title, commit graph in the gutter
        body = frame + bar_bg + bar_line
        body += t(M + 14, cy + 4, "⎇ main", 11.5, "ac", "700", mono=True)
        body += t(w // 2, cy + 4, title, 11.5, "t2", anchor="middle", mono=True)
        y1, y2 = M + BAR + 10, h - M - 10
        if w == W:
            a, b = M + 16, M + 30
            yb, ym = max(M + BAR + 70, band_end), h - M - 46
            body += f'<line x1="{a}" y1="{y1}" x2="{a}" y2="{y2}" class="l1" stroke-width="2"/>'
            if ym - yb > 50:
                body += (f'<path d="M{a} {yb}c0 12 {b - a} 8 {b - a} 22V{ym - 22}c0 14 {a - b} 10 {a - b} 22" '
                         'class="l2" stroke-width="2"/>')
                body += "".join(f'<circle cx="{b}" cy="{y}" r="3.5" class="dot l2" stroke-width="2"/>'
                                for y in range(yb + 44, ym - 22, 52))
            body += f'<circle cx="{a}" cy="{M + PX + 36 - M}" r="4.5" class="ac"/>'
            body += "".join(f'<circle cx="{a}" cy="{y}" r="3.5" class="dot l1" stroke-width="2"/>'
                            for y in range(M + PX + 90 - M, y2 - 6, 60))
        else:
            a = M + 11
            body += f'<line x1="{a}" y1="{y1}" x2="{a}" y2="{y2}" class="l1" stroke-width="2"/>'
            body += f'<circle cx="{a}" cy="{M + BAR + 28}" r="4" class="ac"/>'
        return defs, body

    if ctx.theme == "ide":  # main toolbar: project, branch, run, window buttons; tool window strip
        body = frame + bar_bg + bar_line
        initials = "".join(word[0] for word in title.split()[:2]).upper() or "P"
        body += f'<rect x="{M + 12}" y="{cy - 8}" width="16" height="16" rx="4" class="ac"/>'
        body += t(M + 20, cy + 3.5, initials, 8, "mt", "700", anchor="middle")
        body += t(M + 36, cy + 4, title, 12, "t1", "600")
        body += t(M + 44 + text_width(title, 12, bold=True), cy + 4, "⎇ main", 11.5, "t2")
        body += f'<path d="M{w - M - 152} {cy - 5}l8 5-8 5z" class="d-prod"/>'
        for i, glyph in enumerate(("✕", "▢", "—")):
            body += t(w - M - 18 - i * 36, cy + 4, glyph, 11, "t2", anchor="middle")
        if w == W:
            body += (f'<g clip-path="url(#fc)"><rect x="{M}" y="{M + BAR + 1}" width="26" height="{fh - BAR - 1}" class="strip"/></g>'
                     f'<line x1="{M + 26}.5" y1="{M + BAR + 1}" x2="{M + 26}.5" y2="{h - M}" class="sep" stroke-width="1"/>')
            for i in range(3):
                body += f'<rect x="{M + 7}" y="{M + BAR + 12 + i * 26}" width="12" height="12" rx="3" class="icon" stroke-width="1.3"/>'
        return defs, body

    if ctx.theme == "vim":  # status line on top: mode, file name, encoding; relative line numbers
        body = frame + bar_bg + bar_line
        body += (f'<g clip-path="url(#fc)"><rect x="{M}" y="{M}" width="74" height="{BAR}" class="ac"/></g>'
                 + t(M + 37, cy + 4, "NORMAL", 11, "mt", "700", anchor="middle", mono=True))
        body += t(M + 86, cy + 4, title, 11.5, "t1", "600", mono=True)
        body += t(w - M - 12, cy + 4, "utf-8 · unix", 11, "t2", anchor="end", mono=True)
        if w == W:
            cur = 3
            for n, y in enumerate(range(M + BAR + 26, h - M - 8, 21), 1):
                num, cls = (str(n), "ac") if n == cur else (str(abs(n - cur)), "ln")
                body += t(M + 26, y, num, 10, cls, "700" if n == cur else None, anchor="end", mono=True)
        return defs, body

    if ctx.theme == "notebook":  # file name, toolbar glyphs, kernel status
        body = frame + bar_bg + bar_line
        body += t(M + 14, cy + 4, title, 11.5, "t1", "600", mono=True)
        x = M + 26 + text_width(title, 11.5, mono=True)
        for glyph in ("+", "✂", "⧉", "▶", "■", "↻") if w == W else ():
            body += t(x, cy + 4, glyph, 12, "t2", anchor="middle")
            x += 22
        body += t(w - M - 30, cy + 4, "Python 3", 11, "t2", anchor="end")
        body += f'<circle cx="{w - M - 18}" cy="{cy}" r="5" fill="none" class="sep" stroke-width="1.6"/>'
        return defs, body

    if ctx.theme == "handheld":  # dark screen label, power light and two buttons
        body = frame.replace('stroke-width="1"', 'stroke-width="2"')
        body += f'<g clip-path="url(#fc)"><rect x="{M}" y="{M}" width="{fw}" height="{BAR}" class="bar"/></g>'
        body += f'<rect x="{M + 12}" y="{cy - 4}" width="8" height="8" class="mt"/>'
        body += t(M + 30, cy + 4, title, 11, "mt", "700", mono=True, extra='letter-spacing="1.5"')
        for i, glyph in enumerate(("A", "B")):
            bx = w - M - 20 - i * 24
            body += f'<circle cx="{bx}" cy="{cy}" r="8" class="mt"/>' + t(bx, cy + 3.5, glyph, 9, "t1", "700", anchor="middle", mono=True)
        return defs, body

    if ctx.theme == "crt":  # screen label and a terminal number
        body = frame + bar_line
        body += t(M + 18, cy + 5, "▌" + title, 14, "ac", "700", mono=True, extra='letter-spacing="1"')
        body += t(w - M - 18, cy + 5, "TTY1", 14, "t2", anchor="end", mono=True)
        return defs, body

    if ctx.theme == "classic":
        defs += '<linearGradient id="tb" x1="0" x2="1"><stop offset="0" class="tb1"/><stop offset="1" class="tb2"/></linearGradient>'
        body = f'<rect x="{M}" y="{M}" width="{fw}" height="{fh}" class="frame"/>' + bevel(M, M, fw, fh) + band
        body += f'<rect x="{M + 3}" y="{M + 3}" width="{fw - 6}" height="20" fill="url(#tb)"/>'
        body += t(M + 9, M + 17, title, 12, "tbt", "700")
        for i, glyph in enumerate(("×", "□", "_")):
            bx = w - M - 5 - 16 - i * 16 - (2 if i else 0)
            body += f'<rect x="{bx}" y="{M + 6}" width="16" height="14" class="frame"/>' + bevel(bx, M + 6, 16, 14)
            body += t(bx + 8, M + 17, glyph, 11, "t1", "700", anchor="middle")
        return defs, body

    # win11
    body = frame + f'<rect x="{M + 14}" y="{cy - 7}" width="14" height="14" rx="3" class="ac"/>'
    body += t(M + 38, cy + 4, title, 12, "t1") if title else ""
    for i, glyph in enumerate(("✕", "▢", "—")):
        body += t(w - M - 24 - i * 44, cy + 4, glyph, 11, "t2", anchor="middle")
    return defs, body


def titles(top, title, subtitle, cmd, ident, name, cell):
    """Section heading of a full-width card.

    cmd: the shell command (terminal). ident: the function name (editor, ide, notebook). name: the
    table (sql), the same as in window_title(). cell: the number of the cell (notebook).
    """
    if term():
        return (
            t(IX, top + 40, "$", 14, "ac", "700", mono=True)
            + t(IX + 18, top + 40, cmd, 14, "t1", "700", mono=True)
            + t(IX, top + 62, f"# {title} · {subtitle}", 12, "t2", mono=True)
        )
    if ctx.theme == "editor":
        return (
            code(IX, top + 40, [("export function ", "kw"), (ident, "fn"), ("() {", "t1")])
            + t(IX, top + 62, f"// {title} · {subtitle}", 12, "cm", mono=True)
        )
    if ctx.theme == "browser":
        tw = len(title) * 22 * 0.54  # the box hugs the text, so a closer estimate than text_width
        tip = f"h2.title  {tw:.0f}×30"
        tip_w = text_width(tip, 10.5, mono=True) + 12
        return (
            f'<rect x="{IX - 5}.5" y="{top + 15}.5" width="{tw + 10:.0f}" height="30" rx="2" class="insp" stroke-width="1" stroke-dasharray="3 2"/>'
            + t(IX, top + 38, title, 22, "t1", "700")
            + f'<rect x="{IX + tw + 14:.0f}" y="{top + 20}" width="{tip_w:.0f}" height="20" rx="3" class="tip"/>'
            + t(IX + tw + 20, top + 34, tip, 10.5, "tipt", mono=True)
            + t(IX, top + 62, subtitle, 12.5, "t2", "600")
        )
    if ctx.theme == "sql":
        return (
            code(IX, top + 40, [("db> ", "ac"), ("SELECT * FROM ", "kw"), (name, "t1"), (";", "t2")])
            + t(IX, top + 62, f"-- {title} · {subtitle}", 12, "cm", mono=True)
        )
    if ctx.theme == "git":
        return (
            code(IX, top + 40, [(short_hash(ident) + " ", "hash"), ("(", "ref"), ("HEAD -> ", "head"), ("main", "br"),
                                (") ", "ref"), (title, "t1")], 14)
            + t(IX, top + 62, subtitle, 12, "t2", mono=True)
        )
    if ctx.theme == "ide":
        return (
            code(IX, top + 40, [("fun ", "kw"), (ident, "fn"), ("() {", "t1")])
            + t(IX, top + 62, f"// {title} · {subtitle}", 12, "cm", mono=True)
        )
    if ctx.theme == "vim":
        return (
            t(IX, top + 40, "##", 14, "ac", "700", mono=True) + t(IX + 26, top + 40, title, 14, "t1", "700", mono=True)
            + t(IX, top + 62, f"> {subtitle}", 12, "t2", mono=True)
        )
    if ctx.theme == "notebook":
        cx = IX + 44
        return (
            f'<rect x="{IX - 14}" y="{top + 21}" width="3" height="50" class="sel"/>'
            + t(IX, top + 40, f"[{cell}]:", 12, "t2", mono=True)
            + f'<rect x="{cx}.5" y="{top + 23}.5" width="{W - IX - cx - 1}" height="25" rx="2" class="cell" stroke-width="1"/>'
            + code(cx + 10, top + 40, [("profile", "t1"), (".", "t1"), (ident, "fn"), ("()", "t1")], 12.5, "400")
            + t(IX, top + 66, f"[{cell}]:", 12, "op", mono=True)
            + t(cx + 10, top + 66, f"{title} · {subtitle}", 12.5, "t2", "600")
        )
    if retro():
        return (
            t(IX, top + 40, ("▶ " if ctx.theme == "handheld" else "> ") + title.upper(), 15 if ctx.theme == "handheld" else 17,
              "ac", "700", mono=True, extra='letter-spacing="1"')
            + t(IX, top + 62, subtitle, 12 if ctx.theme == "handheld" else 15, "t2", mono=True)
        )
    if ctx.theme == "classic":
        return t(IX, top + 40, title, 16, "t1", "700") + t(IX, top + 60, subtitle, 12, "t2")
    weight = "600" if ctx.theme == "win11" else "700"
    return t(IX, top + 38, title, 22, "t1", weight) + t(IX, top + 60, subtitle, 12.5, "t2", "600")
