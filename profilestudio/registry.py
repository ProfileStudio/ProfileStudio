"""The cards of a profile, in the order of README.md, and the options that belong to no card."""
from .cards.header import HEADER_CARD
from .cards.links import LINKS_CARD
from .cards.signal import SIGNAL_CARD
from .cards.projects import PROJECTS_CARD
from .cards.languages import LANGUAGES_CARD
from .cards.toolkit import TOOLKIT_CARD
from .cards.activity import ACTIVITY_CARD
from .strings import STRINGS
from .styles import ROLES
from .themes import THEMES

CARDS = (
    HEADER_CARD,
    LINKS_CARD,
    SIGNAL_CARD,
    PROJECTS_CARD,
    LANGUAGES_CARD,
    TOOLKIT_CARD,
    ACTIVITY_CARD,
)

COLOR_ROLES = {"type": "object", "properties": {role: {"type": "string"} for role in ROLES}}
GENERAL_OPTIONS = {  # written like Card.options
    "login": {"type": "string", "description": "GitHub username; all live data is fetched for it."},
    "theme": {"type": "string", "enum": list(THEMES), "default": "terminal", "description": "Look of every card."},
    "accent": {"type": ["string", "object"], "default": None,
               "description": 'A key of ACCENTS, a color, or {"light", "dark"}. Default: the one of the theme.'},
    "host": {"type": "string", "default": None,
             "description": "Host of the terminal title bar. Default: the distribution of the accent, or github."},
    "lang": {"type": "string", "enum": list(STRINGS), "default": "en", "description": "Language of the cards."},
    "timezone": {"type": "string", "default": "UTC",
                 "description": 'Zone that decides which day is today: an IANA name ("America/Santiago") or a '
                                'fixed offset ("-03:00").'},
    "theme_overrides": {
        "type": "object", "default": None, "description": "Changes to the colors of the theme.",
        "properties": {
            "color_scheme": {"type": "string", "enum": ["auto", "dark", "light"], "default": "auto"},
            "light": COLOR_ROLES,
            "dark": COLOR_ROLES,
            "languages": {"type": "object", "additionalProperties": {"type": "string"}},
            "css": {"type": ["string", "object"]},
        },
    },
    "extra_sections": {
        "type": "array", "default": [], "description": "Sections added to README.md after the cards.",
        "items": {"type": "object", "properties": {"heading": {"type": "string"}, "html": {"type": "string"}}},
    },
    "credits": {"type": "array", "items": {"type": "string"}, "default": [],
                "description": "HTML lines at the bottom, such as art credits."},
    "made_with": {"type": "boolean", "default": True,
                  "description": "Badge that links to the generator; false brings the footer line back."},
    "readme": {"type": "boolean", "default": True, "description": "false leaves README.md as it is."},
}


def option_defaults():
    """{profile.json key: value when it is missing}, for the keys that may be missing."""
    options = dict(GENERAL_OPTIONS)
    for card in CARDS:
        options.update(card.options)
    return {key: option["default"] for key, option in options.items() if "default" in option}
