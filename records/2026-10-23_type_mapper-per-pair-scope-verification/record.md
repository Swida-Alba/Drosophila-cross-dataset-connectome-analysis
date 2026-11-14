# 93 — DROCAT per-pair validated shortest scope verification  (2026-10-23)

**Question.** After DROCAT `efad4b43` replaced the typed lane's bodyId witness sampling with one layered forward/backward pass (and `cbc45c3e`/`495a6ac5` added effective-label NT metadata),
 is the grouped-source per-pair production complete on all three volumes, and what changed relative to the old bodyId lane?

**Tests.** The clean `495a6ac5` worktree passes the targeted route-plan, label-mapper, hop-budget and corridor-wiring suites (**205 passed**).

**Runs.**

| mode | dataset | pairs | exhausted | capped | no_path | paths | targets | elapsed | typed | filter | scope |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| `discovery_local` | FAFB | 42 | 40 | 2 | 0 | 30,247 | 21 | 529.8s | False | True | False |
| `grouped_scoped` | FAFB | 42 | 42 | 0 | 0 | 62,799 | 21 | 322.2s | True | True | True |
| `discovery_local` | MCNS | 168 | 0 | 168 | 0 | 55,823 | 21 | 788.8s | False | True | False |
| `grouped_discovery_old` | MCNS | 42 | 0 | 0 | 42 | 0 | 0 | 0.0s | False | True | False |
| `grouped_discovery_fixed` | MCNS | 63 | 41 | 1 | 21 | 35,125 | 21 | 816.4s | False | False | False |
| `grouped_scoped` | MCNS | 42 | 42 | 0 | 0 | 68,815 | 21 | 294.0s | True | True | True |
| `discovery_local` | BANC | 126 | 38 | 18 | 70 | 4,833 | 21 | 53.7s | False | True | False |
| `external_max_local` | BANC | 126 | 28 | 48 | 50 | 8,550 | 21 | 88.9s | False | True | False |
| `grouped_discovery_old` | BANC | 42 | 38 | 4 | 0 | 4,821 | 21 | 49.5s | False | True | False |
| `grouped_scoped` | BANC | 42 | 42 | 0 | 0 | 9,268 | 21 | 432.1s | True | True | True |

**Max-of-local Lt.** 42 source-family/target pairs; max Lt distribution {2: 3, 3: 11, 4: 16, 5: 10, 6: 2}; bounds {4: 3, 5: 11, 6: 16, 7: 10, 8: 2}; status {'exhausted': 42}.

**Findings.**

1. **The type-simple BANC set is stable.** Against the old bodyId lane's type-simple subset: **4,839 common paths**, 0 old-only and 4429 new-only (the two Lt=6 pairs now have bound 8, so a longer simple path can enter). The new lane writes no bodyId CSV and has 0 revisiting rows.
2. **The grouped scoped production is complete on all three volumes.** FAFB 62,799 paths / 21 targets / 322.2s; MCNS 68,815 paths / 21 targets / 294.0s; BANC 9,268 paths / 21 targets / 432.1s. Every run reports `type_pruned_complete=true`, `filter_complete=true`, `scope_complete=true`, `validation_basis=layered_fwd_bwd`, `revisit_policy=simple`, `bodyId_paths=0`, and 42/42 pairs exhausted.
3. **The simple scope reaches every pair.** The common reference has 42 rows (R7/R8 × 21 targets), max Lt 6 and bounds [4, 5, 6, 7, 8]; status {'exhausted': 42}. Production uses per-volume local bounds: FAFB [4, 5, 6, 7]; MCNS [4, 5, 6, 7]; BANC [4, 5, 6, 7, 8]. The earlier common-max bound 8 made FAFB/MCNS enumerate beyond their local Lt5 and hit the 2M walk cap.
4. **No realization envelope remains.** The old `78622540` pilot's 9239 truncated realizations at envelope 100 are historical. The layered lane has no envelope, no sampled witness columns and no `realization_truncated` field; completeness is the enumeration plus a layered verdict per walk.
5. **Policy: type-simple only.** `--type-revisit-policy simple` excludes the revisiting paths (BANC's earlier bounded-revisit run had 3,399 revisiting rows). This is a deliberate smaller universe; `chain_revisit` must be false on every accepted row.
6. **The scope is not a density control.** The production union is **139,714 native-label paths** (26 exact native paths in all three), far above the global-bound 1 % lane. A display cap is still required; `94` keeps the top-3 per source-target pair within Lt/Lt+1 plus all conserved paths.
7. **Memory is bounded, CPU is the cost.** The old-lane FAFB/MCNS runs reached 38.8/31.5 GB footprints and were killed; the layered lane stays under ~11 GB. The type-simple discovery still takes minutes to tens of minutes; FAFB remains the slowest volume.
8. **History.** The native-source and grouped-discovery pilot rows in this table are retained as provenance for the 2026-10-22 scope work; their capped/no_path counts are not the layered production result.

**NT fix.** `86e70a92` aggregates NT over the effective label and gives MCNS R7/R8 histamine on all 51 source edges; path and edge metrics are unchanged. The DROCAT-level metadata contract is requested in `DROCAT_issue_labelmapper_group_nt.md`.
**Decision.** The type-simple grouped-source per-pair scope is verified and complete at per-volume local Lt+2 on DROCAT `efad4b43`; the common max-of-local table remains the display reference. `94` uses the scoped runs for a sparse top-3 coverage display; the global-bound `89` lane remains the article reference and needs its own layered-lane rerun.
