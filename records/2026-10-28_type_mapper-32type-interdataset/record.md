> **Refreshed after the final 2026-10-28 reassignment and c2 rename.** Pair values and page hashes were regenerated; the current run manifest reflects the final labels and memberships.

# 2026-10-28 — 32-type inter-dataset similarity heatmaps

## Question

At the canonical 32-type taxonomy, how similar is each type's connectivity
profile to every type in the other volumes? Render the result in the same
32 × 32 vispath form as the intra-dataset intertype pages.

## Method

All profiled cell pairs between two datasets are scored with the same combined
S as the canonical similarity layer,
`S = (Jaccard + (rank_union + 1)/2 + cosine)/3`, using the existing per-neuron
connectivity profiles. The cell scores are averaged into a 32 × 32 type-mean
matrix: rows are the first dataset's types in dictionary order, columns the
second's, and the diagonal is the same-type cross-dataset mean (not a
within-dataset diagonal). Counts are the number of cross-dataset cell pairs
behind each cell.

Three pairs are written: MCNS→FAFB, MCNS→BANC and FAFB→BANC. The transpose is
not stored as a second page; the pair key states the orientation.

## Results

| pair | rows | columns | profiled cells | diagonal mean | off-diagonal mean | max | same-type wins |
|---|---|---|---:|---:|---:|---:|---:|
| MCNS→FAFB | MCNS | FAFB | 245 × 242 | 0.277 | 0.055 | 0.420 | **28/32** |
| MCNS→BANC | MCNS | BANC | 245 × 197 | 0.209 | 0.060 | 0.448 | **23/32** |
| FAFB→BANC | FAFB | BANC | 242 × 197 | 0.284 | 0.061 | 0.441 | **24/32** |

BANC has one profile-less cell (CB3767, `720575941487532610`, in c1); all 32
BANC types still have at least one profiled cell.

The same-type cross mean is the row's best match for most types. The
MCNS→FAFB exceptions are `5th-LNv`, `s-CPDN3cd1`, `s-CPDN3ab1` and
`s-CPDN3b1`; the BANC pairs have more exceptions because BANC's connectivity
is reference-only. Per-type same-type S, best other type and
`gap = same_type_S − best_other_S` are in
`similarity/32type_interdataset_same_type.csv`.

## Pages

Three pages under `data/clock_validated_32types/figures/`, styled like the
32-type intra intertype pages (type labels on both axes, no per-cell dashed
frames, clustering controls hidden):

- `MCNS_FAFB_32type_interdataset_heatmap.html`
- `MCNS_BANC_32type_interdataset_heatmap.html` (BANC reference only)
- `FAFB_BANC_32type_interdataset_heatmap.html` (BANC reference only)

The cross pages use the metric's **white → Jaccard red** ramp, not the
dataset-theme intra ramp, on a fixed **0–0.5** domain because cross-dataset
values are lower than the within-dataset 0–1 pages. The BANC pages carry the
reference-only note in the title.

## Gates — all green

- Three 32 × 32 matrices in dictionary order on both axes; finite, 0 ≤ S ≤ 1.
- Every cell has at least one cross-dataset cell pair.
- Every page contains all 32 type labels, its rows/columns orientation, and
  the BANC reference note where applicable.
- The same-type CSV has 96 rows (32 types × 3 pairs).
- `208` verifies the new modules among 128 canonical artifacts.

## Caveats

- **The partner-type vocabularies are dataset-native and are not harmonised
  across volumes.** Cross-dataset S is therefore a relative profile-overlap
  measure, not a calibrated biological correspondence. It is lower than the
  within-dataset S for that reason.
- BANC connectivity is reference only; BANC types are mapper-derived and one
  BANC cell has no profile.
- The 0–0.5 colour domain is a display choice; the CSV values are not clipped
  or transformed. Values above 0.5 would saturate if they existed (the
  observed maximum is 0.448).
- The matrices are cross-dataset means, not symmetric within-dataset matrices;
  do not read the diagonal as a within-type cohesion value.

## Files

- `data/clock_validated_32types/similarity/{pair}_32type_interdataset_mean_combined.csv`
- `data/clock_validated_32types/similarity/{pair}_32type_interdataset_counts.csv`
- `data/clock_validated_32types/similarity/32type_interdataset_same_type.csv`
- `data/clock_validated_32types/figures/{pair}_32type_interdataset_heatmap.html`
- `data/clock_validated_32types/32type_interdataset_manifest.json`

## Reproduction

```
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/212_32type_interdataset_heatmaps.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/213_write_interdataset_record.py
```
