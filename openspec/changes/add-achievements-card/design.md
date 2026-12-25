# Design

## Context

Trophy-style cards exist but use one look. ProfileStudio draws everything per theme.

## Goals / Non-Goals

**Goals:**
- Original artwork that fits all 13 themes.
- Thresholds that make sense for new and experienced users.

**Non-Goals:**
- Copying another project's trophy art or level names.
- A rank, a score or a comparison with other users.

## Option

`"achievements": true`, off by default. `{"locked": true}` also shows the ones not reached yet, as
goals; `{}` is the same as `true`, as in `notable_contributions`. With the option off no field is
added to any query and no request is made.

## Achievements and thresholds

A level is reached when the number is **equal to or above** its threshold.

| Achievement | I | II | III | IV | V | What is counted |
|---|---|---|---|---|---|---|
| `stars` | 10 | 50 | 250 | 1000 | 5000 | Stars of the user's public repositories, without forks |
| `followers` | 10 | 50 | 250 | 1000 | 5000 | Followers |
| `years` | 1 | 3 | 5 | 10 | 15 | Full years since the account was created (`createdAt`), in `timezone` |
| `languages` | 3 | 6 | 10 | 15 | 25 | Languages GitHub detects in those same repositories, without `languages_ignore` |
| `merged_prs` | 5 | 25 | 100 | 400 | 1000 | Merged pull requests in public repositories, all time |
| `reviews` | 5 | 25 | 100 | 400 | 1000 | Pull requests of others reviewed, in public repositories, all time |
| `contributed_to` | 1 | 5 | 15 | 40 | 100 | Public repositories of other owners with commits by the user in any year (default or `gh-pages` branch) |
| `organizations` | 1 | 2 | 3 | 5 | 10 | Organizations where the membership is public |

Why these numbers:

- Each step is about 2.5 to 5 times the one before, so level II is near for whoever has level I and
  level V takes years. The slow counters (years, languages, organizations) have smaller steps:
  multiplying by five would make their upper levels impossible. GitHub opened in 2008, so level V of
  `years` is possible today.
- Level I is a real milestone, not a gift for signing up: 3 stars earn nothing. Where the first time
  is the milestone (a year, a project of someone else, an organization), level I is 1.
- Pull requests and reviews share a scale, and so do stars and followers: there is less to remember.
  Level V of stars and pull requests matches what fills those signals in the overall `level`.

The card shows what is true today. A number that goes down (a lost star, a deleted repository) can
lower a level; nothing is stored between runs.

## Data

Only public data. What needs a decision:

- **Organizations** come from `GET /users/{login}/orgs`, which lists public memberships whoever asks.
  GraphQL `user.organizations` also counts the private ones when the token belongs to the user with
  `read:org` (checked on a real account: 2 against 0), which would publish that they exist, and it
  gives a different number with the token of a workflow.
- **Repositories of others**: `repositoriesContributedTo` only covers recent activity, and a
  milestone that expires is not one. The yearly calendars that every run asks already accept
  `commitContributionsByRepository`, as `notable_contributions` does. Commits only, so the number does
  not depend on whether that other card is on. GitHub lists at most 100 repositories per year.
- **Private featured repositories** count for the language card but not here.

### Requests

| Data | Added |
|---|---|
| `createdAt` | none: a field of the profile query |
| Repositories of others | none: a field of the queries by year, shared with `notable_contributions` |
| Stars, followers, languages | none: already asked |
| Merged pull requests, reviews | 1 GraphQL query (`PublicActivity`); none if `level`, `merged_pr_ratio` or `discussions_answered` already make it |
| Organizations | 1 REST request |

At most **2** requests more.

### Missing data

The two added requests are optional: an error (no permission, limit, timeout) prints a note and
leaves out the achievements that need them. An unknown number is **not** a zero: the achievement is
left out of the locked ones too. A query that the level or a tile needs keeps stopping the run, as
today.

## Card

Full width, after the coding habits card, under its own heading. Two columns of tiles; the highest
levels go first, then the order of the table, and the locked ones last. Each tile has the badge, the
name, the number, a bar and a line with the level and the next threshold ("Level II", "Next: 250").

- The bar is the number over the next threshold, the two numbers that are written. Below the
  threshold it never looks full, not even at 249 of 250; at level V it is full and the text says so.
- The word "level" goes with Roman numerals, so it is not taken for the overall level (1 to 10).
- With nothing earned there is no card and no heading, **also with `locked`**: a public card with
  eight padlocks celebrates nothing. The run says why. An image of an earlier run is deleted only if
  it carries the generator's `<metadata>` mark.

## Badges

A badge is a frame, a symbol and five marks, in 56 px. Everything is a filled shape with a theme
class (`ac` frame and marks, `t1` symbol, `t2` when locked), so `accent` and `theme_overrides` apply
with no code here, and light and dark come from the theme.

| Family | Themes | Frame | Symbol | Why |
|---|---|---|---|---|
| Hexagon | `terminal`, `editor`, `ide`, `vim`, `sql` | hexagon | shapes | the usual sticker of developer tools |
| Medal | `win11`, `macos`, `browser` | circle | shapes | soft system interfaces |
| Commit | `git` | circle on a vertical line | shapes | a node of its commit graph |
| Cell | `notebook` | square with a thick left edge | shapes | a selected cell |
| Button | `classic` | raised gray button | 11×11 pixels | its toolbars |
| Pixel | `handheld`, `crt` | octagon with stepped corners | 11×11 pixels | screens of big pixels |

One symbol per achievement: star, two people, hourglass, `</>`, two lanes that join, speech bubble
with a check, arrow that leaves a tray, building. All drawn for this project.

Nothing depends on color alone: each achievement has its own symbol and its name; the level is
written, and the marks of the levels reached are solid while the rest are hollow; a locked badge has
a thin frame, a padlock instead of the marks, and the word "Locked".

## Risks / Trade-offs

- Motivation versus comparison anxiety: earned-only by default, no global ranking.
- The number of languages includes markup and build files that GitHub detects; `languages_ignore`
  takes out the ones that say nothing.

## Credit

The idea comes from [github-profile-trophy](https://github.com/ryo-ma/github-profile-trophy) and the
achievements plugin of [metrics](https://github.com/lowlighter/metrics) (both MIT). No code, artwork,
thresholds or names are copied.
