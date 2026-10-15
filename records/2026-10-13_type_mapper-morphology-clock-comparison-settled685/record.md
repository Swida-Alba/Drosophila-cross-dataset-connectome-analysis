# 55 — the morphology half re-run on the clean head: every score reproduces, only FAFB's null bars moved

**Date**: 2026-10-13 13:56 → 14:11 · **Script**: `analysis/55_morphology_clock_comparison.py --stamp settled685 --phase both` ·
**DROCAT**: head `78ffc8e7969cf64876a323bc9d9e0c7aee48b1b3` on `v4.5.0`, **`drocat_dirty: false`** ·
**Grade**: **quotable** — `54`'s connectivity half and this half now tie to the same commit.

## Question

The 2026-10-11 generation (`…_13552x`, `…_135529`) ran on `35670a2b` **dirty** — dirty in the
Cross-Dataset **Paths** lane only, with the read path (`morphology_comparison.py`,
`comparison/morph_cross_dataset.py`, `utils/label_utils.py`) already committed at `91febbf`/`c19276a`.
§5 grades the folder "a working record" regardless of *which* files were dirty. This pass re-drives
the same two backends on a clean head and asks what actually reproduces.

## Drive — unchanged

Intra: one `MorphologyProfileComparer.run()` per volume, `custom_mapping_file` + `label_mapping_file`
= `53`'s map, method `vector_v2` only, `max_members_per_type 50` / `max_total_neurons 300`,
BANC's provisional-scores warning gated present. Cross: ONE `CrossDatasetMorphComparer.run()` over
all three volumes, the **685 bodyIds as the query**, `null_k 200`, `visualize = False`, all six
ordered pairs, plus `55`'s own `derived_label_level/` label-mean view.

## Deliverables (all gates green)

| folder | contents |
| --- | --- |
| `morphology_comparison_MCNS_…_20261013_135617/` (245 members), `…_FAFB_…_135619/` (242), `…_BANC_…_135620/` (198) | `group_level/group_similarity_vector_v2.csv` 21 × 21, `bodyid_level/bodyid_similarity_vector_v2.csv` N × N label-axed, `members.csv` with its `label` column, `user_warning_notes.txt`, `report.html` |
| `morph_cross_MCNS_FAFB_BANCv888_…_20261013_135622/` (141 MB) | `overview.csv` (+ `label`), `members_summary.csv` 245/242/198, per ordered pair `results/{morph_type_matrix, morph_labeltype_matrix, morph_bodyid_matrix, morph_bodyid_scores.csv, null_baseline.json}`, `derived_label_level/` 6/6 |

Headline readings unchanged: intra label cohesion medians MCNS 0.633 / BANC 0.679 / FAFB 0.522;
cross matched-label `l-CPDN3` still the most shape-conserved label in all six pairs; every
`morph_labeltype_matrix` still equals `55`'s independently derived label means at the published
4-decimal precision.

## The determinism witness — 32 of 52 pinned core files byte-identical, and the split is meaningful

Against the pinned `records/2026-10-11_…morphology…` manifest:

- **Intra, all three volumes**: the three *data* files (`group_similarity_vector_v2.csv`,
  `bodyid_similarity_vector_v2.csv`, `members.csv`) are **byte-identical**; the three that differ
  are `parameters.json`, `README.txt` and `user_warning_notes.txt`, and the only content difference
  is the 2026-10-11 folder rename leaking into a provenance string (`…_clock_production/data/…` →
  `…/clock-production/data/…`). Measured by `diff`, not assumed.
- **Cross**: 29 of 34 identical. Every scored artifact — all six `morph_bodyid_matrix.csv`,
  `morph_type_matrix.csv`, `morph_labeltype_matrix.csv` and all six `derived_label_level/` CSVs —
  is byte-identical. In the two differing `morph_bodyid_scores.csv` (the pairs **into FAFB**) the
  `source/target_bodyId` keys and the **`morph_v2` score column are identical (max |Δ| = 0)**;
  only `null_p95` (59,290 / 59,290 rows and 47,916 / 47,916) and the derived `above_baseline`
  flag moved. `overview.csv` differs in exactly its two `…→FAFB baseline_p95` columns — every
  `best_target` column is identical.

## Why the null bars moved, read out of the source and the cache

`null_sample()` seeds per **dataset name** (`morph_cross_dataset.py:350`, crc32 of
`drocat-morph-null|<dataset>`), so the same seed is used every run — but the seed indexes a
**universe** that is `dataset_bodyids()` narrowed to locally cached skeletons when the narrowed
set reaches `null_k` (`:369-377`). The pool is therefore a function of the machine's cache state,
not of the commit. Cache census: `cache/flywire_FAFB_v783/skeletons/` gained 15 files and its
`find_similar/` 4 files on **2026-10-11**, i.e. after the 13:55 pass it is compared against;
MCNS (4,120) and BANC (5,942) skeleton caches are untouched since before 10-10. Exactly the two
pairs whose *target* is FAFB moved; `FAFB_to_MCNS` and the other three are unmoved (measured
0 / 245 queries differing).

Direction matters for reading: the FAFB bars got **higher**, not noisier — per-query p95 rose by
a mean +0.155 (MCNS→FAFB, 245/245 queries) and +0.133 (BANC→FAFB, 198/198), so 12,124 and 7,968
pairs respectively dropped below their bar while only 31 and 68 rose into it. The 10-11 record's
"BANC→MCNS sits AT its null p95 (0.291 vs 0.350)" is unaffected — that bar belongs to a pair whose
target is male-CNS and it did not move.

## Decisions

- The `…→FAFB` **null-column** readings of the 2026-10-11 pass are superseded; the **scores** are
  confirmed unchanged, so no shape claim in this repo moves. Both generations archived together
  under `archive/2026-10-13_superseded/141553/data/profiling_and_comparison/` (52 tracked files as
  `git mv` renames, renders beside them).
- A cross-dataset **null bar is not a citable number across time** on this toolkit: the run
  publishes `null_k` but not the sampled bodyIds, so a reader cannot reconstruct which pool a bar
  came from. Recorded here as the reason the `above_baseline` column is never cited in a figure;
  the `morph_v2` scores and the label matrices are.
- `55` needs no script change — its gates all passed on the new folders as written.

## Next steps

- If the article ever needs a *reproducible* null bar, the fix is DROCAT-side: pin the sampled
  bodyIds into `parameters.json`/`null_baseline.json`. Not this repo's to make (§1); worth an
  issue report beside `DROCAT_issue_tier0_plus_label_anchors.md` if the user wants it filed.
- Same for `54`'s finding that `type_avg_bodyid_similarity_rank_corr_*` is not a fold of its own
  matrix — measured in `records/2026-10-13_type_mapper-intra-vs-inter-similarity-settled685/`.
