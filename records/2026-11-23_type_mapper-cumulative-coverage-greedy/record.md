# 2026-11-23 — greedy cumulative coverage copy

## Question

Write a new copy of the 20-type cumulative coverage ordered by the
largest newly uncovered clock-neuron set, not by each type's own
coverage.

## Run

- Script: `analysis/321_cumulative_coverage_greedy.py`
- Source order: `15_cumulative_coverage_top20.csv` from `298`
- Original figure: `figures/cumulative_coverage_top20_bilateral_cells.svg`
- Output: `coverage_greedy/fig1_cumulative_coverage_greedy.png|svg`
  and `coverage_greedy/tables/01_greedy_coverage_order.csv`.

## Result

- Greedy order: SLP270, SMP509, DNpe053, SMP082, AN05B101, SMP582, aMe4, SMP517, AVLP594, aMe12, aMe8, SMP523, MeVPaMe1, aMe9, SMP373, SMP338, SMP161, PRW041, MeVPMe12, MeVP15.
- Final cumulative coverage: **207/242 FAFB**, **218/245 MCNS**.
- First 13 steps add at least one new neuron; the remaining 7 add 0.
- Type-coverage rank differs from greedy rank (e.g. DNpe053 #6→#3,
  SMP082 #3→#4, aMe4 #14→#7, aMe12 #17→#10).

## Gates

- 20 unique types; greedy ranks 1–20; `new_mean` non-increasing.
- `new_mean` equals (new_FAFB + new_MCNS)/2.
- Final cumulative totals 207/218; type coverage ranks 1–20.
