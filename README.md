# ProfileStudio

**Everything you need to build, customize and maintain your GitHub profile.**

**English** · [Español](README.es.md)

Generate a polished GitHub profile README from your real GitHub data: SVG cards with live stats,
13 themes inspired by the tools developers use every day, light and dark modes, and an optional **animated header** made from your own image or GIF. A
Claude Code agent asks you a few design questions, builds a preview and publishes it when you
approve. No Claude? The generator is a single Python script with no dependencies.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg)
![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-d97757.svg)

## Live example

<a href="https://github.com/wmrDev"><img src="https://raw.githubusercontent.com/wmrDev/wmrDev/main/assets/header.svg" width="100%" alt="Header of github.com/wmrDev: git theme, animated pixel-art portrait"></a>

[github.com/wmrDev](https://github.com/wmrDev): git theme, Spanish, animated pixel-art portrait.

## 13 themes, inspired by the tools you use every day

| Theme | Dark | Light |
|---|---|---|
| **terminal** · shell prompts, one accent, Linux distro variants | <img src="plugin/skills/github-profile/reference/styles/terminal-dark.jpg" alt="Terminal theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/terminal-light.jpg" alt="Terminal theme, light"> |
| **editor** · tabs, line numbers, your data written as code | <img src="plugin/skills/github-profile/reference/styles/editor-dark.jpg" alt="Editor theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/editor-light.jpg" alt="Editor theme, light"> |
| **classic** · 90s desktop windows and block progress bars | <img src="plugin/skills/github-profile/reference/styles/classic-dark.jpg" alt="Classic theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/classic-light.jpg" alt="Classic theme, light"> |
| **win11** · flat rounded windows, caption buttons | <img src="plugin/skills/github-profile/reference/styles/win11-dark.jpg" alt="Windows 11 theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/win11-light.jpg" alt="Windows 11 theme, light"> |
| **macos** · traffic lights, unified title bar | <img src="plugin/skills/github-profile/reference/styles/macos-dark.jpg" alt="macOS theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/macos-light.jpg" alt="macOS theme, light"> |
| **ide** · tool window strip, run toolbar, Kotlin-style code | <img src="plugin/skills/github-profile/reference/styles/ide-dark.jpg" alt="IDE theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/ide-light.jpg" alt="IDE theme, light"> |
| **vim** · mode in the status line, relative line numbers, markdown buffer | <img src="plugin/skills/github-profile/reference/styles/vim-dark.jpg" alt="Vim theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/vim-light.jpg" alt="Vim theme, light"> |
| **notebook** · numbered cells, code input and its output | <img src="plugin/skills/github-profile/reference/styles/notebook-dark.jpg" alt="notebook theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/notebook-light.jpg" alt="notebook theme, light"> |
| **handheld** · 90s handheld console screen: four greens, portrait recolored | <img src="plugin/skills/github-profile/reference/styles/handheld-dark.jpg" alt="handheld theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/handheld-light.jpg" alt="handheld theme, light"> |
| **crt** · phosphor screen with scan lines and glow, amber or green | <img src="plugin/skills/github-profile/reference/styles/crt-dark.jpg" alt="CRT theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/crt-light.jpg" alt="CRT theme, light"> |
| **browser** · address bar, headings highlighted like the element inspector | <img src="plugin/skills/github-profile/reference/styles/browser-dark.jpg" alt="Browser theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/browser-light.jpg" alt="Browser theme, light"> |
| **sql** · database console: headings as queries, cards as their results | <img src="plugin/skills/github-profile/reference/styles/sql-dark.jpg" alt="SQL theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/sql-light.jpg" alt="SQL theme, light"> |
| **git** · commit graph in the gutter, headings as commits with hash and refs | <img src="plugin/skills/github-profile/reference/styles/git-dark.jpg" alt="Git theme, dark"> | <img src="plugin/skills/github-profile/reference/styles/git-light.jpg" alt="Git theme, light"> |

Every card follows the viewer's GitHub theme on its own. The terminal theme also comes in Linux
distribution variants (`ubuntu`, `arch`, `debian`, `fedora`, `mint`, `cachyos`): their color, and
`you@archlinux: ~` in the title bar; `crt` takes `amber` or `green` phosphor. `classic` and `handheld`
keep a fixed palette. Themes are inspired by these systems and use no logos.

## What you get

- **Header**: name, role, bio and tags, plus an animated GIF, a still image, a neofetch-style
  panel or nothing on the right.
- **Header styles**, off by default: a `wave`, `slice` or `rounded` band behind your name, drawn by
  each theme in its own way with your accent (`header_style`), up to five short lines typed one at a
  time (`typing`) and a matching closing banner (`footer`)
  ([details](plugin/skills/github-profile/reference/configuration.md#header-style-typed-lines-and-footer)).
  Ideas from [capsule-render](https://github.com/kyechan99/capsule-render) and
  [readme-typing-svg](https://github.com/DenverCoder1/readme-typing-svg) (both MIT).
- **Contact links**: a row of buttons under the header (website, blog, email, RSS, LinkedIn,
  GitHub, Mastodon, YouTube and more), each one its own link.
- **Profile signal**: four live stats of your choice (repos, contributions, pull requests, stars,
  followers, projects in production, reviews, issues, accepted discussion answers, share of pull
  requests merged, other people's repos you contributed to, all-time contributions) and an optional
  level from your public activity, off by default.
- **Selected work**: four project cards with description, stack, status, commit count, last push
  and language split. A featured item can also be a public gist, with its files, stars and last
  update (`gist` instead of `repo`; idea from [github-stats-extended](https://github.com/stats-organization/github-stats-extended), MIT).
- **Notable contributions**, off by default: public repositories of other owners with your merged
  pull requests or commits, by stars (`"notable_contributions": true`;
  [details](plugin/skills/github-profile/reference/configuration.md#notable-contributions)). Idea
  from the `notable` plugin of [metrics](https://github.com/lowlighter/metrics) (MIT).
- **Language stack** by bytes of code, as bars, two columns or a donut (`languages_layout`; idea from
  [github-readme-stats](https://github.com/anuraghazra/github-readme-stats), MIT), and your
  **toolkit** grouped by area, with each tool's logo.
- **Contribution heatmap** for the last 52 weeks, with active weeks, current streak and longest
  streak ever. Set `timezone` (`America/Santiago` or `-03:00`) so "today" is your day, and
  `streak_skip_days` for rest days that do not break a streak. Ideas from
  [github-readme-streak-stats](https://github.com/DenverCoder1/github-readme-streak-stats) (MIT).
- **Coding habits**, off by default: your commits by hour and weekday in your `timezone`, and the
  main languages of those repositories, from your public repositories (`"coding_habits": true`;
  [details](plugin/skills/github-profile/reference/configuration.md#coding-habits)). It shows when
  you usually work. Idea from the `habits` plugin of [metrics](https://github.com/lowlighter/metrics) (MIT).
- **Achievements**, off by default: milestones from your public data (stars, followers, years,
  languages, pull requests, reviews, projects of others, organizations) with levels I to V, the
  progress to the next one and badges drawn for each theme (`"achievements": true`;
  [details and thresholds](plugin/skills/github-profile/reference/configuration.md#achievements)).
  Ideas from [github-profile-trophy](https://github.com/ryo-ma/github-profile-trophy) and the
  `achievements` plugin of [metrics](https://github.com/lowlighter/metrics) (both MIT).
- **Accessibility**: a quality report after every run (contrast, alt text, image size, reduced
  motion) and a color-blind friendly heatmap.
- English or Spanish, `README.md` generated from one `profile.json`, and an optional weekly
  refresh with a GitHub Action.

## Quick start with Claude Code

```text
/plugin marketplace add ProfileStudio/ProfileStudio
/plugin install profilestudio@profilestudio
```

Then just say **"set up my GitHub profile"**. The agent:

1. Checks `gh`, Python and git, and reads your public GitHub data. If you already have a
   hand-written profile README, it imports it: links and technologies become cards, and the rest is
   kept as it was, so nothing is lost ([idea](https://github.com/maurodesouza/profile-readme-generator)
   from maurodesouza's profile-readme-generator, MIT).
2. Asks for a theme (13, including Linux distro variants) and a setup mode, like an installer:
   - **Quick**: one more question (do you have an image or GIF for the header?). The agent picks
     your projects, stats and texts from your GitHub data and shows you a preview.
   - **Custom**: you choose the language, featured projects, stats, header and every text.
3. Turns your GIF or image into a header that works in both themes.
4. Builds a local preview. You approve it, change something, or switch from quick to custom.
5. Backs up your current profile, then publishes only what you approve.

### Backups

Before every publish, the agent saves your profile as it is on GitHub to a `backup/<date>` branch
of your profile repository (README, images and data). Ask **"show my profile backups"** or
**"restore my profile from November 15"**: it lists them with date and theme and brings the one you
pick back as a new commit, after backing up the current one, so nothing is lost. Without Claude,
inside your profile repository:

```bash
python3 path/to/scripts/backup.py create          # save the current profile
python3 path/to/scripts/backup.py list            # see backups
python3 path/to/scripts/backup.py restore 2026-11-15-1030 && git push
```

## Quick start without Claude

You need Python 3.9+ and the [GitHub CLI](https://cli.github.com) signed in (`gh auth login`).

```bash
git clone https://github.com/ProfileStudio/ProfileStudio
gh repo create <you>/<you> --public --clone     # or clone it if it already exists
cd <you>
mkdir -p scripts data
cp ../ProfileStudio/plugin/skills/github-profile/scripts/generate.py scripts/
cp ../ProfileStudio/plugin/skills/github-profile/templates/profile.example.json data/profile.json
cp ../ProfileStudio/plugin/skills/github-profile/templates/gitignore .gitignore
# edit data/profile.json, then:
python3 scripts/generate.py
```

Open `preview.html` to check it. If you already had a profile, save it first with
`python3 ../ProfileStudio/plugin/skills/github-profile/scripts/backup.py create`,
then commit and push `README.md assets data scripts .gitignore`.
A public repository named exactly like your account is shown on your profile page.

Every option is documented in
[`configuration.md`](plugin/skills/github-profile/reference/configuration.md).

### Autocompletion and checks

The example starts with a `$schema` line that points to
[`profile.schema.json`](schema/profile.schema.json), so VS Code and other editors suggest keys and
values and underline mistakes as you type. The generator checks the same rules before it asks GitHub
for anything, and lists every problem at once:

```
data/profile.json has 3 errors:
  - Unknown theme 'termial'; use one of: terminal, editor, ... Did you mean 'terminal'?
  - tiels: unknown key. Did you mean 'tiles'?
  - projects[2].kind: unknown value 'production'; use one of: prod, proto. Did you mean 'prod'?
```

### Animated header from a GIF

Needs Pillow (`python3 -m pip install --user pillow`).

```bash
python3 plugin/skills/github-profile/scripts/frames.py my.gif data/portrait-sheet.png --bg white --native auto --height 450
```

- `--bg`: your GIF's solid background (`white`, `black`), or `none` if it is already transparent.
- `--native auto`: detects upscaled pixel art and keeps it sharp. A 21-frame portrait came out at
  under 100 KB.
- `--fade-sides 0.12 --colors 0`: softens a figure cut by the left and right edges.

Then set in `profile.json`: `"portrait": "data/portrait-sheet.png"`,
`"portrait_frames": "data/portrait-sheet.json"`, `"portrait_width": 250`.

For a still image on a solid dark background, `scripts/cutout.py` removes the background.

## Your own colors

Change colors in `data/profile.json`, without touching the script, so you keep getting updates:

- **Your own accent**: `"accent": {"light": "#4b5563", "dark": "#d4d8de"}` (or a single `"#ff6600"`).
- **Fine-tune a theme**: `theme_overrides` sets background, title bar, panels, text, the colors of
  numbers, language colors and extra CSS, per mode. `"color_scheme": "dark"` keeps it dark for
  everyone.

The quality report warns when a color is hard to read. All keys:
[`configuration.md`](plugin/skills/github-profile/reference/configuration.md#custom-colors).

## Accessibility and quality report

Every run ends with a short report: text that is hard to read, images without alt text (or with far
too much), images over 1 MiB (3 MiB together) and animation that ignores "reduce motion". These are
warnings; they never stop a run. Details:
[`configuration.md`](plugin/skills/github-profile/reference/configuration.md#quality-report).

`"heatmap_palette": "colorblind"` draws the activity map with a blue ramp that differs in lightness,
readable with any kind of color blindness, in every theme. The idea of color-blind friendly options
comes from [github-readme-streak-stats](https://github.com/DenverCoder1/github-readme-streak-stats)
(MIT).

## How it works

- `generate.py` calls the GitHub REST and GraphQL APIs through your `gh` login and writes plain SVG
  files. Nothing is hosted elsewhere, so nothing can go down.
- GitHub shows README images as `<img>`. Inside an SVG, CSS still works there, so each card carries
  `prefers-color-scheme` colors for both themes, and the header animation is a CSS sprite sheet
  that steps one frame at a time. It and the blinking cursor of `crt` stop for viewers who prefer
  reduced motion.
- Text in SVG does not wrap, so the generator wraps it by estimated width, on the safe side.

## Good to know

- **Pinned repositories** can only be set by you on your profile ("Customize your pins"); GitHub has
  no API for it.
- **Private work** shows in the heatmap only if you enable "Include private contributions on my
  profile" in your settings.
- **Weekly refresh**: see [below](#weekly-refresh).
- **Images look old after a push?** Each image path carries a hash of the file (`?v=…`), so new
  cards show at once; if one does not, reload with Ctrl+F5.
- **"Made with" badge**: a small badge at the bottom right, in your theme's colors, links back to
  this generator. Remove it with `"made_with": false` in `profile.json`.
- **Links** go in `links` in `profile.json`, `https://` or `mailto:` only. An email address written
  there is public. Brand logos come from simple-icons; LinkedIn, whose logo it removed, gets a
  generic briefcase.
- **Art by someone else** needs a visible credit (`credits` in `profile.json`).
- **Toolkit logos** come from [simple-icons](https://github.com/simple-icons/simple-icons) (CC0-1.0)
  and are trademarks of their owners. Only the ones you use are downloaded, once, into `data/icons/`.
  `"toolkit_icons"` chooses text color (default), `"brand"` colors or `false`.

## Weekly refresh

The `ProfileStudio/ProfileStudio@v2` Action regenerates your cards with the latest 2.x generator and
commits only when they changed. The skill sets it up; by hand, save
[`refresh-action.yml`](plugin/skills/github-profile/templates/refresh-action.yml) as
`.github/workflows/update-profile.yml`. **Until the `v2` tag is published**, use
[`update-profile.yml`](plugin/skills/github-profile/templates/update-profile.yml), which runs the
`scripts/generate.py` of your repository.

It needs a `PROFILE_TOKEN` secret: a read-only token you create (a fine-grained one with access to
public repositories, plus Contents: read on private featured ones). The workflow's own
`GITHUB_TOKEN` only belongs to your profile repository and could publish lower numbers, so it is used
just to push. Without the secret the run is skipped with a warning.

| Input | Default | |
|---|---|---|
| `token` | | The read-only token. Required |
| `path` | `.` | Folder with `data/profile.json` |
| `commit` | `true` | `false` only generates |
| `commit-message` | `chore: refresh profile cards` | |

Outputs: `changed`, `skipped` and `commit` (SHA of the pushed commit). A commit holds only `assets/`,
`README.md` and `data/icons/`. "Updated" on the signal card is the day that card last changed. The
idea of refreshing through an Action comes from
[github-readme-stats-action](https://github.com/stats-organization/github-readme-stats-action) and
[metrics](https://github.com/lowlighter/metrics) (both MIT).

Known pitfalls and how they were solved:
[`lessons.md`](plugin/skills/github-profile/reference/lessons.md).

## Repository layout

```
.claude-plugin/marketplace.json          Claude Code marketplace
plugin/.claude-plugin/plugin.json        plugin manifest
plugin/skills/github-profile/
├── SKILL.md                             the agent's workflow and configuration questions
├── scripts/generate.py                  generator (standard library only), built from profilestudio/
├── scripts/frames.py                    GIF → animated sprite sheet (Pillow)
├── scripts/cutout.py                    removes a dark background (Pillow + numpy)
├── scripts/import_readme.py             proposes profile.json keys from a hand-written README
├── templates/                           profile.example.json, workflows, .gitignore
└── reference/                           configuration, lessons, style screenshots
action.yml, action/                      the refresh GitHub Action
profilestudio/                           source of the generator, one module per card
tools/build_generator.py                 bundles profilestudio/ into generate.py
schema/profile.schema.json               JSON Schema of profile.json, written by tools/build_schema.py
tests/                                   test suite; see CONTRIBUTING.md
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the generator, themes and tests, and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md),
[SECURITY.md](SECURITY.md) (report vulnerabilities privately), [AI_POLICY.md](AI_POLICY.md) and the [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE) © 2026 Walther Mora Rivera. Built with Claude Code.
