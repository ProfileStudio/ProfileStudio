# Design

## Option

`"coding_habits": true`. A boolean, off by default. There is nothing else to set: the time zone is
the existing `timezone` and `languages_ignore` already applies. With the option off no field is added
to any query and no request is made.

## Which commits

| Question | Decision |
|---|---|
| Repositories | The user's own, public, not forks, pushed within the period: the 30 most recently pushed. Forks mostly hold the history of others. |
| Branch | The default branch. A repository without one (empty) has no commits. |
| Author | `history(author: {id})`: commits whose author email is linked to the account. The weekly refresh commits as `github-actions[bot]`, so it never counts. |
| Per repository | Pages of 100, newest first, while the query budget lasts (see below). |
| Period | The last 365 days, by author date in the user's time zone. |
| Merge commits | Left out (more than one parent): they say when something was merged. |
| Same commit in two repositories | Counted once (`oid`). |
| Null repository, branch, history or node | Skipped. |

### Date

`authoredDate`: when the work was written. The committer date moves with every rebase, cherry-pick
and amend. `since` filters by committer date, which is never earlier than the author date in normal
use, so asking from the first day of the period loses nothing; the author date is filtered again here.

GitHub returns both dates in UTC (`2026-03-07T02:00:00Z` for a commit that `git log` shows as
`2026-03-06 23:00:00 -03:00`), including `author.date`, whose type is documented as keeping the offset. So the
offset of the author's machine is not available, and each instant is converted to `timezone`. With an
IANA name the conversion uses the offset of that date (daylight saving included); a fixed offset
never changes.

## Requests

| Request | Added |
|---|---|
| Repository list, languages per repository | none: `fetch_data()` already asks both |
| User id | none: the field `id` in the profile query |
| Commit history | GraphQL queries of up to 10 repositories each: at most **6** |

The repositories form a queue: the first pages of all of them go first (3 queries at most), and a
repository with more commits goes back to its end with a cursor. So there is room for at least 3
older pages, more with few repositories. If pages are left when the sixth query returns, the run
says so and the card is built from what was read: the newest commits of each repository.

One page per repository was tried first. Checked against `git log` on a real account, it dropped
about a quarter of the commits, all from the busiest repository, and moved the peak hour.

Measured against a real account: 1 point of the GraphQL rate limit per query (also with 30
repositories in one), about 2 seconds for 10 repositories. Ten per query keeps each one far from the
server timeout.

## Languages

Asking for the files of each commit costs one REST request per commit. The card shows instead
**commits by the main language of their repository**: the largest one in `/languages`, after
`languages_ignore`. The label says exactly that. Commits of a repository without a language left are
not part of the percentages.

## Minimum

At least **50 commits on 10 different days**. Below that 24 hourly bars are noise, and a single long
day would decide the peak. Otherwise there is no card, no heading, and an image made by an earlier
run is deleted (only a file with the generator's `<metadata>` mark), as for notable contributions;
both cards share that code.

## Card

Full width. 24 bars by hour, then 7 bars by weekday (Sunday first, as the activity map) next to the
top 4 languages. Nothing depends on color alone: heights, numbers above the peak hour and every
weekday, and names with percentages. The time zone is printed on the card. The alternative text
names the busiest hour and weekday; with more than three tied it says there is no single peak.

No "night owl" label: the chart already shows it, and a label needs a threshold the data cannot
justify.

## Privacy

The card publishes the hours a person usually works. It is opt-in, and the skill says so before
turning it on.

## Credit

The idea comes from the habits plugin of [metrics](https://github.com/lowlighter/metrics) (MIT).
No code is copied.
