# 2026-11-18 — vector_v2 bodyId pages re-sourced to the corrected morphology suite

## Question

The three `bodyid_vector_v2_apdn3_cpdn3ae/` pages were generated on
2026-10-21 from the clock-midline override suite
(`…_20261021_161936`, FAFB plane 531,828 nm), which predates DROCAT
`466f3388` and carries inflated FAFB values. Regenerate them from the
corrected morphology generation and confirm whether BANC moves too.

## Inputs

- `analysis/73_custom_figures.py --stages vector` (this run).
- **Corrected suite** `morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_…_20261020_212314`
  — the generation every later lane already uses (32-type heatmaps, s-CPDN3
  group schemes, FAFB CD review).
- Type/order/floor inputs are unchanged: the 21-type profiling run
  `profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625`, the bodyId Jaccard
  order, the stored floor tables.
- DROCAT `3d5b98e9` on `v4.5.0`, **clean** (`drocat_dirty: false`).

## Program change

- `73` now excludes the superseded clock-midline override generation
  (`SUPERSEDED_VECTOR_SUITES = ("20261021_161936",)`) from the automatic
  "newest suite carrying vector_v2 for all three volumes" selection and
  prints the chosen suite at run start.
- New `--morph-run STAMP_OR_PATH` overrides the selection explicitly (gated
  for all three volumes).
- The report section 4, `figures/README.md` item 4 and the run manifest now
  state the source rule and the exclusion.

Why this suite and not the 2026-10-21 one:
`records/2026-10-29_scpdn3-group-schemes-intertype/record.md` measured the
same 242 FAFB clock cells — overall mean 0.170 (2026-10-20) vs 0.412
(2026-10-21), same-side 0.573 vs 0.754 — and identified the pre-`466f3388`
reuse of previous-plane rows plus the missing on-demand reflect side. The
increase was not the plane alone (same-side is plane-invariant), and
MCNS/BANC were bit-identical between the two suites.

## Results — six-label bodyId matrices, old (2026-10-21) → new (2026-10-20)

Off-diagonal mean / median / range of the ordered matrices in
`figures/bodyid_vector_v2_apdn3_cpdn3ae/`:

| volume | axes | old mean | new mean | old median | new median | new range |
|---|---:|---:|---:|---:|---:|---|
| MCNS | 171 | 0.290 | **0.290** | 0.286 | 0.286 | −0.349 … 1.000 |
| FAFB | 169 | 0.499 | **0.237** | 0.544 | 0.225 | −0.346 … 1.000 |
| BANCv888 | 126 | 0.351 | **0.351** | 0.372 | 0.372 | −0.372 … 1.000 |

- FAFB is corrected and now sits **below** MCNS and BANC, in line with the
  `98baf29` zero-spatial correction (raw mean 0.237 recorded there).
- **MCNS and BANC are bit-identical between the two suites** (max |Δ| = 0 on
  the six-label subset). The BANC page therefore shows the same values before
  and after this regeneration; BANC's absolute vector scale was not changed
  by the high-value fix. BANC vector quality remains the documented
  provisional warning of the morphology backend.

## Gates — all green

- `[73] ALL GATES GREEN` (vector stage; the other stages were read from
  their stored outputs, not rerun).
- Every vector matrix is square over its volume's six-label bodyIds,
  symmetric (1e-9), unit-diagonal (1e-12), finite, with all six labels.
- Each page is above the 200 KB hollow-page floor and names every ordered
  axis label; the axis order is clustered within type on vector_v2
  (average linkage on 1 − vector_v2).
- `morphology_parameters.json` now carries the 2026-10-20 suite; the
  manifest records `morphology_run`, `superseded_vector_suites` and the
  source rule.

## Caveats

- The 2026-10-21 generation is superseded, not deleted: its suite and its
  2026-10-21 manifest hashes remain on disk as history. The records in
  `records/2026-10-21_type_mapper-*` describe that generation.
- The floor/hierarchical vector_v2 series were **not** rerun; they already
  read the corrected 2026-10-20 suite through `_profiling_store`.
- Absolute vector_v2 values depend on each cache's sample and whitener;
  compare within a generation, not across cache rebuilds.
- BANC's high values are not addressed by this fix — its matrix is unchanged
  and its backend warning (provisional public-product skeletons) still
  applies.

## Update 2026-11-18 — zero colour and negative clamp

The user asked that 0 read RGB 250,250,250 and that the morphology's negative
values take the same colour as 0. The vector_v2 ramp is now
`((0.0, #FAFAFA), (0.5, #FAFAFA), (1.0, dataset top))` on the fixed −1…1
domain: every value ≤ 0 renders as the neutral #FAFAFA and 0 → +1 runs to the
dataset theme. The data, hover values and the −1…1 colorbar are unchanged;
only the colour mapping is flat below zero. The three pages were re-rendered
(all gates green), the report/README section text was reworded, and the
manifest/hashes rotated.

**Superseded 2026-11-19:** the colorbar is now truncated to 0…1 in 0.2 steps
(negatives clamp to the zero colour) —
`records/2026-11-19_type_mapper-custom-figures/`.

## Files

- `data/profiling_and_comparison/figures/bodyid_vector_v2_apdn3_cpdn3ae/`
  (3 HTML, 3 ordered CSVs, 3 order CSVs, `morphology_parameters.json`).
- `data/profiling_and_comparison/figures/report.html`, `README.md`.
- `analysis/73_custom_figures.py` (source selection + `--morph-run`).
- This folder: `run_manifest.json`, `provenance.json`.
