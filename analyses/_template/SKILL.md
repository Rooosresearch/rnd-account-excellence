---
name: replace-with-analysis-id
description: >-
  REPLACE: One or two sentences saying what this analysis does, which account
  types it applies to, and when to use it. Example: "Reviews floor prices across
  SSPs for web and app publishers to find floors that suppress fill or leave
  revenue unclaimed. Use when fill rate is falling or eCPMs are flat despite
  rising demand." Maximum 1,024 characters.
---

# REPLACE: Analysis display name

<!--
HOW TO USE THIS TEMPLATE
- Copy the whole _template folder, rename it to the analysis ID, and replace
  every "REPLACE" marker. Delete these HTML comments when done.
- The ID (folder name and `name` above) must be lowercase letters, numbers and
  hyphens only, at most 64 characters, and must not contain "claude" or
  "anthropic". It can never change once the analysis is published.
- Keep this file focused on what Claude must do. Put long material (benchmark
  tables, glossaries, background) in reference/ and point to it from here.
- Write rules, not descriptions: exact columns, formulas, thresholds and
  decision rules. If something depends on judgment, say how to judge it.
-->

## Purpose

REPLACE: The business question this analysis answers and why it matters, in one
short paragraph.

## When to use

- REPLACE: Problems, symptoms or requests that should lead to this analysis.

## When not to use

- REPLACE: Situations where this analysis does not apply or another one fits better.

## Inputs

The platform provides the files and answers listed in `manifest.yaml`. Each
file is referred to below by its input ID.

| Input ID | What it is | Required |
|---|---|---|
| REPLACE_input_id | REPLACE: short description | Yes |

Context answers provided with the request (see `context_questions` in
`manifest.yaml`): REPLACE: list them, e.g. reporting currency, analysis period.

## Before you start: data checks

Always run the standard checks in `reference/report_standards.md` first. Then
run these analysis-specific checks:

| Check | If it fails |
|---|---|
| REPLACE: e.g. date range covers at least 28 days | Stop and report the gap in `data_issues` |
| REPLACE | REPLACE: stop / warn and continue / continue with a stated assumption |

## Method

Follow these steps in order. Do every calculation in Python on the uploaded
data; never estimate a figure.

### Step 1: REPLACE step name
- What to do:
- Data used:
- Produces:

### Step 2: REPLACE step name
- What to do:
- Data used:
- Produces:

## Calculations

| Metric | Formula | Input columns | Unit |
|---|---|---|---|
| REPLACE: e.g. Fill rate | impressions / ad_requests | impressions, ad_requests | % |

Scripts in `scripts/` may be used for these calculations. They must use only
the preinstalled libraries listed in `scripts/README.md`.

## Interpretation rules

| Result | Threshold | Meaning |
|---|---|---|
| REPLACE | REPLACE: exact value | REPLACE |

Benchmarks and their sources: REPLACE, or point to a file in `reference/`.

## Recommendations

Decision rules that turn findings into recommendations:

- REPLACE: If [condition] and [condition], recommend [action], because [reason].

Prioritise recommendations by: REPLACE: e.g. estimated revenue at stake, then effort.

## Outputs

Produce these files:

1. **`report.docx`**: the analysis report, following
   `templates/report_outline.md` and the formatting rules in
   `reference/report_standards.md`.
2. **`findings.json`**: a structured summary following
   `reference/findings_schema.json`, used by the platform to display results.
3. **`workbook.xlsx`** (only if `manifest.yaml` lists a workbook output): the
   detailed tables behind the report. REPLACE: list the sheets, or delete this
   item if the analysis has no Excel output.

## Quality checks before finishing

- Every figure in the report matches a value computed in code.
- Totals and percentages reconcile with the input data.
- Every recommendation is supported by a finding with evidence.
- REPLACE: analysis-specific checks.

## Limitations

- REPLACE: Known limitations of the method and the data.
