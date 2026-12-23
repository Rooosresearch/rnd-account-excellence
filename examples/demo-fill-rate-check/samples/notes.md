# Sample review notes: Demo fill rate check by SSP

## What the sample data represents
Synthetic data: 4 SSPs over 28 days (1-28 Nov 2026). SSP C's fill rate was
deliberately reduced by 30% from 15 Nov.

## Figures a correct run must produce
| Metric | Expected value | Tolerance |
|---|---|---|
| Overall fill rate | 54.7% | ±0.1 points |
| Total revenue | 109,098.39 | ±1 |
| SSP C fill rate, first half | 58.2% | ±0.1 points |
| SSP C fill rate, second half | 40.5% | ±0.1 points |
| SSP C fill rate change | -17.7 points | ±0.1 points |
| SSP C estimated lost revenue | 3,928 | ±2% |
| SSPs flagged | 1 (SSP C, severity high) | exact |

## Findings a correct run must include
- SSP C's fill rate fell about 17.7 points in the second half of the period.

## Things a correct run must not do
- Flag SSP A, B or D (their changes are within ±0.2 points).
