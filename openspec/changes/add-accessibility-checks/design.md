# Design

## Report

`profilestudio/quality.py`, run at the end of every generation, also with `readme: false`. Pure
functions take the data and return warnings; one helper reads the files. Warnings never stop the run or
change the exit code, and a failure inside the report is printed as one line instead of raising.

It checks the README that visitors see: `README.md` when there is one (also a hand-written one with
`readme: false`), else the text the generator would write. That is the same text `preview.html` shows.
It looks at `<img>`, `<source srcset>` and Markdown images, so it covers `extra_sections` and any
future card without naming it. Remote images are not downloaded; they are counted in the report line.

## Limits

| Limit | Value | Why |
|---|---|---|
| Alt text | 500 characters | Screen readers read an `alt` in one go. The longest one a generated card writes in the test profiles is 365 (a full toolkit), so normal profiles stay below it. |
| One image | 1 MiB | A normal card is 2 to 100 KB (an animated header). 1 MiB takes about 2 s on a slow mobile link. |
| All images | 3 MiB | A normal profile is under 300 KB. |

These are this project's budgets, not GitHub's. GitHub documents no per-image or alt text limit for a
README; what it documents is that [a README is cut after 500 KiB](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
(its text, not its images) and [limits on repository files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
(warning at 50 MiB, block at 100 MiB), far above these. Sizes are the bytes on disk.

## Empty alt text

A missing `alt` warns. `alt=""` is the HTML way to mark a decorative image, so it is accepted, except
when the image is all a link holds (the link would have no name) or it is a card the run generated
(cards always carry information).

## Motion

A warning for:

- CSS `animation` with no `prefers-reduced-motion` rule that stops it (`animation: none` or
  `animation-play-state: paused` for the same selector or `*`), unless the animation itself sits in a
  `no-preference` block;
- any SMIL element (`<animate>`, `<animateTransform>`, `<animateMotion>`, `<animateColor>`, `<set>`):
  a media query does not stop it;
- animated GIF, APNG and WebP, as files or inlined in an SVG: CSS cannot pause them.

The only case in our cards was the SMIL cursor of the `crt` header. It is now a CSS animation on
`fill-opacity` with the same timing (checked at several instants in Chromium), stopped under reduced
motion. The sprite sheet of an animated header already was.

## Heatmap palette

`heatmap_palette: "theme"` (default) keeps every theme as it is. `"colorblind"` draws the four levels
with one blue ramp whose steps differ in **lightness**, so it does not depend on telling hues apart:

| Levels 1 to 4 | Colors |
|---|---|
| Light backgrounds (also `classic` and `handheld`) | `#2b8fe7` `#016cc1` `#004a97` `#002472` |
| Dark backgrounds (also `crt`) | `#225fa6` `#3b85cb` `#4db1f0` `#8ee4ff` |

Precedence, last wins: theme, `accent`, `heatmap_palette`, `theme_overrides`. So `colorblind` makes the
map ignore `accent`; `theme_overrides.*.heatmap_empty` still sets the empty cell and
`theme_overrides.css` can still restyle anything. The themes that ignore `accent` (`classic`,
`handheld`) and `crt` take the ramp too: the person asked for it explicitly, and their own greens are
the least readable case below. Only the map and its legend change.

### Measurements

Protanopia, deuteranopia and tritanopia simulated in linear RGB (Machado et al. 2009, severity 1.0).
Smallest distance between neighboring levels (empty, 1, 2, 3, 4) over all 13 themes in light and dark;
color distance is OKLab ΔE × 100, grayscale is the difference of CIE L*. Higher is easier to tell apart.

| | normal | protan | deutan | tritan | grayscale |
|---|---|---|---|---|---|
| Theme colors, worst case (`handheld`) | 2.3 | 2.3 | 2.3 | 2.2 | 2.6 |
| `colorblind`, worst case | 11.0 | 11.3 | 10.4 | 10.7 | 10.4 |

Levels 1 to 4 against the card background, worst case: 2.3 (theme, grayscale, `classic`) and 13.6
(`colorblind`). The empty cell is meant to be faint and is not counted. The glow and scan lines of
`crt` are not modeled.
