# Tasks

## 1. Fixtures

- [x] 1.1 Record anonymized REST and GraphQL responses for two sample profiles (small and large)
- [x] 1.2 Add a fixture loader that replaces `rest`, `graphql` and `commit_count` in tests

## 2. Tests

- [x] 2.1 Snapshot tests: one profile per theme, light and dark CSS present, stable output
- [x] 2.2 Layout checks: text width estimates stay inside each card for long names and labels
- [x] 2.3 Config tests: invalid `profile.json` values exit with a clear message

## 3. CI

- [x] 3.1 Workflow running the suite on Python 3.9 and the latest Python on pull requests
- [x] 3.2 Document how to run and update snapshots in CONTRIBUTING notes
