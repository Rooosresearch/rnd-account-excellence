---
name: demo-fill-rate-check
description: >-
  Demo analysis used to test the R&D platform engine. Compares fill rate by SSP
  between the first and second half of the period and flags SSPs whose fill
  rate dropped sharply. Use only for engine testing.
---

# Demo: fill rate check by SSP

## Purpose

Test analysis for the platform engine. It finds SSPs whose fill rate fell
sharply between the first and second half of the period and estimates the
revenue lost as a result.

## When to use

- Testing the engine, the skill upload and the output collection.

## When not to use

- Real account work. This method is deliberately simple.

## Inputs

| Input ID | What it is | Required |
|---|---|---|
| ssp_report | Daily SSP report with date, ssp, ad_requests, impressions, revenue | Yes |

Context answers: reporting currency.

## Before you start: data checks

Run the standard checks in `reference/report_standards.md`. Also:

| Check | If it fails |
|---|---|
| The period covers at least 14 days | Stop and report the gap in `data_issues` |
| Every SSP has data in both halves of the period | Exclude that SSP and note it in `data_issues` |

## Method

### Step 1: Split the period
- What to do: split the dates into two halves of equal length. With an odd
  number of days, the middle day goes to the first half.
- Data used: date.
- Produces: a period label (first, second) for each row.

### Step 2: Fill rate by SSP and half
- What to do: sum ad_requests and impressions by SSP and half; compute fill rate.
- Data used: ssp, ad_requests, impressions.
- Produces: fill rate per SSP for each half, and the change in percentage points.

### Step 3: Flag and estimate impact
- What to do: flag SSPs whose fill rate fell by 5 percentage points or more.
  For each, estimate lost revenue.
- Data used: results of Step 2, revenue.
- Produces: flagged SSPs with estimated lost revenue.

## Calculations

| Metric | Formula | Input columns | Unit |
|---|---|---|---|
| Fill rate | impressions / ad_requests | impressions, ad_requests | % |
| Fill rate change | fill rate (second half) - fill rate (first half) | from Step 2 | percentage points |
| eCPM | revenue / impressions x 1000 (whole period) | revenue, impressions | currency |
| Estimated lost revenue | second-half ad_requests x (first-half fill rate - second-half fill rate) / 1000 x eCPM | from Steps 2-3 | currency |

## Interpretation rules

| Result | Threshold | Meaning |
|---|---|---|
| Fill rate change | -5 points or worse | Significant drop: flag (severity high if -10 points or worse, otherwise medium) |
| Fill rate change | better than -5 points | Stable: no action |

## Recommendations

- If an SSP is flagged, recommend reviewing its floor prices, demand
  configuration and any blocking rules changed around the start of the drop,
  because the drop is specific to that SSP rather than account-wide.
- Prioritise by estimated lost revenue, highest first.

## Outputs

Produce these files:

1. **`report.docx`**: the analysis report, following
   `templates/report_outline.md` and the formatting rules in
   `reference/report_standards.md`.
2. **`findings.json`**: a structured summary following
   `reference/findings_schema.json`, used by the platform to display results.

## Quality checks before finishing

- Every figure in the report matches a value computed in code.
- Fill rates per SSP reconcile with the summed impressions and ad requests.
- Every recommendation cites a flagged SSP.

## Limitations

- Assumes ad requests are counted the same way across SSPs.
- The lost-revenue estimate assumes the whole-period eCPM would have held.
