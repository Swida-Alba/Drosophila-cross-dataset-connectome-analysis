# 2026-11-18 — coverage order with intra-type bilateral connections

## Question

Add the intra-type bilateral (contralateral) connections of the
20 >300-synapse bilateral upstream types to their coverage table.

## Run

- Script: `analysis/310_coverage_intra_type_table.py`
- Inputs: the 300 coverage ranking, its full top-20 table, and the
  304 intra-type contralateral tables.
- Output: `coverage_intra_type/01_coverage_with_intra_type.csv`.

## Main results

- FM pattern: 10 both, 1 FAFB-only, 3 MCNS-only, 6 none.
- All three volumes: 8; at least one: 15; BANC-only: 1 (SMP523).
- Zero BANC neurons: 3 types (SMP082, SMP338, aMe12).

## Gates

- 20 unique coverage rows, ranks 1–20, all keys matched.
- 60 intra-type rows (20 types x 3 volumes); no missing volume.
- FM pattern agrees with the FAFB/MCNS contra pair counts.
- FM mean equals the mean of the FAFB and MCNS contra synapses.
- No volume has contra pairs with zero neurons.
