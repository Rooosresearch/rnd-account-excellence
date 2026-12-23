# Analyses

Each folder here is one analysis that the platform can run. Every analysis
follows the same format so new ones can be added without changing the platform.

## Folder layout

```
analyses/
├── _shared/                 rules and formats common to every analysis
│   ├── report_standards.md    working rules, data checks, formatting, style
│   └── findings_schema.json   structure of the findings.json output
├── _template/               copy this to start a new analysis
└── <analysis-id>/           one folder per analysis
    ├── SKILL.md               the methodology Claude follows
    ├── manifest.yaml          settings the platform reads
    ├── reference/             benchmarks, thresholds, glossaries
    ├── scripts/               optional calculation scripts
    ├── templates/             report outline
    └── samples/               test data and expected results
```

## Adding a new analysis

1. Copy `_template/` and rename the copy to the analysis ID.
2. Fill in `SKILL.md`, `manifest.yaml` and `templates/report_outline.md`,
   replacing every `REPLACE` marker.
3. Add test data and the expected result in `samples/`.
4. Run the format check (below) and fix every error.
5. Set `status: in-review` in `manifest.yaml` and ask an R&D reviewer to check it.

## Checking an analysis

```
pip install pyyaml
python tools/validate_analysis.py analyses/<analysis-id>
python tools/validate_analysis.py --all
```

Errors (missing files or sections, invalid names, unfilled `REPLACE` markers,
unsupported input formats, size over 30 MB) must be fixed. Warnings (items
marked `TO CONFIRM`, missing samples or audit signals) are for review.

## Rules

- **Analysis ID:** lowercase letters, numbers and hyphens only, at most 64
  characters, no "claude" or "anthropic". It is the folder name, the `name` in
  SKILL.md and the `id` in manifest.yaml, and it can never change once published.
- **Inputs:** analyses work only on uploaded files (CSV or Excel). They cannot
  reach the internet, dashboards or Google Sheets.
- **Size:** each analysis folder must stay under 30 MB.
- **Client data:** no real client names or data anywhere in these folders.
  Samples must be synthetic or fully anonymised.
- **Outputs:** every analysis produces `report.docx` and `findings.json`, plus
  `workbook.xlsx` where the analysis needs detailed tables in Excel.
- **Unconfirmed details:** write `TO CONFIRM:` before anything that needs the
  analysis owner's confirmation, so it is easy to find before review.

## Standard input IDs (proposed, to confirm with R&D)

The account audit asks for each file once and reuses it across analyses, so
analyses that need the same report must use the same input ID. Use these where
they fit, and agree any new one with R&D before adding it:

| Input ID | Report |
|---|---|
| `ssp_report` | SSP performance export (date, SSP, requests, impressions, revenue) |
| `ad_server_report` | Ad server delivery export |
| `demand_partner_report` | Demand/bidder performance export |
| `pricing_rules` | Floor and pricing rules (including UPR) |

## Agreed format decisions

- Output: a Word report for every analysis, plus an Excel workbook where needed.
- Inputs: CSV and Excel files only.
- Account types: analyses are grouped by platform category: `web_publisher`, `ssp`, `ctv`. Each analysis lists every category it fits in `applies_to`.
- Areas: any (e.g. yield, programmatic, UPR); each analysis states its own area.
- Sample data: synthetic or fully anonymised only.
