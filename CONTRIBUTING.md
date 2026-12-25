# Contributing

## The generator

Users copy one file, `plugin/skills/github-profile/scripts/generate.py`, but it is generated: do not
edit it. Its source is the `profilestudio/` package, and this command rewrites it:

```bash
python tools/build_generator.py            # --check compares without writing
```

Run it after every change in `profilestudio/` and commit both. If two branches conflict in
`generate.py`, resolve the conflict in `profilestudio/` and run it again.

`schema/profile.schema.json` is generated too, from the card metadata. After changing an option, run
`python tools/build_schema.py` and commit the result (`--check` only compares; CI and the tests run
it). Never edit it by hand.

| Module | What it holds |
|---|---|
| `cards/` | One module per card: its drawing, its README lines and its `Card` metadata |
| `registry.py` | The cards, in the order of the README, and the options that belong to no card |
| `strings.py` | Every text, in each language |
| `github.py` | Token, API calls, and `fetch_data()` with `DATA`, which describes what it returns |
| `schema.py`, `validate.py`, `hints.py` | The JSON Schema of `profile.json`, the check of the file against it, and "Did you mean" |
| `drawing.py`, `window.py`, `langs.py` | Shared drawing: text, chips, bars; window and headings of each theme; language colors |
| `preview_markdown.py` | The Markdown of `extra_sections` as HTML, for `preview.html` only |
| `banner.py`, `typed.py` | The band of `header_style` and the footer: colors, shapes, contrast; the typed line |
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
   key, so read it as `cfg["talks"]`; an option without `default` is required. Give allowed values,
   nested types, `required` and a `description` there: the schema that editors use and the check of
   every run come from it. Only the keywords in `SCHEMA_KEYWORDS` (`validate.py`) are understood;
   add one there, with its check, if you need more. `null` is accepted only if `type` says so.
   For a rule a schema cannot say, add `check=talks_errors` to the `Card`: it takes `cfg`, yields
   `(path, message)` pairs, must not fail on a value of any type and runs before any request. It
   replaces the schema errors at and under its paths.
2. Add its texts to every language of `strings.py`.
3. Import it in `registry.py` and add it to `CARDS`, in its place in the README.
4. Only if it needs data that no card uses yet: fetch it in `fetch_data()` and describe it in `DATA`.
5. Run `python tools/build_generator.py` and `python tools/build_schema.py`, add a scenario to `tests/snapshots.py`, document the options in
   `reference/configuration.md`, and [update the snapshots](#updating-snapshots). A card that every profile gets also
   goes in the list of files of `tests/test_snapshots.py`.

### Rules of the bundle

All modules end up in one file, and the build stops with an explanation when something would not work
there. Import names from other modules with `from .module import name`. Give top-level names that no
other module uses (`TALKS_CARD`, `build_talks`). Read shared values through `ctx`, without `global`.
Only the standard library, and nothing newer than Python 3.9.

## Themes

A theme is a look for every card: its window, colors, shapes and CSS. The generator only knows the
themes listed in `THEMES` in `profilestudio/themes.py`; the `theme` key of `profile.json` accepts only
those names, and its schema is generated from that list.

**Official themes** are the ones in `THEMES`. The maintainers review, test and maintain them, and
they appear in the README and in the snapshot tests. Adding one changes the generator, so it is done in
a pull request. A **theme proposal issue** only describes the idea: no code is needed yet, and the
maintainers decide whether it is worth building. The points below are what the **pull request** must
include (not the issue):

1. Its entry in `profilestudio/themes.py`: the name in `THEMES`, its CSS in `STYLES` (with `@AL@` and
   `@AD@` for the accent in light and dark, as the other themes), and its default accent in
   `DEFAULT_ACCENT`. A new accent goes in `ACCENTS` as a light and a dark value. Any code that tests
   `ctx.theme` (`grep -rn "ctx.theme" profilestudio/`) must also handle the new name.
2. Its name in the snapshot test list `ADAPTIVE_THEMES` (light and dark rules in one CSS) or
   `FIXED_THEMES` (one palette for both), in `tests/snapshots.py`.
3. The regenerated references, `python -m tests.update_snapshots`, reviewed in the diff.
4. The generated schema: `python tools/build_schema.py`.
5. The checks below, and, for a visual change, screenshots of a generated profile in light and dark mode
   (open `preview.html` from the generated folder, with `theme_overrides.color_scheme` set to `light`
   and then `dark` in `profile.json`).
6. The README theme count and list in `README.md` and `README.es.md`.

The checks a theme must pass: `python -m unittest` (the snapshot tests check that the theme list is
complete, that adaptive themes carry light and dark rules and that fixed themes have one palette; the
layout tests check text widths in cards), and `python tools/build_generator.py --check`.

**Community themes** are not code in this repository. There is no way to load a theme from another
file, so a look that is not official can only be shared as a `profile.json` configuration: `accent`,
and `theme_overrides` (see `plugin/skills/github-profile/reference/configuration.md`), with its `css`
key. Share those in Discussions, not as pull requests. If a community look deserves to be official,
open a theme proposal issue; the maintainers decide whether it is added.

## Releases and the GitHub Action

`action.yml` and `action/refresh.py` are the Action users call as `ProfileStudio/ProfileStudio@v2`.
It runs the `generate.py` of the same commit, so what a tag holds is what they get every week. A
release is tagged with the plugin version, and the major tag `v2` moves to the latest 2.x release.

1. In a pull request, set `version` in `plugin/.claude-plugin/plugin.json` and update `README.md` and
   `README.es.md`.
2. After the merge, with `main` checked out and CI green:

   ```bash
   git tag -a v2.1.0 -m "v2.1.0"
   git push origin v2.1.0
   git tag -f v2 v2.1.0
   git push -f origin v2     # the only forced push: it moves the major tag, never a branch
   ```

3. Create the GitHub release from the `vX.Y.Z` tag.

Never move a `vX.Y.Z` tag. A change that would break existing workflows (an input removed or renamed,
more permissions needed, a `profile.json` that stops working) waits for the next major tag. To undo a
bad release, point `v2` back to the previous one.

The Action pins `actions/setup-python` to a commit SHA; to update it, take the SHA of the new release
tag (`git ls-remote https://github.com/actions/setup-python refs/tags/vX.Y.Z`) and update the comment.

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
| `tests/test_achievements.py` | Thresholds against the published table, what each number counts and costs, missing data, badges |
| `tests/test_header_styles.py` | Header bands, typed lines and footer: contrast along the gradient, geometry in every theme, the animation read back from its CSS |
| `tests/test_schema.py` | The published schema and the validator agree; every error in one run; suggestions |
| `tests/test_api.py` | Token lookup, response handling, and the fake GitHub used by the rest |
| `tests/test_bundle.py` | `generate.py` matches `profilestudio/` and works alone; what the build rejects; card metadata |
| `tests/test_import_readme.py` | What `scripts/import_readme.py` takes from invented READMEs, what it keeps, and untrusted input |
| `tests/test_refresh.py` | What the GitHub Action commits and pushes, against temporary git repositories |
| `tests/test_gists.py` | Gists in Selected work: repositories and gists together, files, stars left out or zero, secret and missing gists, invalid items, long and HTML names |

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

## Issues, pull requests and conduct

Use the issue forms: bug, feature, theme proposal and translation. The pull request template lists
the checks above. Before you open a pull request, read [AI_POLICY.md](AI_POLICY.md) if you used an
AI tool, and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Report vulnerabilities as described in
[SECURITY.md](SECURITY.md), never in a public issue. Release notes are in [CHANGELOG.md](CHANGELOG.md).
