"""Advance of the printable ASCII characters (32 to 126), in thousandths of the font size.

Measured with canvas.measureText() in Chromium on Windows. A second copy, apart from the estimate of
the generator, so that the tests see how much room the text of a pill really takes.
"""
SEGOE_UI = [274, 284, 392, 591, 539, 818, 800, 230, 302, 302, 417, 684, 217, 400, 217, 390, 539, 539, 539, 539, 539,
    539, 539, 539, 539, 539, 217, 217, 684, 684, 684, 448, 955, 645, 573, 619, 701, 506, 488, 686, 710, 266, 357,
    580, 471, 898, 748, 754, 560, 754, 598, 531, 524, 687, 621, 934, 590, 553, 570, 302, 379, 302, 684, 415, 268,
    509, 588, 462, 589, 523, 313, 589, 566, 242, 242, 497, 242, 861, 566, 586, 588, 589, 348, 424, 339, 566, 479,
    723, 459, 484, 452, 302, 239, 302, 684]
ARIAL = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556,
    556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500,
    667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333,
    556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500,
    722, 500, 500, 500, 334, 260, 334, 584]
TAHOMA = [313, 332, 401, 728, 546, 977, 674, 211, 383, 383, 546, 728, 303, 363, 303, 382, 546, 546, 546, 546, 546,
    546, 546, 546, 546, 546, 354, 354, 728, 728, 728, 474, 909, 600, 589, 601, 678, 561, 521, 667, 675, 373, 417,
    588, 498, 771, 667, 708, 551, 708, 621, 557, 584, 656, 597, 902, 581, 576, 559, 383, 382, 383, 728, 546, 546,
    525, 553, 461, 553, 526, 318, 553, 558, 229, 282, 498, 229, 840, 558, 543, 553, 553, 360, 446, 334, 558, 498,
    742, 495, 498, 444, 480, 382, 480, 728]
SEGOE_UI_VARIABLE = [274, 284, 392, 591, 539, 818, 800, 230, 302, 302, 417, 684, 217, 400, 217, 390, 539, 379, 539,
    539, 539, 539, 539, 539, 539, 539, 217, 217, 684, 684, 684, 448, 955, 645, 573, 619, 701, 506, 488, 686, 710,
    266, 357, 580, 471, 898, 748, 754, 560, 754, 598, 531, 524, 687, 621, 934, 590, 553, 570, 302, 379, 302, 684,
    415, 268, 509, 588, 462, 589, 523, 313, 589, 566, 242, 242, 497, 242, 861, 566, 586, 588, 589, 348, 424, 339,
    566, 479, 723, 459, 484, 452, 302, 239, 302, 684]

# Monospace advances
CONSOLAS, CASCADIA, LUCIDA_CONSOLE, LIBERATION_MONO = 550, 586, 603, 600

# Theme -> font of its pills on Windows, then the one most other systems fall back to
PILL_FONTS = {
    **{theme: (SEGOE_UI, ARIAL) for theme in ("terminal", "notebook", "browser", "git")},
    "win11": (SEGOE_UI_VARIABLE, ARIAL), "classic": (TAHOMA, ARIAL), "macos": (ARIAL, SEGOE_UI),
    "editor": (CASCADIA, LIBERATION_MONO),
    **{theme: (CONSOLAS, LIBERATION_MONO) for theme in ("ide", "vim", "sql")},
    **{theme: (LUCIDA_CONSOLE, LIBERATION_MONO) for theme in ("handheld", "crt")},
}


def width(text, font, size=12):
    """font: a table above, or the advance of a monospace font."""
    if isinstance(font, int):
        return len(text) * font * size / 1000
    return sum(font[ord(c) - 32] for c in text) * size / 1000
