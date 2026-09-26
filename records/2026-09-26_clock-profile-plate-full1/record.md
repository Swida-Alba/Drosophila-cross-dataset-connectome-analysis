# 2026-09-26 — clock profile plate (21 types × 3 connectomes)

**Question:** rendered as profiles, what do the §0 clock types look like in each
volume — FAFB itself, and the neurons the mapper claims for male-CNS and BANC?

**Requested operations, in order:**
1. export the 21 FAFB clock types by type, in FAFB native coordinates;
2. export the 204 claimed male-CNS neurons grouped by those same 21 types, same
   colours, same profile settings, in male-CNS native coordinates **without the
   VNC mesh**;
3. same for the 198 claimed BANC neurons;
4. crop every exported profile to the same size and assemble 21 rows × 3 columns
   into an **A4 portrait** deck with the type name beside each row.

**Scripts:** `analysis/03_clock_profile_groups.py` (the row membership),
`analysis/04_export_clock_profiles.py` (the renders, through the skeleton tab's
backend), `analysis/05_profile_plate_pptx.py` (crop + deck).

## Measured run

04, tube mode, viewport 1600×900 at scale 2 → every cell 3200×1800:

| Column | Layers | Neurons | `plot_neurons` | export | cells |
| --- | --- | --- | --- | --- | --- |
| FAFB | 21 | 242 | 126.1 s | 36.3 s | 21/21 |
| MCNS | 21 | 211 | 42.0 s | 35.7 s | 21/21 |
| BANC | 21 | 198 | 191.1 s | 39.6 s | 21/21 |

Total **471 s** for all 63 profiles. 05 then cropped each column to its own
content box and resized every cell to one 900×900 square, and built
`clock_profile_plate.pptx`: **3 slides, 7 rows per slide, 34.3 mm cells on a
210×297 mm page**. Gates that ran and passed: no cell touches its frame edge
(clipping), no type has identical bytes across columns, no shape overruns the
page.

Raw cells are 105 MB under `data/raw/skeleton_profiles/full1/` (ignored,
append-only); the deck and manifests are committed here.

## Five things that had to be discovered

1. **A 900×900 viewport clips wide arbors.** `plot_individuals` hardcodes it, and
   the first tube render came back with content at `L=0 R=0` — cut off, not
   merely tight. The module-level `export_individuals_from_html` takes
   `width`/`height`, so 04 drives that instead; at 1600×900 the same neuron
   renders with ~600 px of margin. **A crop cannot undo this**, so 05 fails the
   run if any cell touches its edge.
2. **`_compute_unified_crop_bounds` returns `(row_min, row_max, col_min, col_max)`,**
   not the PIL `(left, top, right, bottom)` order I assumed. The wrong unpacking
   still produced a valid-looking deck — 3 slides, 21 pictures each — while every
   FAFB cell was a 129×378 sliver. Only the numbers being absurd
   (`square=378` vs `2853`) and a look at the images caught it.
3. **The three columns wrote the same intermediate filenames.** Cells are named
   `<TYPE>.png` in every column, so FAFB, MCNS and BANC all wrote
   `cropped/<TYPE>.png`, and the deck was silently plating BANC three times. 05
   now namespaces intermediates by column and refuses to build if any type's
   three cells hash equal.
4. **A4 portrait does not exist in DROCAT.** `_create_individual_pptx` hardcodes
   13.333×7.5in, and `report_utils.img2pptx`'s `a4` preset is A4 *landscape*
   (11.69×8.27in). Neither does a row×column grid, so the deck is built here with
   python-pptx from DROCAT's PNGs — see `05`'s docstring for why.
5. **Line mode cannot be used for a figure at all.** It bakes an in-image banner
   into every profile (the corner pixel of a line-mode cell is the banner's
   `(217,119,6)`), and DROCAT's own text says switch to tube for high-quality
   exports. Tube also happens to be affordable here: 7.9 min for 63 profiles.

**Cell size is derived, not assumed:** on A4 portrait the rows bind long before
the columns (7 × 48 mm would run to 357 mm on a 297 mm page), so 05 computes the
cell from the page and then verifies every shape fits.

## What the plate actually shows

Per-type membership is the claim set from `02_`, so MCNS rows place 211 cells
while the claim set is 204 neurons: **7 male-CNS neurons appear in two rows** —
`11901/12254/13531/14633` under both `5th-LNv` and `LNd_CRY+_ITP+`, and
`42274/94735/124307` under both `s-CPDN3C` and `s-CPDN3D`. BANC's 198 are
disjoint across its 21 rows. A row is therefore "what this type claims", not a
partition of the volume.

## Caveats

`provenance.json` here reads `drocat_sha: d7da979`, `drocat_dirty: true` — the
DROCAT tree still carries uncommitted work, so these profiles are a working
figure, not a quotable one, until DROCAT commits and 04/05 are re-run together
(~8 min). Colours are `PALETTE` in 04 sliced in the global type order, so a
subset run keeps each type's colour.
