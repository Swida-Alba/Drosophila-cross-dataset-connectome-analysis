# 2026-10-03 — `22` annot4: the 77 unmatched pool targets, front view, as a portrait deck and two scenes

**Question.** The curator's table (`user_data/tmvev_banc_unmatched_annotations.csv`) now carries all
77 of the BANC curated cell's `unmatched` pool targets: 17 coded (`f` 9, `s` 4, `x` 4) and 60 left
blank, which means *fits the morphology of the branch*. Three things were asked for: keep only the
front view, put every portrait in a PPTX built like the plate deck, and store one HTML skeleton
scene of all 77 grouped and coloured by mapped FAFB type and annotation class.

**Script.** `analysis/22_tmvev_unmatched_annotation_scene.py`, run three times:

```
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot4 --mode both --scope all --views front
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot4 --mode per-neuron --scope all --views front --skip-render
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot4 --mode both --scope all --views front --skip-render
```

Only the first drew pixels (~4 min: 77 layers, then 19). The second added the deck's plate order
and re-composed from the first call's profiles; the third is that second call's own repair (see
*Defects 1*), and it changed no picture. It did file an archive copy of a deck it had not changed:
the no-op test then in place hashed the whole `.pptx`, and a pptx is a zip whose entry timestamps
move on every save. Measured later the same day (`annot5`'s record names the four archived decks
and which of them really differ), the test now compares entry names and CRCs instead.

**Datasets / versions.** Renders read `banc_v888` (`neuron_indexes/banc_v888/neuron_index.parquet`
for native `type`/`Class`/`Cable length (nm)`); the source run is
`data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`.
DROCAT head `c50233e`, `drocat_dirty: true`. The dirty set is 8 files
(`docs/core-features/*`, `skills/drocat-usage/tabs/find-shortest.md`, `src/coana.py`,
`src/comparison/comparison_analyzer.py`, `src/type_level_refill.py`, two tests) and **none of them
is on the render path, measured rather than inferred**: importing `visualize_skeleton` loads 17
DROCAT modules, and the intersection with the dirty set is empty (`/tmp/dirty_reach.py`). §5 still
grades the flag, so the deck is a working figure, not a quotable one.

**Parameters.** Viewport 1600×900 at scale 2, tube mode, `brain_mesh='native'` at
`(44,160,44,0.02)`, `neuron_alpha=0.5`, `skip_synapse=True`, `export_views=False` — `04`'s plate
settings; `views=['front']`. Deck: A4 portrait on `05`'s frame (`MARGIN_X 12`, `TOP_BAND 26`,
`BOTTOM 10` mm), 2 × 4 cells per slide, slot 90.5 × 56.25 mm with a 6 mm caption band, so
77 portraits → 10 slides.

## What was produced

| Artifact | Content |
| --- | --- |
| `data/raw/skeleton_profiles/type_mapper-unmatched-annot-annot4/BANC/plot-3d_…_195125/` | **per-neuron scene**: 77 layers, one neuron each, named `{class} {FAFB type}->{BANC type} {bodyId}`, coloured by **annotation class**; 77 front profiles; page HTML 17.72 MB |
| `…/plot-3d_…_195456/` | **grouped scene**: 19 layers named `{FAFB type} :: {class}` (the validator's own `group :: category` convention), coloured by **mapped FAFB type** from `user_data/clock_neuron_palette.csv` through `04.load_palette`; 19 front profiles; page HTML 17.70 MB |
| `figures/type_mapper-tmvev_unmatched_portraits.pptx` + `_1.._10.png` | the deck: 77 portraits, 8 per A4 page, one preview canvas per slide |
| `data/processed/type_mapper-unmatched-annot-annot4/portraits-content/` | the 77 minimal crops the deck embeds (relocated from `…_portraits-annot4/` on 2026-10-03; see *Layout*) |
| `archive/2026-10-03_superseded-unmatched-sheets/data_processed/…_sheet-annot4{,-tight}.png` | contact sheets, 77 cells each (5400×4446 / 4200×5746) — superseded by the deck as the review surface |
| `data/processed/type_mapper-unmatched-annot-annot4/layers.csv` | the 19 grouped layers with code, definition, member bodyIds and hue |
| `records/2026-10-03_type_mapper-tmvev-unmatched-annotation-scene-annot4/` | this folder |

**Verified, not assumed.**

- Both copies of the curator's codes are the same 77 `(bodyId, branch, code)` triples — and the
  comparison now covers the **blank** code, which the 17-only check could not see. A bodyId
  annotated on two branches would abort: the per-neuron scene draws one layer per neuron, so a
  split verdict cannot be drawn twice under two labels.
- `viz_layer_info.csv` in each page: 77 layers / 77 neurons, and 19 layers / 77 neurons. The
  grouped page's own layer→neuron assignment was read back and compared with
  `type_mapper-unmatched-annot-annot4/layers.csv`: **identical for all 19 layers**, 77 unique
  neurons, and every
  layer's colour in the page equals the hue in the table. The HTML scene and the table cannot
  disagree silently.
- All 77 pictures embedded in the deck hash-match their crop file **byte-for-byte** — python-pptx
  passes the PNG through, so the deck holds exactly the intermediates the manifest lists (the
  check `05`'s row-order note asks for).
- `check_deck` re-opens the saved file: 10 slides, 77 pictures for 77 portraits, nothing overruns
  the A4 page (`05.check_geometry`).
- Viewport-cut gate: no profile's content touches its frame (margin < 2 px). The threshold is 2,
  not `05`'s 8, because `export_individuals_from_html` already auto-crops each cell.
- The 19 grouped layers sum to 77 members: `fits branch` 60, `fragment` 9, `wrong soma` 4,
  `wrong typing` 4.

**Cable length by class** (from the `banc_v888` index, truncated nm — min / median / max):

| class | n | min | median | max |
| --- | --- | --- | --- | --- |
| `""` fits branch | 60 | 258 | 647 | 1,814 |
| `f` fragment | 9 | 68 | 102 | 294 |
| `s` wrong soma location | 4 | 113 | 934 | 1,045 |
| `x` wrong typing | 4 | 713 | 1,018 | 1,140 |

The separation the annot3 record found holds on the full 77: every `f` is under 300 nm while the
shortest `fits branch` arbor is 258 nm, so the two classes overlap at one neuron, not nine.

**Deck order is the plate's, the scene's is the export's.** The deck sorts portraits by
`user_data/clock_plate_row_order.csv` rank, then class, then bodyId (so `LPN` first, then the DN1p
series, then the CPDN3 block — the sequence a reader already has from the plate). The scene legends
keep `pool_categories_annotation.csv`'s row order so a legend line can be diffed against the export
line-for-line. `05`'s rule applies to the sort: a type absent from the curated order aborts rather
than vanishing.

## Defects this run caused, and what was changed for them

1. **A `--skip-render --mode per-neuron` rebuild rewrote the whole manifest** and left it listing
   only the per-neuron scene, while the grouped scene was still on disk — a manifest that
   under-describes its own stamp. Fixed by rebuilding with `--mode both`. The archive call was made
   content-aware in the same pass, but its first form (whole-file SHA-256) could not detect a
   no-op, so it still filed a copy of an unchanged deck; see *Script* and `annot5`'s record.
2. **`load_palette` returns the whole curated table**, so the first print claimed "21 mapped FAFB
   types resolved" for a set of 11. It now prints the subset it was asked about and fails through
   `04`'s own guard if a type has no entry or is black.
3. The old `--views front,left` default is gone: a side view of a fragment cannot be told from a
   fragment, so the second camera added pixels and no evidence. The script says so when a caller
   passes other views.

## Superseded

`annot3` (the 17 coded neurons, front + left, grouped **by branch**) is replaced: same population's
annotated subset, fewer views, and a grouping the new ask retired. Its scene moved to
`archive/2026-10-03_superseded-unmatched-annot-3/` and its record folder with it, per §3/§5.

`annot5` later the same day asked for the 17 coded neurons as whole-brain portraits plus a
per-mapped-type page, and the two were combined into one deck. **This run's deck and its ten page
previews moved to `archive/2026-10-03_superseded-unmatched-decks/figures/`** — the 77-neuron
population is still the one the article cites, and the deck regenerates from pixels that remain on
disk:

```
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot4 --modes per-neuron,grouped \
       --scope all --framing content --views front --skip-render
```

Its scenes (`data/raw/skeleton_profiles/type_mapper-unmatched-annot-annot4/`), crops, contact sheets
and layer inventory all stay where they are.

## Windows caveat, stated once

DROCAT names a scene's page HTML from the raw layer labels, so these page files contain `:` and `>`
(the grouped labels read `DN1pA :: fits branch`). Legal on APFS, illegal on NTFS. Nothing tracked
carries them — `data/` is git-ignored — but a Windows re-test must re-render the scene, not copy
this folder across.

## Layout, settled after the run

Later the same day `22` was restructured so a run's derived files live in **one folder** —
`data/processed/<producer>-unmatched-annot-<stamp>/` with `portraits-<framing>/`, `bytype/` and
`layers.csv` — instead of four loose names sharing a stamp, and the contact-sheet step was dropped:
the deck is the review surface for exactly those profiles, and `12.build_sheet` remains `12`'s own
tool. This run's two sheets went to
`archive/2026-10-03_superseded-unmatched-sheets/data_processed/` rather than being deleted, and its
manifest was repointed with a `processed_relocated` block naming every old→new pair, so the record
still states what the run wrote where it wrote it.

## Next

- The 60 `fits branch` neurons are the article's problem, not the 17: `unmatched` there means the
  connectivity ranks said no while the arbor says yes. A connectivity read of those 60 (who they
  actually touch, against the branch they were pooled on) is the measurement that turns "looks
  right" into a claim.
- If a quotable version of this deck is wanted, re-run `22` after DROCAT commits.
