"""The JSON Schema of profile.json, built from the options of the cards and the general ones.

tools/build_schema.py publishes it as schema/profile.schema.json and validate.py checks against it.
"""
from .registry import CARDS, GENERAL_OPTIONS

SCHEMA_URL = "https://raw.githubusercontent.com/ProfileStudio/ProfileStudio/main/schema/profile.schema.json"


def profile_options():
    """{profile.json key: its schema}, for every option."""
    options = dict(GENERAL_OPTIONS)
    for card in CARDS:
        options.update(card.options)
    return options


def profile_schema():
    """A key without a "default" is required."""
    options = profile_options()
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "$id": SCHEMA_URL,
        "title": "ProfileStudio profile.json",
        "description": "Texts and design choices of a GitHub profile made with ProfileStudio.",
        "type": "object",
        "required": [key for key, option in options.items() if "default" not in option],
        "additionalProperties": False,
        "patternProperties": {"^_": {"description": "A note: keys starting with _ are ignored."}},
        "properties": {"$schema": {"type": "string", "description": "Address of this schema, for editors."},
                       **options},
    }
