# DROCAT status check — clock paths  (2026-10-25)

**Status.** HEAD `495a6ac5` on `v4.5.0`; 0 commits in
`495a6ac5..HEAD`; origin remains `9466baa4` (local ahead 5).
The working tree has 95 modified files (dirty). An older sibling
commit `86e70a92` (2026-10-23) exists off `efad4b43`, not on v4.5.0;
it is not used by the clock-path runs.

**Relevant diffs.** `route_plan.py` changes only `_record_scope_pair_mass`
(deduplicated selected edge mass), which feeds `route_connection_type.csv`,
not `route_paths_type.csv`, top-k selection or path weights. The
`type_resolver.py` change is in `expand_profile_types`;
`canonical_merge_key` is unchanged. `coana.py` and
`comparison_analyzer.py` are not imported by the typed-lane driver;
`vispath.py` changes only heatmap custom range handling.

**Parity.** A clean detached worktree at `495a6ac5` reran the
type-level FAFB input production. It produced **404,894** paths with the
same path set, identical `min_ratio_adj`, `min_weight`, length and
`chain_revisit=0` as the dirty-tree table. Evidence:
`data/clock-paths/modules/tables/drocat_status_parity.csv`.

**Conclusion.** The dirty DROCAT tree does not change the clock-path
results. The 2026-10-25 type-level records were produced while the tree
was dirty, so they are not quotable by §5; a clean-worktree rerun is
needed only to clear provenance, not to change numbers.
