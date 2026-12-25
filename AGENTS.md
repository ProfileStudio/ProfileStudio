# Agents

This file is for coding agents. The project's layout, hard constraints, commands and workflow are in
[CLAUDE.md](CLAUDE.md); read it first and follow it. Do not copy its content into your own notes.

Rules that are easy to break:

- Do not edit the generated files: `plugin/skills/github-profile/scripts/generate.py` and
  `schema/profile.schema.json`. Edit `profilestudio/` and run the build scripts named in
  [CONTRIBUTING.md](CONTRIBUTING.md).
- Run `python -m unittest` before a pull request.
- Work on a branch and open a pull request into `main`; never push to `main`, create tags or publish a
  release unless a maintainer asks you to do it in that conversation.
- Do not open issues, pull requests or comments on your own. See [AI_POLICY.md](AI_POLICY.md).
- Report vulnerabilities through [SECURITY.md](SECURITY.md), never in a public issue.
- Never write tokens, passwords or personal data into the repository or into a test fixture.
