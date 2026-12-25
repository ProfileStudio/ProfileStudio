"""The typed line of the header ("typing"): lines written and erased one at a time, in CSS only.

Every character is a <tspan> whose font size goes between 0 and its own. At 0 it takes no room, so the
browser places the cursor after the last visible one, whatever font the viewer has: nothing is measured
or clipped. The still state is the first line; reduced motion removes the animation and leaves that.
"""
import math
import unicodedata

from .drawing import esc
from .state import ctx
from .styles import mono

TYPING_LINES = 5
TYPING_LENGTH = 40  # characters of a line
TYPING_MIN_SIZE = 11  # font size
TYPE_MS, ERASE_MS, HOLD_MS, GAP_MS = 70, 35, 1800, 400
# What the theme writes before the line: (text, class)
TYPING_PROMPTS = {"terminal": ("$ ", "ac"), "vim": (":", "t2"), "sql": ("db> ", "ac"), "git": ("$ ", "ac"),
                  "editor": ("// ", "cm"), "ide": ("// ", "cm"), "crt": ("> ", "t2"), "handheld": ("> ", "t2")}


def characters(text):
    """text split where a person would: an emoji sequence, a flag or a letter with its accents is one."""
    out = []
    for c in " ".join(text.split()):
        code = ord(c)
        joins = (unicodedata.combining(c) or unicodedata.category(c) in ("Mn", "Me", "Mc")
                 or code == 0x200D or 0xFE00 <= code <= 0xFE0F or 0x1F3FB <= code <= 0x1F3FF or 0xE0020 <= code <= 0xE007F)
        flag = 0x1F1E6 <= code <= 0x1F1FF and out and len(out[-1]) == 1 and 0x1F1E6 <= ord(out[-1]) <= 0x1F1FF
        if out and (joins or flag or out[-1][-1] == "\u200d"):
            out[-1] += c
        else:
            out.append(c)
    return out


def typed_width(text, size):
    """Estimated width in px, prompt and cursor included. Emoji and CJK take more than a letter."""
    prompt = TYPING_PROMPTS.get(ctx.theme, ("", ""))[0]
    wide = sum(len(c) > 1 or unicodedata.east_asian_width(c) in "WF" for c in characters(text))
    letters = len(characters(text)) - wide + len(prompt) + 1
    return (letters * (0.62 if mono() else 0.58) + wide * 1.4) * size


def typed_size(lines, size, width):
    """The font size, at most size, with which every line fits width."""
    widest = max(typed_width(line, 1) for line in lines)
    return min(size, int(width / widest * 2) / 2)


def typing_errors(value, width):
    """What is wrong with "typing". width: px of the text column, or None when it is not known."""
    if not isinstance(value, list):
        return
    for i, line in enumerate(value):
        if not isinstance(line, str):
            continue
        where, length = f"typing[{i}]", len(characters(line))
        if length > TYPING_LENGTH:
            yield where, f"{where}: it has {length} characters; use at most {TYPING_LENGTH}, so it is read before it changes."
        elif width and line.strip() and typed_size([line], TYPING_MIN_SIZE, width) < TYPING_MIN_SIZE:
            fits = length
            while fits > 1 and typed_width("".join(characters(line)[:fits]), TYPING_MIN_SIZE) > width:
                fits -= 1
            yield where, (f"{where}: it does not fit beside the portrait; write at most {fits} characters "
                          f"(it has {length}) or lower portrait_width.")


def seconds(ms):
    return f"{ms / 1000:.3f}".rstrip("0").rstrip(".") + "s"


def typed_text(x, y, lines, size, cls, weight=None):
    """The <text> with every line and the cursor, and its <style>. Classes: w0.. lines, i1.. positions, wc."""
    lines = [characters(line) for line in lines]
    prompt, prompt_cls = TYPING_PROMPTS.get(ctx.theme, ("", ""))
    body = f'<tspan class="{prompt_cls}">{esc(prompt)}</tspan>' if prompt else ""
    alone = len(lines) == 1  # typed once, and it stays
    for n, line in enumerate(lines):
        chars = "".join(f'<tspan{f" class={chr(34)}i{i}{chr(34)}" if i else ""}>'
                        + (esc(c) if alone else f"<tspan>{esc(c)}</tspan>") + "</tspan>" for i, c in enumerate(line))
        body += f'<tspan class="w{n}">{chars}</tspan>'
    cursor = "█" if ctx.theme in ("terminal", "vim", "sql", "git", "crt", "handheld") else "|"
    body += f'<tspan class="wc ac">{cursor}</tspan>'
    font = "m" if mono() else "f"
    bold = f' font-weight="{weight}"' if weight else ""
    text = f'<text x="{x}" y="{y}" font-size="{size:g}" class="{font} {cls}"{bold} xml:space="preserve">{body}</text>'
    return typing_css([len(line) for line in lines]) + text


def typing_css(lengths):
    """One @keyframes per line: visible during its turn. Characters use it with a delay by position."""
    longest = max(lengths)
    if len(lengths) == 1:
        css = "@keyframes w0{from{font-size:0}}.w0 tspan{animation:w0 1ms step-end backwards}"
        css += "".join(f"tspan.i{i}{{animation-delay:{seconds(i * TYPE_MS)}}}" for i in range(1, longest))
        still = ".w0 tspan"
    else:
        busy = [n * (TYPE_MS + ERASE_MS) for n in lengths]
        # A character shows when its two copies of the turn overlap: the one moved later by typing and
        # the one moved earlier by erasing. They must not meet again on the other side of the loop.
        others = len(lengths) - 1
        hold = max([HOLD_MS] + [math.ceil((busy[i] - sum(busy) + busy[i] - (others + 1) * GAP_MS) / others) + 50
                                for i in range(len(lengths))])
        total = sum(busy) + len(lengths) * (hold + GAP_MS)
        css, start = "", 0
        share = lambda ms: f"{ms / total * 100:.3f}".rstrip("0").rstrip(".") + "%"
        for n, length in enumerate(busy):
            end = start + length + hold
            before = f"0%{{font-size:0}}{share(start)}{{font-size:1em}}" if start else "0%{font-size:1em}"
            css += f"@keyframes w{n}{{{before}{share(end)}{{font-size:0}}}}.w{n} tspan{{animation:w{n} {total}ms step-end infinite}}"
            start = end + GAP_MS
        css += ",".join(f".w{n} tspan tspan" for n in range(1, len(lengths))) + "{font-size:0}"  # still state
        for i in range(1, longest):  # "tspan.i1" and not ".i1": it has to win over the shorthand of its line
            css += f"tspan.i{i}{{animation-delay:{seconds(i * TYPE_MS - total)}}}.i{i} tspan{{animation-delay:{seconds(-i * ERASE_MS)}}}"
        still = ",".join(f".w{n} tspan" for n in range(len(lengths)))
    return (f"<style>{css}.wc{{animation:wc 1.1s step-end infinite}}@keyframes wc{{50%{{fill-opacity:0}}}}"
            f"@media (prefers-reduced-motion:reduce){{{still},.wc{{animation:none}}}}</style>")
