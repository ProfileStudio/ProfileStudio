# Contributing

## Tests

From the repository root, with Python 3.9 or newer and nothing to install:

```bash
python -m unittest
```

The tests run the generator against invented GitHub responses (`tests/fixtures/`), with a fixed date:
no network and no token. They run on every pull request with Python 3.9 and the latest Python.

| Tests | What they check |
|---|---|
| `tests/test_snapshots.py` | Cards, `README.md` and `preview.html` match `tests/snapshots/`, byte for byte except line endings; light and dark CSS; stable output |
| `tests/test_layout.py` | Estimated text widths stay inside cards, tiles and chips, and texts do not collide |
| `tests/test_config.py` | Invalid `profile.json` values stop with a clear message |
| `tests/test_api.py` | Token lookup, response handling, and the fake GitHub used by the rest |

An **expected failure** is a known bug of the generator, explained in the test's docstring. When you
fix one, the run reports "unexpected success": remove the decorator (and, for a layout bug, its
entry in `KNOWN_BUGS`).

### Updating snapshots

When a change is meant to alter the output, rewrite the references and review the diff before
committing it:

```bash
python -m tests.update_snapshots
```

Running the tests never writes them. Text references (`theme-*` and the variants, which only store
the files that differ from their theme) show what changed; `large-*` folders keep one SHA-256 per
file. A new card option needs a scenario in `tests/snapshots.py`, and a new GitHub request needs its
answer in the fixtures; the run names the missing path.
