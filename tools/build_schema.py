#!/usr/bin/env python3
"""Writes schema/profile.schema.json from the options of the cards (profilestudio/schema.py).

    python tools/build_schema.py            # writes the schema
    python tools/build_schema.py --check    # writes nothing; fails if the schema is out of date

Standard library only.
"""
import argparse
import difflib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from profilestudio.schema import profile_schema  # noqa: E402

OUTPUT = REPO_ROOT / "schema" / "profile.schema.json"


def schema_text():
    return json.dumps(profile_schema(), indent=2, ensure_ascii=False) + "\n"


def schema_difference(text, output=OUTPUT):
    """Unified diff from the stored file to text; empty when they match. Ignores CRLF line endings."""
    stored = output.read_text(encoding="utf-8") if output.is_file() else ""
    return list(difflib.unified_diff(stored.splitlines(), text.splitlines(), output.name, "card metadata",
                                     n=1, lineterm=""))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if the schema is out of date; write nothing")
    args = parser.parse_args()
    text = schema_text()
    where = OUTPUT.relative_to(REPO_ROOT).as_posix()
    if not args.check:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_bytes(text.encode("utf-8"))
        print(f"{where}: written")
        return
    diff = schema_difference(text)
    if diff:
        sys.stdout.reconfigure(errors="replace")  # a Windows console may not have every character
        print("\n".join(diff[:40]))
        sys.exit(f"{where} is out of date or was edited by hand. Run `python tools/build_schema.py`.")
    print(f"{where} is up to date")


if __name__ == "__main__":
    main()
