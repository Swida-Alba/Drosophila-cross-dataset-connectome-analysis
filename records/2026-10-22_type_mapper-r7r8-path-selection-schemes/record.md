# 92 — path-selection schemes for the 1 % R7/R8→clock network  (2026-10-22)

**Question.** Can a shortest-length cap (Lt / Lt+1 per source-target pair) plus top-3 paths per pair remove the redundant depth variety without losing source-target pairs, clock targets, or 3-dataset conserved paths? What does a 2–5 % threshold cost in coverage?

**Method.** Read-only over `89`'s 1 % mapped paths. Global Lt per pair = minimum path length over the union of the three volumes. Rank by mean adjusted ratio, then mean synapse count, then number of supporting volumes. Add all 16 three-dataset conserved paths after the cap. Threshold rows filter the 1 % accepted set by `min_ratio_adj >= t`; this is an upper bound on a true t-threshold run (the pair prune can only remove more).

**Length redundancy.** FAFB: Lt=2 20 pairs, Lt=3 15 pairs, Lt=4 5 pairs; MCNS: Lt=2 11 pairs, Lt=3 24 pairs, Lt=4 6 pairs; BANC: Lt=2 6 pairs, Lt=3 14 pairs, Lt=4 18 pairs. The 1 % union has **5,003 paths / 1,354 edges / 306 nodes**. Paths beyond Lt+1 are 2,503 / 1,163 / 125 (FAFB / MCNS / BANC).

**Schemes (all-volume union).**

| scheme | paths | edges | nodes | targets | pairs | conserved retained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `all_1pct` | 5003 | 1354 | 306 | 21 | 42 | 16/16 |
| `shortest_plus_1` | 1343 | 813 | 224 | 21 | 42 | 9/16 |
| `top3` | 124 | 173 | 97 | 21 | 42 | 4/16 |
| `shortest_plus_1_top3` | 123 | 156 | 89 | 21 | 42 | 5/16 |
| `shortest_plus_1_top3_plus_conserved` | 134 | 174 | 96 | 21 | 42 | 16/16 |
| `top3_plus_conserved` | 136 | 187 | 102 | 21 | 42 | 16/16 |

**Recommended sparse set.** `shortest_plus_1_top3_plus_conserved`: 134 paths / 174 edges / 96 nodes; all 42 source-target pairs and all 21 targets are retained, and all 16 conserved paths are restored after the cap. Applying the same rule to the FAFB+MCNS shared paths gives **115 paths / 137 edges / 77 nodes**, **19 targets / 38 pairs**, **45 BANC-supported edges (solid)** and **92 absent (dashed)**. The all-volume sparse set has **174 edges**, 56 BANC-supported / 118 absent; it reaches all 21 targets. The FAFB+MCNS shared set reaches 19/21 (missing DN2 and s-CPDN3C); add those pairs' top coverage paths as exceptions if the shared-only figure must be complete.

**Are the conserved paths inside Lt/Lt+1?** Only **9/16** conserved paths are within the global Lt+1 scope; the 7 outside are all at Lt+2. Per-volume Lt+1 gives FAFB 9 / MCNS 14 / BANC 16, all three scopes 9. Pairs that lose every conserved path under global Lt+1: **R7->DN1a, R8->APDN3, R8->l-CPDN3**. Lt+2 equals the full 1 % set under max_interlayer=3, so there is no intermediate depth cap that keeps all 16 conserved paths.

**Max-of-local-Lt scope.** Using the slowest dataset's shortest length per pair: max(Lt_i)+1 gives **3,560 paths / 1,302 edges / 304 nodes**, conserved 16/16; max(Lt_i)+2 is the full 1 % set. So on this data +1 already preserves all 16 conserved paths and +2 does not prune; for an unknown source the max-of-local rule is the safer cross-dataset definition, but +2 is a coverage safeguard, not a density control.

**Threshold cost.** Filtering the 1 % accepted set: FAFB at 5 % → 104 paths / 11 targets; MCNS at 5 % → 68 paths / 13 targets; BANC at 5 % → 8 paths / 4 targets. BANC already loses s-LNv at 2 % (max path adj 1.94 %). A global 5 % filter therefore cannot be made coverage-complete by any downstream path selector; 1 % must stay the coverage floor. Use 5 % only as a styling tier (core vs supplementary), not a filter.

**Recommendation.** Keep the 1 % floor. For each source-target pair use a **global** Lt (minimum over the union, not per volume), retain Lt/Lt+1, take the top 3 by mean adjusted ratio → mean synapse count → support count, then add back all 3-dataset conserved paths. Use BANC support as an edge style (solid/dashed) and/or a toggle, not as a topology filter. This separates the sparse-conserved dilemma from the dense-all-path dilemma: the base topology stays sparse and coverage-complete, while conserved/support is an explicit layer.

**Future unknown-source pathfinding scope.** Define Lt per pair as the **maximum** of the per-dataset Lt_i, where Lt_i is the shortest accepted/validated path at the same 1 % floor (not a raw type-BFS shortest, which can be a phantom). A common bound of max(Lt_i)+2 is conservative for cross-dataset discovery: every dataset's shortest is in scope with one extra relay of headroom. On this data it is a no-op (the full 5,003-path set), so it is a coverage safeguard, not a density control; add an absolute compute cap and report pairs/targets that hit it. If the new source has direct connections (Lt_i=1), +2 permits only three hops; pilot the Lt distribution and consider +3 if longer outputs matter.

**Lt+1 as a pathfinding scope?** Not for the article's current 16-path conserved set: only 9/16 lie inside it, and three pairs (R7->DN1a, R8->APDN3, R8->l-CPDN3) lose every conserved path. A hard per-pair Lt+1 pathfinding lane would define a different, smaller object and must be labelled `shortest+next`, not complete up to three interlayers. Use Lt+1 for display/selection with the conserved add-back; only make it a pathfinding bound after deciding that the loss of those long conserved routes is acceptable (and after a DROCAT per-pair-bound lane exists; the current bound is global).

**Tradeoffs.** Top-3 drops alternative 2-volume/volume-unique routes that may be biologically interesting; the conserved-add-back only protects 3-dataset paths. A per-volume Lt is stricter and can drop conserved paths (only 9/16 survive global shortest+1 and 4/16 top3 without add-back). Top-3 can be raised to top-5 or diversified by relay/edge overlap if the user wants more alternatives; the length cap is the bigger density lever (73 % / 46 % / 31 % of FAFB/MCNS/BANC paths are beyond Lt+1).

**Provenance.** DROCAT `e6568642485c3b750baa9ce2303c183c4ab9a514`, branch `HEAD`, dirty `False`.
