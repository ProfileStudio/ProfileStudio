# `data/profile.json` reference

Everything the README shows comes from this file plus live GitHub data. Keys starting with `_` are
ignored, so they can hold notes (remove them before publishing). The file may be saved with or
without a UTF-8 BOM.

## Schema and validation

Start the file with this line, and editors with JSON Schema support (VS Code, for one) suggest keys
and values and underline mistakes:

```json
"$schema": "https://raw.githubusercontent.com/ProfileStudio/ProfileStudio/main/schema/profile.schema.json",
```

The generator checks the file against the same rules before it asks for a token or calls GitHub,
plus what a schema cannot say (colors, link addresses, header image files, time zone names). It
stops once, with every error and its path:

```
data/profile.json has 2 errors:
  - tiels: unknown key. Did you mean 'tiles'?
  - projects[2].kind: unknown value 'beta'; use one of: prod, proto.
```

`projects[2]` is the third project: positions start at 0. Required keys: `login`, `name`, `role`,
`bio`, `pills`, `projects` (at least one) and `toolkit`. An unknown key at the top level, in
`links` or in `theme_overrides` stops the run.

## Identity

| Key | Type | Notes |
|---|---|---|
| `login` | string | **Required.** GitHub username; all live data is fetched for it. |
| `name` | string | Display name in the header. |
| `role` | string | One line under the name, e.g. "Backend developer · Company". |
| `bio` | string | Two or three short sentences, about 180 characters. |
| `pills` | string[] | 4 to 6 short tags under the bio. |

## Links

`links` is a list of contact and social links, shown as a row of buttons under the header. Without it
(the default, `[]`) nothing changes.

```json
"links": [
  { "type": "website", "url": "https://example.com" },
  { "type": "linkedin", "url": "https://www.linkedin.com/in/you" },
  { "type": "email", "url": "mailto:you@example.com", "label": "Write me" }
]
```

| Key | Notes |
|---|---|
| `type` | **Required.** One of the types below; it chooses the icon and the default name. |
| `url` | **Required.** `https://` or `mailto:` only, without spaces. Anything else stops the run, naming the entry. |
| `label` | Name shown on the button instead of the default one. Long names are cut; `alt` and `title` keep them whole. |

- With a generic icon drawn by the generator: `website`, `blog`, `email`, `rss`, `portfolio`, `link`
  and `linkedin` (simple-icons removed its logo, so it gets a briefcase).
- With the logo from simple-icons, cached in `data/icons/` like the toolkit ones: `github`, `gitlab`,
  `codeberg`, `x`, `bluesky`, `mastodon`, `threads`, `facebook`, `instagram`, `tiktok`, `youtube`,
  `twitch`, `discord`, `telegram`, `whatsapp`, `reddit`, `stackoverflow`, `devto`, `medium`,
  `hashnode`, `substack`, `kaggle`, `orcid`, `npm`, `nuget`, `kofi`, `patreon`, `buymeacoffee`.
  A logo that cannot be had shows the generic link icon.
- **An email address written here is public**, in the README and in `data/profile.json`.
- Each button is `assets/social-<type>.svg` (`-2`, `-3` for repeats). When a link goes, the next run
  deletes its file; only files the generator made are deleted.

## Style

| Key | Values | Default |
|---|---|---|
| `theme` | `terminal`, `editor`, `ide`, `vim`, `notebook`, `classic`, `win11`, `macos`, `handheld`, `crt`, `browser`, `sql`, `git` | `terminal` |
| `accent` | a color (`cyan`, `green`, `amber`, `magenta`), a Linux distro (`ubuntu`, `arch`, `debian`, `fedora`, `mint`, `cachyos`) or a system color (`vscode`, `ide`, `notebook`, `win`, `mac`, `browser`, `sql`, `git`). Or your own color: `"#ff6600"` (both modes) or `{"light": "#4b5563", "dark": "#d4d8de"}`. `crt` uses it as phosphor (`amber`, `green`, `cyan`, `magenta`). `classic` and `handheld` ignore it | terminal `cyan`, editor `vscode`, ide `ide`, vim `green`, notebook `notebook`, win11 `win`, macos `mac`, crt `amber`, browser `browser`, sql `sql`, git `git` |
| `host` | host shown as `user@host` in the terminal title bar | the distro of `accent`, else `github` |
| `lang` | `en`, `es` | `en` |
| `timezone` | zone that decides which day is today, and the hours of the [coding habits](#coding-habits) card: an IANA name (`America/Santiago`) or a fixed offset (`-03:00`) | `UTC` |
| `streak_skip_days` | weekdays that do not break a streak: `monday` to `sunday`, at most six | `[]` |
| `tiles` | up to four of the metrics below | `repos`, `contributions`, `prs`, `production` |
| `level` | `true` adds an overall level (1 to 10) to the profile signal card | `false` |
| `heatmap_palette` | `theme` keeps the colors of the activity map; `colorblind` draws it with a blue ramp (below) | `theme` |

### Color-blind friendly activity map

`"heatmap_palette": "colorblind"` draws the four levels of the activity map and its legend with one
blue ramp whose steps differ in lightness, so they can be told apart with protanopia, deuteranopia,
tritanopia and in grayscale, in all 13 themes, light and dark. Nothing else on the card changes.

What wins, from weakest to strongest: the theme, `accent`, `heatmap_palette`, `theme_overrides`. So
with `colorblind` the map ignores `accent`; `theme_overrides.light.heatmap_empty` (or `dark`) still
sets the empty days, and `theme_overrides.css` can restyle the levels (`.h1` to `.h4`). It also
replaces the fixed colors of `classic`, `handheld` and the phosphor of `crt`.

## Streaks and time zone

The activity card shows two streaks: the **current** one, and the **longest streak ever**, computed
over every year with contributions. The rest of that card covers the last 52 weeks.

- A streak counts days in a row with contributions. Today without any yet does not break it. It may
  cross years and be longer than the heatmap.
- `timezone` decides which day is today, and the "Updated" date of the profile signal card. The
  days of the contribution calendar are the ones GitHub assigns: the key does not move them.
- An IANA name follows daylight saving time; an offset does not. Python on Windows has no time zone
  data: with an IANA name, run `pip install tzdata` or write the offset. The run stops and says so;
  it never takes the zone of the computer, so a local run and the weekly workflow agree.
- `streak_skip_days`, for example `["saturday", "sunday"]`: a listed day without contributions
  neither breaks a streak nor counts in it; one with contributions counts.

Streaks cost one request per five years with contributions.

## Weekly refresh and "Updated"

The "Updated" date of the profile signal card is the day the card last changed: a run that finds the
same numbers keeps it, so it leaves nothing to commit. The contribution heatmap moves every day, so a
later week usually has changes even without new contributions.

The refresh workflow (`templates/refresh-action.yml`, or `templates/update-profile.yml` until the
`v2` tag exists) reads the data with the `PROFILE_TOKEN` secret, a read-only personal token: see
"Weekly refresh" in the README. The Action's inputs are `token`, `path`, `commit` and
`commit-message`; its outputs `changed`, `skipped` and `commit`.

## Tile metrics

"Token" numbers depend on what the token of the run can read, so a local run and the weekly workflow
may differ. "Public" numbers are the same with any token. GitHub can report contributions in private
repositories only as a total: `contributions` and `contributions_all_time` then include them, while
`prs`, `reviews` and `issues` leave them out.

| Tile | Counts | Period | Visibility |
|---|---|---|---|
| `repos` | own repositories that are not forks, plus the featured ones | now | public, plus featured |
| `contributions` | contributions | last 12 months | token |
| `prs` | pull requests opened | last 12 months | token |
| `stars` | stars of own repositories | now | public |
| `followers` | followers | now | public |
| `production` | featured projects whose `kind` is `prod` | now | from `profile.json` |
| `reviews` | pull request reviews | last 12 months | token |
| `issues` | issues opened | last 12 months | token |
| `discussions_answered` | discussions where the accepted answer is yours | all time | public |
| `merged_pr_ratio` | merged / (merged + closed without merging), rounded down; open ones are left out. `—` without any | all time | public |
| `contributed_to` | repositories of other owners you committed to, reviewed, or opened a pull request or issue in (up to 100 per kind) | last 12 months | public |
| `contributions_all_time` | contributions of every year on your profile | all time | token |

Extra requests are made only for what the profile uses: none for `reviews`, `issues` and
`contributed_to`, nor for `contributions_all_time`, which uses the calendars already asked for the
streaks; one shared by `merged_pr_ratio`, `discussions_answered` and `level`.

## Level

`"level": true` draws "Level N of 10" at the bottom left of the profile signal card. It uses public
activity only. Each signal `x` earns `weight × min(1, ln(1 + x) / ln(1 + full))`:

| Signal | Weight | `full` |
|---|---|---|
| merged pull requests | 30 | 1000 |
| reviews of other people's pull requests | 20 | 1000 |
| issues opened | 10 | 500 |
| discussions answered | 10 | 100 |
| stars on own repositories | 15 | 5000 |
| own repositories | 15 | 100 |

The level is `min(10, 1 + floor(score / 10))`. A new account is level 1. It measures public
activity, not skill.

## Custom colors

Two levels, both in `profile.json`, so `scripts/generate.py` stays the official one and keeps
receiving updates. Never edit the script to change colors.

**Level 1, your own accent.** `accent` takes a color instead of a name:

```json
"accent": { "light": "#4b5563", "dark": "#d4d8de" }
```

The light color is used on light backgrounds and the dark one on dark backgrounds, so pick a dark
shade for `light` and a light shade for `dark`. A single `"#ff6600"` is used for both.

**Level 2, fine-tune a theme** with `theme_overrides`:

```json
"theme_overrides": {
  "color_scheme": "dark",
  "dark": { "background": "#050505", "titlebar": "#0d0d0f", "panel": "#0b0b0d",
            "text": "#e8eaed", "muted": "#9aa0a6", "data1": "#f1f3f5" },
  "light": { "background": "#ffffff" },
  "languages": { "Python": "#d4d8de" },
  "css": { "dark": ".frame{stroke-width:2}" }
}
```

| Key | Notes |
|---|---|
| `color_scheme` | `auto` (default) follows the viewer's GitHub theme. `dark` always draws the dark palette, `light` always the light one. |
| `light`, `dark` | Colors per mode, by role (below). Only what you list changes. |
| `languages` | Color of a language in the stack card and project bars, e.g. `{"Python": "#d4d8de"}`. |
| `css` | Extra CSS for the cards, as a string (both modes) or `{"both", "light", "dark"}`. For effects the roles do not cover. No `<` or `>`, and no nested `@` blocks inside `light` or `dark`. Class names differ between themes: read the theme's style in `generate.py`. |

Roles, the same in every theme:

| Role | What it colors |
|---|---|
| `background`, `border` | the window of every card |
| `titlebar` | the title bar |
| `panel`, `panel_border` | tiles, pills and chips inside a card |
| `text`, `muted` | main and secondary text |
| `lines`, `track` | separators; the empty part of progress bars |
| `heatmap_empty` | days without contributions |
| `data1` to `data4` | the four colors of numbers and counters (blue, cyan, purple, green by default) |
| `status_live`, `status_wip` | the dot of a project in production and of a prototype |

Colors are `#rgb`, `#rrggbb`, `rgb(...)`, `hsl(...)` or a CSS color name. A typo in a key or a
color stops the run with the list of valid ones. The [quality report](#quality-report) warns when
text (under 4.5:1), muted text or the accent (under 3:1) is hard to read on the background.

## Quality report

Every run ends with a report of what would make the profile harder to use, or one line saying that
nothing was found. Its warnings never stop the run or change the exit code.

| Check | Warns when |
|---|---|
| contrast | text, muted text or the accent is hard to read on the background, or text on the band of `header_style` and `footer` at any point of its gradient |
| alt text | an image of the README has no `alt`, one over 500 characters, or `alt=""` on a card or on the only content of a link. Elsewhere `alt=""` marks a decorative image and is accepted |
| size | an image is over 1 MiB, or all of them over 3 MiB (bytes on disk; the message names the file) |
| motion | something keeps moving with "reduce motion" on: CSS animation without a `prefers-reduced-motion` rule, SMIL (`<animate>` and family), or an animated GIF, APNG or WebP |

It checks the images of `README.md` (with `"readme": false`, of your own file), including the HTML of
`extra_sections`. Remote images are not downloaded; the report says how many it skipped. The limits
are this project's budgets: GitHub documents none for README images.

To fix a motion warning on a header, turn the GIF into a sprite sheet with `scripts/frames.py`
instead of using an animated WebP or PNG as `portrait`.

## Header, right side

Use one of these; with none, the text spans the whole card.

| Key | Type | Notes |
|---|---|---|
| `portrait` | path | Image relative to the repo root. Transparent PNG/WebP: drawn as a cutout standing on the bottom edge (works in both themes). JPEG: fills the right side and fades into the card. |
| `portrait_frames` | path | JSON written by `scripts/frames.py`. Turns `portrait` (the sprite sheet) into an animation. |
| `portrait_width` | number | Cutout width in px (default 380; 220 to 300 suits square sprites). |
| `fetch` | `[key, value][]` | neofetch-style panel, e.g. `[["os", "Arch Linux"], ["editor", "Neovim"]]`. Used when there is no `portrait`. |

The animation stops for viewers who enabled "reduce motion" in their OS.

## Header style, typed lines and footer

All three are off by default and work together or on their own.

```json
"header_style": "wave",
"typing": ["I build tools for the command line", "Learning Go"],
"footer": true
```

| Key | Type | Notes |
|---|---|---|
| `header_style` | string | `default` draws no band. `wave`, `slice` (a diagonal cut) and `rounded` (an inset panel) put a band with a gradient behind the name and the role. |
| `typing` | string[] | Up to 5 lines of up to 40 characters, typed and erased one at a time under the role. A single line is typed once and stays. |
| `footer` | `true` or text | A closing banner, `assets/footer.svg`, after `extra_sections` and before the credits. `true` shows the name, a text shows that text; both add `github.com/<login>`. |

**Band.** Each theme draws the shape its own way: curves in `editor`, `ide`, `notebook`, `browser`,
`win11` and `macos`; columns of a console in `terminal`, `vim`, `sql` and `git`; the gradient of the
title bar in `classic`; big pixels in three greens in `handheld`; reverse video in `crt`. In `classic`
and `handheld` the corners of `rounded` are square or cut by pixels, since those systems had no curves.

- The gradient comes from `accent`, darkened when the text could not be read on it (your exact color
  is still in the layers behind). On a light window, a bright accent keeps its color and the text
  turns dark. `theme_overrides` and `color_scheme` apply; `classic` and `handheld` ignore `accent`.
- A portrait stands in front of the band. With `fetch`, the band ends where the panel starts.
- Long names and roles get a smaller font on a band, so that they end inside it.
- To change its colors, use `theme_overrides.css` with `.bn1` and `.bn2` (`stop-color`) and
  `.bnr text` (`fill`). The [quality report](#quality-report) measures the text on the whole gradient.

**Typed lines.** Write plain text; emoji work. The font shrinks to fit beside a portrait; if a line
still does not fit, the run stops and says how many characters do. With "reduce motion", or where
animations do not run, the first line is shown complete and still: put the most important one first.
The `alt` of the header adds the lines after the bio while the text stays under 450 characters.

**Footer.** It follows `header_style`; with `default` it is a straight band. Turn it off and its image
is deleted (only one drawn by the generator).

Ideas from [capsule-render](https://github.com/kyechan99/capsule-render) and
[readme-typing-svg](https://github.com/DenverCoder1/readme-typing-svg), both MIT; the shapes and the
animation are original.

## Featured work

`projects` is a list, best with exactly 4 (two rows of two). Each item is a repository or a gist:
give `repo` or `gist`, never both and never neither. Each item:

| Key | Notes |
|---|---|
| `repo` | `owner/name`; may belong to an organization. Instead of `gist`. |
| `gist` | Id of a public gist: the last part of `gist.github.com/<owner>/<id>`, in hexadecimal. Instead of `repo`. A secret gist stops the run, because showing it would publish its link. |
| `title` | Display name. |
| `label` | Small caps line above the title, e.g. `WEB APP · PWA`. |
| `desc` | About 150 characters, from the repo's README. |
| `stack` | 4 short items; a fifth usually wraps to a second row. |
| `status` | Short footer line, e.g. "In production · Vercel" (keep under about 28 characters). |
| `kind` | `prod` (green dot) or `proto` (amber dot). |

Commits, last push date and the language bar are fetched live. A gist card shows its number of files,
its stars and its last update where a repository shows commits and push date. Its bar and donut count
the languages of its files (a file without a language counts for the files only), and the line under the
title names its first file, cut when long. When the footer has no room, the card drops the file count
first, then the stars, and keeps the date.

The gists of the profile come from one GraphQL request. A gist of another owner, or one that query does
not return, is read over REST, and its stars come from GraphQL with one query per owner. When GitHub does
not give a star count, the card leaves the stars out and the run says so. A gist that does not exist, that
the token cannot see, or that is secret stops the run with a message; so does a gist that GitHub cannot
deliver (a server error), which names its id. Gists do not count in the language stack, the achievements
or the metrics; the `production` count does include a gist whose `kind` is `prod`.

Idea from [github-stats-extended](https://github.com/stats-organization/github-stats-extended) (MIT), which has gist cards. No code was copied.

## Notable contributions

`notable_contributions` adds a card, after Selected work, with the public repositories of other
owners where you have merged pull requests or commits: name, stars and merged pull requests, by
stars. Off by default; `true` or `{}` turns it on.

```json
"notable_contributions": {"max": 5, "exclude": ["my-company", "someone/homework"]}
```

| Key | Notes |
|---|---|
| `max` | Rows at most, 1 to 10. Default 5. |
| `exclude` | Owners or `owner/name` to leave out. Your organizations count as other owners: list them here if they should not show. |

- **Pull requests**: merged and public, of all time. GitHub's search lists at most 1000; with more, the newest
  1000 are counted, so the numbers are a minimum (the run says so), and excluded ones use part of them.
- **Commits**: of every year with contributions, as GitHub counts them (default or `gh-pages` branch,
  with an email of your account), for the 100 repositories with most commits of each year. A
  repository with commits only says "commits" instead of a number.
- **Left out**: your own repositories, forks included (compared without case), private ones and
  deleted ones. Archived ones stay.
- **Cost**: one extra request per 100 merged pull requests elsewhere (1 to 10). Commits are asked in the
  queries the streaks already make.
- With nothing to show there is no card and no heading, and the image of an earlier run is deleted.

Idea from the `notable` plugin of [metrics](https://github.com/lowlighter/metrics) (MIT).

## Coding habits

`coding_habits` (set it to `true`) adds a card, after the activity card, with your commits by hour of day and
by day of the week (Sunday first), and the main languages of those repositories. Off by default.
**It publishes when you usually work**: turn it on only if you are fine with that.

- **Time zone**: hours and days are those of `timezone` (UTC without it), printed on the card. With
  an IANA name each commit uses the offset of its own date, daylight saving time included.
- **Commits**: yours (with an email of your account), in the default branch of your own public
  repositories that are not forks, authored in the last 365 days. Merge commits are not counted,
  and a commit that is in two repositories counts once.
- **Repositories**: the 30 most recently pushed.
- **Languages**: each commit counts for the largest language of its repository, after
  `languages_ignore`, not for the files it changed. The four with most commits are listed, as shares
  of the commits that have a language.
- **Minimum**: 50 commits on 10 different days. With fewer there is no card and no heading, the
  image of an earlier run is deleted, and the run says how many it found.
- **Peak**: the hours or days tied at the top are named, up to three; with more, there is no single
  peak.
- **Cost**: at most 6 GraphQL queries (1 point of the rate limit each) and no REST request: up to 3
  for the newest 100 commits of every repository, the rest for older pages. Past that the card uses
  what was read and the run says so.

Idea from the `habits` plugin of [metrics](https://github.com/lowlighter/metrics) (MIT).

## Achievements

`achievements` adds a card, after the activity and habits cards, with the milestones you have
reached, each with a level from I to V, a badge in the style of the theme and the progress to the
next level. Off by default; `true` or `{}` turns it on.

```json
"achievements": {"locked": true}
```

| Key | Notes |
|---|---|
| `locked` | `true` also shows the ones not reached yet, in gray, with a padlock and the number that unlocks them. Default `false`. |

A level is reached when your number is equal to or above its threshold:

| Achievement | I | II | III | IV | V | What is counted |
|---|---|---|---|---|---|---|
| Stars | 10 | 50 | 250 | 1000 | 5000 | Stars of your public repositories that are not forks |
| Followers | 10 | 50 | 250 | 1000 | 5000 | Your followers |
| Years on GitHub | 1 | 3 | 5 | 10 | 15 | Full years since you created the account, in `timezone` |
| Languages | 3 | 6 | 10 | 15 | 25 | Languages GitHub detects in those same repositories, markup and build files included, without `languages_ignore` |
| Merged PRs | 5 | 25 | 100 | 400 | 1000 | Your merged pull requests in public repositories, your own included, of all time |
| PR reviews | 5 | 25 | 100 | 400 | 1000 | Pull requests of others you reviewed in public repositories, of all time |
| Repos of others | 1 | 5 | 15 | 40 | 100 | Public repositories of other owners with commits of yours in any year, as GitHub counts them (default or `gh-pages` branch, up to 100 repositories a year). Your organizations count as other owners |
| Organizations | 1 | 2 | 3 | 5 | 10 | Organizations that show you as a member. A private membership does not count: make it public in the People tab of the organization |

- **Order**: the highest levels first; the locked ones last.
- **It shows what is true today**: with fewer stars or followers than before, a level can go down.
- **Only public data**. A number GitHub does not give (no permission, an error) leaves out that
  achievement, never as a zero, and the run says so.
- **Cost**: at most 2 more requests: one for the organizations and one search query, which is shared
  with `level` and the tiles that already make it.
- With nothing reached there is no card and no heading, not even with `locked`; the run says so, and
  the image of an earlier run is deleted.
- These levels have nothing to do with `level`, the overall one from 1 to 10.

Ideas from [github-profile-trophy](https://github.com/ryo-ma/github-profile-trophy) and the
`achievements` plugin of [metrics](https://github.com/lowlighter/metrics) (both MIT). The artwork and
the thresholds are original.

## Languages and toolkit

| Key | Notes |
|---|---|
| `languages_layout` | Drawing of the stack card: `"bars"` (default), `"compact"` or `"donut"`. See below. |
| `languages_ignore` | Languages left out of the stack card, e.g. `["HTML", "CSS"]`. The card says which. |
| `toolkit` | List of `{ "label": "Backend", "items": ["Django", "FastAPI"] }` groups, 4 to 6 groups. |
| `toolkit_icons` | Logo before each tool. `true` (default): in the color of the text. `"brand"`: in the brand color. `false`: text only. |

**Language card layouts.** The three draw the same figures: the six largest languages, weighted by
bytes of code, each with its name and share as text.

- `bars`: one bar per language.
- `compact`: two columns, read down the left one first. A shorter card.
- `donut`: a ring with a legend in the same order, clockwise from the top. When there are more than
  six languages, the rest are one slice called "Other", so the ring is the whole. Block themes draw
  the ring in blocks and `handheld` and `crt` in pixels; a very small language still gets a visible
  slice, and its legend says its real share.

In `compact` and `donut`, a share under 0.5% reads `<1%` and one over 99.5% with others reads `>99%`.
The idea of offering layouts comes from
[github-readme-stats](https://github.com/anuraghazra/github-readme-stats) (MIT).

**Logos** come from [simple-icons](https://github.com/simple-icons/simple-icons) 16.41.0 (CC0-1.0).
They are trademarks of their owners: showing one does not imply endorsement.

- The first run downloads only the logos your toolkit uses (from jsDelivr, without your token) and
  saves them in `data/icons/`. Commit that folder: later runs need no network for them.
- Write the usual name (`Node.js`, `C++`, `PostgreSQL`, `K8s`, `ASP.NET Core`). A tool without a logo
  stays as text, as do the ones whose brand had it removed (VS Code, C#, AWS, Azure, Playwright...).
- A download that fails leaves the text for that run and is tried again on the next one.
- `"brand"` uses the brand color only where it can be read (3:1 against the pill); elsewhere the logo
  takes the text color, so black logos turn light on dark pages. `handheld` and `crt` are one-color
  screens and ignore it.

## README

| Key | Notes |
|---|---|
| `extra_sections` | List of `{ "heading": "...", "html": "..." }` added after the cards, verbatim (`html` may hold Markdown). With `"heading": ""` there is no heading. `preview.html` only approximates the Markdown: GitHub decides the final look. |
| `credits` | List of HTML lines shown at the bottom, e.g. art credits. |
| `made_with` | `true` (default) draws `assets/made-with.svg`, a small badge in the profile's theme linking to the generator, at the bottom right; it replaces the footer line. `false` removes it and brings the footer back. An old text "Made with" line in `credits` is skipped while the badge is on. |
| `readme` | `false` stops the generator from writing `README.md`. |
