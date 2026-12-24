# refresh-action Specification

## Purpose
Keeps a profile's numbers current without manual work.

## Requirements

### Requirement: Commit only on change
The action SHALL commit only when generated files differ from the repository.

#### Scenario: No change
- **WHEN** nothing changed since the last run
- **THEN** no commit is created

#### Scenario: Only the date differs
- **WHEN** a later run finds the same data
- **THEN** the "Updated" date stays and no commit is created

### Requirement: No numbers without a data token
The action SHALL NOT publish data read without a token meant for it.

#### Scenario: Missing secret
- **WHEN** no token is given, or the workflow's own token while committing
- **THEN** the run is skipped with a warning
