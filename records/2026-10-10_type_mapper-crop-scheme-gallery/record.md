# 2026-10-10 — `52` fourth and fifth passes: the plate's palette, neuron alpha 0.8, the aggregates become renders, and BANC's SMP217 joins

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
they were. **`45` moved later the same day** — the user chose to carry α 0.8 through the deck rather
than leave two grades below page 11 — and `22` stayed as written here; see the fifth-pass
section at the end of this file.

---

## Fifth pass, same day — BANC's `SMP217` joins, and the deck is rebuilt in owner order

**The user's request:** *"add the SMP217 of BANC to @figures/type_mapper-validation-expansion.pptx as
a new group of BANC."* (Its sibling request, the edge list and network, is
`2026-10-10_type_mapper-smp540-smp217-verified-network/`.)

**What joined.** Six rows of `BANC_validated_198.csv` where `type == SMP217`: `mapper_status
= not_mapped`, `fafb_mapped_type` empty, `match_annotation` empty, `custom_annotation = settled_type =
s-CPDN3A`, `Sub Class = DN3`, `Class` empty. They were not excluded by any earlier decision — they sat
outside the three derivation rules this gallery had (`retyped_clock`, `verified_added`, `46`'s ten
fragments), which is why `31`'s ladder carries them as their own tier. The group is gated to be
**exactly the table's `not_mapped` class in both directions**, so a seventh no-flow neuron cannot join
it by changing status while the key still says `SMP217`.

**Why the key names the basis.** Male-CNS already has a row called `SMP217 → s-CPDN3A` — six neurons,
same letter, same count — and those six arrived through `24`'s window rule with a pooled calibration
behind them. The BANC six have no instrument at all: `16` publishes them as "a curator's assignment and
no name from either source". Two rows that read alike on two pages of one deck would report an
allocation where there is only an eye, so the key is `BANC · SMP217 (curated, no flow) → s-CPDN3A`.

**The census moved, and everything downstream with it:** 53 → **59 rows**, 15 → **16 groups** (9 with
more than one neuron), 17 → **18 scenes** (the BANC portrait scene grows 17 → 23 layers and one group
scene is added), 212 → **236** row crops and 60 → **64** aggregate crops, and the deck from 18 pages /
356 pictures to **19 pages / 384 pictures** — two group pages (11-12, 8 rows each) and **seven**
per-neuron row pages (13-19), packing 10/7/7/12/6/11/**6** at the 18 mm row that §12 records.
`s-CPDN3A` resolves to `block-wide`, the same block as the existing `retyped → s-CPDN3A` row, so the
new group borrows a frame already measured for its letter. Aggregate mesh boxes are unchanged from the
fourth pass (male-CNS 1332×790 at (35,30,1299,758); BANC 1899×627 at (38,31,1854,595)) — the fourth
pass's record quoted (28,29,1304,761)/(26,29,1871,598), which were the numbers before the render pass
moved the framing; what the gate asserts is the EQUALITY of an aggregate's box with its members', and
that holds on both passes.

**The rebuild, in owner order, rehearsed before it was run.** `45`'s pages had to be re-composed at
α 0.8 first, so the deck was reset to `22`'s three pages, `45 --skip-render` re-appended its seven,
then this script appended its nine. The whole sequence ran against a scratch `--out-deck` first, which
is how `45`'s three defects were found (its record names them: a scene identified by profile COUNT,
the project-relative path rule living in three files, and a note line claiming "pixels rendered here"
on a recompose). Verified out of the saved package, not out of the log: pages 1-3 byte-identical to
HEAD, pages 4-10 matching the scratch rebuild's digests exactly and hashing to `45`'s 0.8 crop set and
to no 0.5 set, all 45 of them within **7.8°** of their letter's palette hue (median 4.9°), pages 11-19
new. Looked at through LibreOffice, including page 3 beside page 4 to see what α 0.5 against α 0.8
actually looks like: **denser, not wider** — the dev 4-12 and 13-30 bands are identical to three
decimals between the two renders because that is the mesh, and the α 0.8 core (>90) share rises
0.094 % → 0.143 %. A bare `dev > 12` count on an uncropped portrait is therefore not a neuron-ink
measure; `52`'s mesh-subtracted arbor mask is the instrument.

**Three defects, all fixed in code.**

1. **The run replaced its own folder's manifest.** `be.new_record` keys on date + topic, so the fifth
   pass landed in the fourth's folder and overwrote `run_manifest.json`; only `git show HEAD:` brought
   the fourth's paper back, filed as `run_manifest-20261010_003845-palette-alpha-pass.json`. The rule
   is now code: `be.preserve_prior_manifest()` moves the file it is about to overwrite aside, names it
   uniquely per preservation (a third pass of one stamp would otherwise destroy the second's sidecar —
   found by running it three times), and returns digest/bytes/mtime for the new manifest to publish as
   `same_folder_previous_run`. `52` and `45` call it.
2. **`population.groups_of_more_than_one` read `len(aggs)`** — every group gets an aggregate, including
   the singletons — so the manifest said 16 while the same run's log line printed 9 for the same fact.
   One computation (`multi`) is now read by both. Republishing the manifest meant a recompose, and the
   recompose is verified to have moved **no pixels**: all 384 picture digests identical before and
   after, which is what lets this be stated as a paper fix.
3. **`find_portrait()` was still in the file**, with `PORTRAIT_DIRS` and `NAMED_FALLBACK`, dead ever
   since the render pass made every image its own. pyflakes cannot see an uncalled function; a lookup
   that could only find pre-0.5 pixels was a surface describing its own absence, and its
   `SMP540 → full.png` exception was the kind of stale allowance that reads as a rule.

**One quoted number corrected in three documents.** The fourth pass recorded the worst midline drift
as 3 px; that is the **aggregate** worst (the fourteen-neuron `CB4091 → s-CPDN3C` scene), while the
**row** worst is 1 px, and the manifest published the row figure under the single name
`midline_drift_px_worst` — one field, two possible readings, the shape §7 records for a reused stage
reporting 0.0 s. The fields are now `midline_drift_px_worst_rows` and `..._aggregates`. **The manifest
this pass published still carries the old single key**, because fixing it in code without a third
compose would have left the documentation citing a field that does not exist in the live bytes; the
next run of this stamp's topic carries both.

**Grade: DROCAT `d02369e`, `drocat_dirty: true`** — a sibling session has the toolkit modified (and
moved the head twice during this pass, and added `53` alongside). Nothing above these 19 pages was
re-drawn except `45`'s seven, which the user asked for; `22`'s three pages keep their clean `e005a35`
pixels at α 0.5, and the deck states its alpha per page rather than once for the file.
