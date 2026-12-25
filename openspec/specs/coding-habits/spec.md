# coding-habits Specification

## Purpose
Describes when the user usually commits and what they used recently, from public data.

## Requirements

### Requirement: Timing in the user's time zone
Hours and weekdays SHALL be computed in the configured time zone.

#### Scenario: Night owl
- **WHEN** most commits happen at 23:00 local time
- **THEN** the hour chart peaks at 23

### Requirement: API budget
Collecting habits MUST stay within a documented maximum number of API calls.

#### Scenario: Many repositories
- **WHEN** the user owns 300 repositories
- **THEN** only the most recently pushed ones are scanned

### Requirement: Optional
The card MUST NOT be generated, and no further request made, unless `coding_habits` is on.

#### Scenario: Profile without the option
- **WHEN** `profile.json` does not set `coding_habits`
- **THEN** the profile is the same as before and no commit history is asked

### Requirement: Public data only
Only commits of public repositories owned by the user SHALL be counted, without merge commits.

#### Scenario: Private repository
- **WHEN** a repository of the user is private
- **THEN** its history is not asked

### Requirement: Enough data
With fewer than 50 commits on 10 different days the card MUST NOT be generated.

#### Scenario: Few commits
- **WHEN** the user has 49 commits in the period
- **THEN** there is no card and no empty section
