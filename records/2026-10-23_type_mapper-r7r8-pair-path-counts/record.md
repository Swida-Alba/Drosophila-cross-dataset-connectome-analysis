# 96 — per-pair and per-depth path counts  (2026-10-23)

**Question.** Where do the type-simple scoped paths sit by source-target pair and hop depth?

**Totals.** FAFB 62,799 / MCNS 68,815 / BANC 9,268; **140,882** paths across 42 pairs.

**Depth curve.** FAFB L2 30, L3 267, L4 2,895, L5 7,747, L6 17,328, L7 34,532; MCNS L2 11, L3 227, L4 2,609, L5 14,768, L6 17,510, L7 33,690; BANC L2 4, L3 29, L4 199, L5 759, L6 1,976, L7 4,845, L8 1,456.

**Top pairs.** `R8->s-CPDN3C` 52,339 (37.2%); `R7->s-CPDN3C` 22,308 (15.8%); `R8->DN1pE` 11,016 (7.8%); `R8->s-CPDN3B` 7,476 (5.3%); `R7->s-CPDN3B` 4,203 (3.0%); `R8->LNd_CRY-` 3,346 (2.4%); `R8->DN1pA` 3,005 (2.1%); `R8->DN2` 2,949 (2.1%); `R7->LPN` 2,519 (1.8%); `R7->DN1pC` 2,258 (1.6%).

**Reading.** The counts grow steeply with depth (FAFB/MCNS have most paths at L6–L7), and two s-CPDN3C pairs hold 53 % of all paths. The local scope is therefore an empirical clamp fitted to these sources, not a scalability guarantee: a deeper source query moves the per-pair Lt and the same complete enumeration explodes. A top-k or per-pair strongest-first search is needed for new source populations.

**Counting rule.** Native accepted type paths before the `89` relay mapping (mapping collapses 1,083 FAFB / 0 MCNS / 32 BANC paths). Conserved counts are the mapped paths selected in `26_grouped_scope_paths.csv`; all 23 are present.
