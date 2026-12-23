# Report standards (all analyses)

These rules apply to every analysis. They are copied into each analysis's
`reference/` folder when it is published. Edit them here only.

## Working rules

1. Calculate every figure in Python from the uploaded files. Never estimate,
   round in your head or carry a number from memory.
2. Use only the methodology in SKILL.md. Do not add thresholds, benchmarks or
   steps that are not written there. If the method does not cover a situation,
   say so in the report rather than improvising.
3. Base every finding on evidence from the data, and show the figure it rests on.
4. State every assumption explicitly in the "Scope and data" section.
5. If the data cannot support a reliable conclusion, say so plainly instead of
   producing one.
6. Do not name clients, publishers or partners unless the name appears in the
   uploaded data or the request.

## Standard data checks (run before every analysis)

| Check | Action if it fails |
|---|---|
| Every required input file is present | Stop; list what is missing |
| Every required column is present (names compared case-insensitively, ignoring spaces and underscores) | Stop; list missing columns |
| Dates parse correctly and cover the required range | Stop if the range is too short; otherwise note gaps |
| Numeric columns contain numbers (after removing currency symbols and thousands separators) | Stop if a required column cannot be read; note rows dropped |
| Duplicate rows | Remove exact duplicates; report how many |
| Negative values where impossible (impressions, revenue) | Exclude those rows; report how many |
| Currency matches the stated reporting currency | Note any mismatch; do not convert without a stated rate |

Record every issue found in the report's "Scope and data" section and in
`findings.json` under `data_issues`.

## Formatting

- Currency: the reporting currency symbol, two decimals for eCPM and CPM
  values, whole numbers for revenue totals above 1,000.
- Percentages: one decimal place.
- Large counts: thousands separators; use K/M only in charts.
- Dates: "1 Dec 2026" format.
- Tables: a header row, units in column headers, totals where meaningful.
- Charts: a title, labelled axes with units, no more than six series.

## Writing style

- Plain, direct business English for account teams, not data scientists.
- Lead with the conclusion, then the evidence.
- Short paragraphs; no filler.
- Recommendations are specific actions, not general advice.
