# Descending DN → clock paths at 1 % (2026-11-03)

**Question.** Do the seven descending DN families reach the 32 clock types, so
that DN can be reciprocal in the module I/O analysis (DN → clock as well as
clock → DN)?

**Rule.** New DROCAT typed-lane production, not a reversal of the clock→DN
output paths: sources = the seven descending module groups; targets = the 32
clock types. Same module-lane gates: ≥3 synapses, type-simple, exact realized
`min_ratio_adj > 1 %`, top-1000 per pair, clock relays allowed, and a common
max-Lt scope. F/M shared paths are exact path matches; BANC path support is
diagnostic.

**Production.** 224 pairs per volume (7 × 32), all reached:
FAFB **96,211** paths, MCNS **106,657**, BANC **11,777**. Discovery had
`no_path = 0` in all three volumes; scope max hops 9. The BANC production
contains only `descending_DN_other` and `descending_DNc` source groups; the
other families have no BANC paths.

## F/M shared and all-excitatory

**1,473** exact FAFB+MCNS shared paths; **374** are all-excitatory (every
non-clock presynaptic hop FAFB+MCNS consensus ACh; clock-presynaptic hops
ignored). BANC path support is 4 shared paths, all `descending_DN_other`.

| family | FAFB paths | MCNS paths | BANC paths | F/M shared | all-excitatory | share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `descending_DN_other` | 16,411 | 24,065 | 8,555 | 212 | 0 | 0.00 % |
| `descending_DNc` | 32,000 | 21,864 | 3,222 | 0 | 0 | — |
| `descending_DNd` | 17,344 | 26,458 | 0 | 57 | 2 | 3.51 % |
| `descending_DNg` | 7,655 | 9,637 | 0 | 233 | 100 | 42.92 % |
| `descending_DNge` | 12,864 | 15,010 | 0 | 220 | 3 | 1.36 % |
| `descending_DNp` | 8,270 | 7,745 | 0 | 450 | 76 | 16.89 % |
| `descending_DNpe` | 1,667 | 1,878 | 0 | 301 | 193 | 64.12 % |

`descending_DNc` has FAFB and MCNS paths but no exact shared path; it is the
only empty input descending row in the reciprocal summary. `DN_other` has
shared paths but none all-excitatory.

## Files

- Production (ignored): `data/processed/clock_network_32types_paths/
  clock_net_module_paths_descending_input_1pct_v1/`.
- Deliverable: `data/clock-paths-32types/module-summary/descending-to-clock/`
  - `tables/FM_shared_paths.csv` — 1,473 shared paths with F/M minima,
    all-excitatory flag and BANC path support.
  - `tables/family_summary.csv` — the seven-family table above.
  - `README.md`, `manifest.json`.

Scripts: `analysis/209_descending_to_clock_paths.py` (production) and
`analysis/210_descending_clock_shared.py` (shared table). DROCAT
`e087fd53` clean.

## Caveats

- This is a new forward pathfinding run; it does not reverse the existing
  clock→DN paths.
- BANC is diagnostic path support only; it is not part of the F/M shared
  denominator.
- Counts are pre-clock-boundary/full paths and subject to the top-1000
  per-pair cap.
- The reciprocal paths are pooled into the single `DN` input row of the
  per-module summary (`module-summary/all-excitatory-proportions/`,
  **374 / 1,473 = 25.39 %**) and drawn as DN→clock edges on the combined
  all-module page (`206`: **27 edges / 165 boundary paths**, after truncating
  at the first clock and deduplicating); this folder remains the family-level
  drill-down. The per-module all-ACh pages remain clock→module output-only.
