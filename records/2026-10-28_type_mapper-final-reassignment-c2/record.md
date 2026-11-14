# 2026-10-28 — final review reassignment and c2 rename

## Question

Close the review reassignment, apply the final membership moves and the BANC mapper refresh, then rename the former `cd2` group to `c2` and place it immediately before `cd1` in the canonical 32-type order.

## Final cell moves (19, after the committed a1/ab1 refinement)

The `cd2/d1` batch was applied before the rename; its source group is shown under its final name `c2`. The side and native type are the cell's own values; `old → new` uses the group names in force at the time of each move, with `cd2` displayed as `c2`.

| batch | dataset | bodyId | side | native | old → new |
|---|---|---|---|---|---|
| cd1/bd1 | MCNS | 58554 | L | CB4091 | d1 → cd1 |
| cd1/bd1 | MCNS | 56763 | L | CB4091 | cd1 → bd1 |
| cd1/bd1 | FAFB | 720575940630541783 | R | s-CPDN3C | cd1 → bd1 |
| cd1/bd1 | FAFB | 720575940638137200 | L | s-CPDN3C | cd1 → bd1 |
| cd1/bd1 | FAFB | 720575940630152076 | L | s-CPDN3D | d1 → cd1 |
| cd1/bd1 | FAFB | 720575940614519157 | R | s-CPDN3D | d1 → cd1 |
| cd2/d1 | MCNS | 46295 | R | SMP222 | c2 → d1 |
| cd2/d1 | MCNS | 54074 | L | SMP222 | c2 → d1 |
| cd2/d1 | FAFB | 720575940621384101 | L | s-CPDN3C | c2 → d1 |
| cd2/d1 | FAFB | 720575940634904677 | R | s-CPDN3C | c2 → d1 |
| cd2/d1 | FAFB | 720575940618378708 | R | s-CPDN3D | c2 → d1 |
| cd2/d1 | FAFB | 720575940626580528 | L | s-CPDN3D | c2 → d1 |
| e1/e2 | FAFB | 720575940614444338 | L | s-CPDN3E | e1 → e2 |
| e1/e2 | FAFB | 720575940622821731 | L | s-CPDN3E | e1 → e2 |
| e1/e2 | FAFB | 720575940619354673 | R | s-CPDN3E | e2 → e1 |
| bd1/b1 | MCNS | 84060 | L | SMP227 | bd1 → b1 |
| bd1/b1 | MCNS | 100133 | R | SMP227 | bd1 → b1 |
| bd1/b1 | FAFB | 720575940616837716 | R | s-CPDN3B | bd1 → b1 |
| bd1/b1 | FAFB | 720575940624162328 | L | s-CPDN3B | bd1 → b1 |

## BANC review (29 type moves + 1 fragment exclusion)

The native-type bridge was rebuilt from the current 32-type MCNS/FAFB labels; the remaining moves are review assignments driven by morphology, with connectivity as reference only. The 10 cells flagged `match_annotation=unmatched_fragments` were already absent from the validated 198; the missed fragment-only CB3767 720575941487532610 was now excluded.

| batch | bodyId | native | side | old → new | basis |
|---|---|---|---|---|---|
| mapper refresh | 720575941499907041 | CB1791 |  | a1 → d1 | mapper refresh: user review a1->d1 |
| mapper refresh | 720575941433443681 | CB3612 |  | c2 → d1 | mapper refresh: native-type majority (10/10) |
| mapper refresh | 720575941461953732 | CB3612 |  | c2 → d1 | mapper refresh: native-type majority (10/10) |
| mapper refresh | 720575941473335616 | CB2989 |  | e1 → a1 | mapper refresh: user review e1->a1 |
| a1 review | 720575941415325585 | CB1791 | right | a1 → d1 | user review a1->d1; morphology-led |
| a1 review | 720575941463294477 | CB1791 | left | a1 → ab1 | a1 review; assigned to ab1 |
| a1 review | 720575941504713666 | SMP217 | right | a1 → ab1 | a1 review; assigned to ab1 |
| a1 review | 720575941535285226 | SMP217 | right | a1 → ab1 | a1 review; assigned to ab1 |
| a1 review | 720575941561602861 | CB1791 | right | a1 → ab1 | a1 review; assigned to ab1 |
| a1 review | 720575941599712553 | CB1791 | right | a1 → ab1 | a1 review; assigned to ab1 |
| a1 review | 720575941613396582 | CB1791 | left | a1 → ab1 | a1 review; assigned to ab1 |
| a1 review | 720575941413909140 | CB1791 | right | a1 → ab1 | a1 review; assigned to ab1 |
| a1 review | 720575941442137807 | CB1791 | left | a1 → ab1 | a1 review; assigned to ab1 |
| a1 review | 720575941446117034 | CB1791 | right | a1 → a2 | a1 review; assigned to a2 |
| a1 review | 720575941505747762 | CB1791 | right | a1 → a2 | a1 review; assigned to a2 |
| a1 review | 720575941509394722 | CB1791 | right | a1 → a2 | a1 review; assigned to a2 |
| a1 review | 720575941537410197 | CB1791 | right | a1 → a2 | a1 review; assigned to a2 |
| d1 L-side review | 720575941461953732 | CB3612 | left | d1 → c2 | d1 L-side review; connectivity/vector side-aware |
| d1 L-side review | 720575941492758222 | CB3508 | left | d1 → c1 | d1 L-side review; connectivity/vector side-aware |
| d1 L-side review | 720575941529318276 | CB3508 | left | d1 → c1 | d1 L-side review; connectivity/vector side-aware |
| d1 L-side review | 720575941657184468 | CB3508 | left | d1 → c1 | d1 L-side review; connectivity/vector side-aware |
| d1 L-side review | 720575941449615965 | CB3508 | left | d1 → bd1 | d1 L-side review; connectivity/vector side-aware |
| d1 L-side review | 720575941463955725 | CB3508 | left | d1 → bd1 | d1 L-side review; connectivity/vector side-aware |
| c1 CB2438 | 720575941551558143 | CB2438 | right | c1 → c2 | user review c1->c2; morphology-led |
| c1 CB2438 | 720575941601564201 | CB2438 | right | c1 → c2 | user review c1->c2; morphology-led |
| c1 CB2438 | 720575941612155053 | CB2438 | right | c1 → c2 | user review c1->c2; morphology-led |
| c1 CB2438 | 720575941619258239 | CB2438 | left | c1 → c2 | user review c1->c2; morphology-led |
| c1 CB2438 | 720575941652920853 | CB2438 | right | c1 → c2 | user review c1->c2; morphology-led |
| bd1 CB1449 | 720575941452151930 | CB1449 | right | bd1 → c1 | user review bd1->c1; morphology-led |

Fragment exclusion:

| bodyId | native | side | old type | proofread | profile | reason |
|---|---|---|---|---|---|---|
| 720575941487532610 | CB3767 | right | c1 | False | False | fragment-only; missed by the first annotation |

## Rename and order

`s-CPDN3cd2` → **`s-CPDN3c2`**. The group keeps its cells and palette colour (`#98bd37`) and moves immediately before `s-CPDN3cd1`.

Final tail order: `s-CPDN3c1, s-CPDN3c2, s-CPDN3cd1, s-CPDN3d1, s-CPDN3d2, s-CPDN3d3, s-CPDN3e1, s-CPDN3e2`.

The c2 counts are MCNS 8 / FAFB 8 / BANC 12; the rename changed no membership. `type32`, `subtype`, dictionary, palette, combined table and LabelMapper use `c2`; the LabelMapper JSON arrays and marker palette were rebuilt, and the historical refinement key was renamed `c2_d1_refinement`. The only deliberate old-name references are the rename mapping's `old` field and the README rename note.

## Final s-CPDN3 counts

| type | MCNS | FAFB | BANC |
|---|---:|---:|---:|
| a1 | 16 | 16 | 15 |
| a2 | 9 | 10 | 7 |
| ab1 | 16 | 16 | 11 |
| b1 | 18 | 19 | 13 |
| bd1 | 8 | 8 | 4 |
| c1 | 14 | 12 | 7 |
| c2 | 8 | 8 | 12 |
| cd1 | 16 | 14 | 11 |
| d1 | 12 | 12 | 12 |
| d2 | 10 | 10 | 7 |
| d3 | 8 | 7 | 1 |
| e1 | 10 | 11 | 6 |
| e2 | 14 | 14 | 8 |
| **total** | **159** | **157** | **114** |

Totals include the 14 non-DN3 types, l-CPDN3 and the four APDN3 subtypes; the full per-dataset totals are 245 / 242 / 197.

## Decision notes

- **cd1/bd1:** MCNS 56763 was the only negative-margin cd1 cell (own S .512 vs bd1 .519, margin −.007); after the batch cd1's minimum margin is +.035 and bd1's is +.007. MCNS 58554 is a review override: d1 S .481 vs cd1 .382, and it becomes a −.101 cd1 margin. The FAFB cells are review-led; 630152076 moves from d1 (.529 vs cd1 .413) and 614519157 is a strong cd1-side cell (.585 vs d1 .402).
- **cd2/d1:** all six cells scored higher against cd2 than d1 before the move (Δ −.046 to −.321). The MCNS move consolidates all four SMP222 cells in d1; FAFB cd2 becomes pure C (8) and d1 becomes 10 D + 2 C. After the batch both datasets have cd2 8 (4L/4R) and d1 12 (6L/6R); the cost is visible in d1's minimum margins (MCNS −.023, FAFB −.194).
- **e1/e2 and bd1/b1:** review-led moves. FAFB e1/e2 ends 11/14; MCNS and FAFB bd1 are 8 (4L/4R), b1 18/19. FAFB b1 is pure s-CPDN3B (19); MCNS b1 gains the two SMP227 cells.
- **BANC:** 29 type moves. The mapper refresh moved CB3612 ×2 to d1, CB2989 to a1 and CB1791 to d1. The a1 review confirmed 15 cells, moved 8 to ab1 (2 SMP217 + 6 CB1791) and 4 to a2. The d1 L-side review moved 461953732 to c2, 492758222 / 529318276 / 657184468 to c1, and 449615965 / 463955725 to bd1. The five-cell CB2438 block moved c1→c2 and CB1449 moved bd1→c1. The fragment-only CB3767 720575941487532610 was excluded; the proofread/profiled CB3767 720575941601795369 remains. Final BANC: a1 15, a2 7, ab1 11, b1 13, bd1 4, c1 7, c2 12, cd1 11, d1 12, d2 7, d3 1, e1 6, e2 8 (197 cells; sCPDN3 114).
- These are review-override assignments; pooled connectivity was not used as a veto. BANC connectivity is reference only and its partner vocabulary is dataset-native.

## Downstream regeneration

- Similarity layer: mean adjacent S 0.5886; 0 blocks changed.
- Inter-dataset pairs: MCNS_FAFB 0.276/0.056 (28/32); MCNS_BANC 0.216/0.061 (25/32); FAFB_BANC 0.290/0.061 (26/32).
- Global symmetric: 0.263/0.059 (29/32); balanced max diff 0.0445.
- Metric global: jaccard 0.243/0.077; rank_union -0.071/-0.592; cosine 0.562/0.087.
- Three 32-layer scenes, 32 profiles each; 14-page plate deck; 4-page CPND3 sheet; partner-count histograms; README and all manifests.
- LabelMapper JSON arrays and the marker palette rebuilt from the canonical tables after the rename; historical cd2/d1 metadata key renamed c2/d1.
- Expanded BANC source and 21-type LabelMapper/combined/label-map tables updated to 197; the historical 21-type decks (and pages 4/8 inherited into the plate deck) remain the 198 lane.
- `208` verifies 161 canonical artifacts.

## Validation network — 23rd fragment entry

The 22-curated-neuron validation network (`BANC_validated_unmatched22_network-20261009_111337.html`) now includes the newly excluded fragment-only CB3767 `720575941487532610` as a 23rd entry and an 11th `DN3 fragments` member: the bodyId and native-type nodes, three edges (`bodyId → CB3767`, `bodyId → DN3 fragments`, `CB3767 → s-CPDN3C (mapped)` with `mapper status: evidence_reached`), and the route counts updated to 23 neuron→native / 23 neuron→outcome / 15 claimed + 1 evidence_reached. Graph: **62 nodes / 65 edges**; the footer static counts were corrected after the browser check. The page still reads localStorage only; the `-layout-bak.json` sidecar carries the new nodes and is a manual Import Layout backup. `BANC_validated_unmatched22_edgelist.csv` now has 65 rows; the `unmatched22` stem is retained for path stability and the historical raw scene copy remains the 22-node render. Files: `BANC_validated_unmatched23_update_README.md`, `BANC_validated_unmatched23_update_manifest.json`.

## Gates — all green

- 32 types; c2 at position 26, cd1 at 27, c1 at 25.
- Counts match the expected final table for all 13 s-CPDN3 types and all three datasets.
- 19 MCNS/FAFB moves, 29 BANC type moves and the CB3767 fragment exclusion are present in the snapshots; no duplicate bodyIds.
- No active type32/subtype carries the old `cd2` label.
- Scenes, similarity, decks, inter-dataset, global and metric manifests rerun; `208` verifies 161 artifacts.

## Caveats

- The review outranks pooled connectivity. The strongest connectivity-opposed cell is FAFB 634904677 (cd2 .645 vs d1 .324; after the move its d1 margin is −.194).
- BANC is reference only; the mapper uses native-type links, and the a1/d1/c1/c2/bd1 review moves are morphology-led. The fragment-only CB3767 720575941487532610 was excluded after the first annotation missed it; 720575941601795369 is proofread and profiled.
- The separate 32-type network/path lane under `data/clock-network-32types/` still carries the old `s-CPDN3cd2` label; it was not regenerated in this pass.
- The 21-type data tables were updated to 197, but the historical 21-type decks and the inherited 21-type pages (page 4 and the validated summary on page 8) of the plate deck were not regenerated; the canonical 32-type pages are 197.
- The only remaining old-name references in active metadata are the rename mapping's `old` field and the README rename note; `type32`/`subtype` use `c2`.
- Cross-dataset partner vocabularies remain dataset-native; BANC inter-dataset values are relative profile overlap.

## Reproduction

```
python .../220_apply_cd1bd1_refinement.py
python .../221_apply_cd2d1_refinement.py
python .../222_apply_e1e2_refinement.py
python .../223_apply_bd1b1_refinement.py
python .../224_refresh_banc_type32_mapper.py
python .../225_rename_cd2_to_c2.py
python .../227_fix_rename_metadata.py
python .../228_apply_banc_a1_d1_review.py
python .../229_label_banc_a1_pending.py
python .../230_assign_banc_smp217_ab1.py
python .../231_render_banc_a1_pending_scene.py
python .../232_assign_banc_cb1791_ab1.py
python .../233_assign_banc_cb1791_a2.py
python .../234_apply_banc_d1_l_side.py
python .../235_assign_banc_cb2438_c2.py
python .../236_assign_banc_cb1449_c1.py
python .../237_consolidate_banc_moves.py
python .../238_exclude_banc_fragment.py
python .../240_strip_baked_network_layouts.py
python .../241_expand_banc_197_sources.py
python .../242_add_banc_fragment_to_unmatched_network.py
python .../200_build_32types_similarity.py
python .../201_build_32types_aux.py
python .../202_clock_32types_scenes.py --dataset all --force
python .../203_clock_32types_plate_pages.py
python .../204_cpdn3_block_breakdown_32types.py
python .../205_cpdn3_skeleton_population_pages_32types.py
python .../206_clock_partner_count_histograms_32types.py
python .../207_clock_partner_type_count_histograms_32types.py
python .../212_32type_interdataset_heatmaps.py
python .../214_global_interdataset_heatmap.py
python .../216_metric_heatmaps.py
python .../208_finalize_32types_readme.py
python .../213_write_interdataset_record.py
python .../215_write_global_interdataset_record.py
python .../217_write_metric_heatmap_record.py
python .../226_write_final_reassignment_record.py
```

## Artifacts

Snapshots: `data/cd1_bd1_refinement/`, `data/cd2_d1_refinement/`, `data/e1_e2_refinement/`, `data/bd1_b1_refinement/`, `data/banc_mapper_refresh/`, `data/cd2_c2_rename/`.

The follow-up validation deck rebuild is recorded separately in
`records/2026-10-29_type_mapper-validation-expansion-banc03-197/`: pages 11–19 of
`figures/type_mapper-validation-expansion_banc03.pptx` now read `BANC_validated_197.csv` and
carry the validated fragment-only CB3767 as the 11th `DN3 fragments` member (60 rows / 388
pictures; pages 1–10 untouched; previous deck archived under `archive/2026-10-29_banc03-deck-197/`).

The 32-type plate deck follow-up is recorded in
`records/2026-10-29_type_mapper-plate-banc03-32types-197/`: its inherited 21-type
validated pages 4/7/8/9/10 now read BANC 197 (s-CPDN3C 18 cells, `7|11`; page 8
`197 neurons / 44 native types`; page 9 chart/statistics recomputed), with pages
1–3, 5–6 and 11–14 image-identical. The CPND3 subtype sheet is 197
(c1 7) and its page 4 note now names CB3767 `720575941487532610`; previews refreshed.
