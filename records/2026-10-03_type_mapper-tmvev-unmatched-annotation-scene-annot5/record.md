# 2026-10-03 — `22` annot5: the 17 annotated neurons as whole-brain portraits, and a per-mapped-type page in the plate's own layout

**Question.** annot4 put all 77 `unmatched` pool targets on a deck, each cropped to its own arbor.
That answers "what does this neuron look like" and loses "where is it". The curator's ask here was
the other framing, for the **17 coded neurons only**: individual portraits exported through the
visualization → skeleton tab's own backend with the **full brain mesh** in frame, front view, plus
**aggregated per-mapped-type** views laid out like page 1 of
`figures/type_mapper-clock_profile_plate.pptx` but with the BANC column alone.

**Script.** `analysis/22_tmvev_unmatched_annotation_scene.py`:

```
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot5 --modes per-neuron,per-type \
       --scope annotated --framing full --views front
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot5 --modes per-neuron,per-type \
       --scope annotated --framing full --views front --skip-render
```

Only the first drew pixels (~2 min). The second re-composed from the first's profiles to repair a
manifest written by a still-unfixed deck test (see *Defects*), and reported `deck unchanged` for
both pages.

**Datasets / versions.** `banc_v888` index for native type/Class/cable; source run
`data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`;
colours from `user_data/clock_neuron_palette.csv` through `04.load_palette`; row order from
`user_data/clock_plate_row_order.csv`. DROCAT `c50233e`, `drocat_dirty: true`; the dirty set is 8
files and none is on the render path, measured again for this run (importing `visualize_skeleton`
loads 17 DROCAT modules, intersection with the dirty set empty). §5 still grades the flag: working
figures, not quotable ones.

**Parameters.** Viewport 1600×900 at scale 2, tube mode, `brain_mesh='native'` at
`(44,160,44,0.02)`, `neuron_alpha=0.5`, `skip_synapse=True`, `auto_crop=True` — `04`'s plate
settings; `views=['front']`; `--framing full` so the exporter's own whole-brain frame is what the
deck embeds (no `12.content_crop`).

## What was produced

| Artifact | Content |
| --- | --- |
| `data/raw/skeleton_profiles/type_mapper-unmatched-annot-annot5/BANC/plot-3d_…_202705/` | **per-neuron scene**, 17 layers named `{class} {FAFB type}->{BANC type} {bodyId}`, coloured by annotation class; 17 whole-brain front profiles; page HTML |
| `…/plot-3d_…_202803/` | **per-type scene**, 5 aggregate layers (one per mapped FAFB type), each drawn in that type's plate hue; 5 whole-brain front profiles |
| `figures/type_mapper-tmvev_unmatched_portraits-annotated-full.pptx` + `_1.._2.png` | the 17 portraits, 2 columns × 6 rows per A4 page (12 + 5) |
| `figures/type_mapper-tmvev_unmatched_bytype.pptx` + `_1.png` | the per-mapped-type page: 5 rows, label gutter + one BANC column, cell height 47.8 mm |
| `data/processed/type_mapper-unmatched_portraits-full-annot5/`, `…-unmatched_bytype-annot5/` | the pictures both decks embed |
| `data/processed/type_mapper-unmatched_annotation_sheet-annot5{,-tight}.png` | contact sheets of the same 17 profiles |
| `records/2026-10-03_type_mapper-tmvev-unmatched-annotation-scene-annot5/` | this folder |

**Rows on the per-type page** (plate order, `n` = neurons pooled on that branch):
`LPN 1` `#9467bd`, `s-CPDN3A 5` `#98df8a`, `s-CPDN3C 3` `#70883a`, `s-CPDN3D 6` `#dbdb8d`,
`s-CPDN3E 2` `#bcbd22` — 17 total.

**Verified, not assumed.**

- The per-type page's own `viz_layer_info.csv` was read back and compared with what the deck
  claims: **identical layer→neuron mapping for all 5 rows**, 17 neurons, and each row's colour in
  the page equals the hue the deck used.
- Both decks: every embedded picture hash-matches its stored crop — 17/17 and 5/5.
- `check_deck` re-opens each saved file: 17 pictures for 17 portraits, 5 for 5 rows, and
  `05.check_geometry` finds nothing overrunning A4.
- No profile touches its frame (the 2 px viewport gate ran on the render path).
- The 17 are the same `(bodyId, branch, code)` triples in both the versioned table and the run
  export; `--scope annotated` selects exactly the coded rows and the counts print as
  `{f: 9, s: 4, x: 4}`.

**What the whole-brain framing adds.** The tight crops of annot4 made the three
`s-CPDN3A -> CB1791` fragments look like three unrelated stubs; in the mesh frame they sit in the
same dorsal-anterior patch, which is the curator's point — they are pieces of one territory. The
per-type page makes the same statement per row: `s-CPDN3D`'s six are bilateral and dorsal,
`s-CPDN3E`'s two are small and lateral, `LPN`'s one reaches the ipsilateral neuropil. These are
descriptions of what the page shows, not new claims about the mapping.

## Three changes to `22` this run needed

1. **`--modes` is now a list** (`per-neuron`, `per-type`, `grouped`) instead of `--mode both`,
   because the two asks need different groupings and `both` had hardwired which pair.
2. **`--framing full|content`.** `content` keeps annot4's behaviour (the plate's cells); `full`
   stores the exporter's frame. For `per-type` the framing is forced to full and says so: an
   aggregate's subject is where the arbours sit, and a content crop answers that by deleting it.
3. **The portrait grid is solved from the pictures** (`plan_rows`): a ~3.03:1 whole-brain frame
   gives 2 × 6, while annot4's mixed tight crops (median aspect 3.16 but ranging 1.22–5.36) gave
   2 × 4. A fixed 8-cell grid would have wasted half of every whole-brain page.

## Defect found and fixed: a byte hash cannot tell whether a deck changed

`place_deck` is supposed to archive the live deck only when the new one differs. The first version
compared SHA-256 of the whole `.pptx`, and a `.pptx` is a zip whose entry timestamps change on
every save — so **every** re-composition looked like a change. Measured across today's four
archived decks: `195931` genuinely differs (the pre-plate-order 77-neuron deck), while `200121`,
`202935` and `202936` are content-identical to the file that replaced them. The test now compares
entry names and CRCs (`pptx_identity`), which is timestamp-free; the re-run above reports
`deck unchanged` and filed nothing. The three content-duplicate copies were moved to
`/tmp/spurious-deck-copies-20261003/` rather than deleted, and are not in git.

## Naming

`figures/<producer>-tmvev_unmatched_portraits.pptx` stays the plain name for the default parameter
set (all 77, content crop); any other set carries it in the filename —
`…-portraits-annotated-full.pptx` here. The per-type page has its own name,
`…-unmatched_bytype.pptx`, because it is a different figure, not another page of the same one.

## Next

- annot4's record claimed the third call "filed no archive copy"; that claim was false for the
  reason above and is corrected in that record.
- The aggregate page is the one to extend if the article wants the whole 77: 11 rows still fit an
  A4 page at ~21 mm per cell.
