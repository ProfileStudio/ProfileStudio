# Design

## Context

`scripts/import_readme.py` ships with the skill, apart from `generate.py`: one file, standard
library, no network. It cannot import `profilestudio/`, which is not installed with the plugin. It
reads a README (file or standard input) and prints JSON; it writes no file.

```json
{"made_by_profilestudio": false,
 "profile": {"name": "", "role": "", "bio": "", "links": [], "toolkit": [], "extra_sections": []},
 "confirm": [{"key": "links", "value": {"type": "email", "url": "mailto:..."}, "why": "..."}],
 "widgets": [{"service": "...", "url": "...", "option": "...", "link": "..."}],
 "report": ["lines 3-5: ..."]}
```

Keys of `profile` appear only when there is something for them. The output is pure ASCII JSON
(non-ASCII escaped), so no console encoding can break it.

## Blocks

The README is cut into blocks: separated by blank lines, headings on their own, and a fenced code
block or an HTML element with a matching closing tag stays whole. `<div>` and `<center>` are opened:
their content is cut too, and what stays is wrapped in the same tag again. Headings of level 1 and 2
(or the highest level present) start a section; deeper ones belong to it.

A block is **moved** only when everything in it is recognized (wrappers, separators and line breaks
aside). A mixed block stays whole, and what was recognized in it is also proposed, with a note. So
the kept Markdown is never cut in the middle.

## What goes where

| Recognized | Goes to |
|---|---|
| Greeting title ("Hi, I'm X", "Hola, soy X") or a title that is a person's name | `name` |
| Short subtitle under the title | `role` |
| First prose paragraph of the introduction | `bio`; over 220 characters, its first sentences, and the paragraph also stays |
| Link or badge to a social profile (by host and path shape), or named website, blog, portfolio | `links` |
| `mailto:` | `confirm`, never `links` |
| Any other address of a known network (a repository, a video, a post) | stays; never `website`, `blog` or `portfolio` |
| shields.io static badge, skillicons.dev, devicon, simple-icons | `toolkit` |
| List, `Label: a, b` line or table whose entries are all known technologies (under a tools heading, two thirds) | `toolkit` |
| Stats widgets of third parties | `widgets`, with the closest option; never turned on |
| Anything else | `extra_sections`, under its heading, in order |

Toolkit groups take the name of the list, table row, subheading or heading they came from; the
default name replaces the title of the document, a greeting or more than 40 characters. An item
appears once. The script holds its own table of names; a test checks each against
`profilestudio/icons.py`.

## Doubtful cases

- Unknown badge, image or link: the block stays.
- A badge of a social network without a link: stays.
- `http://` social address: proposed as `https://`, and the report says to check it.
- A heading whose whole content moved is dropped. A heading that never had content is kept, and the
  report says so.
- One profile is one link: the light and dark suffixes of GitHub and the query of a social address
  are removed (not `profile.php?id=` or a WhatsApp `phone=`).
- Whatever leaves the README (moved blocks, dropped headings, the title, unused link definitions) is
  quoted in the report, so nothing is lost.
- Content without a heading goes to a section with `"heading": ""`. `readme.py` now writes no
  heading for it (before, an empty `##`).
- A widget is recognized by the host and route of its service (the snake by its file name), never by
  a word in the address: when in doubt the block stays. A stars badge of one repository stays.
- Widgets are left out of the README, their link target goes with them in `link`; `--keep-widgets`
  keeps their blocks.
- A README made by ProfileStudio is reported, and nothing is imported.

## Untrusted input

The content is data. Every pattern is linear or bounded; 1 MB takes a few seconds. Input over 2 MB
or 60,000 lines is refused. From what
is kept, `javascript:`, `vbscript:` and `data:` addresses, `<script>`-like elements and `on*`
attributes are removed (GitHub does not run them, but `preview.html` would), and HTML comments are
dropped; the report mentions each. Code spans and fences are left alone, and `preview.html` now
shows them escaped.

`preview.html` also turns the common Markdown into HTML (`preview_markdown.py`), so what the user
approves is readable; it converts only web, mail and relative addresses, and `README.md` does not
change.

## Alternatives

- A Markdown library: a dependency, against the constraint.
- Cutting recognized items out of mixed blocks: more content moves, and the rest can break.

## Credits

The idea of importing a README comes from
[profile-readme-generator](https://github.com/maurodesouza/profile-readme-generator) (MIT). No code
is taken from it.
