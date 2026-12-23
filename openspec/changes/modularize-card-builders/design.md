# Design

## Context

The generator is copied into every user's profile repository and run there by people, agents and a weekly workflow. Python alone, one file, no installs. Several branches that add cards and options will be open at the same time once this change lands, so the source has to let them work on different files.

## Goals / Non-Goals

**Goals:**
- Cards can be added by contributors without reading the whole generator: one new module, its texts and one line in the registry.
- The copied artifact stays one readable standard-library file.
- Card metadata can be read from Python without running the generator or using the network.

**Non-Goals:**
- Changing the output, the console messages or the errors. Known bugs (the expected failures of the test suite) stay as they are.
- Run-time plugins.
- New keys in `profile.json`. The registry has an order, but choosing cards or their order from `profile.json` would be a new option and belongs to a later change.

## Decisions

### Layout

The source is a normal Python package at the root of the repository, outside `plugin/`: everything under `plugin/` is installed on each user's machine, where a second copy of the generator would only confuse the agent that reads it. The build script joins the other repository tool in `tools/`.

```
profilestudio/                 source of the generator
├── main.py                    command line, profile.json checks, one run from start to end
├── state.py                   ctx: what the current run knows (theme, texts, folder, token...)
├── strings.py                 STRINGS: every text, by language
├── themes.py                  data: theme names, CSS, accents
├── styles.py                  the CSS of a run: accents, overrides, contrast warnings
├── drawing.py                 sizes, text, chips, tiles, bars
├── window.py                  window frame and section heading of each theme
├── langs.py                   colors and shares of programming languages
├── github.py                  token, API calls, fetch_data() and DATA, which describes what it returns
├── card.py                    Card (the metadata of a card) and the README image helpers
├── cards/                     one module per card
│   ├── header.py  signal.py  projects.py  languages.py  toolkit.py  activity.py
├── badge.py                   the "made with" badge
├── registry.py                CARDS, in order, and the options that belong to no card
└── readme.py                  README.md and preview.html
tools/build_generator.py       bundles the package into generate.py
plugin/skills/github-profile/scripts/generate.py    the result, committed
```

Dependencies go one way: `main` → `readme` → `registry` → `cards/*` → `card`, `window`, `langs` → `drawing` → `styles` → `themes`, `strings`, `state`. `github.py` uses only `state`. No card imports another card.

### Shared state

Today `main()` rebinds module globals (`THEME`, `ACCENT`, `S`, `TOKEN`...) and every function reads them. That works in one file and breaks in a package: `from .state import THEME` copies the value it had at import time.

`state.py` defines one object, `ctx`, and every module does `from .state import ctx` and reads `ctx.theme`. The object is shared, so it behaves the same in the package and in the bundle, with no rewriting of names by the build script. Only `main.py` assigns to it.

| Before | After |
|---|---|
| `THEME`, `ACCENT`, `OVERRIDES`, `SCHEME`, `HOST` | `ctx.theme`, `ctx.accent`, `ctx.overrides`, `ctx.scheme`, `ctx.host` |
| `S` | `ctx.text` |
| `today`, a variable of `main()` | `ctx.today` |
| `LOGIN`, `TOKEN` | `ctx.login`, `ctx.token` |
| `ROOT`, `ASSETS` | `ctx.root`, `ctx.assets` |
| `LANG_RANK` | `ctx.lang_rank` |
| `OY` | constant in `cards/projects.py`: `main()` always set it to the same value |

Alternative: pass the context to every function. Rejected: it touches each call of the drawing helpers to express what is, in practice, one run per process.

### Cards and metadata

Each card module ends with a `Card`, a named tuple:

| Field | Meaning |
|---|---|
| `id`, `name` | Stable id (`signal`) and readable name (`Profile signal`) |
| `build(cfg, **data)` | Returns `{file name: svg}`; the project card returns several files |
| `readme(cfg)` | The card's lines in README.md |
| `section` | Key in `STRINGS` of the heading it goes under; consecutive cards share it |
| `data` | What it needs from GitHub: keys of `DATA` in `github.py`, which says the API and the access each one takes |
| `options` | Its `profile.json` keys, each one a JSON Schema fragment (`type`, `default`, `description`...). Without `default`, the key is required |

Two fields do work at run time, so they cannot drift from the code: `build` receives only the data listed in `data`, and the values of `default` are what a missing key takes (`main` merges them under the user's file), so builders do not repeat them. Options that belong to no card (`login`, `theme`, `credits`...) are described the same way in `registry.py`. `from profilestudio.registry import CARDS, GENERAL_OPTIONS` is all that `add-profile-schema` needs; importing it has no side effects.

`data` says what a card draws, not what is fetched: every run still makes the same requests, in the same order.

The window title and the heading of a card were spread over tables in `wtitle()` and `titles()` that listed every card for every theme. Now each card passes its own values, so a new card does not edit `window.py`.

### Registry

`registry.py` lists the cards in the order of README.md, which is today's order: header, signal, projects, languages, toolkit, activity. The list is written by hand: a card is added with an import and a name in the tuple. Finding modules by scanning the folder would save that line, but hides the order and does not work in a single file.

The files are written, and listed in the console, in another order (signal and activity last). To keep the console output, `main.py` moves those two to the end.

The badge is not a card: it has no place in the order (it closes the README, after the credits) and `made_with` replaces it with the footer line.

### Bundling

`python tools/build_generator.py` writes `generate.py`; `--check` writes nothing and fails, with a diff, when the file is not what the source gives. It joins the text of the modules, so comments and formatting survive.

- **Order**: it starts at `main.py` and follows the relative imports, in the order they are written; each module goes after the ones it needs. Import cycles are an error, and so is a module nobody imports (a card missing from the registry).
- **Imports**: relative imports are dropped, because all names end up in one file. They must have the form `from .module import name`: no `as`, no `*`, no modules as objects. Standard library imports are gathered at the top without repetitions; any other import is an error. Imports go before the rest of the module.
- **Names**: a name may be defined at the top level of only one module; two definitions, or one that hides an imported module, are an error that names both files, and so is one that hides a Python builtin. Names are never rewritten. That is why each card is `HEADER_CARD`, `SIGNAL_CARD`... and not `CARD`.
- **Undefined names**: a module that uses a name it neither defines nor imports would work in the bundle and fail in the package, so it is an error too.
- **`global`** is an error: shared values go in `ctx`.
- **Header**: a comment that says the file is generated, where the source is and how to rebuild it. The docstring of `main.py` becomes the docstring of the file. Each module is preceded by its path, and its docstring becomes a comment.
- **Same bytes everywhere**: read as text and written as UTF-8 with LF, with no date, version or digest. `--check` ignores CRLF, which git may have written on Windows; `.gitattributes` keeps LF for the file. Without a digest in the header, two branches that change different cards usually merge without conflicts in the bundle; when they do conflict, running the script again resolves it.

Alternative: a zipapp, rejected because users and agents read and diff the file.

## Risks / Trade-offs

- Fetching and drawing are now separate steps, which shows in two cases, both with an invalid `profile.json`. A project without `desc` or `stack` ends in the same error, but after all the requests instead of midway. With two mistakes at once, the one reported first may be the other one.
- Bundling bugs: the test suite runs the bundle, never the package, so what is tested is what users get. CI rebuilds and compares.
- Contributors editing the bundle by hand: header comment, a CI check and a test.
- The bundle is committed, so changes show twice in a diff. `.gitattributes` marks it as generated and GitHub collapses it.
- One flat namespace: short names collide more easily. The build stops and says where.
