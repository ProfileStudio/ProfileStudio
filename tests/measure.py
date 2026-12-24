"""Where the texts of a card end up, estimated from the SVG.

Fonts differ between systems, so widths are estimates: the same factors the generator uses to lay
the cards out, kept here as a second copy so that loosening them there cannot hide an overflow.
A text after a logo is measured with the real widths of its font (font_widths.py).
"""
import xml.etree.ElementTree as ET

from tests import font_widths

SVG = "{http://www.w3.org/2000/svg}"
MARGIN = 6  # transparent margin around each card
MONO_THEMES = ("vim", "handheld", "crt", "sql")  # their body font is monospace too
CONTAINERS = ("tile", "chip", "pill", "field", "tip")  # classes of boxes that hold text


def typed_lines(element):
    """The lines of a <text> of "typing", [] in any other."""
    return ["".join(child.itertext()) for child in element
            if child.get("class", "")[:1] == "w" and child.get("class")[1:].isdigit()]


class Text:
    def __init__(self, element, theme):
        self.text = "".join(
            (child.text or "") for child in element.iter() if child.tag in (SVG + "text", SVG + "tspan"))
        lines = typed_lines(element)
        if lines:  # they take turns: the room is the one of the longest, with its prompt and cursor
            self.text = self.text.replace("".join(lines), max(lines, key=len))
        self.size = float(element.get("font-size"))
        self.x, self.y = float(element.get("x")), float(element.get("y"))
        classes = element.get("class", "").split()
        self.tooltip = "tipt" in classes
        weight = element.get("font-weight")
        if "m" in classes or theme in MONO_THEMES:
            factor = 0.62
        else:
            factor = 0.6 if weight and int(weight) >= 600 else 0.55
        spacing = float(element.get("letter-spacing", 0))
        self.width = len(self.text) * (self.size * factor + spacing)
        anchor = element.get("text-anchor")
        self.left = self.x - (self.width if anchor == "end" else self.width / 2 if anchor == "middle" else 0)
        self.right = self.left + self.width

    def __repr__(self):
        return f"{self.text!r} at y={self.y:g}, x={self.left:.0f} to {self.right:.0f}"


class Card:
    def __init__(self, svg, theme):
        root = ET.fromstring(svg)
        self.width, self.height = float(root.get("width")), float(root.get("height"))
        self.texts = [Text(e, theme) for e in root.iter(SVG + "text")]
        elements = list(root.iter())
        after_logo = {after for before, after in zip(elements, elements[1:])
                      if before.tag == SVG + "path" and " si-" in before.get("class", "")}
        for element, text in zip(root.iter(SVG + "text"), self.texts):
            if element in after_logo:
                text.width = font_widths.width(text.text, font_widths.PILL_FONTS[theme][0], text.size)
                text.right = text.left + text.width
        self.boxes = [
            tuple(float(r.get(k)) for k in ("x", "y", "width", "height"))
            for r in root.iter(SVG + "rect")
            if set(r.get("class", "").split()) & set(CONTAINERS)
        ]

    def outside_the_card(self, slack=1):
        """Texts that cross the frame on the left, the right or the bottom."""
        return [t for t in self.texts
                if t.left < MARGIN - slack or t.right > self.width - MARGIN + slack or t.y > self.height - MARGIN]

    def outside_their_box(self, slack=2):
        """Texts drawn on a tile, chip or pill that are wider than it.

        The slack is wider here because boxes have no margin of their own: a tile label that ends
        right at the edge of its tile is within the error of the estimate.
        """
        out = []
        for t in self.texts:
            middle = t.y - t.size * 0.35
            holders = [(x, w) for x, y, w, h in self.boxes
                       if y <= middle <= y + h and x <= (t.left + t.right) / 2 <= x + w]
            if holders:
                x, w = min(holders, key=lambda b: b[1])
                if t.left < x - slack or t.right > x + w + slack:
                    out.append(t)
        return out

    def collisions(self, slack=1):
        """Pairs of texts on the same line that run into each other.

        The browser theme puts an "element inspector" tooltip right after each heading, placed with
        a tighter estimate than these; that pair is not checked.
        """
        out = []
        for i, a in enumerate(self.texts):
            for b in self.texts[i + 1:]:
                same_line = abs(a.y - b.y) < min(a.size, b.size) * 0.5
                if same_line and not (a.tooltip or b.tooltip) and min(a.right, b.right) - max(a.left, b.left) > slack:
                    out.append((a, b))
        return out
