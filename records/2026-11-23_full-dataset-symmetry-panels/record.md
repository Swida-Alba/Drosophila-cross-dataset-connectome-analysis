# Full-dataset symmetry panels for the pan-dataset comparison

Generated 2026-11-23 from DROCAT `8a0a56dc` (clean; see `provenance.json`).
Follow-up to the 2026-11-16 global-module-compartments lane.

## Question

`data/global_module_compartments/figures/fig1_pan_dataset_comparison.{png,svg}`
is a byte-identical copy of `data/global_dataset_comparison/figures/
fig1_user_selection` (SHA `368c2f81…`, `264`). Its last column — symmetry score
vs t (panel 3) and vs r (panel 6) — was drawn from `18_module_symmetry_ratio.csv`
(module `ALL`, `276`), which pools only the seven sub-brain modules'
**intra-module** edges on the brain-only pair tables. That pool is 42,131 /
57,100 / 29,289 canonical type edges at t=3, i.e. ~5–6 % of each volume's
all-type type edges, and it excludes the `other` roster and every cross-module
edge. The request: write a **new copy** whose panels 3/6 use full-dataset data,
leaving the published figure untouched.

## Method

Script `analysis/322_full_dataset_symmetry_panels.py`.

- **Base:** `data/processed/global_dataset_comparison/type_graph/<volume>/
  base_pairs_index.parquet` — the whole index-internal pair table, typed on both
  ends, ≥3 synapses, no autapses. MCNS (10,349,832 bodyId edges) and BANC
  (2,782,715) therefore include VNC; FAFB (6,588,042) has none.
- **Keys:** as `273`/`276` — strict mapper `canonical_key`, volume-native
  `vol::type` fallback, clock = 32-type inventory label.
- **Side:** presynaptic soma side from the neuron index; unknown stays in the
  denominator as non-shared. A type edge is shared when its surviving
  presynaptic bodyIds include both L and R.
- **Thresholds:** synapse t = 3…100 (98 points), ratio r = 0.1…20 % (200 × 1 bp).
  Per canonical type pair the code keeps max weight overall and per side;
  every row is a count over those maxima, which is exactly `276`'s re-pruned
  bodyId-edge semantics.
- **Ratio denominator:** full typed postsynaptic weight at t=3 for that target
  key (not `276`'s intra-module denominator).
- **Panels 1/2/4/5** are drawn unchanged from `264`'s inputs (`06`, `09`,
  `10`, `12` plus the brain-only F–M/F–B Jaccard overrides `22/23`, `28/29`).
  Only `srp.draw` panels 3/6 read the new table; label "all types, full dataset".

## Results

t = 3 (new table, `19_full_dataset_bilateral_share.csv`):

| volume | full type edges | full share | module-pool share (old) | module-pool edges |
|---|---:|---:|---:|---:|
| FAFB | 821,311 | 0.49196 | 0.61760 | 42,131 |
| MCNS | 1,500,086 | 0.48468 | 0.58890 | 57,100 |
| BANC | 774,377 | 0.33976 | 0.40554 | 29,289 |

The synapse axis is nearly flat under the full scope: t = 100 gives
0.613 / 0.601 / 0.462. On the ratio axis the share rises as the cut tightens:
r = 0.1 % gives 0.607 / 0.628 / 0.379; r = 20 % gives 0.885 / 0.752 / 0.725.
FAFB's t=3 value matches `292`'s brain-only all-types share (0.4920) as it must
(no VNC); MCNS/BANC now exceed their brain-only values (0.4873 / 0.2924)
because VNC edges are included.

## Verification

- Share table: 894 rows (294 synapse + 600 ratio), every
  `n_shared + n_left_only + n_right_only + n_unknown_only == n_type_edges`,
  every share in [0, 1].
- Panel-level diff against the baseline SVG after normalizing matplotlib's
  marker and clip-path ids: **panels 1, 2, 4, 5 identical; panels 3 and 6
  differ** — exactly the requested change. Six `panel_N` groups present; PNG
  inspected.
- The baseline `fig1_pan_dataset_comparison.{png,svg}` and the source
  `fig1_user_selection.{png,svg}` were not rewritten (baseline SVG still
  `368c2f81…`).

## Files

- `data/global_module_compartments/tables/19_full_dataset_bilateral_share.csv`
- `data/global_module_compartments/figures/
  fig1_pan_dataset_comparison_full_dataset_symmetry.{png,svg}`
- `data/global_module_compartments/README.md` — table/figure entries added.
- `data/global_module_compartments/manifest.json` — the three new entries were
  appended without re-running `290`; existing hashes were not touched.

## Caveats

1. This is a **full-volume** symmetry, not brain-only: MCNS/BANC include VNC.
   It is not comparable to `fig1_pan_dataset_comparison_brain_only` (all types,
   brain only) or to the seven-module `ALL` row.
2. BANC's indexed pair table drops 4,038,661 edges with an endpoint outside the
   188,508-neuron index, so its full-dataset weights and shares are lower
   bounds (lane caveat 4).
3. The ratio axis denominator changed with the scope (full postsynaptic weight
   instead of intra-module), so ratio-axis values are not an apples-to-apples
   delta from the old panel; only the t=3 share and the synapse axis isolate
   the scope change.
4. Keys use the mapper with a native fallback; the clock types are forced to
   the 32-type inventory labels, as in `273`/`276`. A different key policy
   changes the edge set, hence the share.