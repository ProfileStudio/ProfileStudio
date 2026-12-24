# Design

## One source: the card metadata

`profilestudio/schema.py` builds the schema from `GENERAL_OPTIONS` and each `Card.options`; a key
without a `default` is required. The generator validates against that dict, and
`tools/build_schema.py` writes the same dict to `schema/profile.schema.json` (`--check` runs in CI
and in the test suite). The two cannot disagree on keys, types or allowed values. A new card option
needs only its metadata, plus `Card.check` if it has a rule that a schema cannot say.

## JSON Schema draft-07

It is the draft VS Code supports completely. The schema uses a small set of keywords (`type`,
`enum`, `anyOf`, `properties`, `patternProperties`, `additionalProperties`, `required`, `items`,
`minItems`, `maxItems`, `minLength`, `pattern`), which `validate.py` implements with the standard
library. A test fails if the schema ever uses a keyword the validator does not know.

## Public URL

`https://raw.githubusercontent.com/ProfileStudio/ProfileStudio/main/schema/profile.schema.json`

`main` exists as soon as this is merged. The `v2` tag would match the generator the Action runs, but
it is created at release time, so the address would not resolve until then, and a later move to `v3`
would leave old profiles behind. The cost of `main`: an editor may suggest a key that an older
copied `generate.py` does not know; that run names the key and stops.

## Errors

The run collects every problem and stops once, before asking for the token:

1. Checks of each card and of the general options (`(path, message)` pairs) for what a schema cannot
   say: colors, link addresses, image files, and the messages the generator already had.
2. The schema errors, except those at or under a path that a check already reported.

Unknown keys and values suggest the closest valid one (`difflib`).

## Compatibility

Accepted as before: a BOM; keys starting with `_` (now at any depth) and `$schema`; `null` in
`accent`, `host`, `theme_overrides`, `portrait`, `portrait_frames`, `portrait_width` (without a
transparent portrait), `fetch`, `level`, `made_with`, `readme` and a link `label`; `""` in `accent`,
`host`, `portrait`, `portrait_frames`; numbers in `fetch` rows.

Stricter, on purpose:

- An unknown top-level key stops the run (the spec requires it); it used to be ignored.
- Items of `projects`, `toolkit` and `extra_sections` keep accepting extra keys: all their known
  keys are required, so a typo there is already reported, as a missing key with a hint.
- Values that only worked by accident are rejected, such as `"level": "false"` (which turned the
  level on) or a project `kind` other than `prod` and `proto`.

`"readme": false` without a `README.md` builds `preview.html` from the text that would have been
written.
