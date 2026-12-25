"""The Markdown of README.md as HTML, for preview.html only. GitHub renders the real README.

An approximation of the common parts: images, links (also by reference), bold, italics, headings,
lists, quotes, simple tables and rules. What it does not recognize stays as it is, and so does HTML.
Code is turned into text before this (see readme.py). Every pattern is linear or bounded.
"""
import html
import re

from .drawing import esc

# a line that starts one of these tags, or is one tag alone, is HTML until the next blank line
MD_HTML_BLOCK = re.compile(
    r" {0,3}<(?:!--|/?(?:address|article|aside|blockquote|body|caption|center|col|colgroup|dd|details|dialog|div|dl|"
    r"dt|fieldset|figcaption|figure|footer|form|h[1-6]|head|header|hr|html|li|main|menu|nav|ol|p|picture|pre|"
    r"script|section|source|style|summary|table|tbody|td|textarea|tfoot|th|thead|tr|track|ul)(?=[\s/>]|$))", re.I)
MD_LONE_TAG = re.compile(r" {0,3}</?[A-Za-z][A-Za-z0-9-]*(?:[^<>\"']|\"[^\"<]*\"|'[^'<]*')*>[ \t]*")
MD_PROTECTED = re.compile(
    r"<(code|pre)\b[^<>]*>[^<]*</\1>"  # code, already text
    r"|<((?:https?://|mailto:)[^\s<>]*)>"  # an autolink
    r"|</?[A-Za-z!](?:[^<>\"']|\"[^\"<]{0,4000}\"|'[^'<]{0,4000}')*>"  # any other tag, attributes included
    r"|\\([\\`*_{}\[\]()#+\-.!|>~])")  # an escaped character
MD_TARGET = (r"(?:\([ \t]{0,20}<?((?:[^\s()<>]|\([^\s()<>]{0,500}\)){0,2000})>?(?:[ \t]{1,20}\"[^\"\n]{0,300}\")?"
             r"[ \t]{0,20}\)|\[([^\[\]]{0,200})\])")
MD_IMG = re.compile(r"!\[([^\[\]]{0,500})\]" + MD_TARGET)
MD_A = re.compile(r"\[([^\[\]]{0,1000})\]" + MD_TARGET)
MD_URL = re.compile(r"\bhttps?://[^\s<>\x00]+")
MD_EMPHASIS = (  # nothing inside holds the mark itself, so each scan stops at the next one
    (re.compile(r"\*\*(?=[^\s*])([^*\n]+)(?<=\S)\*\*"), "strong"),
    (re.compile(r"(?<!\w)__(?=[^\s_])([^_\n]+)(?<=\S)__(?!\w)"), "strong"),
    (re.compile(r"(?<![\w*])\*(?=[^\s*])([^*\n]+)(?<=\S)\*(?![\w*])"), "em"),
    (re.compile(r"(?<!\w)_(?=[^\s_])([^_\n]+)(?<=\S)_(?!\w)"), "em"),
)
MD_HELD = re.compile("\x00(\\d+)\x00")
MD_DEFINITION = re.compile(r" {0,3}\[([^\[\]\n]{1,200})\]:[ \t]*<?([^\s<>]+)>?(?:[ \t].*)?")
MD_ITEM = re.compile(r"([ \t]*)([-*+]|\d{1,9}[.)])(?:[ \t]+|$)")
MD_GAP = '<div style="height:10px"></div>'  # a blank line separates paragraphs on GitHub
MD_CELL = "border:1px solid var(--bd);padding:6px 13px"
MD_QUOTE = "margin:0;padding:0 1em;border-left:.25em solid var(--bd);opacity:.75"


def md_url(url):
    """The address, escaped for an attribute, or None: only web, mail and relative ones are converted."""
    url = html.unescape(url)
    scheme = re.match(r"([a-z][a-z0-9+.-]*):", re.sub(r"[\x00-\x20]", "", url).lower())
    if "\x00" in url or not url or scheme and scheme.group(1) not in ("http", "https", "mailto"):
        return None
    return esc(url)


def md_inline(text, refs):
    """One line of Markdown. Tags and code are set aside, so nothing inside them is touched."""
    held = []  # (what goes back, what it was)

    def hold(out, was):
        held.append((out, was))
        return f"\x00{len(held) - 1}\x00"

    def original(value):  # for an attribute: what was set aside returns as text, never as a tag
        return esc(html.unescape(MD_HELD.sub(lambda m: held[int(m.group(1))][1], value)))

    def whole(value):
        return MD_HELD.sub(lambda m: held[int(m.group(1))][0], value)

    def protected(m):
        if m.group(2) is not None:
            url = md_url(m.group(2))
            return hold(f'<a href="{url}">{url}</a>', m.group(0)) if url else m.group(0)
        return hold(m.group(3) if m.group(3) is not None else m.group(0), m.group(0))

    def target(m):
        found = m.group(2) if m.group(2) is not None else refs.get((m.group(3) or m.group(1)).lower(), "")
        return md_url(found)

    def image(m):
        url = target(m)
        return hold(f'<img src="{url}" alt="{original(m.group(1))}">', m.group(0)) if url else m.group(0)

    def link(m):
        url = target(m)
        return hold(f'<a href="{url}">{whole(emphasis(m.group(1)))}</a>', m.group(0)) if url else m.group(0)

    def emphasis(part):
        for pattern, tag in MD_EMPHASIS:
            part = pattern.sub(rf"<{tag}>\1</{tag}>", part)
        return part

    text = MD_PROTECTED.sub(protected, text.replace("\x00", ""))
    text = MD_A.sub(link, MD_IMG.sub(image, text))
    text = MD_URL.sub(lambda m: hold(m.group(0), m.group(0)), text)  # its "_" are not italics
    return whole(emphasis(text))


def md_heading(line):
    """(level, text) of an ATX heading, or None."""
    text = line.lstrip(" ")
    level = len(text) - len(text.lstrip("#"))
    if len(line) - len(text) > 3 or not 1 <= level <= 6 or text[level:level + 1] not in (" ", "\t"):
        return None
    title = text[level:].strip()
    closed = title.rstrip("#")
    return level, closed.rstrip() if closed.endswith((" ", "\t")) else title


def md_rule(line):
    marks = line.replace(" ", "").replace("\t", "")
    return len(marks) >= 3 and marks[0] in "-*_" and marks == marks[0] * len(marks) and not line.startswith("    ")


def md_separator(line):
    """The line under the header of a table, such as |---|:--:|."""
    return "|" in line and "-" in line and not line.strip(" \t|:-")


def md_cells(line):
    line = MD_PROTECTED.sub(lambda m: m.group(0).replace("|", "&#124;"), line.strip())
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") else line
    return [cell.strip() for cell in line.split("|")]


def md_table(rows, refs):
    out = ['<table style="border-collapse:collapse">']
    for i, row in enumerate(rows):
        tag = "th" if not i else "td"
        cells = "".join(f'<{tag} style="{MD_CELL}">{md_inline(c, refs)}</{tag}>' for c in md_cells(row))
        out.append(f"<tr>{cells}</tr>")
    return out + ["</table>"]


def md_list(lines, refs):
    """Items, nested by their indentation; a line that is no item continues the one before."""
    out, open_lists = [], []  # (indent, tag)
    for line in lines:
        item = MD_ITEM.match(line)
        if not item:
            if line.strip():
                out.append(md_inline(line.strip(), refs))
            continue
        indent, mark = len(item.group(1).expandtabs(4)), item.group(2)
        tag = "ol" if mark[0].isdigit() else "ul"
        while open_lists and (indent < open_lists[-1][0] or indent == open_lists[-1][0] and tag != open_lists[-1][1]):
            out.append(f"</li></{open_lists.pop()[1]}>")
        if open_lists and (indent < open_lists[-1][0] + 2 or len(open_lists) >= 8):
            out.append("</li>")
        else:
            start = f' start="{int(mark[:-1])}"' if tag == "ol" and int(mark[:-1]) != 1 else ""
            out.append(f"<{tag}{start}>")
            open_lists.append((indent, tag))
        out.append("<li>" + md_inline(line[item.end():], refs))
    while open_lists:
        out.append(f"</li></{open_lists.pop()[1]}>")
    return out


def md_blocks(lines, refs, depth=0):
    out, i, raw, text_above = [], 0, False, False
    while i < len(lines):
        line = lines[i]
        above, text_above = text_above, False
        if not line.strip():
            out.append(MD_GAP)
            raw = False
            i += 1
            continue
        raw = raw or bool(MD_HTML_BLOCK.match(line) or not above and MD_LONE_TAG.fullmatch(line))
        heading = md_heading(line)
        if raw:
            out.append(line)
        elif heading:
            out.append(f"<h{heading[0]}>{md_inline(heading[1], refs)}</h{heading[0]}>")
        elif above and line.strip(" \t") and not line.strip(" \t").strip("=") or above and line.strip() == "---":
            level = 1 if "=" in line else 2
            out[-1] = f"<h{level}>{out[-1]}</h{level}>"
        elif md_rule(line):
            out.append("<hr>")
        elif line.lstrip().startswith(">") and depth < 5:
            quoted = []
            while i < len(lines) and lines[i].strip():
                each = lines[i].lstrip()
                quoted.append(each[2:] if each.startswith("> ") else each[1:] if each.startswith(">") else each)
                i += 1
            out += [f'<blockquote style="{MD_QUOTE}">', *md_blocks(quoted, refs, depth + 1), "</blockquote>"]
            continue
        elif MD_ITEM.match(line) and not line.startswith("    "):
            items = []
            while i < len(lines) and lines[i].strip() and (MD_ITEM.match(lines[i]) or lines[i][:1] in " \t"):
                items.append(lines[i])
                i += 1
            out += md_list(items, refs)
            continue
        elif "|" in line and i + 1 < len(lines) and md_separator(lines[i + 1]):
            rows = [line]
            i += 2
            while i < len(lines) and "|" in lines[i]:
                rows.append(lines[i])
                i += 1
            out += md_table(rows, refs)
            continue
        else:
            broken = line.endswith(("  ", "\\"))
            out.append(md_inline(line[:-1] if line.endswith("\\") else line, refs) + ("<br>" if broken else ""))
            text_above = True
        i += 1
    return out


def markdown_preview(text):
    """The HTML lines of preview.html for the Markdown of README.md."""
    refs, lines = {}, []
    for line in text.splitlines():
        found = MD_DEFINITION.fullmatch(line)
        if found:
            refs.setdefault(found.group(1).lower(), found.group(2))
        else:
            lines.append(line)
    return md_blocks(lines, refs)
