# Contributing

## The generator

Users copy one file, `plugin/skills/github-profile/scripts/generate.py`, but it is generated: do not
edit it. Its source is the `profilestudio/` package, and this command rewrites it:

```bash
python tools/build_generator.py            # --check compares without writing
```

Run it after every change in `profilestudio/` and commit both. If two branches conflict in
`generate.py`, resolve the conflict in `profilestudio/` and run it again.

| Module | What it holds |
|---|---|
| `cards/` | One module per card: its drawing, its README lines and its `Card` metadata |
| `registry.py` | The cards, in the order of the README, and the options that belong to no card |
| `strings.py` | Every text, in each language |
| `github.py` | Token, API calls, and `fetch_data()` with `DATA`, which describes what it returns |
| `drawing.py`, `window.py`, `langs.py` | Shared drawing: text, chips, bars; window and headings of each theme; language colors |
| `themes.py`, `styles.py` | CSS and accents of the themes; custom colors |
| `state.py` | `ctx`, the values of the current run: `ctx.theme`, `ctx.text`, `ctx.login`... |
| `main.py`, `readme.py`, `badge.py`, `card.py` | The run, `README.md` and `preview.html`, the badge, the `Card` type |

### Adding a card

1. Create `profilestudio/cards/<id>.py`. The closest existing card is the best template; `toolkit.py` is
   the shortest. It ends with its metadata:

   ```python
   TALKS_CARD = Card(
       id="talks",
       name="Talks",
       build=build_talks,        # build_talks(cfg, calendar) -> {"talks.svg": svg(...)}
       readme=talks_readme,      # talks_readme(cfg) -> [image("talks.svg", "alt text")]
       section="h_activity",     # heading in the README: a key of STRINGS
       data=("calendar",),       # what build_talks receives besides cfg: keys of DATA
       options={"talks": {"type": "array", "default": [], "description": "..."}},
   )
   ```

   `options` are its `profile.json` keys, written as JSON Schema. `default` is the value of a missing
   key, so read it as `cfg["talks"]`; an option without `default` is required.
2. Add its texts to every language of `strings.py`.
3. Import it in `registry.py` and add it to `CARDS`, in its place in the README.
4. Only if it needs data that no card uses yet: fetch it in `fetch_data()` and describe it in `DATA`.
5. Run `python tools/build_generator.py`, add a scenario to `tests/snapshots.py`, document the options in
   `reference/configuration.md`, and [update the snapshots](#updating-snapshots). A card that every profile gets also
   goes in the list of files of `tests/test_snapshots.py`.

### Rules of the bundle

All modules end up in one file, and the build stops with an explanation when something would not work
there. Import names from other modules with `from .module import name`. Give top-level names that no
other module uses (`TALKS_CARD`, `build_talks`). Read shared values through `ctx`, without `global`.
Only the standard library, and nothing newer than Python 3.9.

## Tests

From the repository root, with Python 3.9 or newer and nothing to install:

```bash
python -m unittest
```

The tests run the generator against invented GitHub responses (`tests/fixtures/`), with a fixed date:
no network and no token. They run on every pull request with Python 3.9 and the latest Python, after
checking that `generate.py` is up to date. They test `generate.py`, so build it first.

| Tests | What they check |
|---|---|
| `tests/test_snapshots.py` | Cards, `README.md` and `preview.html` match `tests/snapshots/`, byte for byte except line endings; light and dark CSS; stable output |
| `tests/test_layout.py` | Estimated text widths stay inside cards, tiles and chips, and texts do not collide |
| `tests/test_config.py` | Invalid `profile.json` values stop with a clear message |
| `tests/test_api.py` | Token lookup, response handling, and the fake GitHub used by the rest |
| `tests/test_bundle.py` | `generate.py` matches `profilestudio/` and works alone; what the build rejects; card metadata |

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
