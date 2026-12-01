# 2026-11-19 — bodyId-level combined similarity of APDN3 + s-CPDN3A–E (six labels)

## Question

The user asked that the combined bodyId folder cover **APDN3 + s-CPDN3A–E, six
types in total** (not all 21), with the colorbar ticks `0:0.2:1`.

## Inputs

- Live 21-type profiling run
  `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625`,
  per volume `intra_dataset/<safe>/results/`:
  `bodyid_similarity_{jaccard,rank_corr_union,cosine}_overall.csv`
  (identical full axes in all three components, gated before subsetting).
- DROCAT `3d5b98e9` on `v4.5.0`, **clean** (`drocat_dirty: false`).

## Method

`analysis/307_bodyid_combined_apdn3_cpdn3ae.py` (renamed from
`307_bodyid_combined_21types.py`; the 21-type generation is archived):

    S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3

per bodyId pair, after subsetting the component matrices to the six labels
whose settled type is APDN3 or s-CPDN3A–E.

- Six blocks in APDN3 → s-CPDN3E order; bodyIds clustered within each block
  by average linkage on 1 − S.
- Rendering: dotted type frames, reversed y-axis (APDN3 at the top), label
  toggle, one shared margin pair, **#FAFAFA (RGB 250,250,250) → dataset
  blended top** (80% theme + 20% Jaccard red) on a fixed 0…1 domain.
- Colorbar truncated to 0…1 with **0.2 steps** (0, 0.2, 0.4, 0.6, 0.8, 1)
  through 73's new `colorbar_ticks` hook.
- Initial canvas is the 800 px default; six blocks fit without label
  collisions.

## Results

| volume | neurons | blocks (APDN3 / A / B / C / D / E) | S mean | S median | S range (off-diag) | page |
|---|---:|---|---:|---:|---|---:|
| MCNS | 171 | 12 / 37 / 23 / 36 / 39 / 24 | 0.127 | 0.091 | 0.022 … 0.856 | 12.0 MB |
| FAFB | 169 | 12 / 38 / 25 / 32 / 37 / 25 | 0.135 | 0.100 | 0.020 … 0.866 | 12.1 MB |
| BANCv888 | 126 | 12 / 31 / 16 / 18 / 35 / 14 | 0.109 | 0.073 | 0.000 … 0.724 | 9.2 MB |

Within-type mean S:

| type | MCNS | FAFB | BANC |
|---|---:|---:|---:|
| APDN3 | 0.343 | 0.329 | 0.305 |
| s-CPDN3A | 0.262 | 0.230 | 0.251 |
| s-CPDN3B | 0.269 | 0.243 | 0.160 |
| s-CPDN3C | 0.220 | 0.271 | 0.193 |
| s-CPDN3D | 0.213 | 0.238 | 0.160 |
| s-CPDN3E | 0.324 | 0.344 | 0.168 |

## Outputs

`data/profiling_and_comparison/figures/bodyid_combined_apdn3_cpdn3ae/`

- `bodyid_combined_apdn3_cpdn3ae_{MCNS,FAFB,BANCv888}_heatmap.html` — 3 pages.
- `<VOL>_bodyid_combined_ordered.csv`, `<VOL>_bodyid_order.csv`.
- `combined_metric_summary.csv` — five metrics per volume (off-diagonal
  min/max, diagonal separately).
- `combined_parameters.json` (labels, ramp, colorbar ticks, margins),
  `README.md`.
- This folder: `run_manifest.json`, `provenance.json`.

## Archived

The 21-type generation this folder replaces moved whole to
`archive/2026-11-18_bodyid-combined-six-types/` —
`data/profiling_and_comparison/figures/bodyid_combined_21types/` and
`records/2026-11-18_type_mapper-bodyid-combined-21types/` (its two preserved
manifest sidecars included). Nothing was deleted.

## Gates — all green

- Exactly the six labels on every volume, each present and contiguous after
  ordering; the three component matrices share one axis order before and
  after subsetting.
- S is symmetric, unit-diagonal, finite and inside [0, 1]; the reordered
  Jaccard reproduces the profiling matrix.
- Every page is above the hollow-page floor and names every ordered axis and
  all six labels; the colorbar tick source is `niceTicks(colorMin, colorMax, 6)`
  with the 0…1 domain pinned.
- Rendered in headless Chrome: six blocks, APDN3 at the top, dotted frames,
  ticks 0 / 0.2 / 0.4 / 0.6 / 0.8 / 1.

## Caveats

- Intra-dataset only; not a cross-dataset matrix.
- Rank-union is mapped to [0, 1] before averaging; raw signed values stay in
  the profiling matrices and in `combined_metric_summary.csv`.
- BANC connectivity is reference only.