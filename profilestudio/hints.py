"""The "did you mean" of the error messages about profile.json."""
import difflib


def suggestion(value, options):
    """" Did you mean 'x'?" with the option closest to value, or "" when none is close."""
    if not isinstance(value, str):
        return ""
    by_lower = {o.lower(): o for o in options if isinstance(o, str) and o}
    text = value.lower()
    found = difflib.get_close_matches(text, by_lower, n=1, cutoff=0.75)  # a typo
    if not found:  # "production" means "prod", although "proto" shares more letters with it
        found = [o for o in by_lower if len(o) > 3 and text.startswith(o)]
        found = found or difflib.get_close_matches(text, by_lower, n=1, cutoff=0.5)
    return f" Did you mean {by_lower[found[0]]!r}?" if found else ""
