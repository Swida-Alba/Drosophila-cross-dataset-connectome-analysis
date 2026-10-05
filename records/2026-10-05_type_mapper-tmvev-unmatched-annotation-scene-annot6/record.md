# 2026-10-05 — `22` annot6: the coded population is 18 neurons, so the deck needed new pixels

**Question.** The curated table grew an 18th disposition (`720575941442027983`, `DN1pA → DN1pA`,
coded `x`), and `annot5`'s deck held 17. `--skip-render` cannot serve that: it selects a scene by its
layer count, and no 18-layer scene exists. So this generation **rendered**.

**Script.**

```
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot6 --modes per-neuron,per-type \
       --scope annotated --framing full --views front
```

`--grid` was left at its `annot5` default of `auto`, and `stated_grid()` inherited **`3 x 6`** out of
the live deck's own note line — the layout the 10-03 record states as a decision. That grid holds
18 cells exactly, so 18 portraits fit one page instead of splitting onto two.

**Datasets / versions.** `banc_v888` index for native `type`/`Class`/`Cable length (nm)`; source cell
`data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`;
colours `user_data/clock_neuron_palette.csv` via `04.load_palette`; row order
`user_data/clock_plate_row_order.csv`. **DROCAT `6020293`, clean, and this time the flag is earned** —
unlike the annot5 recomposition, these pixels were drawn on a committed tree, so the scene is a
quotable rendering of the current curation (subject to §5's rule that the *curation* it visualises is
still moving, see below).

## What was produced

| Artifact | Content |
| --- | --- |
| `data/raw/skeleton_profiles/type_mapper-unmatched-annot-annot6/BANC/plot-3d_BANC_LPN_DN1pA_etc4_20261005_155026/` | **per-neuron scene**, 18 layers (`{class} {FAFB}->{BANC} {bodyId}`), coloured by annotation class; 18 whole-brain front profiles; page HTML |
| same folder, second scene (per-type) | **6 aggregate layers** — `LPN 1, DN1pA 1, s-CPDN3A 5, s-CPDN3C 3, s-CPDN3D 6, s-CPDN3E 2` = 18; `DN1pA` is a new row, the `x` that arrived today |
| `data/processed/type_mapper-unmatched-annot-annot6/{portraits-full/,bytype/}` | the 24 pictures the deck embeds (18 + 6) |
| `figures/type_mapper-tmvev_unmatched-annotated.pptx` | **2 pages, 24 pictures**: page 1 the per-mapped-type map, page 2 the 18 portraits at the inherited `3 x 6` |
| `figures/type_mapper-tmvev_unmatched-annotated/{1,2}.png` | its previews, one canvas per page; nothing stranded (`pruned []`) |
| `archive/2026-10-05_superseded/<hhmmss>/figures/` | the annot5 deck it replaced (`replaced_a_deck: true`) |
| `records/2026-10-05_type_mapper-tmvev-unmatched-annotation-scene-annot6/` | this folder (`annotation_scene_manifest.json`, `provenance.json`, this record) |

**Read back from the saved deck, not from the run's own prints:** 2 slides, 24 pictures, the page
note says `grid 3 x 6`, and the caption tally is **fragment 10 / wrong soma 3 / wrong typing 5** —
which matches the curated table's census (`{'': 59, f: 10, s: 3, x: 5}`) and the manifest's
`codes` line. Scene inventory: per-neuron 18 layers / 18 profiles, per-type 6 / 6. The viewport-cut
gate ran on the render path (no profile touches its frame at 1600×900).

Render wall time 8.8 s for the skeletons plus ~7 s of individual exports — the fetch is cached, so a
18-neuron scene is cheap; the 10-03 "~2 min" figure was the cold cache.

## What this deck does NOT show

Three of the 18 are exactly the neurons the curator has now given a **human-verified FAFB type**
(`DN2`, `DN1pD` ×2 — see
`records/2026-10-05_banc-human-verified-type-assignments/`), and this figure still captions them by
failure class only (`wrong typing`), because `22` reads the curated annotation table, not `16`'s
roster. If that record's reading B is adopted (the neuron stays in the population, retyped), the
caption and the per-type row should name the corrected type beside the class — a change to `22`'s
input list, not a re-render of these pixels.
