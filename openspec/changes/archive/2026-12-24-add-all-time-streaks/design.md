# Design

## Context

The activity card counted both streaks over the 52 weeks of the heatmap and took "today" from the UTC
clock. Both live in `cards/activity.py` and `main.py`.

## What GitHub returns

The documentation does not say which time zone the contribution calendar uses. The "Contributions on
your profile" page says contributions are timestamped in UTC; the "Profile contributions reference"
says commits keep the time zone of their timestamp and pull requests and issues use the browser's.
Read-only queries on one account (December 2026) showed:

- A day is a plain date. Asking with `from`/`to` in `-03:00`, `+14:00` or `Z` gave the same count for
  every date: the offset only moves the edges of the window.
- Without `from`/`to`, the window started at `03:00Z` for an account in UTC-3: GitHub chooses it,
  not the caller, so the last day may not be "today" in the configured zone.
- With `from`/`to`, the calendar holds the UTC dates of those two instants, and dates that have not
  arrived yet are included with zero contributions.

## Decisions

### Days are matched by date

The configured zone only decides which date is today. Dates of the calendar are never shifted.

- Today is not in the calendar yet (zone ahead of UTC): it counts as a day without contributions,
  which does not break the streak.
- The calendar holds days after today (zone behind UTC): they are left out of both streaks. Without
  this, an empty tomorrow would end the current streak.

### Joining the years

Both streaks are computed from one `{date: contributions}` map: the calendar of each year in
`contributionYears` plus the 52 week calendar. A date present twice keeps its largest count. The
rule walks day by day from the first active date to today, so a streak across 31 December is one
streak, and a year without contributions (absent from `contributionYears`) is a run of empty days
that ends it. The same map gives the current streak, which may be longer than the heatmap.

The per year queries end on the later of today and the last day of the 52 week calendar. With a zone
behind UTC on 1 January, "today" is still in the previous year while the calendar already has the new
one.

### Cost

One request per five years with contributions, for every profile (the activity card is always
drawn). `contributions_all_time` uses the same answers, so it now adds none. `contributionYears` is
a field of the profile query and costs nothing by itself.

### Time zone

`timezone` takes an IANA name or a fixed offset from `-14:00` to `+14:00`; the default is `UTC`.
It lives in `clock.py`, which #10 can reuse for hours and weekdays (`ctx.zone`). The clock is read in
one place, `utc_now()` in `main.py`.

- Offsets and `UTC` need no time zone database. An offset does not follow daylight saving time.
- IANA names use `zoneinfo`. Windows has no database without the `tzdata` package, and the generator
  cannot require it: the run stops and offers both ways out. An unknown name has its own message.
- The name must appear exactly in `zoneinfo.available_timezones()`, so that a case-insensitive file
  system does not accept locally what the Linux runner rejects. `localtime` is rejected: it would be
  the zone of the machine.

A value of `timezone` or `streak_skip_days` that cannot be used is listed with every other mistake of
`profile.json` (`Card.check`, `GENERAL_CHECK`), before the token is asked for.

### Excluded weekdays

`streak_skip_days` takes lowercase English weekday names, at most six. An excluded day without
contributions neither breaks a streak nor adds to it. An excluded day with contributions adds one:
the work happened, and leaving it out would punish it. Weekdays are those of the calendar dates.

### Card

Only the streak numbers and the label of the longest one change ("longest streak ever"). The
heatmap, active weeks and maximum stay on the last 52 weeks.
