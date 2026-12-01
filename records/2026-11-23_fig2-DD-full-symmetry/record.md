# Figure 2 (page 4) with D–D′ on full-dataset symmetry

Generated 2026-11-23 from DROCAT `8a0a56dc` (clean; see `provenance.json`).
Follow-up to `322` and the `fig1_pan_dataset_comparison` copy.

## Task

Copy page 4 (Figure 2) of `article-level/KRL-clock-connectome-A4-20261122.pptx`
into a new one-page PPTX and replace panels D and D′ with the new
full-dataset symmetry plots. The new SVG panels must become native editable
shapes with the same grouping, line widths and text positions as the current
D–D′; nothing else on the page may change.

## What the current D–D′ are

Page 4's notes map B–D′ to
`data/global_module_compartments/figures/fig1_pan_dataset_comparison.svg`.
The slide's panel groups are PowerPoint-style native freeforms:
each panel has an axes group (two spines + ticks), three series groups
(one polyline + 98 markers for D, 200 for D′), and a tick-label group.
Panel letters, the top-right dataset legends, the pairwise legend, the
caption and the notes are separate slide shapes.

The symmetry values in the old D–D′ are the seven-module `ALL` pool
(`18_module_symmetry_ratio.csv`). The new panels use
`19_full_dataset_bilateral_share.csv` (full typed pair tables, VNC included;
canonical keys as `273`/`276`; full postsynaptic ratio denominator).

## Method

Script `analysis/323_fig2_DD_full_dataset_symmetry_deck.py`.

- Locate the D group (id 9594, "Group 9593") and D′ group (id 9595,
  "Group 9594") under the page's B–D group.
- In each of the three series groups, read the 98/200 marker centres and fit
  value → y in the series group's child space against the old `ALL` table.
  The fit is exact: max residual 0.5 EMU (R² = 1), which pins the conversion.
  Series colours map FAFB `FF7F0E`, MCNS `1F77B4`, BANC `2CA02C`.
- Move each marker to the full-dataset share for the same threshold and
  volume, keeping its x, glyph and style. Markers keep their 0.279 pt
  outline.
- Rewrite each series line's `custGeom` as a 98- or 200-point polyline
  through the new marker centres. The line's colour, transparency and
  1.1165 pt width are untouched, and the series/grouping structure is
  unchanged.
- The axes, ticks, tick labels, panel letters, legends, caption, E pictures
  and all other page elements are not touched.
- Drop the other 21 slides from the copy (`drop_rel`, as in `320`), freeze the
  slide number to 4, and split the notes' `B-D’` source line into `B-C’`
  (old figure) and `D-D’` (new figure).

## Results

D (symmetry vs t), old → new at t = 3 and t = 100:

| volume | t=3 | t=100 |
|---|---|---|
| FAFB | 0.6176 → 0.4920 | 0.6309 → 0.6133 |
| MCNS | 0.5889 → 0.4847 | 0.6239 → 0.6011 |
| BANC | 0.4055 → 0.3398 | 0.4018 → 0.4618 |

D′ (symmetry vs r), old → new at r = 0.1 % and 20 %:

| volume | r=0.1 % | r=20 % |
|---|---|---|
| FAFB | 0.6966 → 0.6065 | 0.9400 → 0.8852 |
| MCNS | 0.6413 → 0.6285 | 0.9569 → 0.7519 |
| BANC | 0.4534 → 0.3792 | 0.6592 → 0.7254 |

## Verification

- Value→y fit max residual 0.538 EMU; 3 series per panel; 98 markers in D,
  200 in D′; every rewritten polyline has the same point count.
- Protected XML hashes (all top-level shapes outside the B–D group, every
  other child of that group, and the axes/tick-label children of D and D′)
  are unchanged.
- The new deck has 1 slide, the A4 size, 3 pictures (panel E), the page
  number reads 4, and the source deck's sha256 is unchanged
  (`2af07faa…`).
- Rendered through LibreOffice at 110 dpi (full page) and inspected; a
  D/D′ crop shows the marker/line alignment, axes and legends intact.

## Files

- `article-level/KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx`
  — one page, 1,804,368 B, sha `4505550b…`.
- `analysis/323_fig2_DD_full_dataset_symmetry_deck.py`
- `records/2026-11-23_fig2-DD-full-symmetry/run_manifest_323.json`

## Caveats

1. The new SVG's in-panel legend and its "all types, full dataset" panel
   label are **not** imported: the current D–D′ use the page's top-right
   dataset legend and the separate D/D′ letters, and those are kept exactly.
2. D–D′ are now full-volume symmetry (MCNS/BANC include VNC). They are not
   comparable to the brain-only F–H′ panels below them, whose caption still
   describes optic-lobe data.
3. BANC's full pair table drops edges with an endpoint outside its
   188,508-neuron index, so BANC values are lower bounds (lane caveat 4).
4. Line geometry is re-emitted as literal-point custGeom; marker glyphs,
   line transparency, widths and the series grouping are the originals.
   The page caption's description of D–D′ remains valid.