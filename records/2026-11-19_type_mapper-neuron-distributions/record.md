# 2026-11-19 — per-cell coverage and clock-targeted synapses

## Question

For the 20 >300-synapse bilateral upstream types, how are clock
coverage and the number of synapses onto clock neurons distributed
over their single strict bilateral cells?

## Run

- Script: `analysis/311_neuron_distributions.py`
- Inputs: `12_bilateral_cell_population.csv` for per-cell
  `clock_targets`, and `17_output_share_by_cell_bilateral.csv`
  for per-cell `to_clock_synapses`.
- Outputs: `neuron_distributions/` tables, two figures, README
  and manifest.

## Main results

- Population: 188 FAFB+MCNS strict bilateral cells
  (92 FAFB + 96 MCNS),
  20 types, 4-35 cells per type.
- Coverage: median 16 clock targets
  (IQR 9-26),
  range 2-78.
  Highest type median: SLP270 (68);
  lowest: aMe4 (7).
- Clock-targeted synapses: median 160 (IQR 82-257), range 13-846.
  Highest type median: SLP270 (632);
  lowest: MeVP15 (70).

Coverage and clock-targeted synapse count rank the types
differently; each figure is sorted by its own type median. The
per-cell table carries both orders. The largest single-cell count
is 846 (MCNS aMe8); the largest total outgoing cell is a different
cell (MCNS DNpe053, 19,409 outgoing but 602 clock-targeted).

## Scope

- One point = one strict bilateral cell, FAFB+MCNS only, matching
  the example output-share page. BANC has no per-cell synapse
  field in `17`, so it is not plotted.
- Coverage is `12.clock_targets` (distinct clock neurons with >=3
  synapses).
- Synapses are `17.to_clock_synapses`: all synapses onto clock
  neurons, including sub-3 contacts. This is not total outgoing
  and not the strict >=3 clock-target sum `12.synapses_total`.

## Gates

- 188 cells, 92 FAFB + 96 MCNS, 20 types; per-type counts equal
  `13_bilateral_cells_per_type`.
- `clock_targets` equals L+R for every cell; no duplicate
  dataset/bodyId; to-clock never exceeds total outgoing.
- Coverage is 2-78 and clock-targeted synapses 13-846; both
  figures stay inside their pinned axes (0-80 and 0-900).
- Both figure SVGs contain their 20 type labels; both PNG/SVG
  pairs pass the size gate.
