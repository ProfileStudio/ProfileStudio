# Design

## Context

`lang_segments` gives every language its share of all the bytes that are not ignored; the card then
keeps the six largest. The bars show six independent measures, so nothing suggests that they add up
to 100%. A ring does.

## Decisions

- **The rest is a slice.** `donut` adds the languages after the sixth into "Other" / "Otros", in the
  muted color of the theme. Rescaling the six to 100% was rejected: it would show other figures than
  `bars`. A gap in the ring was rejected: it reads as a drawing error. `compact` has no whole, so it
  lists the same six as `bars`.
- **`bars` does not change.** Its output is byte for byte the same, including "0%" for tiny shares
  and long names that run into the bar. The new layouts cut long names and write `<1%` and `>99%`.
- **Small slices stay visible.** A slice has a minimum size (5 degrees, one block, or 16 degrees in
  the pixel ring); the larger ones give up that room in proportion. The text always says the real share.
- **Pixel separators.** In the pixel ring, the pixels within half a pixel of a boundary are left
  blank, from the inner edge to the outer one. A single blank pixel was rejected: it does not cross
  the ring and two slices read as one.
- **Not by color alone.** Every language has its name and share as text, the legend follows the ring
  clockwise, and slices are separated by a gap. `crt` has one color, so slices also differ in
  brightness. `handheld` has three greens that show on its background, two of them alike for the
  language colors to tell slices apart: the donut takes turns with the darkest and a light one, and
  uses the third when the last slice would meet the first. `theme_overrides.languages` wins.
- **Color-blind palette.** `heatmap_palette` only covers the activity map. These layouts use the
  language colors and `theme_overrides.languages`, like `bars`.
- **Character of each theme.** Blocks in `terminal`, `git` and `classic` (on a sunken panel), square
  pixels in `handheld` and `crt`, solid rings elsewhere, thinner in editor-like themes.
- **Same width.** Every layout is a full-width card; `compact` is shorter.
