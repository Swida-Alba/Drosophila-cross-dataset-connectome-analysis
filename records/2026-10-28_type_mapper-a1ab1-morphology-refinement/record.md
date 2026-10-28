# 2026-10-28 — a1/ab1 morphology refinement

## Question

Refine the canonical 32-type a1/ab1 membership around the morphology blocks
selected in the scene: move the most ab1-like a1 cells into ab1, and the
least ab1-like ab1 cells into a1, while leaving the MCNS CB3118 pair in ab1.

## Applied moves (11)

| dataset | bodyId | instance | side | old → new |
|---|---|---|---|---|
| MCNS | 40236 | SMP228_R | R | a1 → ab1 |
| MCNS | 65226 | SMP228_L | L | a1 → ab1 |
| MCNS | 76071 | SMP228_R | R | a1 → ab1 |
| MCNS | 110322 | SMP228_L | L | a1 → ab1 |
| FAFB | 720575940615876438 | PLP.SMP.101 | L | a1 → ab1 |
| FAFB | 720575940617085504 | SMP.2003 | L | a1 → ab1 |
| FAFB | 720575940626212178 | SMP.1947 | R | a1 → ab1 |
| FAFB | 720575940635635374 | SMP.1657 | L | a1 → ab1 |
| FAFB | 720575940638186842 | PLP.SMP.111 | R | a1 → ab1 |
| FAFB | 720575940612148210 | SMP.2175 | R | ab1 → a1 |
| FAFB | 720575940630642380 | SMP.1806 | L | ab1 → a1 |

The MCNS CB3118 cells 92698 (R) and 109477 (L) stay in ab1.

## Counts

| dataset | a1 before | ab1 before | a1 after | ab1 after |
|---|---:|---:|---:|---:|
| MCNS | 20 | 12 | **16** | **16** |
| FAFB | 19 | 13 | **16** | **16** |
| BANC | 28 | 3 | 28 | 3 |

Sides after: MCNS a1 8L/8R, ab1 8L/8R; FAFB a1 7L/9R, ab1 9L/7R. The MCNS
SMP228 split is 6 a1 / 6 ab1; the FAFB ab1 block is 12 s-CPDN3A + 4
s-CPDN3B.

## Decision rationale

- **MCNS SMP228 (4):** the top ab1-tilted SMP228 a1 cells by intra NBLAST;
  vector_v2 supports 3/4; they form two L/R pairs. Accept.
- **FAFB five a1→ab1:** strongest block; intra NBLAST/vector and cross
  morphology favor ab1 for 4/5. Accept.
- **FAFB two ab1→a1:** 612148210 is the top intra-morphology a1 candidate and
  was previously linker-rejected for a1→ab1; 630642380 is the best available
  L partner but still favors ab1. Accepted as the least-cost R/L pair needed
  for 16/16, not as strong absolute a1 matches.
- **MCNS CB3118 (2):** rejected. Connectivity strongly favors ab1 (Jaccard
  0.27–0.29 vs 0.14; cosine 0.59 vs 0.30–0.35) and morphology is mixed/near
  zero. Keeping them ab1 gives the clean MCNS 16/16 split.

This is a **morphology-led** refinement, not a connectivity-supported one.
Pooled connectivity often favors the previous group. It reverses the earlier
612148210/630642380 a1→ab1 moves and accepts 626212178, previously rejected on
linker evidence.

## Downstream regeneration

- Similarity: all 32-type/DN3 matrices, refined orders, six split pages, three
  18-type archive pages; mean adjacent S 0.5817 → 0.5822, 4 blocks changed.
- Scenes: three 32-layer scenes and 32 profiles each.
- Decks: 14-page plate deck and 4-page CPND3 sheet.
- Inter-dataset: three directed pair pages and the global symmetric page.
- Metrics: twelve pooled-type-profile pages.
- README, manifests and the 32-type production record refreshed.

Final inter-dataset values: MCNS→FAFB 0.277/0.056 (28/32 same-type wins),
MCNS→BANC 0.209/0.061 (23), FAFB→BANC 0.284/0.061 (24); global 0.261/0.059
(29/32). Metric global diagonal/off-diagonal: Jaccard 0.238/0.075, rank union
−0.082/−0.589, cosine 0.545/0.084.

## Gates — all green

- Exactly 11 moves; all old groups match; no duplicate bodyIds.
- MCNS and FAFB a1/ab1 counts are 16/16; BANC unchanged.
- Side counts match the expected vectors.
- Canonical tables, combined table, LabelMapper and marker updated.
- Similarity, scenes, decks, inter-dataset and metric manifests rerun.
- `208` verifies 161 canonical artifacts.

## Caveats

- Morphology-led; the connectivity evidence often favors the prior assignment.
- The FAFB ab1→a1 pair is the least-cost count-balancing choice; 630642380 is
  weak in absolute morphology.
- 626212178 was previously rejected on linker evidence; accepted here on
  morphology.
- MCNS CB3118 stay in ab1; moving them was the weakest part of the proposal.
- BANC remains a1 28 / ab1 3 and was not rebalanced.
- This refines a1/ab1 only; all other 30 types are unchanged.

## Reproduction

```
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/218_apply_a1ab1_refinement.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/200_build_32types_similarity.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/201_build_32types_aux.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/202_clock_32types_scenes.py --dataset all --force
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/203_clock_32types_plate_pages.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/204_cpdn3_block_breakdown_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/205_cpdn3_skeleton_population_pages_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/212_32type_interdataset_heatmaps.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/214_global_interdataset_heatmap.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/216_metric_heatmaps.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/208_finalize_32types_readme.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/211_promote_32types_canonical.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/213_write_interdataset_record.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/215_write_global_interdataset_record.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/217_write_metric_heatmap_record.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/219_write_a1ab1_record.py
```
