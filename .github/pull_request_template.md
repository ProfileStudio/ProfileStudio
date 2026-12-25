## What and why

<!-- What changes, and the reason. Link the issue: Closes #N -->

## Checks

- [ ] `python -m unittest` passes.
- [ ] After changing `profilestudio/`: `python tools/build_generator.py` was run, and `--check` passes.
- [ ] After changing card options: `python tools/build_schema.py` was run, and `--check` passes.
- [ ] After changing the output: `python -m tests.update_snapshots` was run and the diff was reviewed.
- [ ] For a visual change: I looked at a generated profile in light and dark mode.
- [ ] Texts exist in every language of `profilestudio/strings.py`, or the change says why not.
- [ ] Documentation is updated (`CLAUDE.md` layout, `reference/configuration.md`, README) where it changes.

## AI use

- [ ] I used no AI tool for this pull request.
- [ ] I used an AI tool. It is named here, and what it did: <!-- for example: wrote the tests, reviewed the diff -->

I read every line of this change, I ran the checks above, and I can explain it. See AI_POLICY.md.
