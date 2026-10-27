# 2026-10-27 — f5 → c1 and left-three comparison

## Question

Move the two FAFB f5 cells to s-CPDN3c1, then compare the three remaining
cd2/d1 subgroups of each dataset with the other s-CPDN3 neurons, within and
between datasets.

## Method

`179_move_f5_to_c1.py` updates the source manual table, the canonical FAFB
31-type annotation, the dictionary/combined counts and the working cd2/d1
annotation. The two f5 cells (720575940617643092, 720575940645800739) become
`s-CPDN3c1`; their `f5` history remains in `subgroup_5`/`subgroup_7` and the
new `moved_to` column.

`180_left3_vs_other_scpdn3.py` compares the left groups (MCNS m12/m34/m567;
FAFB f13/f24/f67) with the other ten s-CPDN3 types:

- mean combined bodyId S to each other type in the same dataset and in the
  other dataset;
- aggregate mean to all other s-CPDN3 cells;
- 3×3 pairwise matrices among the left groups (within MCNS, within FAFB,
  cross-dataset).

The canonical 31-type type means/counts and intertype heatmaps were refreshed
with `154`/`155`.

## Result

Canonical FAFB counts: **s-CPDN3c1 16, s-CPDN3d1 10**. FAFB left groups cover
26 cells; f5's two cells are now c1.

Left-group pairwise means (diagonal excludes self-pairs):

| | m12/f13 | m34/f24 | m567/f67 |
|---|---:|---:|---:|
| MCNS m12 | 0.57 | 0.29 | 0.16 |
| MCNS m34 | 0.29 | 0.58 | 0.14 |
| MCNS m567 | 0.16 | 0.14 | 0.43 |
| FAFB f13 | 0.67 | 0.33 | 0.18 |
| FAFB f24 | 0.33 | 0.63 | 0.17 |
| FAFB f67 | 0.18 | 0.17 | 0.46 |

Cross-dataset left groups: m12→f24 0.352, m34→f13 0.240, m567→f67 0.265;
the off-target cross cells are 0.08–0.16.

Comparison with other s-CPDN3 types:

| group | within-other mean | within top | cross-other mean | cross top |
|---|---:|---|---:|---|
| MCNS m12 | 0.119 | bd1 .266, c1 .227 | 0.083 | bd1 .177, c1 .147 |
| MCNS m34 | 0.143 | bd1 .210, a2 .207 | 0.087 | cd1 .139, bd1 .127 |
| MCNS m567 | 0.136 | b1 .189, ab1 .182 | 0.082 | b1 .105, c1 .099 |
| FAFB f13 | 0.166 | a2 .249, bd1 .242 | 0.087 | a2 .142, c1 .123 |
| FAFB f24 | 0.156 | c1 .317, a2 .264 | 0.079 | bd1 .156, c1 .151 |
| FAFB f67 | 0.147 | c1 .185, a2 .176 | 0.090 | b1 .142, bd1 .108 |

The left groups are generally more similar to each other (within-left
0.15–0.26; cross-left 0.09–0.13) than to other types (within-other 0.12–0.17;
cross-other 0.08–0.09); m34/f13 sit near the within-other range. Their
strongest external neighbours are bd1/c1/a2 in MCNS and c1/a2/bd1 in FAFB.

Files: `left3_comparison/`, `f5_destination/`, the updated annotations, and
figures `left3_pairwise_similarity`, `left3_vs_other_types`,
`f5_destination_vs_sCPDN3`.

## Gates — all green

- f5 rows moved in source, canonical and working annotations; FAFB c1 16,
  d1 10; 242 cells.
- Left groups: MCNS 28 cells, FAFB 26 cells; all bodyIds found in both matrices.
- 6 × 10 within/cross tables and 3 × 3 pairwise matrices complete.
- Pairwise diagonal excludes self-pairs.
- Figures written above 50 KB.

## Caveats

- The f5 move is based primarily on the cross-dataset MCNS comparison; FAFB
  within-dataset support was split (one cell c1, one d1).
- The 31-type annotation, dictionary, combined table, type means and intertype
  heatmaps were refreshed. The 31-type skeleton scenes, plate deck and DN3
  crop deck were not rerun in this step and still show the pre-move c1/d1
  images.
- The comparison uses the existing all-clock and cross-dataset combined
  bodyId matrices; no new profile computation was run.
- The working cd2/d1 annotation keeps the moved f5 rows with `notes=c1` and
  `moved_to=s-CPDN3c1` for provenance.
