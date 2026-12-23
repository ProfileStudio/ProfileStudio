# social-links Specification

## Purpose
Lets visitors reach the profile owner through clearly labeled, theme-consistent links that work inside GitHub's README rendering.

## Requirements

### Requirement: Linked icons
Each entry in `links` SHALL render as its own image wrapped in a link to its URL, with alternative text naming the destination.

#### Scenario: Website link
- **WHEN** `links` contains a website URL
- **THEN** the README shows a website icon that opens that URL and has alt text

### Requirement: Safe destinations
Only `https:` and `mailto:` URLs MUST be accepted.

#### Scenario: Unsafe URL
- **WHEN** a link uses `javascript:`
- **THEN** the run stops with an error naming the entry

### Requirement: Unchanged without links
Without `links` the generator SHALL write the same files as before this capability existed.

#### Scenario: No links
- **WHEN** `profile.json` has no `links`
- **THEN** the README and the cards are unchanged

### Requirement: No left-over images
A run SHALL delete the link images it generated earlier for links that are gone, and no other file.

#### Scenario: Removed link
- **WHEN** a link is removed from `links`
- **THEN** its `assets/social-*.svg` is deleted and files the generator did not make stay
