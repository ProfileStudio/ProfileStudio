# Design

## Shape

`action.yml` (composite, repository root) sets up Python and runs `action/refresh.py`, which runs
the `generate.py` shipped with the Action against the checked-out profile. Users get generator
improvements without copying files. The script holds all the commit logic, so it is tested locally
against temporary git repositories.

The workflow checks the repository out itself (`actions/checkout`). The Action never receives the
token that pushes: it uses the credentials that step leaves in the clone.

| Input | Default | |
|---|---|---|
| `token` | none | Read-only token for the data |
| `path` | `.` | Folder with `data/profile.json` |
| `commit` | `true` | `false` only generates |
| `commit-message` | `chore: refresh profile cards` | |

Outputs: `changed`, `skipped`, `commit` (SHA of the pushed commit).

## The date

The signal card prints the day of the run, and the README carries a hash of each card, so every run
differed. The generator now keeps the stored signal card when the new one differs only in that date.
"Updated" therefore means **the day this card last changed**: its numbers were still the same on
later runs. A first run, and any change of data, theme, language or generator, stamps today.

It lives in the generator, so the Action, the copied template and local runs behave alike, and a
plain `git diff` decides whether to commit. Comparing in the Action instead would not help the
template, and would have to undo the date and the README hash.

The other cards are not touched: the contribution heatmap draws the last 52 weeks, so a new day adds
a cell and counts as new data, even with no contributions. A weekly run of an inactive profile can
therefore commit.

## Commit and push

Only `assets`, `README.md` and `data/icons` are staged and committed, deletions included. A rejected
push whose branch moved is retried (three attempts) by resetting to the new head and generating
again, which needs no conflict resolution and uses the new `profile.json`. Never `--force`. Any other
rejection (branch protection, permissions) fails. A clone with uncommitted changes is refused, since
the retry would discard them.

## Tokens

- Data: a personal token in the `PROFILE_TOKEN` secret, read-only. The workflow's `GITHUB_TOKEN` is
  an installation token limited to the profile repository: it cannot read private featured
  repositories and sees other data as an outsider would, so the numbers can drop. Without `token`,
  or with the workflow's own token while committing, the run is skipped with a warning.
- Push: `GITHUB_TOKEN` with `permissions: contents: write`, nothing else.
- The data token reaches only the generator process (`GH_TOKEN`); git runs without it.

## Security and pinning

Inputs reach the script as environment variables, never inside shell code. The only third-party
Action, `actions/setup-python`, is pinned to a full commit SHA with its version in a comment: a tag
can be moved, a SHA cannot. Updating it is a reviewed change.

## Versions

Releases are tagged `vX.Y.Z`, the same number as the plugin, and `v2` moves to the latest 2.x. Until
`v2` exists, the skill installs the previous template.

## CI

The `action` job runs `uses: ./` with `commit: false` and no secret: once without a token (skips) and
once with the workflow token for a public account.
