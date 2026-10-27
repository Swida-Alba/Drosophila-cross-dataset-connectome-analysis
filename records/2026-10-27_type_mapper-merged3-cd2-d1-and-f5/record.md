# 2026-10-27 — merge m3+m4 / f1+f3 and place f5

## Question

Merge the next pair of groups (m3+m4, f1+f3), then decide where the unmatched
FAFB f5 group belongs by comparing it with all s-CPDN3 types.

## Method

`175_merge_cd2_d1_subgroups_round2.py` adds `subgroup_5` (the previous merge
labels) and sets `notes` to:

- MCNS: m12 (8), m34 (10), m567 (10);
- FAFB: f13 (8), f24 (8), f5 (2), f67 (10).

`176_merged_cd2_d1_subgroup_mapping_round2.py` remaps the 3 MCNS groups onto
the 4 FAFB groups using the existing cross-dataset combined bodyId matrix
(1,000 bootstrap draws). `177_f5_destination_analysis.py` scores the two f5
cells against all 12 s-CPDN3 types in FAFB (within-dataset) and MCNS
(cross-dataset), excluding the f5 cells from the target sets.
`178_merged3_cd2_d1_subgroup_scenes.py` renders the current 3- and 4-layer
skeleton scenes.

## Result

Connectivity mapping:

| MCNS | n | FAFB | S | bootstrap |
|---|---:|---|---:|---:|
| m12 | 8 | f24 | 0.352 | 1.00 |
| m34 | 10 | f13 | 0.240 | 1.00 |
| m567 | 10 | f67 | 0.265 | 1.00 |

f5 is unmatched (maximum S 0.117). If f5 is excluded, the three MCNS groups
map one-to-one onto f24, f13 and f67.

### f5 destination

**s-CPDN3c1** is the best destination:

| comparison | c1 | d1 |
|---|---:|---:|
| FAFB within mean S | 0.3155 | 0.3225 |
| MCNS cross mean S | 0.1897 | 0.1167 |
| combined mean | 0.2526 | 0.2196 |

Both f5 cells rank c1 first across datasets. FAFB-within support is split:
SMP.1639 prefers c1 (0.343 vs 0.299), SMP.1363 prefers d1 (0.346 vs 0.288).
If f5 moves to c1, FAFB c1 becomes 16 cells and d1 10; this was not applied to
the canonical 31-type table.

Scenes (merged3): MCNS 8,468,546 B (`0e2497a1a079…`), FAFB 7,758,401 B
(`7b66f220f42d…`), 28 neurons each; previews saved.

## Gates — all green

- Merged counts 8/10/10 and 8/8/2/10; 28 cells each.
- 3×4 matrix finite; injective map leaves exactly f5 unmatched; assigned
  bootstrap 1.00.
- f5 compared against all 12 s-CPDN3 types; cross/combined top is c1.
- Scenes contain the expected 3/4 group labels and exceed 1 MB.
- `subgroup_5` and `subgroup_7` preserve the earlier labels.

## Caveats

- The f5→c1 move is a recommendation, not applied; the source `type31` stays
  s-CPDN3d1. Applying it would alter FAFB 31-type counts (c1 14→16, d1 12→10).
- FAFB-within similarity slightly favors d1; the cross-dataset MCNS comparison
  is what favors c1.
- The mapping uses the existing cross bodyId matrix, not a new profile run.
- f5 has only two cells, so per-cell heterogeneity matters.
