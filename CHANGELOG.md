# Changelog

All notable changes to this project are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow the plugin version in
`plugin/.claude-plugin/plugin.json`. Only versions that the git history names are listed.

## Unreleased

### Added

- Test suite for the generator, run on every pull request (Python 3.9 and the latest version).
- Published JSON Schema of `profile.json`, checked on every run, with suggestions for mistyped keys.
- Refresh GitHub Action that regenerates the profile on a schedule (`action.yml`).
- Social and contact links.
- Quality report and a color-blind palette for the activity map.
- Achievements card, with levels from I to V and a badge in each theme.
- Coding habits card.
- Contributions to projects you do not own.
- Header styles: bands, an animated typed line and a footer.
- Two-column layouts, and a doughnut chart for the language card.
- Gists in Selected work.
- Import of an existing hand-written README into `profile.json` (`scripts/import_readme.py`).
- Streaks computed over the whole history and in your time zone.
- Community health files: CONTRIBUTING (themes policy), CODE_OF_CONDUCT, SECURITY, AI_POLICY,
  AGENTS.md, issue forms and a pull request template.

### Changed

- The generator is split into modules under `profilestudio/`; `generate.py` is built from them.
- The OpenSpec plan of the v2.0 milestone is in `openspec/`, one change per GitHub issue.
- `CLAUDE.md` describes the layout, constraints and commands for contributors and coding agents.

## 1.8.0

- The project is renamed to ProfileStudio.

## 1.7.0

- Custom colors in `profile.json`, without editing the script.

## 1.6.0

- Built-in "made with" badge per theme, and cache marks on the images.
