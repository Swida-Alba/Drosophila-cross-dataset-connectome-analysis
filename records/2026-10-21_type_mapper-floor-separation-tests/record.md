# 2026-10-21 — floor tests rebuilt on the refined vector_v2 matrix

## Question

The regrouping floor figures were still scoring the **pre-refinement** vector_v2 matrix: the
standalone APDN3 / s-CPDN3 morphology runs of 2026-10-18 predate the side-based midline and the
FAFB bundle-bounds fix. Rebuild the floor grid so vector_v2 is the corrected 2026-10-20 matrix,
and check the APDN3 vector_v2 result against the four-group heatmap.

## Inputs

- Connectivity: `standalone_type_comparisons/connectivity/APDN3/…_20261018_215259` and
  `…/s-CPDN3A-E/…_20261018_220326` (jaccard + rank_union; unchanged).
- vector_v2: `morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_…_20261020_212314`, all three
  volumes (`intra_dataset/<volume>/bodyid_level/bodyid_similarity_vector_v2.csv`).
- NBLAST: the standalone run of 2026-10-18 (table-only; the corrected suite does not re-emit it).
- Census floors: `similarity_statistics/tables/similarity_per_cell_per_type.csv`.

## Change

`analysis/71_floor_separation_tests.py` now selects a morphology run only when it carries the
matrix for **all three volumes** (a newer, incomplete run briefly shadowed the complete one), and
loads vector_v2 from that run while keeping NBLAST on its own axis mapping. The two morphology
matrices are aligned by bodyId separately because the refined BANC vector_v2 labels carry `_L/_R`
suffixes that the older NBLAST matrix does not.

## Results

The refined matrix changes the APDN3 vector_v2 grouping materially:

| APDN3, MCNS | old vector_v2 (2026-10-18) | refined vector_v2 (2026-10-20) |
|---|---|---|
| spectral k=4, mean group Jaccard | 0.379 (min 0.045) | **0.590** (min **0.460**) |
| spectral k=4 partition vs the four subtypes | ARI 0.867, one singleton + repair | **ARI 1.0**, exactly CL125 / PLP080 / SLP249 / SLP250 |
| within-group vector_v2 for the four subtypes | — | **0.804** (0.667–0.873) |
| within-group Jaccard for the four subtypes | 0.590 | **0.590** |

The refined matrix recovers the four MCNS groups exactly at spectral k=4; the old matrix did not
(one singleton, repaired). FAFB and BANC do **not** recover the connectivity-assigned subtypes at
k=4 (ARI 0.161 / 0.337; BANC singleton), and their spectral k=4 vector_v2 group means are 0.384
(min 0.105) and 0.270 (min 0.184). That is morphology/connectivity disagreement in the
cross-dataset transfer, not a matrix bug; the heatmap the user cites is MCNS.

### Why the APDN3 vector_v2 marker looked low

Two separate reasons, both measured:

1. **The violin's y-axis is Jaccard, not vector_v2.** `_partition_stats` always scores each
   method's groups on the connectivity Jaccard matrix. The four APDN3 subtypes have
   within-group vector_v2 **0.804** but within-group Jaccard **0.590**; the heatmap shows the
   former, the violin the latter. No value near 0.8 is expected on that axis.
2. **The screenshot is the hierarchical sensitivity view.** Average-linkage cuts on vector_v2
   affinity at k=4 give a different partition from the spectral clustering that recovers the four
   subtypes: hierarchical k=4 mean Jaccard 0.353 (min 0.138) versus spectral 0.590 (min 0.460).
   The heatmap's four groups are the spectral/native partition; the hierarchical violin is a
   sensitivity check, not the same clustering.

## Outputs

- `standalone_type_comparisons/floor_separation_tests/tables/{floor_tests,draw_tests,group_tests}.csv`
  — 339 grid rows / 3,120 raw draws, all gates green.
- `figures/floor_scatter.png/svg` (standalone floor scatter) and the live report.
- The refined tables feed `73 --stages floor`, which regenerates the custom floor figures.

## Gates — all green

- Census floor unchanged: MCNS 0.2655, FAFB 0.2586, BANC 0.1356 (DN2).
- Every group/volume has at least two neurons per side; every tested partition has no group
  under two neurons.
- APDN3 jaccard 2-way still passes the floor in every volume.
- vector_v2 uses the complete refined run for all three volumes; NBLAST remains table-only.

## Caveat

NBLAST is still the 2026-10-18 matrix; it is not plotted. The FAFB/BANC vector_v2 clusters do not
reproduce the connectivity-assigned APDN3 subtypes, so their k=4 values are lower than MCNS's
and should not be read as a failure of the refined midline itself.

## 2026-10-21 16:42 — rebuilt on the FAFB clock-population midline

The 16:16 rebuild used the FAFB cache's **523,665 nm** whole-brain side estimate. That cache was then
rebuilt on the clock-population gap midline **531,828 nm** (DROCAT `17483281`; suite
`clock_midline_v8_v2`), and `71` was rerun at 16:42. The Jaccard floor series are unchanged; the
vector_v2 series in this folder's tables and figures now use the clock-midline matrix. FAFB APDN3
within-subtype V2 is **0.804 / 0.618 / 0.723 / 0.756** (whole 0.591), not the 0.598 / 0.331 / 0.397 /
0.357 of the 523,665 nm cache. The narrative above about FAFB/BANC morphology clusters was measured
on the earlier plane; re-read the current tables and figures rather than carrying that conclusion
forward.
