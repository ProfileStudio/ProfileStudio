# Design

## Shape

`links` in `profile.json` is a list of `{"type", "url", "label"?}`; the default is `[]`. All of it lives
in `profilestudio/cards/links.py`, a card placed after the header with no heading. Without links it
draws nothing and adds no line, so the output of an existing profile does not change.

## One image per link

GitHub shows an SVG as `<img>`, so each link is its own `assets/social-<type>.svg` (`-2`, `-3` for
repeats) inside its own `<a>`. The image is a small button in the window colors of the theme (the
`frame` class, opaque on any page, which `crt` needs): an icon in the accent color and a visible
name. The name is there because generic icons are ambiguous (a briefcase does not say "LinkedIn")
and `title` does not show on touch screens. Long labels are cut with an ellipsis; `alt` and `title`
keep the full label and the destination.

In the README the row is one `<p align="center">` with one `<a><img></a>` per line. There is no space
inside an `<a>`, so GitHub has nothing to underline; the space between lines and the transparent
margin of each image separate the buttons, also when the row wraps on a phone.

## Types and icons

- Drawn here, no network: `website`, `blog`, `email`, `rss`, `portfolio`, `link`, and `linkedin`, whose
  logo simple-icons removed: it gets the briefcase, never an imitation of the mark.
- From simple-icons through `icons.py` (cache, no token, validation): `github`, `gitlab`, `codeberg`,
  `x`, `bluesky`, `mastodon`, `threads`, `facebook`, `instagram`, `tiktok`, `youtube`, `twitch`,
  `discord`, `telegram`, `whatsapp`, `reddit`, `stackoverflow`, `devto`, `medium`, `hashnode`,
  `substack`, `kaggle`, `orcid`, `npm`, `nuget`, `kofi`, `patreon`, `buymeacoffee`.
  A logo that cannot be had falls back to the `link` icon.

An unknown type stops the run; `link` with a `label` covers anything else.

## Safety

Every entry is checked before the token is read or anything is requested. A URL must be `https://`
with a host, or `mailto:` with an address; the scheme is compared without case, and any space or
control character anywhere in the URL is rejected (browsers drop some of them before reading the
scheme). `href`, `alt` and `title` are HTML-escaped. Labels cannot hold control characters or line
breaks.

## Left-over files

Each button carries `<metadata>profilestudio:link</metadata>`. After writing, the generator deletes
the `assets/social-*.svg` files that have that mark and were not written in this run; any other file
stays.
