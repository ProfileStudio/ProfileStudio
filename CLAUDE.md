# ProfileStudio

Everything you need to build, customize and maintain your GitHub profile. A Claude Code plugin
(skill `github-profile`) plus a Python CLI that turns live GitHub data into static SVG cards.

## Layout

| Path | What |
|---|---|
| `.claude-plugin/marketplace.json` | Marketplace `profilestudio` |
| `plugin/.claude-plugin/plugin.json` | Plugin `profilestudio`; **its `version` is the release version** |
| `plugin/skills/github-profile/SKILL.md` | The agent flow: questions, preview, publish, backups |
| `profilestudio/` | Source of the generator: `data/profile.json` → `assets/*.svg`, `README.md`, `preview.html`. One module per card in `cards/`, listed in `registry.py` |
| `tools/build_generator.py` | Bundles `profilestudio/` into `generate.py` |
| `tools/build_schema.py`, `schema/` | Writes `schema/profile.schema.json` from the card options. **Generated: never edit it** |
| `action.yml`, `action/refresh.py` | The refresh GitHub Action (`@v2`); release process in `CONTRIBUTING.md` |
| `plugin/skills/github-profile/scripts/generate.py` | The bundle that users run. **Generated: never edit it**; edit `profilestudio/` and rebuild |
| `plugin/skills/github-profile/scripts/backup.py` | `backup/*` branches: create, list, restore |
| `plugin/skills/github-profile/scripts/cutout.py` | Optional background removal (Pillow) |
| `plugin/skills/github-profile/scripts/import_readme.py` | Proposes `profile.json` keys from a hand-written README; one file, standard library, no network |
| `plugin/skills/github-profile/reference/` | `configuration.md` (every `profile.json` key), `lessons.md`, theme screenshots |
| `openspec/` | Specs and planned changes (OpenSpec 2.x); one change = one GitHub issue |
| `tools/openspec_issues.py` | Creates labels, milestones and issues from `openspec/changes/` |
| `tests/` | `unittest` suite: fake GitHub, fixtures and stored output (`snapshots/`); see `CONTRIBUTING.md` |

## Hard constraints

- `generate.py` is copied into each user's profile repository and run there and by a weekly
  workflow: it must stay a single file that runs with **Python 3.9+ and the standard library only**.
  Optional tools may have dependencies.
- Everything is static: no server, no database, no hosted API.
- GitHub shows README images as `<img>`: no scripts, no external fonts, no links inside an SVG.
  Light and dark come from `@media (prefers-color-scheme:dark)` inside each SVG.
- Colors are configured in `profile.json` (`accent`, `theme_overrides`), never by editing the script.
- Ideas from other projects are credited; never copy code from a project without a license, and
  keep the notice of copied MIT/Apache code.

## Commands

```bash
python tools/build_generator.py              # after touching profilestudio/; --check only compares
python tools/build_schema.py                 # after touching card options; --check only compares
python plugin/skills/github-profile/scripts/generate.py --root <profile-folder>   # needs `gh auth login`
python -m unittest                           # the test suite: no network, no token
python -m tests.update_snapshots             # only when the output is meant to change
claude plugin validate .                     # after touching manifests or SKILL.md
openspec validate --all                      # after touching openspec/
python tools/openspec_issues.py              # dry run; --apply --project 1 creates issues
```

Run the test suite before every pull request (CI runs it on Python 3.9 and the latest one). For a
visual change, also generate a profile for several themes and open `preview.html` in light and dark.

## Workflow

1. Pick an issue; its spec is in `openspec/changes/<id>/` (proposal, specs, design, tasks).
   Issue labels suggest the model (`model: haiku|sonnet|opus`) and effort (`effort: low|medium|high`).
2. Work on a branch `feat/<id>`, `fix/<id>` or `docs/<id>` and open a pull request to `main`
   with `Closes #N`.
3. Tick the change's `tasks.md`; when it is merged, archive it with `/openspec-archive-change`.
4. A release bumps `plugin/.claude-plugin/plugin.json` `version` and updates README.md and
   README.es.md (both are maintained).

New planned work: `/openspec-propose <idea>`, add `x-milestone`, `x-type`, `x-area`,
`x-priority`, `x-model`, `x-effort` to its `.openspec.yaml`, then `python tools/openspec_issues.py --apply --project 1`.

## Conventions

- Repository artifacts (code, specs, issues, README.md) in English; README.es.md in Spanish
  without voseo.
- Card texts live in `profilestudio/strings.py` (en, es); more languages are a later
  milestone (#19).
- Values of the current run are read as `ctx.theme`, `ctx.text`... from `profilestudio/state.py`; no `global`.
- Commits: short imperative subject; end with the `Co-Authored-By` line of the agent that helped.
