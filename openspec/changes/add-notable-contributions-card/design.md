# Design

## Shape

One optional key in `profile.json`, off by default:

```json
"notable_contributions": {"max": 5, "exclude": ["my-company", "someone/homework"]}
```

`true` or `{}` turns it on with those defaults; `false`, `null` or no key leaves the profile as it
is and adds no request. `max` is 1 to 10 rows. Each entry of `exclude` is an owner or an
`owner/name`, compared without case.

The card is `profilestudio/cards/notable.py`, listed after Selected work, under its own heading. It
writes `assets/notable-contributions.svg`.

## What counts

A repository is listed when it is public, its owner is not `login` (compared without case) and the
user has a merged pull request there or commits GitHub counts as contributions. Organizations the
user belongs to are other owners, as the spec says; `exclude` leaves them out. The user's own forks
are their own repositories, so commits in them do not count; a pull request from a fork counts for
the repository that merged it. Archived repositories stay: the work was done. A renamed repository
comes back with its current name from both sources. A deleted one has no `repository` (null) or is
not returned at all, and is skipped.

## Data

| Source | Covers | Limits | Extra requests |
|---|---|---|---|
| GraphQL `search`: `author:L is:pr is:public is:merged -user:L sort:created-desc` | Merged pull requests of all time, counted per repository | 100 per page; the search returns at most 1000 results, the newest ones | 1 per 100 pull requests, 1 to 10 |
| `contributionsCollection.commitContributionsByRepository` | Commits of every year with contributions, on default or `gh-pages` branches, with an email of the account | The 100 repositories with most commits of each year | 0: it is added to the query of the year calendars, which every run already makes |

So the card adds one request for most profiles. Stars come in the same answers. With more than 1000
merged pull requests elsewhere the counts are a minimum and the run says so. `exclude` is applied
after the answer, so excluded pull requests still use part of those 1000.

The `contributed_to` tile is not reused: it covers the last year only and counts issues and reviews.

## Card

Rows of `owner/name`, stars and merged pull requests, ordered by stars, then merged pull requests,
then name without case, so equal numbers keep their order between runs. A repository with commits
only says `commits` in that column, never "0 PRs". A name that does not fit loses the end of the
owner first, then the end of the name. No avatars. The alt text names the first three.

## Empty state

With no rows there is no file and no README line, and `readme.py` writes a section heading only when
a card under it has lines. `Card.readme` keeps its signature: it looks for the file with the card's
mark in `<metadata>`. Only a file with that mark is deleted when the card has nothing to show or is
turned off, so a file of the user with the same name stays.

## Prior art

The idea comes from the `notable` plugin of [metrics](https://github.com/lowlighter/metrics) (MIT).
No code was copied.
