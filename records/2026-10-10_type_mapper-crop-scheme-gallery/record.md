# 2026-10-10 — `52` fourth pass: the plate's palette, neuron alpha 0.8, and the aggregates become renders

**Script:** `analysis/52_crop_scheme_gallery.py` (`python analysis/52_crop_scheme_gallery.py`).
**Datasets:** `flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888`. **DROCAT:** `d02369e`,
**`drocat_dirty: true`** (a sibling session has the toolkit modified; its head moved twice during this
pass, `e4f3034 → e642ce3 → … → d02369e`).
**This pass renders.** The previous three did not; this one draws 17 scenes through DROCAT's own
skeleton backend, because both things the user asked for are render-time properties.

## Question

The user looked at the two group pages and asked for two changes: *"the neurons should use the palette
of 21 types in `figures/type_mapper-clock_profile_plate.pptx`. please inspect the profile plate
generation. Except the DN3 fragments, keep the current red for it"*, and *"use neuron alpha = 0.8 in
these renderings"*. Two follow-up decisions were taken by the user before writing: **re-render
everything** rather than only the gallery's own images, and **render each group as one scene** rather
than keep compositing portraits.

## Why this needed a render, and the inspection that says so

The plate's colours are curated data, not a constant: `user_data/clock_neuron_palette.csv` holds 21
rows of `fafb_type,family,color`, read by `04.load_palette()`, which refuses a type with no entry and
refuses one colour serving two types (`analysis/04_export_clock_profiles.py:82-108`), and passes them
as `neuron_colors` per layer (`:187`). `05` then refuses to plate a render whose
`render_params.json` records a different palette sha — *"the pixels carry the palette they were
rendered with; the file on disk may have moved since"* (`analysis/05_profile_plate_pptx.py:507-520`).
Neuron opacity is `04.NEURON_ALPHA = 0.6`, imported by `07`/`08`/`13`/`21`; **`22` and `45` each draw
at 0.5** (`22:1063`, `45:116`), so the deck this figure sits in is already two-alpha.

Both requested properties are therefore in the pixels. Recolouring and brightening the existing PNGs
in software would have produced a page that states `alpha 0.8` about pixels drawn at 0.5 — the exact
shape `05`'s gate exists to refuse — so the script renders.

**What the 53 neurons carried before this pass**, measured as the hue *angle* of each portrait's
densest ink against its settled letter's palette entry (angle, because a 0.5-alpha blend of a hue is
the same hue dimmer, and an RGB distance calls every one of them wrong):

* 33 of the 36 male-CNS portraits were already correct — `s-CPDN3C` ×14, `s-CPDN3D` ×9, `s-CPDN3A` ×6,
  `5th-LNv` ×2, `LNd_CRY+_ITP+` ×2 — and SMP540 carried `DN1pD`'s hue;
* the three `SMP227 → s-CPDN3B` neurons sat 14-15° off `#2ca02c`;
* **all six BANC retyped neurons were a different hue entirely, 56° to 172° off** — they are coloured
  by `22`'s *disposition* vocabulary (`retyped_clock` = `#17becf`), not by type. That was the real
  mismatch;
* the ten fragments are `#d62728`, kept per the user — and that value is also the palette's
  `LNd_CRY-`, so a red panel is ambiguous against the plate. No group in this figure holds an
  `LNd_CRY-` neuron, so the two do not collide here; the fact is recorded rather than smoothed.

## What is rendered now

17 scenes, `VisualizeSkeleton` → `export_individuals_from_html(granularity="legend")`, with `04`'s
mesh (`BRAIN_MESH_HEX[column]` at `04.MESH_ALPHA`), tube mode, viewport 1600×900 at scale 2 — the
plate's framing, because §4's fraction projection is only valid where the template lands where it was
measured. Each scene writes its own `render_params.json`, and every image is **certified** against it:
`neuron_alpha == 0.8`, the column, the dataset and the layer count, with an absent or mismatched field
refusing rather than defaulting (`21`'s marker rule, applied to an alpha).

* **2 portrait scenes** (male-CNS 36 layers, BANC 17), one layer per neuron, labelled by bodyId, each
  coloured `palette[settled_type]` — the 53 row images;
* **15 group scenes**, each holding its members as layers that share ONE legend name, so the exporter
  collapses them into a single profile while each neuron keeps its own colour — `07`'s documented
  trick. That is what replaces the merge: crossing arbors now blend the way DROCAT draws them, so the
  `overlap_px` caveat and the max-deviation composite are both gone, and a mixed-letter group shows
  two hues, which is what a palette is for.

Measured after: the male-CNS `s-CPDN3B` aggregate sits **5.5°** from `#2ca02c` (the 0.5-alpha portraits
were 14-15° off), and every aggregate's mesh box equals the box its members' profiles share — male-CNS
1332×790 at (28,29,1304,761), BANC 1899×627 at (26,29,1871,598) — which is the gate that lets a row and
the aggregate containing it be cropped by the same four frames. Worst projected-midline drift is 3 px
(`CB4091 → s-CPDN3C`, fourteen neurons in one scene) against the 6 px floor; every other aggregate is
0-1 px. All 53/53 rows and 15/15 aggregates still pass containment on both masks after clamping, and
the collision gate from the last pass is kept and pointed at the render: no two groups' crops are
byte-identical in any column.

## The deck

`figures/type_mapper-validation-expansion.pptx` — **18 pages, 356 pictures**, unchanged in count: the
8 pages this script owns were REPLACED, not added. Verified from git, not from the script: the ten
`22`/`45` pages' ordered embedded-picture digest lists are identical to HEAD's, no title appears twice,
`05.check_geometry` is clean, and a picture pulled out of the saved page 11 measures as the rendered
aggregate (1265×729, core 3860 px, hue 5.5° from the palette green) — the check runs on the bytes in
the deliverable, not on the crop folder that fed it. The pre-pass deck is at
`archive/2026-10-10_superseded/`, the path the manifest cites.

## Defects this pass found

1. **`22.GROUP_HUE` is keyed by the token, not by a short name** — `GROUP_HUE["fragments"]` raised
   `KeyError` where the key is `unmatched_fragments`. The fix is to use the token, which is also the
   vocabulary every consumer of that table reads.
2. **A deletion by line index ate a function that lived between the two anchors.** Removing the dead
   `composite_group` by slicing from its `def` to `build_aggregates` also deleted `group_slug`, which
   sat between them — pyflakes caught it as three `undefined name`s before anything ran. A removal
   anchored on two points must be checked for what it spans, not only for what it names.
3. **The hue was being set inside the render function**, so `--skip-render` produced rows with no
   colour and died on `KeyError: 'hue'`. The hue belongs to the neuron, not to the act that drew it:
   the palette is now read once in `main` and `r["hue"]` is set for both paths. The same defect in the
   reuse path: `certify()` was handed a scene directory name where it expected a column, raising
   `KeyError: 'plot-3d_MCNS_…'`.
4. **A page's own note went stale in the page itself.** The first rendered compose still read "the
   group's neurons composited into one image" — true of the last pass, false of this one, and printed
   on every group page. `22.header_fits` was re-run over all 15 candidate titles afterwards (0
   refusals at 338 characters of note), because the note got longer, not shorter.

## Grade, and what is still open

`drocat_dirty: true` on a tree that moved under the run. The render is the reason the grade matters
here more than elsewhere: these pixels came out of DROCAT's `visualize_skeleton`, so on a clean tree
this figure is a re-run away from being quotable, and the re-run is `python
analysis/52_crop_scheme_gallery.py` (17 scenes, ~6 minutes) — `--skip-render` reuses them only within
this stamp, because an index naming files that no longer exist refuses.

**Open, and the user's call:** the decision to "re-render everything" reaches `22`'s and `45`'s pages,
and there it meets a fact this inspection turned up. `22`'s first three pages colour by **disposition**
by design — AGENTS §7 records that colouring them by anything else was the defect annot12 fixed ("a
panel that drew two opposite outcomes in one hue, in the file that exists to review the curation").
And 6 of its 22 neurons are the curator's *non-clock* answers plus 2 unnamed ones, which settle to no
§0 type at all, so they have no entry in the 21-type palette to take. Re-rendering those pages with
type hues therefore needs a rule for what colour a neuron with no type gets, and a decision on whether
the disposition axis moves to the grouping alone. This pass did not guess at either: it rendered the
crop-scheme pages, which name their own population, and left `22`'s and `45`'s pixels and grades as
they were.
