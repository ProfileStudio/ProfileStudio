# Design

## Context

Every header is a window of the theme: title bar, sometimes a gutter (line numbers, tool strip, commit
graph), then kicker line, name, role, bio and pills. On the right there may be a cutout portrait
(still or animated), a JPEG that fades into the window, a `fetch` panel, or nothing. A banner glued on
top would hide that window, which is what the usual widgets do. Here the banner is the *background of
the window's content*.

## Goals / Non-Goals

**Goals:** shapes that look drawn by each theme; text that can be read on the whole gradient; typing
that works with any font and stops under reduced motion; nothing changes for existing profiles.

**Non-Goals:** user SVGs as banners (an image already works as `portrait`); animated shapes; fonts.

## Options

| Key | Values | Default |
|---|---|---|
| `header_style` | `default`, `wave`, `slice`, `rounded` | `default`: today's header, byte for byte |
| `typing` | up to 5 lines of up to 40 characters | `[]` |
| `footer` | `true`, or the text to show | `false` |

## Where the band goes

The band starts under the title bar and holds the kicker, the name, the role and the typed line. Bio
and pills stay on the plain window. `shell()` draws it right above the window background, so title
bar, line numbers, tool strip and commit graph stay on top; in themes with a gutter the band starts
after it, and the second lane of the `git` graph starts below the band.

| Right side | With a band |
|---|---|
| nothing | the band spans the window |
| cutout, still or animated | drawn over the band: the person stands in front of it |
| JPEG | drawn over the band, with its usual fade |
| `fetch` | the band ends at the divider; the panel keeps the plain window, where its colors are readable |

## Shapes per theme family

The three shapes are one function each: the height of the lower edge at every x. What changes per
family is how that edge is drawn.

| Family | Themes | Edge | Why |
|---|---|---|---|
| Smooth | `editor`, `ide`, `notebook`, `browser`, `win11`, `macos` | curves, two translucent layers of the accent behind | modern interfaces |
| Cells | `terminal`, `vim`, `sql`, `git` | columns, like the block characters of a console | the same language as their segmented progress bars |
| Classic | `classic` | 2 px stairs without antialiasing and a light bevel; the gradient is the one of its title bar, navy to blue | setup wizards of the time had that blue gradient |
| Handheld | `handheld` | 8 px pixels; no gradient, which the console could not draw: three of its four greens, one step each | four-color screen |
| Phosphor | `crt` | curve in reverse video: dark text on lit phosphor that dims to the right | how a terminal highlighted a line |

Names and roles take a smaller font when they would run past the end of the band, where light text on
a light window disappears.

`rounded` is an inset panel with the corner radius of the family. `classic` had no round corners, so
it gets a sunken panel; `handheld` cuts its corners by pixels.

## Colors

`banner_palette()` computes, for each palette the run draws, two gradient stops and the text color
(ink). It reads the final CSS, so `accent`, `theme_overrides` and `color_scheme` are already in it.

- The ink is the lighter of the window background and the text color, and the band is the accent,
  darkened in HSL (it keeps its hue) until the ink reaches **4.6:1**. The second stop goes further
  the same way, so contrast can only grow along the gradient.
- On a light window, an accent too bright for the light ink (under 3.5:1: yellow, orange) takes the
  dark ink instead and keeps its color; the band goes lighter.
- The accent as written is in the layers behind the band, and is the first stop itself when it
  already reaches the contrast.
- `crt` and `handheld` do the same with their own colors; `classic` ignores `accent`, as always.

The colors go in the theme's `<style>` as `.bn1`, `.bn2` and `.bnr`, before `theme_overrides.css`, so
that one can still change them. The quality report then measures the ink at 21 points of the gradient,
on the final CSS, and warns below 4.5:1. By default it never does: a test checks every theme and a
range of accents.

## Typing

The line goes **under the role and above the bio**: role and bio are facts and stay still. With a band
it is inside it. Prompt-like themes put their prompt before it.

**No clipping.** The first idea, `steps()` over a clipped width, needs the width of the text, and that
depends on fonts we do not know: letters get cut or the cursor floats away. Instead every character is
a `tspan` that goes between `font-size: 0` and its size. A character of size 0 takes no room, so the
browser itself places the cursor after the last visible one, with any font, emoji included. All the
lines live in one `<text>` with one cursor. Characters made of several code points (emoji sequences,
accents) are one step.

**Small CSS.** One `@keyframes` per line: visible during its turn, hidden the rest. Each character uses
it twice, on two nested `tspan`: delayed for the outer one (typing) and ahead for the inner one
(erasing). A character shows when both do. The delays depend only on its position, so all lines share
them. The size grows with the longest line, not with lines x characters x keyframes.

Timing: 70 ms per character typed, 35 ms erased, at least 1.8 s to read, 0.4 s between lines. One
line alone is typed once and stays.

**Reduced motion or no animation:** the still state is the plain CSS, first line complete with a still
cursor and the others at size 0; the animation is added on top and `prefers-reduced-motion: reduce`
removes it. No SMIL.

**One cursor.** `terminal`, `vim` and `crt` already draw one by the name or the role; with `typing`
it moves to the typed line.

**Limits.** 5 lines and 40 characters. The font shrinks to fit the column, down to 11 px; if a wide
portrait leaves less room, the run stops saying how many characters fit.

**Alt text.** The README's `alt` adds the lines after the bio while it stays under 450 characters.

## Footer

`assets/footer.svg`: a strip in the theme's window, without title bar, with the band upside down (the
shape on its upper edge). With `header_style: default` the band is straight. It shows the name, or the
text of `footer`, and `github.com/<login>`; that is also its `alt`, so it is never empty nor marked as
decorative.

It goes **after `extra_sections` and before the credits and the badge**: it closes the content, and
the small print stays last. When it is turned off, the image is deleted only if it carries our
`<metadata>` mark.

## Risks / Trade-offs

- Each typed character is two CSS animations. Measured in Chromium
  on one computer, as an `<img>`: 5% of one core with two normal lines, 17% with 240 characters,
  above the 200 that the limits allow. An animated portrait takes 1%.
- A band makes the header 24 to 60 px taller, and the typed line 26 more.
- Known layout bugs (a very long name over the `fetch` panel) are the same with a band.
