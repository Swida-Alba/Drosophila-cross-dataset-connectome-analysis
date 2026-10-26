# 2026-10-26 — one-to-one MCNS ↔ FAFB mapping of the split C/D groups

## Question

The user split MCNS c1/cd1/cd2 into six groups (c1, c11, cd1, cd11, cd2,
cd21) and FAFB c1/cd2 into six groups (c101–c103, cd201–cd203). Can the six
MCNS groups be mapped one-to-one to the six FAFB groups by connectivity
similarity?

## Method

Loaded the original per-neuron connectivity profiles from the 21-type
profiling run. For every MCNS cell × FAFB cell pair, computed
`ProfileComparator.combined_score(direction='both')`; the scorer reproduces
the existing intra-dataset matrices exactly (checked on an MCNS pair).
Aggregated to 6 × 6 group means using the same combined score as the heatmaps:

```
S = (Jaccard + (rank_union + 1)/2 + cosine) / 3
```

Solved the one-to-one assignment by Hungarian maximisation on the combined
matrix and separately on Jaccard, cosine and raw rank-union. Margins are best
minus second-best per MCNS row. A 1,000-draw cell bootstrap (seed 0) resampled
cells within each group, recomputed the group means and assignment, and
recorded the assigned-pair frequency.

## Result

The assignment is identical under all four metrics:

| MCNS group | n | FAFB group | n | mean combined | row margin | bootstrap |
|---|---:|---|---:|---:|---:|---:|
| c1 | 16 | c101 | 14 | 0.191 | 0.046 | 1.000 |
| c11 | 6 | c103 | 8 | 0.270 | 0.118 | 1.000 |
| cd1 | 15 | cd201 | 10 | 0.176 | 0.003 | 0.747 |
| cd11 | 5 | c102 | 6 | 0.114 | 0.012 | 0.747 |
| cd2 | 10 | cd202 | 6 | 0.248 | 0.078 | 1.000 |
| cd21 | 8 | cd203 | 10 | 0.320 | 0.143 | 1.000 |

The cell-bootstrap 0.747 for cd1/cd11 reflects the near-swap:
cd1↔cd201 (0.1760) vs cd1↔c102 (0.1729), and cd11↔c102 (0.1145) vs
cd11↔cd201 (0.1023). The one-to-one solution is still preferred by the
combined totals and is identical across metrics; those two pairs are the
review cases.

## Outputs

`manual_groups/data/cd_subgroup_mapping/`:

- `cd_group_mapping.csv` — assignment, component means, margins, bootstrap.
- `cd_group_similarity_combined.csv`, `_jaccard.csv`, `_rank_union.csv`,
  `_cosine.csv` — 6 × 6 matrices.
- `cd_cell_pair_scores.csv` — all 3,240 cross-dataset cell pairs.
- `cd_mapping_bootstrap.csv` — assignment frequency summary.
- `README.md` — method and caveats.

Figure: `manual_groups/figures/cd_subgroup_mapping.png/.svg` (assigned cells
outlined in red).

## Gates — all green

- Six non-empty groups per dataset; 60 MCNS and 54 FAFB split cells.
- All selected cells have original profiles.
- Hungarian assignment is one-to-one; combined, Jaccard, cosine and
  rank-union assignments agree.
- Bootstrap frequencies recorded; figure and tables written.

## Caveats

- The six groups are user-defined splits, not independent biological types;
  group sizes differ.
- Cross-dataset similarities are low (0.05–0.32), so this is a relative
  connectivity mapping, not an absolute identity claim.
- cd1/cd11 and their FAFB counterparts deserve review because of the small
  row margins and the 0.747 bootstrap frequency.
- FAFB is the pre-cd1 split; MCNS is the current split annotation. The older
  heatmaps/scenes have not been regenerated for these six-way splits.
