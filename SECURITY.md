# Security Policy

## Supported versions

Only the latest release and the `main` branch receive security fixes. The plugin version is in
`plugin/.claude-plugin/plugin.json`. Older releases are not patched; update to the latest one.

## What counts as a vulnerability here

ProfileStudio runs on GitHub data and on a token that you give it, so these are in scope:

- **Tokens in the GitHub Action.** A way for a token to be printed in logs, committed to a repository,
  sent to a host other than `api.github.com`, or kept with more permissions than the Action needs.
- **Untrusted data in the output.** Text from the GitHub API, from a `profile.json` file, from a
  hand-written README (`scripts/import_readme.py`), or from a gist or repository name that ends up
  unescaped in an SVG or in `preview.html`, where it could run script, load external content or
  break out of its element.
- **Writes outside the profile folder**, or a path in the configuration that reads or overwrites
  files the user did not choose.
- **Backups and restores** (`backup/*` branches) that delete or rewrite a branch other than the one
  the user chose.

These are not vulnerabilities by themselves: a layout that looks wrong, a rate limit from GitHub,
or a token that a user puts in a public file of their own choice. Report those as normal issues.

## How to report

Do not open a public issue or a pull request for a vulnerability. Use GitHub's private vulnerability
reporting: https://github.com/ProfileStudio/ProfileStudio/security/advisories/new

Include the version, the steps to reproduce, the effect, and any `profile.json` or input that triggers
it, with tokens removed. The maintainers answer as soon as they can, and publish the fix in a release
once it is ready. Reporters are credited in the release notes unless they ask not to be.
