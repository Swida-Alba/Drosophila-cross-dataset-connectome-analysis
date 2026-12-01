# 2026-11-19 — morphology vector_v2 colorbar truncated to 0…1 in 0.2 steps

## Question

The user asked that the morphology `bodyid_vector_v2_apdn3_cpdn3ae/` heatmaps
truncate the colorbar to 0–1 with 0.2 steps, ignoring data below 0.

## Change

- `analysis/73_custom_figures.py::_heatmap()` gained `colorbar_ticks`: it
  replaces the page template's `niceTicks(colorMin, colorMax, 5)` count with
  the requested count. For the pinned 0…1 domain, `niceTicks(0, 1, 6)` is
  exactly 0, 0.2, 0.4, 0.6, 0.8, 1.
- The vector pages now render with `zmin=0.0, zmax=1.0` and a two-point
  `#FAFAFA (RGB 250,250,250) → dataset blended top` ramp. Values below 0 are
  outside the colour domain and clamp to the #FAFAFA zero colour; the stored
  matrices, cell values and hover keep the true negative values. The
  interactive Min/Max fields start at 0 and 1.
- This supersedes the 2026-11-18 intermediate state (a −1…1 bar with a flat
  negative half, `records/2026-11-18_type_mapper-custom-figures/`).

## Gates — all green

- `[73] ALL GATES GREEN` (vector stage).
- Every page is above the hollow-page floor, names every axis, and its
  template now carries `niceTicks(colorMin, colorMax, 6)` with
  `customZmin = 0.0`, `customZmax = 1.0`.
- Rendered in headless Chrome: the colour bar reads 0, 0.2, 0.4, 0.6, 0.8, 1;
  the COLOR panel Min/Max read 0 / 1; negative cells share the zero colour.
- Data unchanged: the ordered CSVs and their values are the corrected
  2026-10-20 matrices (FAFB mean 0.237; MCNS 0.290; BANC 0.351).

## Files

- `data/profiling_and_comparison/figures/bodyid_vector_v2_apdn3_cpdn3ae/`
  (3 HTML; CSVs unchanged by this run).
- `data/profiling_and_comparison/figures/report.html`, `README.md` (section 4
  text now states the 0…1 / 0.2-step bar and the below-zero clamp).
- `analysis/73_custom_figures.py` (`colorbar_ticks`, zmin/zmax, ramp).
- This folder: `run_manifest.json` (carries `vector_colorbar`), `provenance.json`.