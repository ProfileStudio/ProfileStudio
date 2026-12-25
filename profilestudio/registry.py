"""The cards of a profile, in the order of README.md, and the options that belong to no card."""
from .cards.header import HEADER_CARD
from .cards.links import LINKS_CARD
from .cards.signal import SIGNAL_CARD
from .cards.projects import PROJECTS_CARD
from .cards.notable import NOTABLE_CARD
from .cards.languages import LANGUAGES_CARD
from .cards.toolkit import TOOLKIT_CARD
from .cards.activity import ACTIVITY_CARD
from .cards.habits import HABITS_CARD
from .cards.achievements import ACHIEVEMENTS_CARD
from .cards.footer import FOOTER_CARD
from .clock import parse_zone
from .hints import suggestion
from .strings import STRINGS
from .styles import COLOR, ROLES, SCHEMES, accent_errors, override_errors
from .themes import ACCENTS, THEMES

CARDS = (
    HEADER_CARD,
    LINKS_CARD,
    SIGNAL_CARD,
    PROJECTS_CARD,
    NOTABLE_CARD,
    LANGUAGES_CARD,
    TOOLKIT_CARD,
    ACTIVITY_CARD,
    HABITS_CARD,
    ACHIEVEMENTS_CARD,
    FOOTER_CARD,
)

COLOR_PATTERN = rf"^\s*(?:{COLOR.pattern})\s*$"
COLOR_VALUE = {"type": "string", "pattern": COLOR_PATTERN}
OWN_ACCENT_PATTERN = rf"^(?=#|rgb|hsl)(?:{COLOR.pattern})\s*$"  # as is_own_accent() tells them apart
NOTES = {"^_": {}}  # keys that start with "_" are ignored
COLOR_ROLES = {"type": "object", "additionalProperties": False, "patternProperties": NOTES,
               "properties": {role: COLOR_VALUE for role in ROLES}}
CSS_VALUE = {"type": "string", "pattern": "^[^<>]*$"}


def general_errors(cfg):
    """What the schema of the general options cannot say, or says with less detail."""
    theme = cfg["theme"]
    if theme not in THEMES:
        yield "theme", f"Unknown theme {theme!r}; use one of: {', '.join(THEMES)}.{suggestion(theme, THEMES)}"
    yield from accent_errors(cfg["accent"])
    yield from override_errors(cfg["theme_overrides"])
    try:
        parse_zone(cfg["timezone"])
    except ValueError as error:
        yield "timezone", str(error)


GENERAL_CHECK = general_errors
GENERAL_OPTIONS = {  # written like Card.options
    "login": {"type": "string", "minLength": 1,
              "description": "GitHub username; all live data is fetched for it."},
    "theme": {"type": "string", "enum": list(THEMES), "default": "terminal", "description": "Look of every card."},
    "accent": {
        "default": None,
        "anyOf": [
            {"type": "string", "enum": [*ACCENTS, ""]},
            {"type": "string", "pattern": OWN_ACCENT_PATTERN},
            {"type": "object", "required": ["light", "dark"],
             "properties": {"light": COLOR_VALUE, "dark": COLOR_VALUE}},
            {"type": "null"},
        ],
        "description": 'An accent name, a color like "#ff6600", or {"light", "dark"}. Default: the one of the theme.'},
    "host": {"type": ["string", "null"], "default": None,
             "description": "Host of the terminal title bar. Default: the distribution of the accent, or github."},
    "lang": {"type": "string", "enum": list(STRINGS), "default": "en", "description": "Language of the cards."},
    "timezone": {"type": "string", "default": "UTC",
                 "description": 'Zone that decides which day is today: an IANA name ("America/Santiago") or a '
                                'fixed offset ("-03:00").'},
    "theme_overrides": {
        "type": ["object", "null"], "default": None, "description": "Changes to the colors of the theme.",
        "additionalProperties": False, "patternProperties": NOTES,
        "properties": {
            "color_scheme": {"type": "string", "enum": list(SCHEMES), "default": "auto",
                             "description": "auto follows the viewer; dark or light always draws that palette."},
            "light": {**COLOR_ROLES, "description": "Colors of the light palette, by role."},
            "dark": {**COLOR_ROLES, "description": "Colors of the dark palette, by role."},
            "languages": {"type": "object", "additionalProperties": COLOR_VALUE, "patternProperties": NOTES,
                          "description": "Color of a language, such as {\"Python\": \"#d4d8de\"}."},
            "css": {"anyOf": [CSS_VALUE, {"type": "object", "additionalProperties": False, "patternProperties": NOTES,
                                          "properties": {m: CSS_VALUE for m in ("both", "light", "dark")}}],
                    "description": "Extra CSS for the cards, without < or >."},
        },
    },
    "extra_sections": {
        "type": "array", "default": [], "description": "Sections added to README.md after the cards.",
        "items": {"type": "object", "required": ["heading", "html"],
                  "properties": {"heading": {"type": "string", "description": 'Title of the section; "" for none.'},
                                 "html": {"type": "string", "description": "Its content, written as it is."}}},
    },
    "credits": {"type": "array", "items": {"type": "string"}, "default": [],
                "description": "HTML lines at the bottom, such as art credits."},
    "made_with": {"type": ["boolean", "null"], "default": True,
                  "description": "Badge that links to the generator; false brings the footer line back."},
    "readme": {"type": ["boolean", "null"], "default": True, "description": "false leaves README.md as it is."},
}


def option_defaults():
    """{profile.json key: value when it is missing}, for the keys that may be missing."""
    options = dict(GENERAL_OPTIONS)
    for card in CARDS:
        options.update(card.options)
    return {key: option["default"] for key, option in options.items() if "default" in option}
