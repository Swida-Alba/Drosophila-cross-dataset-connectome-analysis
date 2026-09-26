# 2026-09-27 — clock population panels, stamp pop1

**Asked for:** one plot of all neuron types per dataset, `neuron_alpha = 0.2`, on a new
page of the plate deck, at the same scale as the exported profiles.

**What it is:** page 2 of `figures/type_mapper-clock_profile_plate.pptx` — three panels,
male-CNS (204 neurons / 21 layers), FAFB (242 / 21), BANC (198 / 21), each the
whole clock population overlaid in one frame, every neuron keeping the colour its type
has everywhere else in the article.

## How the same scale is achieved

`07` renders through **the same call 04 uses**, not the aggregate scene export: the 21
type layers are given one shared legend name, and at `granularity='legend'` DROCAT's
profile key is the trace label, so the layers collapse into a **single profile** that
still draws each neuron in its own colour. Same exporter, same 1600×900 viewport at
scale 2, same camera, same `native` mesh at 0.02 → the scene lands on the same pixels
as the plate's cells, and the plate's own `unified_crop_bounds` (+ `CROP_MARGIN` 12)
reproduce its framing exactly.

Measured, not assumed — the drawn extent (threshold 3, low enough to see a 0.02 tint,
which 05's default 12 misses) in each panel against a plate cell of the same column:

| Column | Panel px | Outline delta vs cell | Clip gate | Seconds |
| --- | --- | --- | --- | --- |
| male-CNS | 1296 × 754 | 2 px | clean | 59.9 |
| FAFB | 1371 × 683 | 1 px | clean | 150.0 |
| BANC | 1862 × 590 | 0 px | clean | 222.2 |

Read back from the saved deck: 2 pages; page 1 still holds **63 pictures, all 63
hash-matching their plate cells** (the append did not disturb it); page 2's three
pictures sit on page 1's own column boxes — lefts 80.69 / 104.70 / 132.43 mm, sizes
22.00 × 12.81, 25.73 × 12.81, 30.88 × 9.79 mm — centred at top 142.09 mm, zero shapes
overflowing.

## Two dead ends, recorded so nobody repeats them

- `VisualizeSkeleton(export_views=['front'])` does write a whole-scene PNG, but its
  viewport is pinned to **1200×900**, and an all-neurons scene has a different data box
  from a per-type one. Measured against a plate cell it was a **non-uniform** rescale
  (x 0.534 against y 0.412) — not the plate's scale at a different zoom. The first
  version of `07` gated on exactly this and refused the page, which is the gate working.
- `export_png_webdriver()` — the module-level function its own docstring points users
  at — **cannot export any DROCAT page**: it waits for an element of class `plotly`
  while the toolkit's pages carry `plotly-graph-div`, so it always burns its 60 s
  timeout and returns `None`. Worth a DROCAT fix; not patched from here (AGENTS §1).

## Known weakness of this page, by the user's own constraint

"Same scale as the plate" means the same millimetre boxes, and the plate's boxes are
small because 21 rows must fit one A4 page — so the three panels are ~13 mm tall each
and the page is mostly white. That is what was asked for, and it does make the honest
point about how much of each brain the clock set occupies; it is not a legible figure.
Enlarging is a one-line change (a multiple of the plate's box, stated on the page), and
`07` would then print the ratio it used instead of 1×.

## Superseded / provenance

`data/raw/skeleton_profiles/type_mapper-population-pop-test{,2}/` were the two test
renders (one column each) and are deleted, not archived — regenerable, superseded
within the hour by `pop1`. `provenance.json` reads **`dcee2fb` with `drocat_dirty: true`** — DROCAT's head moved
under this run (it was `f8c2005` when the queue started), and the tree is dirty because the
TM VEV matrix is running in the same checkout. So this page is a working figure until
DROCAT commits and `04 → 07` are re-run.
