# 55 — the clock populations' morphology compared, within and across all three volumes, on the settled-type label map

**Date**: 2026-10-10 · **Script**: `analysis/55_morphology_clock_comparison.py` ·
**DROCAT**: `5cded7d8` (`drocat_dirty: true` — working record, §5)

## Question

The user asked to drive **UI > Similarity > Morphology > Comparison**,
inter- and intra-dataset, with the clock neurons' label mapping — the shape
half of `54`'s connectivity question, on the same settled 685-neuron
population and the same `LabelMapper_clock_FAFB-MCNS-BANC.json` vocabulary.

## Run

- **Intra-dataset** — one `MorphologyProfileComparer.run()` per volume with
  the label map as `custom_mapping_file` (rows = the 21 settled labels,
  forces aggregation `custom`), method `vector_v2` (the Find-Similar space;
  NBLAST is intra-only and not run), `max_members_per_type 50` (largest
  label: male-CNS `s-CPDN3D` 39), `max_total_neurons 300` (largest
  population: 245), heatmaps on, caches on. Run folders
  `data/profiling_and_comparison/morphology_comparison_{MCNS,FAFB,BANC}_…`:
  `group_level/group_similarity_vector_v2.csv` (21 × 21),
  `bodyid_level/`, `members.csv`, `user_warning_notes.txt`, `report.html`.
- **Cross-dataset** — ONE `CrossDatasetMorphComparer.run()` over all three
  volumes (the panel's own 3-dataset dispatch), the 685 bodyIds as the
  query (bodyId tokens resolve dataset-locally, so each volume contributes
  exactly its settled population), `null_k 200` seeded random targets per
  ordered pair, `visualize = False` (matrices are the deliverable; scenes
  belong to the visualization scripts), heatmaps on. Run folder
  `data/profiling_and_comparison/morph_cross_MCNS_FAFB_BANCv888_…_20261010_225318`
  (157 MB): `overview.csv`, `members_summary.csv`, per ordered pair
  `<SRC>_to_<TGT>/results/{morph_type_matrix.csv, morph_bodyid_matrix.csv,
  morph_bodyid_scores.csv, null_baseline.json}` (6 pairs), `report.html`.
- **Derived label view** — the bodyId matrix is the scored primitive, so
  the script additionally writes `derived_label_level/<pair>_label_mean_vector_v2.csv`:
  each ordered pair's bodyId scores averaged over the label map's member
  pairs (21 × 21, all **441/441** cells covered on every pair — every label
  is populated in every volume). Marked derived; never citable as the
  backend's own output.

## Main results

- **Intra (label cohesion, the group matrices' diagonal)**: median
  within-label `vector_v2` — male-CNS 0.633 (weakest label `DN1pB` 0.363),
  BANC 0.679 (weakest `s-CPDN3D` 0.418), FAFB 0.522 (weakest `5th-LNv`
  0.151 — v783 annotates two `5th-LNv`, and they are not shape-neighbours);
  off-diagonal medians 0.099 / 0.128 / 0.213, so the labels are
  morphologically coherent relative to their volumes' background.
- **Cross (matched-label diagonal of the derived matrices, against the
  pair's null)**: `l-CPDN3` is the most shape-conserved clock label in
  **all six** ordered pairs (0.479–0.739). Matched-label medians
  MCNS→FAFB 0.353 (null p95 median 0.161), FAFB→MCNS 0.437 (0.370),
  MCNS→BANC 0.347 (0.275), BANC→MCNS 0.291 (0.350), FAFB→BANC 0.317
  (0.281), BANC→FAFB 0.300 (0.169) — the BANC→MCNS pair sits AT its null,
  the two pairs into FAFB are the clearest above theirs. A→B ≠ B→A by
  design (each direction scores in a different render frame with a
  different whitening basis — the backend's own disclosure, now measured).
- **Members re-measured**: `members_summary.csv` totals 245 / 242 / 198
  (gated equal to the label map), every queried member scored — the
  intra `members.csv` carries no `no vector` row on any volume.

## Decisions

- **`visualize=False` on the cross run**: the overlay scene is fail-soft
  extra weight (21 types × 3 volumes × 3 members), and this operation's
  question is the matrices; the record cites the numbers, not a scene.
- **BodyId query for the cross run rather than type names**: type names
  resolve per dataset against NATIVE names (BANC's `DN1pC` is `SMP530`),
  while bodyIds pin the exact settled populations; the label alignment is
  then derived, not hoped for from the backend's native type folding.
- **One method, both phases**: `vector_v2` is the only scorer defined
  cross-dataset, so running it intra too keeps the three intra matrices
  and the six pair matrices on one scale. NBLAST intra is a possible
  extension, not a gap.

## Gates (all green)

`54`'s label-map gate (member sets reproduce 242/245/198, 685 unique);
each intra run at the custom level with 21 label rows and per-group
compared counts equal to the map; BANC's run carries the documented
provisional-scores warning in `user_warning_notes.txt`; the cross run
writes all SIX ordered pairs with a `null_baseline.json` each;
`members_summary.csv` re-measures 245/242/198.

## Grade

**Working record, not yet quotable**: `drocat_dirty: true` on DROCAT
`5cded7d8` (the tree the sibling banc03 deck pass shares; BANC's
vector-quality validation is also still pending toolkit-side — the
provisional warning is why BANC's numbers carry the caveat in the figure).
Per §5, repeat on a committed DROCAT before quoting in the article.

## Third pass (2026-10-11 13:55) — moved to its own record

The LabelMapper-axes re-run is date-keyed 10-11: see `records/2026-10-11_type_mapper-morphology-clock-comparison-settled685/` (the 10-10 generation and one refused pass archived at `archive/2026-10-11_superseded/144900/`). The passes below are 2026-10-10.

## Second pass, same evening (23:42) — the bodyId level, made explicit

The user asked for the deliverables to "include the bodyId-level data". This
one already did — the bodyId × bodyId matrix is the scored primitive both
backends aggregate from — so the pass **re-certified instead of re-ran**:
`55` gained `--verify-only` plus two new per-neuron gates, and the gates ran
green over the live folders with no number moving —

- every intra `bodyid_level/bodyid_similarity_vector_v2.csv` is square over
  EXACTLY that volume's settled members (245 / 242 / 198, tree-legend axis
  labels parsed back to bodyIds — an unknown id refuses);
- every cross `morph_bodyid_matrix.csv` is exactly |source| × |target|
  settled members (e.g. `MCNS_to_FAFB` 245 × 242, `FAFB_to_BANCv888`
  242 × 198).

`run_manifest.json` was republished with `verify_only: true`, the new gate
list and `same_folder_previous_run` (the first pass's manifest preserved as
a sidecar); the run folders, their bytes and the tracked results core are
unchanged. For the connectivity half — which HAD skipped its bodyId level —
see `54`'s second pass in its own record.

## Next steps

- If the article wants the claimed-pair reading (FAFB neuron vs its
  claimed target, not label means), the per-pair `morph_bodyid_scores.csv`
  already carries every scored neuron pair — a join against `15`'s pair
  tables, no new render.
