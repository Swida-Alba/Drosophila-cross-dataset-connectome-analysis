# vector_v2 midline fix — DROCAT change, FAFB cache rebuild, morphology rerun

**Date**: 2026-10-20 20:05 → 20:48 · **Status**: **applied**; new caches,
morphology suite and bodyId vector pages regenerated. · **DROCAT**:
`bc5646c161ca61acbebbf6c4c8fab564b768b66c` on `v4.5.0`,
**`drocat_dirty: true`** — a parallel session has unrelated edits in the
shared worktree; `src/morphology.py` is the committed file above. Not a
quotable clean-tree result until the shared tree is cleaned.

## Question

The pilot (`2026-10-20_type_mapper-vector-v2-midline-pilot`) found that
vector_v2's lateral plane was the midpoint of a sampled population bbox,
which on FAFB was 5.04% of the x span left of the bilateral centroid
midpoint; FAFB L/R homologs averaged 0.286 under the old cache. Implement a
side-based midline and side-based reflection in DROCAT, rebuild the FAFB V2
cache, and rerun the morphology suite and bodyId vector pages.

## DROCAT change (`bc5646c1`)

`src/morphology.py`:

- **`side_midline(centroids, sides)`** — midpoint of the median centroid x
  of annotated left/right neurons; returns the high-x (reflect) side and
  counts; `None` below 5 observations per side.
- **`vectorize_neuron_v2(..., midline_x=None, reflect=None)`** — explicit
  plane and side override; the default remains the bbox/centroid rule.
- **`SkeletonVectorCacheV2.spatial_midline()`** — samples up to 200 cached
  skeletons (FAFB falls back to the healed bundle), computes the bilateral
  estimate, and persists `spatial_midline_x`, `spatial_midline_source`,
  left/right medians/counts and `spatial_reflect_side` in `meta_v2.json`.
  The side estimate is used only when it differs from the bbox midpoint by
  **≥2% of the x span**; otherwise the bbox is kept (it already agrees).
- Reflection is now by annotated side (centroid fallback), passed to both
  file and bundle workers; V2 cache schema bumped to **7**.
- `_dataset_soma_side_map` now reads BANC's `Soma side` column.
- Tests: 52 passed in `tests/core/test_morphology_v2.py` (new estimator and
  explicit midline/reflect tests).

Estimator output on the rebuilt caches:

| volume | midline | source | reflect side | L/R sample | cache rows |
|---|---:|---|---|---:|---:|
| MCNS | 48,263 | bbox (side estimate within 2%) | left | 95/76 | 4,550 |
| FAFB | 523,665.5 | side | right | 106/94 | 1,742 |
| BANCv888 | 473,443.1 | side | left | 85/108 | 6,139 |

## Cache cleanup

The three FAFB skeleton V2 files and their metadata/whitener were moved to
`cache/flywire_FAFB_v783/find_similar/morphology/archive_20261020_v6_midline/`
(parquet, pending, meta, whitener). The FAFB mesh/V1/render sidecars were
left alone. The schema bump also rebuilt the MCNS and BANC skeleton V2
caches; their old files were not separately archived. This refresh changed
their populations (MCNS 3,515 → 4,550 rows; BANC → 6,139) and refit their
ZCA whiteners, so their matrices changed **in addition to** the midline
effect. MCNS's own midline source stayed `bbox`.

## Morphology rerun

`analysis/55_morphology_clock_comparison.py --stamp midline_v7` wrote
`morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_..._20261020_200714/`
(204 MB, all intra + six ordered cross pairs), and all suite gates passed.
Record folder:
`records/2026-10-20_type_mapper-morphology-clock-comparison-midline_v7/`
(manifest/provenance only).

Six-label bodyId matrix changes, old (2026-10-18 run) → new, aligned by
bodyId and native-subtype L/R pairs:

| volume | L/R mean old → new | mean abs matrix Δ | note |
|---|---:|---:|---|
| MCNS | 0.569 → 0.614 | 0.064 | midline unchanged; cache population/whitener refresh |
| FAFB | 0.283 → 0.842 *(invalid; see correction)* | 0.371 | zero-spatial fetched rows, not the midline |
| BANC | 0.543 → 0.600 | 0.102 | side midline (473,443) + refreshed cache |

The new BANC axes stamp the curated soma side into labels
(`bodyId_label(native_L/R)`); 73 maps them back to the Jaccard page's
canonical `bodyId_label(native)` labels by bodyId.

The controlled pilot remains the clean comparison of the midline itself
(same old cache/whitener): FAFB 0.286 → 0.766, MCNS unchanged, BANC +0.009.
**Correction (2026-10-20 21:37).** The FAFB 0.842 was produced by a
cache build-order bug: fetched FAFB rows were vectorized before bounds existed
and stored zero histograms/profiles, which became a constant standardized
block (cosine 1.0) for every pair. DROCAT `98baf29` fixes the bounds order and
the cache was rebuilt. Corrected six-label FAFB: raw mean **0.237**, L/R
**0.423** (old 0.293); it is now below MCNS/BANC. The controlled pilot
(0.286 → 0.766 on the old cache/whitener) remains the midline-only evidence.
See `2026-10-20_type_mapper-vector-v2-zero-spatial-fix/`.

## BodyId vector pages

`73 --stages vector,vectorz` regenerated the three
`bodyid_vector_v2_apdn3_cpdn3ae/` raw pages and the three row-normalized
pages from the corrected `midline_v7c` run; all 18 gates green. Each type
remains contiguous, the axis orders are metric-specific, the BANC labels are
canonicalized, the ramps and 285/305 margins are unchanged. FAFB's corrected
six-label range is −0.346…0.969 (raw mean 0.237), and the raw page renders
without the inflated background. The row-normalized pages are additive.

## Caveats / next

- The shared DROCAT tree is dirty from a parallel session, so this is a
  working result, not a quotable one. `morphology.py` is committed at
  `bc5646c1`.
- MCNS/BANC changed beyond the midline because the cache rebuild discovered
  more skeletons and refit the whitener. The pilot's controlled comparison
  is the midline-only evidence; the new suite is the operational result.
- The floor tests (`71`) and the floor/group vector_v2 series in `73` were
  **not rerun**; they still use the 2026-10-18 morphology matrices. A full
  71 + 73 floor rebuild is required before quoting the vector_v2 floor
  results on the new cache.
- The old morphology run (2026-10-18) remains on disk as the historical
  generation; the 2026-10-20 run is current.

## Files

- DROCAT: `src/morphology.py`, `tests/core/test_morphology_v2.py` at
  `bc5646c1`.
- Cache archive:
  `cache/flywire_FAFB_v783/find_similar/morphology/archive_20261020_v6_midline/`.
- New morphology run:
  `data/profiling_and_comparison/morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_..._20261020_200714/`.
- Vector pages: `data/profiling_and_comparison/figures/bodyid_vector_v2_apdn3_cpdn3ae/`.
- `73` manifest: `records/2026-10-20_type_mapper-custom-figures/run_manifest.json`
  (merged into the 2026-10-19 record after this run).
