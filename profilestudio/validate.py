"""Checks profile.json before anything is requested and reports every mistake at once.

The rules are the published schema (schema.py), read by a validator that knows only the keywords it
uses, plus the checks of the cards for what a schema cannot say.
"""
import json
import re
import sys

from .hints import suggestion
from .registry import CARDS, GENERAL_CHECK
from .schema import profile_schema

SCHEMA_KEYWORDS = ("type", "enum", "anyOf", "properties", "patternProperties", "additionalProperties",
                   "required", "items", "minItems", "maxItems", "uniqueItems", "minLength", "pattern")
TYPE_NAMES = {"string": "text", "number": "a number", "boolean": "true or false", "array": "a list",
              "object": "an object", "null": "null"}


def json_type(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    return {str: "string", list: "array", dict: "object"}[type(value)]


def allows_type(schema, value):
    types = schema.get("type")
    if types is None:
        return True
    return json_type(value) in ([types] if isinstance(types, str) else types)


def type_names(types):
    return " or ".join(TYPE_NAMES[name] for name in ([types] if isinstance(types, str) else types))


def shown(value):
    """A value as it is written in the file, cut when long."""
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 60 else text[:57] + "..."


def same_value(a, b):
    return json_type(a) == json_type(b) and a == b  # true == 1 in Python, but not in JSON


def schema_errors(value, schema, path=""):
    """Yields (path, message) for every way value breaks schema."""
    where = path or "profile.json"
    if "anyOf" in schema:
        if any(next(schema_errors(value, option, path), None) is None for option in schema["anyOf"]):
            return
        fitting = [option for option in schema["anyOf"] if allows_type(option, value)]
        if len(fitting) == 1:
            yield from schema_errors(value, fitting[0], path)
        else:
            yield path, f"{where}: {shown(value)} is not a valid value."
        return
    if not allows_type(schema, value):
        yield path, f"{where}: use {type_names(schema['type'])}, not {shown(value)}."
        return
    if "enum" in schema and not any(same_value(value, o) for o in schema["enum"]):
        options = [o for o in schema["enum"] if o != ""]
        listed = ", ".join(o if isinstance(o, str) else json.dumps(o) for o in options)
        yield path, f"{where}: unknown value {value!r}; use one of: {listed}.{suggestion(value, options)}"
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            yield path, f"{where}: it cannot be empty."
        elif "pattern" in schema and not re.search(schema["pattern"], value):
            yield path, f"{where}: {shown(value)} does not have the expected format."
    elif isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            yield path, f"{where}: it needs at least {schema['minItems']} item(s), it has {len(value)}."
        if len(value) > schema.get("maxItems", len(value)):
            yield path, f"{where}: at most {schema['maxItems']} item(s) fit, it has {len(value)}."
        if schema.get("uniqueItems") and any(same_value(a, b) for i, a in enumerate(value) for b in value[:i]):
            yield path, f"{where}: {shown(value)} repeats an item."
        for i, item in enumerate(value):
            yield from schema_errors(item, schema.get("items", {}), f"{path}[{i}]")
    elif isinstance(value, dict):
        yield from object_errors(value, schema, path)


def object_errors(value, schema, path):
    properties = schema.get("properties", {})
    prefix = f"{path}." if path else ""
    unknown = [key for key in value if key not in properties
               and not any(re.search(p, key) for p in schema.get("patternProperties", {}))]
    for key in schema.get("required", ()):
        if key not in value:
            near = suggestion(key, unknown)[len(" Did you mean "):-1]
            found = f" Is {near} a typo of it?" if near else ""
            yield prefix + key, f"{prefix}{key}: missing, it is required.{found}"
    extra = schema.get("additionalProperties", True)
    for key, item in value.items():
        if key in properties:
            yield from schema_errors(item, properties[key], prefix + key)
        elif key in unknown:
            if extra is False:
                yield prefix + key, f"{prefix}{key}: unknown key.{suggestion(key, properties)}"
            elif isinstance(extra, dict):
                yield from schema_errors(item, extra, prefix + key)


def covered(path, reported):
    """Whether path is one a check reported, or is inside one."""
    return any(path == other or path.startswith((other + ".", other + "[")) for other in reported)


def profile_errors(profile):
    """Every message about the content of profile.json, in the order of its keys."""
    if not isinstance(profile, dict):
        return [f"profile.json: use an object, {{...}}, not {shown(profile)}."]
    checks = [GENERAL_CHECK] + [card.check for card in CARDS if card.check]
    schema = profile_schema()
    defaults = {key: option["default"] for key, option in schema["properties"].items() if "default" in option}
    cfg = {**defaults, **profile}
    errors = [error for check in checks for error in check(cfg)]
    reported = [path for path, _ in errors]
    errors += [error for error in schema_errors(profile, schema) if not covered(error[0], reported)]
    order = {key: i for i, key in enumerate(profile)}  # missing keys first
    errors.sort(key=lambda error: order.get(re.split(r"[.\[]", error[0])[0], -1))
    return [message for _, message in errors]


def load_profile(path):
    """The content of profile.json, or the end of the run with everything that is wrong in it."""
    try:
        profile = json.loads(path.read_text(encoding="utf-8-sig"))  # tolerates a BOM
    except FileNotFoundError:
        sys.exit(f"{path} does not exist. Start from templates/profile.example.json of the skill, "
                 "or point --root to the folder that holds data/profile.json.")
    except UnicodeDecodeError:
        sys.exit(f"{path} is not UTF-8 text; save it as UTF-8.")
    except json.JSONDecodeError as error:
        sys.exit(f"{path} is not valid JSON: line {error.lineno}, column {error.colno}: {error.msg}.")
    errors = profile_errors(profile)
    if errors:
        count = "1 error" if len(errors) == 1 else f"{len(errors)} errors"
        sys.exit(f"data/profile.json has {count}:\n" + "\n".join(f"  - {message}" for message in errors))
    return profile
