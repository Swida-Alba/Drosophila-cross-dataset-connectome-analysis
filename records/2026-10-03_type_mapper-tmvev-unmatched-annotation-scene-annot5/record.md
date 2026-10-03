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
| `figures/type_mapper-tmvev_unmatched-annotated.pptx` | **two pages**: page 1 the per-mapped-type rows (5), page 2 all 17 individual portraits in a 3 × 6 grid |
| `figures/type_mapper-tmvev_unmatched-annotated/{1,2}.png` | its page previews — one per slide, in a folder named after the deck |
| `data/processed/type_mapper-unmatched-annot-annot5/portraits-full/`, `…/bytype/` | the 22 pictures the deck embeds (17 + 5), one folder for the run |
| `data/processed/type_mapper-unmatched-annot-annot5/` | the run's derived files together; its contact sheets were dropped as redundant to the deck and the two that existed moved to `archive/2026-10-03_superseded-unmatched-sheets/` |
| `records/2026-10-03_type_mapper-tmvev-unmatched-annotation-scene-annot5/` | this folder |

**The two decks were then combined into one** (the user's ask, 2026-10-03 evening): the aggregate
page is page 1 and the portraits follow, because the aggregate is the map and the portraits are its
detail — split across two files a reader opens one and forgets the other. Composition goes through
`05.build_deck(…, prs=prs, save=False)` for page 1 and `build_portrait_deck(…, prs=prs,
slide_start=2, save=False)` for the rest, into one `Presentation` saved once, so the plate's row
layout and the portrait grid share a file without either reimplementing the other. The two separate
decks, their three loose previews and annot4's deck with its ten went to
`archive/2026-10-03_superseded-unmatched-decks/figures/`.

**Then the 17 compacted onto one page.** `--grid 3x6` puts every portrait on a single slide (18
slots, 17 filled), so the deck is two pages: the map, then every neuron. The grid is now a stated
parameter rather than only a measurement (`--grid auto` keeps the aspect-solved default the
77-neuron deck uses); a grid too small for the population **fails the run** instead of spilling onto
a second slide; and the page's own note line carries `| grid 3 x 6`, because a layout that lives
only in the command is a layout that silently reverts on the next re-run. At 3 columns the slot is
58.67 mm wide, so a 3.03:1 whole-brain cell draws 19.4 mm inside a 40.17 mm row and the two caption
lines fit beneath it without touching the next row.

That re-run also exposed a preview defect: the folder still held `3.png` after the deck lost its
third page. A preview with no page is worse than none — a reader looks for slide 3 — so
`05.prune_previews(deck, n)` now deletes any numbered preview past the last page, and the run
reports `pruned ['3.png']`. (`05` itself cannot strand one: it archives the whole folder before
rewriting it.) Verified after the relayout: 2 slides holding 5 and 17 pictures, all 22 embedded
blobs hash-matching their source files, geometry clean, and the three-page deck filed at
`archive/2026-10-03_superseded/214159/` because it genuinely changed.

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

## `figures/` now holds a deck, not a deck and its dumps

The page previews moved out of the loose namespace: `05.preview_file(deck, n)` writes
`figures/<deck stem>/<n>.png`, and `05.preview_dir(deck)` is what a caller archives alongside the
pptx. `05`'s supersede sweep was updated with it — it used to glob `figures/<stem>_[0-9]*.png`,
whose own comment records that a wrong pattern there silently overwrote a previous generation
instead of filing it. One folder per deck means the sweep cannot miss.

Two more things that rule exposed:

- `05.build_deck` gained `prs=` / `save=` so another script can compose a page INTO a deck. It
  creates a fresh one-page Presentation today, which is why `07`/`08`/`13`/`21` each hand-append
  their own page and `22` could not put its aggregate page and its portraits in one file.
- The preview path is derived from the deck path handed in, so composing into a **staged** file
  first wrote the previews into `figures/<stem>.staged/` on the first combined build. Fixed by
  passing the live deck path with `save=False` (the staged file is only where the bytes are saved
  before `place_deck` decides whether they changed). Measured, not assumed: the stray folder was
  there, three PNGs in it, and `figures/…-annotated/` was not.

`08`, `13` and `21` still compute `deck.with_name(f"{deck.stem}_{page_no}.png")` inline. They are
under another session's uncommitted sweep right now, so the one-line change to route them through
`05.preview_file` is owed to the docs sweep rather than mixed into their diff — until then the
plate's own page previews stay loose, because `05` would otherwise write page 1 into a folder while
`08`/`13`/`21` write pages 3, 4, 5, 6 beside it.

## Naming

`figures/<producer>-tmvev_unmatched-<scope>.pptx` — the deck is named for the population it covers
(`-annotated` here, `-all` for the 77), because scope is what a reader cannot tell from opening it.
Framing and class colours are in the page note, not the filename. annot4's `-all` deck was
archived with this change rather than renamed: `22 --stamp annot4 --modes per-neuron,grouped
--scope all --framing content --skip-render` regenerates it from pixels that are still on disk.

## One folder per run, and the move proved itself

`22` then stopped scattering four names per stamp: everything it derives now lands in
`data/processed/<producer>-unmatched-annot-<stamp>/` — `portraits-<framing>/`, `bytype/`,
`layers.csv` — the same shape `figures/` uses for a deck and its pages, so a superseded run is one
directory to move rather than a glob. The contact-sheet step went with it: two PNGs per run that
re-present the profiles the deck already shows page by page.

The re-run over the moved files reported **`deck unchanged`**, which is the proof the relocation
moved no pixels — `place_deck` compares the deck's zip entry names and CRCs, and the embedded
images are those files. Had any crop differed, the deck would have differed and been archived.

## Next

- annot4's record claimed the third call "filed no archive copy"; that claim was false for the
  reason above and is corrected in that record.
- The aggregate page is the one to extend if the article wants the whole 77: 11 rows still fit an
  A4 page at ~21 mm per cell.
