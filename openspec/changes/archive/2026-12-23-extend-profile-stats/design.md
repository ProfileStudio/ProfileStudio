# Design

## Metrics

"Token" means what the token of the run can read, as the existing tiles already do. "Public" means
the query is restricted to public items, so the number is the same with any token. "12 mo" is the
default window of `contributionsCollection` (the last year). GitHub can report contributions in
private repositories only as `restrictedContributionsCount`: the calendar totals include them, the
per-type totals (pull requests, reviews, issues) do not.

| Tile | Source (GraphQL) | What it counts | Period | Visibility |
|---|---|---|---|---|
| `reviews` | `contributionsCollection.totalPullRequestReviewContributions` | pull request reviews, as GitHub counts them | 12 mo | token |
| `issues` | `contributionsCollection.totalIssueContributions` | issues opened | 12 mo | token |
| `discussions_answered` | `search(type: DISCUSSION, "answered-by:L is:public")` | discussions whose accepted answer is the user's | all time | public |
| `merged_pr_ratio` | `search(type: ISSUE, "author:L is:pr is:public is:merged")` and `... is:unmerged is:closed` | merged / (merged + closed without merging), rounded down | all time | public |
| `contributed_to` | `commit-`, `issue-`, `pullRequest-` and `pullRequestReviewContributionsByRepository` | distinct public repositories owned by someone else | 12 mo | public |
| `contributions_all_time` | `contributionCalendar.totalContributions` of each year in `contributionYears` | contributions, as the profile page counts them | all time | token |

Notes:

- `merged_pr_ratio` leaves open pull requests out: they are not decided yet. With no merged or closed
  pull request there is no ratio: the tile shows `—` and no bar. It includes pull requests to the
  user's own repositories. It is rounded down, so 100% means all of them.
- `User.pullRequests` and `User.repositoriesContributedTo` were not used: the first also returns
  private pull requests the token can read, so the ratio would change between a local run and the
  workflow; the second only covers "recent" contributions, a period that cannot be labelled.
- `contributed_to` reads at most 100 repositories of each kind of contribution.
- `contributionYears` is used instead of the creation date of the account: it is the list of years
  the profile page offers, and it also covers commits dated before the account.

## Labels

A label carries "· 12 mo" only when the number covers the last year. Labels stay under about 20
characters so they fit a tile in every theme, hence "Other repos · 12 mo" for `contributed_to`.
Numbers from one million are shortened (`1.2M`, rounded down).

## Requests

Nothing changes for a profile that uses none of the new tiles and no level: same requests, same query
text.

| Uses | Added requests |
|---|---|
| `reviews`, `issues`, `contributed_to` | none: fields added to the profile query |
| `merged_pr_ratio`, `discussions_answered`, level | 1 (`PublicActivity`, shared by all of them) |
| `contributions_all_time` | 1 per 5 years with contributions (`YearCalendars`, one alias per year) |

`fetch_year_calendars(login, years, today)` returns `{year: calendar}` with the days of each year, for
all-time streaks (#9) to reuse.

## Level

Optional (`"level": true`, default `false`), from public activity only. Each signal `x` earns
`weight × min(1, ln(1 + x) / ln(1 + full))`: the first contributions move the score most, and
nothing above `full` adds more.

| Signal (public) | Weight | `full` |
|---|---|---|
| merged pull requests | 30 | 1000 |
| reviews of other people's pull requests | 20 | 1000 |
| issues opened | 10 | 500 |
| discussions answered | 10 | 100 |
| stars on own repositories (no forks) | 15 | 5000 |
| own repositories (no forks) | 15 | 100 |

The score goes from 0 to 100 and `level = min(10, 1 + floor(score / 10))`, so levels go from 1 to 10.
Reference points: an empty account is level 1; 5 repositories, 2 stars, 3 merged pull requests and 2
issues give level 2; 25, 50, 60 merged, 40 reviews, 20 issues and 2 answers give level 6; 80, 1500,
900, 1200, 300 and 20 give level 10. It measures public activity, not skill or quality.

It is drawn as "Level N of 10" at the bottom left of the profile signal card, on the line of the
update date, which no theme uses on that side.
