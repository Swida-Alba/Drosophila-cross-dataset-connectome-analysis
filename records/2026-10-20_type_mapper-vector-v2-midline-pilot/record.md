# vector_v2 midline/side pilot — APDN3 + s-CPDN3A-E bodyIds

**Date**: 2026-10-20 19:45 → 20:05 · **Status**: **pilot only** — read-only;
no cache, matrix, heatmap or page was modified. · **Script**: ad-hoc pilot
(`/tmp/vector_midline_pilot.py`, reproduced below in method form) ·
**DROCAT**: `4e1107dab8d2b7f18c431436faca1e0c25ae9b9d` on `v4.5.0`,
**`drocat_dirty: true`** — a parallel session has unrelated edits in the shared
worktree; the pilot read `src/morphology.py` whose sha256
`0d04119039d7f9fb362c2113d7b099735b171c8e2be7b364050855f67e26d5d2` is
byte-identical at `4e1107da` and `6e706d0e`. This is a **pilot, not a
quotable result**.

## Question

Does vector_v2's lateral normalization mis-handle the left/right axis for
the six APDN3 + s-CPDN3A-E labels, given that its "midline" is the midpoint
of a sampled population bounding box rather than an anatomical midline?

## Inputs

- The six-label bodyId populations from the 21-type profiling run:
  MCNS 171, FAFB 169, BANC 126 bodyIds.
- BodyId axis order and labels from
  `figures/bodyid_jaccard_apdn3_cpdn3ae/*_bodyid_order.csv`.
- Raw skeletons from the local skeleton caches: MCNS/BANC
  `skeletons/raw_skeletons`, FAFB `skeletons/cave_skeletons`.
- The stored matrix
  `morphology_comparison_.../intra_dataset/{MCNS,FAFB,BANCv888}/bodyid_level/
  bodyid_similarity_vector_v2.csv`.
- Cache V2 meta (`spatial_bounds`, `lateral_normalize: true`) and whitener.

## Method

The production baseline was reproduced exactly from the cache: raw 256-dim
rows → cache mean/std standardisation → cache ZCA whitener → shape/spatial
block cosine with weights **0.30 / 0.70**. The reproduced baseline matches
the stored matrix off-diagonals with **mean |Δ| 0.0 and Spearman 1.000** in
all three volumes, so the variants are on the same scale.

The current rule and three variants:

| variant | midline | which arbors are reflected |
| --- | --- | --- |
| `bbox_centroid` (current) | bbox midpoint | arbor centroid x > mid |
| `bbox_side` | bbox midpoint | annotated high-x side (centroid fallback) |
| `side_centroid` | side midpoint | arbor centroid x > mid |
| `side_side` | side midpoint | annotated high-x side (centroid fallback) |

The **side midpoint** is `0.5 * (median centroid_x of L + median centroid_x
of R)`; the high-x side is whichever annotated side has the larger median.
L/R homology uses the native label with its `_L`/`_R` suffix stripped, so
pairs are same-settled-type, same-native-subtype. Same-side pairs are the
L×L and R×R pairs in the same native groups.

## Results

### Midline and side audit

| volume | n | bbox mid | side mid | Δ (% x span) | high-x side | current reflections | annotated-side mismatches | within 5% of bbox mid |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| MCNS | 171 | 48,263 | 48,264 | +0.001% | L | 86 (all L) | 0 | 2.3% |
| FAFB | 169 | 490,938 | 531,645 | **+5.040%** | R | 87 (85 R + 2 L) | 2 | **17.8%** |
| BANCv888 | 120* | 493,187 | 483,682 | −1.115% | L | 63 (all L) | 0 | 0% |

\* BANC's six side-unannotated SMP217 neurons are excluded from side stats.

### Variant comparison (native-subtype L/R pairs)

| volume | variant | L/R mean | Δ L/R | same-side mean | within-type mean | Δ within | matrix Spearman | order adjacency |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MCNS | bbox_centroid | 0.56895 | — | 0.55396 | 0.46576 | — | 1.000 | 1.000 |
| MCNS | side_side | 0.56895 | +0.000002 | 0.55396 | 0.46575 | −0.000003 | 1.000 | 1.000 |
| FAFB | bbox_centroid | 0.28610 | — | 0.75438 | 0.52271 | — | 1.000 | 0.810 |
| FAFB | bbox_side | 0.28402 | −0.0006 | 0.76446 | 0.52594 | +0.0124 | 0.967 | 0.792 |
| FAFB | **side_centroid** | **0.76649** | **+0.48312** | 0.78525 | **0.74405** | **+0.23054** | 0.531 | 0.393 |
| FAFB | side_side | 0.76649 | +0.48312 | 0.78525 | 0.74405 | +0.23054 | 0.531 | 0.393 |
| BANC | bbox_centroid | 0.55021 | — | 0.56499 | 0.52132 | — | 1.000 | 1.000 |
| BANC | side_side | 0.55940 | +0.00919 | 0.58213 | 0.53432 | +0.01300 | 0.968 | 0.576 |

`order adjacency` is the fraction of consecutive pairs in the variant's
within-type average-linkage leaf order that are also consecutive in the
current order.

The FAFB **midline sweep** (reflect all R, 5,000-unit steps) is monotone up
to a broad peak at **535,000–540,000** (L/R 0.769–0.771, within
0.747–0.751), while the current bbox midpoint **490,938** sits on the steep
left slope (L/R 0.275, within 0.522). The side midpoint 531,645 is just
below the peak.

## Findings

1. **FAFB is materially wrong.** The sample-bbox midline is 5.04% of the x
   span left of the bilateral centroid midpoint. Under the current vectors
   FAFB L/R homologs average 0.286, less than half the same-side 0.754 —
   a red flag that is not plausibly biological. Correcting only the midline
   raises L/R to 0.766 (near same-side 0.785), raises within-type cohesion
   from 0.523 to 0.744, changes the matrix substantially (Spearman 0.531,
   median |Δ| 0.164) and the within-type order (adjacency 0.393).
2. **MCNS is already correct.** Its bbox midpoint coincides with the side
   midpoint to 0.001% of span; every variant is numerically identical.
3. **BANC is modestly affected.** The bbox midpoint is 1.12% of span right of
   the side midpoint; the correction raises L/R by 0.009 and within-type
   cohesion by 0.013, with matrix Spearman 0.968 and order adjacency 0.576.
4. **The reflection rule is not the main problem; the midline is.** At the
   correct midline, centroid and side rules are identical here. At the wrong
   midline, switching to a side rule only moves the two FAFB near-midline
   cases (and slightly lowers L/R because the wrong plane remains).
5. **The spatial block carries 70% of the score**, so this is not a
   cosmetic feature. The raw spatial cosine moves little (the 96-bin
   histogram is y/z-heavy and one-sided) but the whitened full-vector score
   moves a lot; the current FAFB L/R deficit is dominated by the offset.

## Limitations

- The side midpoint uses the same annotated sides used to evaluate L/R
  homology; it is a symmetry-plane estimate, not an independent biological
  measurement.
- BANC's six side-less neurons are excluded from the side-era statistics;
  they are still reflected by the centroid fallback.
- The stored whitener was fitted on the current features and is reused for
  variants. The final-score deltas are therefore indicative; the raw spatial
  cosine deltas are exact for the recomputed blocks.
- FAFB's L/R annotation is documented as opposite to the other datasets.
  A label swap leaves the side midpoint unchanged, but L/R pair naming
  remains label-dependent.
- This is the six-label bodyId level only; the full 21-type morphology suite
  was not re-scored.

## Recommendation

Do not interpret FAFB vector_v2 L/R comparisons or the current FAFB bodyId
vector order as biology until the midline estimator is fixed. MCNS is safe;
BANC should be rechecked after the fix.

Backend fix (DROCAT, new commit + cache rebuild):

1. Estimate `mid_x` from annotated sides (median L/R soma or arbor-centroid
   midpoint), or fit a symmetry plane; fall back to the bbox midpoint only
   when sides are unavailable.
2. Reflect by annotated side (centroid fallback), not by arbor centroid
   alone.
3. Persist `mid_x` and the `side_source` in cache meta and expose a
   `midline_x` override for datasets with a known brain-mesh midline.
4. Rebuild the V2 caches and rerun the morphology suite. Expect FAFB to
   change materially, MCNS not at all, BANC modestly. Then regenerate the
   bodyId vector pages.

Until that rebuild, the current pages can remain as the "current-cache"
state with this caveat recorded; no figure or cache was changed by this
pilot.

## Follow-up (2026-10-20 20:48)

Implemented in DROCAT `bc5646c1`: side-based midline with a 2% bbox
agreement guard, side-based reflection, persisted midline metadata and cache
schema v7. The FAFB skeleton V2 cache was archived and rebuilt; the
morphology suite was rerun (`midline_v7`). Six-label FAFB L/R rose from
0.283 to **0.842**; MCNS/BANC also shifted from the cache population/
whitener refresh. See
`2026-10-20_type_mapper-vector-v2-midline-fix/`.

## Deliverables

- `midline_summary.csv` — per-volume midlines, side counts, mismatches,
  near-midline fractions.
- `variant_comparison.csv` — four variants × three volumes, all metrics.
- `fafb_mid_sweep.csv` — FAFB L/R and within-type means across 470k–570k.
- `neuron_midline_audit.csv` — per-neuron native label, side, arbor centroid
  x, max-radius proxy x, bbox mid and span.
