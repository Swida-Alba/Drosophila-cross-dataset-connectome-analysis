# 2026-10-27 — APDN3's four MCNS subtypes: within-subtype similarity and a standalone crop deck

## Question

Using the four APDN3 subtypes annotated in the male-CNS — CL125, PLP080, SLP249 and SLP250 — measure the within-subtype bodyId Jaccard and vector_v2 morphology similarity, the bodyId-averaged intra-APDN3 similarity, and render the four subtypes in MCNS, FAFB and BANC with the validation deck's four crop schemes (`mesh`, `population`, `skeleton`, `block-wide`) as a standalone A4-portrait PPTX.

## Inputs

- `data/profiling_and_comparison/standalone_type_comparisons/connectivity/APDN3/profiling_MCNS_FAFB_BANC_APDN3_20261018_215259` — 12 APDN3 profiles per volume, intra bodyId Jaccard `bodyid_similarity_jaccard_overall.csv`, and the type-average diagonal.
- `data/profiling_and_comparison/morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_APDN3_DN1a_DN1pA_etc_20261021_161936` — intra `bodyid_similarity_vector_v2.csv` and the MCNS→FAFB / MCNS→BANC `morph_bodyid_matrix.csv` cross blocks (the 2026-10-21 clock-midline run).
- `records/2026-10-09_type_mapper-cropping-midline-test/midline_measurement.json` — template bbox, midline and crop fractions for all three volumes.
- `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet` — FAFB's own native labels from `additional_type(s)`; the 12 APDN3 bodies carry SLP249, PLP080, `LMTe01, CL125` or `LTe71, SLP250`.
- FAFB vector_v2 cache rebuilt with the clock-population gap midline **531,828 nm** (DROCAT `17483281`, meta source `override`); the previous 523,665 nm cache is archived under `cache/flywire_FAFB_v783/find_similar/morphology/archive_20261021_v7_midline523665/`.
- `data/clock_validated_31types/type31_palette.csv` — APDN3a–d subtype colours.

## Method

### Subtype definitions

MCNS's native `neuron_type` supplies the four classes: CL125 (4), PLP080 (2), SLP249 (4), SLP250 (2).

### Assignment of FAFB and BANC bodies

The mapper is type-level, so each FAFB/BANC APDN3 body was assigned to the subtype with the highest mean cross-dataset expanded-type Jaccard to that subtype's MCNS members (`ProfileComparator.expanded_type_jaccard`, direction `both`, 2-hop expansion of untyped partners). No ties; leave-one-out over the MCNS members changes none of the 24 assignments. Morphology is corroboration only: vector_v2's own argmax is recorded and agrees on 20/24. FAFB's native labels are the index's `additional_type(s)`, and they name the assigned subtype for 12/12 bodies. BANC's native labels were not used to assign; all four LMTe01 land in CL125 and the one LTe71 in SLP250.

### Similarity

`J` = bodyId Jaccard of the APDN3 standalone run (both directions). `V2` = bodyId vector_v2 morphology cosine from the 2026-10-21 clock-midline suite. A subtype mean averages every within-subtype pair; the whole-APDN3 row averages all 66 within-type pairs and equals the diagonal of `type_avg_bodyid_similarity_jaccard_overall.csv` on all three volumes (gated).

## Palette update (2026-10-27)

The four subtype scenes now use the strengthened type31 palette instead of the
single `#9edae5` hue: CL125 `#B2182B`, PLP080 `#D01C8B`, SLP249 `#F46D43`,
SLP250 `#762A83`. Pages 2–5 and previews 2–5 were rerendered; pages 1, 6 and 7
are unchanged. Deck: 7,900,382 B, sha256 `4daeca017d0e…`.

## Results

| dataset | subtype | n | pairs | Jaccard mean ± SD | vector_v2 mean ± SD | J range |
|---|---|---:|---:|---|---|---|
| MCNS | CL125 | 4 | 6 | 0.460 ± 0.076 | 0.873 ± 0.041 | 0.362–0.564 |
| MCNS | PLP080 | 2 | 1 | 0.545 (1 pair) | 0.667 (1 pair) | 0.545–0.545 |
| MCNS | SLP249 | 4 | 6 | 0.653 ± 0.047 | 0.805 ± 0.070 | 0.614–0.732 |
| MCNS | SLP250 | 2 | 1 | 0.703 (1 pair) | 0.872 (1 pair) | 0.703–0.703 |
| MCNS | APDN3 (all) | 12 | 66 | 0.195 ± 0.205 | 0.588 ± 0.159 | 0.030–0.732 |
| FAFB | CL125 | 4 | 6 | 0.513 ± 0.092 | 0.804 ± 0.083 | 0.385–0.610 |
| FAFB | PLP080 | 2 | 1 | 0.618 (1 pair) | 0.618 (1 pair) | 0.618–0.618 |
| FAFB | SLP249 | 4 | 6 | 0.633 ± 0.081 | 0.723 ± 0.157 | 0.565–0.744 |
| FAFB | SLP250 | 2 | 1 | 0.565 (1 pair) | 0.756 (1 pair) | 0.565–0.565 |
| FAFB | APDN3 (all) | 12 | 66 | 0.202 ± 0.202 | 0.591 ± 0.141 | 0.047–0.744 |
| BANC | CL125 | 4 | 6 | 0.383 ± 0.057 | 0.604 ± 0.259 | 0.333–0.485 |
| BANC | PLP080 | 2 | 1 | 0.340 (1 pair) | 0.821 (1 pair) | 0.340–0.340 |
| BANC | SLP249 | 4 | 6 | 0.330 ± 0.103 | 0.674 ± 0.147 | 0.224–0.511 |
| BANC | SLP250 | 2 | 1 | 0.312 (1 pair) | 0.825 (1 pair) | 0.312–0.312 |
| BANC | APDN3 (all) | 12 | 66 | 0.146 ± 0.120 | 0.570 ± 0.195 | 0.017–0.511 |

Assignment counts: FAFB {'SLP249': 4, 'CL125': 4, 'PLP080': 2, 'SLP250': 2}; BANC {'SLP249': 4, 'CL125': 4, 'PLP080': 2, 'SLP250': 2}. Every subtype mean clears its volume's whole-APDN3 Jaccard average (0.146–0.202). The widest subtype vector_v2 spread is BANC CL125 (0.285–0.857, mean 0.604); FAFB SLP249 spans 0.553–0.978 (mean 0.723), and its Jaccard pairs stay 0.565–0.744.

## Deck

- `figures/type_mapper-apdn3-subtype-crops.pptx` — 7 A4-portrait pages: a summary table and chart, one page per volume (4 subtype rows × 4 crop columns), a compact 3 × 4 block-wide contact sheet whose cells list `bodyId (native type)`, a per-bodyId averages page, and an assignment-evidence page. 48 volume-row crops, 12 repeated block crops on the contact sheet, and the summary chart.
- Previews `figures/type_mapper-apdn3-subtype-crops/{1..7}.png`; tracked tables and the summary chart under `figures/apdn3_subtype_crops/`.
- Render: `data/processed/type_mapper-apdn3-subtype-deck-20261027_colors` scenes; DROCAT skeleton backend, viewport 1600x900, scale 2, tube mode, neuron alpha 0.8, the four APDN3 subtype colours from `type31_palette.csv`, native brain mesh.
- Each subtype is one scene with its members as layers sharing one legend name, so the exporter collapses them into one profile while every neuron keeps its colour.
- All four columns are crops of that same rendered scene. `mesh` is `05.content_bbox`; `population` and `block-wide` are the measured volume fractions; `skeleton` is the image's own skeleton ink plus 2% of the source image, with the mesh kept.
- The population and block-wide frames use `midline_measurement.json`; APDN3 is in `block-wide`.

## Gates — all green

1. Four MCNS subtypes, all 12 bodies covered, every subtype at least two members.
2. One argmax per target, no tie; leave-one-out stable 24/24.
3. Both within-subtype matrices carry exactly the 12 assigned bodyIds per volume.
4. Every scene certifies its own `render_params.json` (dataset, layer count, alpha 0.8) and exports one front profile; midline drift is inside the 6 px floor.
5. Core and mesh-subtracted arbor boxes sit inside the population and block crops after clamping; every crop is at least 50×50 px; skeleton ink stays under 10% of the template mask (guide §1).
6. The four subtypes of a volume have distinct crops in every scheme and share one mesh anchor.
7. The saved deck has 7 pages, every volume page has 16 pictures, the block matrix has 12, `05.check_geometry` is clean, and every preview is above 50 KB.

## Caveats

- FAFB/BANC membership is an inferred transfer of MCNS cell-type names, not an independent annotation. Connectivity assigns; morphology corroborates.
- The within-subtype values are conditional on that assignment. A morphology-primary partition gives FAFB Jaccard CL125 0.308 / PLP080 0.259 / SLP249 0.644 / SLP250 0.097 and BANC CL125 0.244 / PLP080 0.103 / SLP249 0.256 / SLP250 a singleton — lower coherence and no 2-member BANC SLP250.
- FAFB's population and block-wide frames are nearly coextensive (the left edge differs by ~1 px), so those two columns show almost the same crop by construction.
- FAFB's vector_v2 cache now uses the clock-population gap midline 531,828 nm; the previous 523,665 nm side estimate is archived. The rebuilt cache raises FAFB whole-APDN3 V2 from 0.373 to the value in the table above.
- The J values come from the 2026-10-18 APDN3 standalone run; V2 from the 2026-10-21 clock-midline suite. The floor tests' vector series were not rebuilt.
- The V2 suite is vector_v2-only; NBLAST was not rerun. The previous both-method suite remains the NBLAST source.
- This deck and its tables ran on clean DROCAT `17483281`; the V2 suite was rerun on the same clean tree after the FAFB clock-midline cache rebuild. The J values come from the 2026-10-18 APDN3 standalone run and do not depend on the vector cache.
