# achievements-card Specification

## Purpose
Celebrates verifiable milestones from public GitHub data in the profile's own visual style.

## Requirements

### Requirement: Earned achievements
The card SHALL show only achievements whose threshold the user has reached, each with its level, unless the user asks to show locked ones.

#### Scenario: New user
- **WHEN** the user has 3 stars
- **THEN** the stars achievement is not shown

### Requirement: Documented thresholds
Every achievement and level MUST have a threshold documented in the configuration reference.

#### Scenario: Docs
- **WHEN** a user wonders why a level was given
- **THEN** the reference lists the threshold

### Requirement: Optional
The card MUST NOT be generated, and no further field or request asked, unless `achievements` is on.

#### Scenario: Profile without the option
- **WHEN** `profile.json` does not set `achievements`
- **THEN** the profile is the same as before and no more data is asked

### Requirement: Nothing earned
Without any earned achievement there MUST be no card and no heading, also when locked ones are asked for.

#### Scenario: New account
- **WHEN** the account is two weeks old and reaches no threshold
- **THEN** there is no card, no empty section, and the run says why

### Requirement: Public data only
Achievements SHALL be computed from public data, whatever the token can read.

#### Scenario: Private membership
- **WHEN** the user belongs to an organization that does not show them as a member
- **THEN** it is not counted

### Requirement: Missing data
A number GitHub does not give MUST leave out its achievement, without stopping the run and without being shown as zero.

#### Scenario: Token without permission
- **WHEN** the organizations cannot be read
- **THEN** that achievement is not shown, not even as locked, and the others are

### Requirement: Progress and level without color
Each achievement SHALL show its level and the next threshold as text, and its badge SHALL tell levels and locked ones apart by shape.

#### Scenario: Almost there
- **WHEN** the user has 249 stars
- **THEN** the card says level II and next 250, and the bar is not full
