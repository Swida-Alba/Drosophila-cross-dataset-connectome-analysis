# 2026-10-21 — vector_v2 morphology suite after the FAFB clock-midline cache rebuild

## Question

Why is FAFB's APDN3 vector_v2 lower than MCNS/BANC, and does the refined midline change it? The FAFB cache's side estimate came from a 200-neuron whole-brain sample and stored **523,665 nm**; the clock population's own gap midline is **531,828 nm** (`36_symmetry_per_type.py`, gap 143,608 nm). Rebuild the FAFB cache on that plane and rerun the suite.

## Inputs and cache

- DROCAT `17483281` adds the explicit `midline_x` / `reflect_side` override to `SkeletonVectorCacheV2` and `find_similar_dataset_cache_v2`; the plane is persisted as `spatial_midline_source: override`.
- The previous FAFB cache (523,665 nm) is archived at `cache/flywire_FAFB_v783/find_similar/morphology/archive_20261021_v7_midline523665/`.
- Rebuilt cache: **1,742 rows** (1,500 bundle sample + 242 FAFB clock neurons), bounds from the bundle, midline **531,828 nm**, reflect side **right**, whitener refit.
- Suite: `analysis/55_morphology_clock_comparison.py --stamp clock_midline_v8_v2 --method vector_v2`; output `data/profiling_and_comparison/morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_APDN3_DN1a_DN1pA_etc_20261021_161936/`.

## Results

| dataset | APDN3 subtype | V2 before (523,665 nm) | V2 after (531,828 nm) |
|---|---|---:|---:|
| MCNS | CL125 / PLP080 / SLP249 / SLP250 | 0.873 / 0.667 / 0.805 / 0.872 | unchanged |
| FAFB | CL125 | 0.598 | **0.804 ± 0.083** |
| FAFB | PLP080 | 0.331 | **0.618** (one pair) |
| FAFB | SLP249 | 0.397 ± 0.422 | **0.723 ± 0.157** |
| FAFB | SLP250 | 0.357 | **0.756** (one pair) |
| FAFB | APDN3 (all) | 0.373 ± 0.250 | **0.591 ± 0.141** |
| BANC | CL125 / PLP080 / SLP249 / SLP250 | 0.604 / 0.821 / 0.674 / 0.825 | unchanged |

FAFB APDN3 cross-side similarity rises from 0.235 to **0.562** (same-side 0.625), so the previous low values were the midline, not the anatomy: the 523,665 nm plane left right arbors under-reflected. FAFB SLP249's vector_v2 pair range narrows from 0.097–0.969 to **0.553–0.978** (mean 0.723); Jaccard is unchanged (0.565–0.744). The subtype assignment is unchanged (connectivity assigns); morphology's own argmax now agrees on 20/24 bodies rather than 18/24.

## Gates — all green

`[55] ALL GATES GREEN`; six ordered cross pairs; 441/441 label cells carry member pairs; intra bodyId matrices square over the settled members; the suite is `vector_v2` only. The APDN3 deck's rebuild gates (assignment, LOO 24/24, scene certification, containment, crop rules) are in `records/2026-10-21_type_mapper-apdn3-subtype-crops/record.md`.

## Caveats

- The suite is **vector_v2 only**; NBLAST was not rerun. The previous both-method suite (`..._20261020_212314`) remains the NBLAST source.
- The floor tests and the 21-type vector pages were **not** rebuilt; their vector series still carry the old cache. The APDN3 deck and its tracked tables are the regenerated deliverables.
- The 531,828 nm plane is the clock population's gap midline, not a whole-brain plane; it is the right frame for clock morphology comparisons, which is the population this suite scores.

## Update — 2026-10-22

The APDN3 deck now takes FAFB's native labels from the index's `additional_type(s)`.
For these 12 bodies they read SLP249, PLP080, `LMTe01, CL125` or `LTe71, SLP250`,
and they name the deck's connectivity-assigned subtype for **12/12**. No value in
this suite changed: the subtype rows above keep the same assignment and the same
V2 matrices. Deck record: `records/2026-10-22_type_mapper-apdn3-subtype-crops/`.
