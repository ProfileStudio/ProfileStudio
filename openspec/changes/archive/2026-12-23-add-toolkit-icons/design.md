# Design

## Where it lives

`profilestudio/icons.py` holds names, download, cache and drawing of a logo, so other cards can use it
(social links, #4). `drawing.py` only learns that a chip may carry one. The toolkit card asks for
its icons while it draws; `fetch_data()` is not involved.

## Source and version

`ICON_VERSION = "16.41.0"`, read from the npm package through jsDelivr
(`cdn.jsdelivr.net/npm/simple-icons@<version>/`):

- `data/simple-icons.json`: every slug and brand color. About 450 KB, read only when some icon is not
  cached, never stored.
- `icons/<slug>.svg`: one per icon the profile uses.

A new version is a change of that constant, shipped with `generate.py`.

## Names

A name is turned into a slug with simple-icons' own title rules, after a table of aliases for common
spellings (`Node.js`, `Postgres`, `K8s`...). The table also says "no logo" for names whose slug would
be another brand (`Shell` is the oil company, `C#` would become `C`, `Make` is not GNU Make). Logos
removed by their brands (VS Code, C#, AWS, Azure, Playwright...) are simply not in the release.

## Cache

`data/icons/<slug>.json`, one file per name asked for, committed with the profile:

```json
{"version": "16.41.0", "hex": "3776AB", "d": "M11.9..."}
{"version": "16.41.0", "absent": true}
```

- A file of the current version is final: no network.
- Any other version, or a file that fails validation, is downloaded again. After a version bump each
  icon is refreshed the first time it is used; an old drawing is not used meanwhile.
- `absent` is written only when the slug is not in the release's index. A network error, or a file
  that does not validate, warns, leaves the text pill and writes nothing. After the first network
  error the run stops asking.
- Files of icons no longer listed stay; they are small and can be deleted by hand.

## Untrusted input

- Downloads use their own request, with only a `User-Agent`: `request()` adds the GitHub token and is
  not used.
- The SVG is never inserted. Only the `d` of its single `<path>` is taken, checked against the
  characters of path data and a length limit; the color must be six hex digits. Cache files pass the
  same checks.
- A slug is `[a-z0-9_]{1,64}` and not a reserved Windows device name, so it cannot leave the folder.
- Downloads have a size limit and a timeout.

## Drawing and color

- 12 px logo, 5 px gap, label after it (left aligned). A pill without a logo is drawn as before.
- Since an error of the estimate is not split between both sides, these pills have their own: a small
  table of character widths (the wider of Segoe UI and Arial), and one advance per kind of monospace
  font. Measured in Chromium on Windows, 9 px on the left leave about 5 to 13 px on the right. The
  other cards keep `text_width`.
- `true`: the class of the label, so the logo always has the label's color.
- `"brand"`: a CSS rule per logo and per light or dark palette, only where the brand color reaches
  3:1 against the pill background (WCAG contrast for graphics). Otherwise the logo keeps the label
  color in that palette: black logos turn light on dark pages, yellow ones turn dark on light pages.
  The brand color is never altered into another shade.
- `handheld` and `crt` are one-color screens: `"brand"` draws them like `true`.
