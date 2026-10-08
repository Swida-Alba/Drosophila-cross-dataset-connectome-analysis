# 2026-10-05 — `22` annot12: every page on the disposition TOKEN — 10 fragments, 6 retyped, 6 excluded

**Question.** annot10 grouped the deck on the curator's LETTER, so its second panel held 12 "wrong
typing" neurons together. `16.token_for()` has split that letter since the final pass: 6 of them are
`retyped_clock` (the curator rejected the mapper's type and verified a type of §0 by eye — the neuron
STAYS in the validated table) and 6 are `unmatched_excluded` (nothing clock-like stands behind the
rejection — the neuron is REMOVED). A figure that draws kept and removed in one panel argues against the
curation it reviews. Can the deck move onto the token, on all three pages, with the same gates?

**Script.** `python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot12 --modes
per-class,per-neuron,class-by-type --scope annotated --framing full --views front --grid 3x4
--portrait-order class` — one real render, one compose. A render was forced, not chosen: the layer
labels carry the group words, so annot10's 2-layer and 12-layer scenes cannot serve 3 and 14, and
`--skip-render` selects by layer count alone.

**Versions.** `banc_v888`; source cell
`data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`;
palette and row order from `user_data/`. **DROCAT `e005a35`, `drocat_dirty: false` for both acts**: the
three scenes are stamped `20261005_214049` / `_214122` / `_214220`, all after `e005a35` was committed at
21:30:11, and the compose ran on the same clean tree — so the caption takes its `pixels rendered here on
DROCAT e005a35 clean` branch (the split clause only fires when a scene is reused). This is the reason the
run exists: annot11 rendered the same figure at 21:30:04, seven seconds before that commit, so its three
scenes straddled a tree change and §5 could not grade them as one.

## What changed in the script

| site | what it now does |
| --- | --- |
| the vocabulary | `DEFINITION` / `CLASS_SHORT` / `CLASS_ORDER` / `CLASS_HUE` (letter-keyed) are GONE, replaced by `GROUP_OF` / `GROUP_SHORT` / `GROUP_ORDER` / `GROUP_HUE` keyed on the token. One vocabulary, because a second, letter-shaped one is the defect AGENTS §9 already records |
| `group_of(code, verified)` | the token for a row, through `native16().token_for()` — `22` never restates the rule, and an unknown token REFUSES rather than drawing in a default hue |
| `per-class` / `class-by-type` / `grouped` / the portrait bands and captions | all group, sort, colour and name on the token, so page 1's panels, page 2's grids and page 3's columns are the same partition read three ways |
| `build_class_columns_deck` | draws at the **portrait page's cell size**, which is handed to it: `build_portrait_deck` now returns the box its pictures were fitted into, `portrait_cell_box()` measures that box out of the live deck when this run built no portrait page, and the cell is built the way a portrait cell is — picture aspect-fitted into `slot_w x img_h`, two-line caption UNDER it. The label column beside the panel is gone, because 3 x 58.67 mm cells plus gutters fill the text width exactly and a side label cannot fit alongside one |
| a heading-size solver + three refusals | a column heading is a non-clipping box too: 10 pt over 58.67 mm holds ~32 chars and "wrong typing, retyped by eye - 6 neurons" is 40, so the size steps down to a 7.5 pt floor and then refuses; a caption that would wrap onto its own count refuses; and a page whose rows cannot fit at the inherited cell size refuses with "fewer rows per column, not a smaller cell" — the size is the claim, so it is never the thing that gives |
| `check_cell_equality()` | after the save, reads both pages' placed boxes out of the STAGED bytes and refuses if the breakdown page's largest cell differs from the portrait page's by more than 0.02 mm. Largest rather than modal, because a cell is aspect-fitted: a stub draws smaller on either page, while the cell that reaches the box width proves which box was used |

## What the deck holds

`figures/type_mapper-tmvev_unmatched-annotated.pptx` **`0943e51232cc…`**, 3 pages / **39** pictures
[3, 22, 14], measured out of the saved file:

| page | geometry |
| --- | --- |
| 1, panels | `fragments only` 10 (`#d62728`) / `wrong typing, retyped by eye` 6 (`#17becf`) / `wrong typing, excluded` 6 (`#7f7f7f`), each 150 × 49.53 mm, rows at 27.0 / 81.5 / 136.1 mm, **content bottom 185.6 mm of the 287 mm band** — the page stops where its last panel does |
| 2, portraits | three grids on one page, `3 x 4` per panel: headings at 26.0 / 155.5 / 223.2 mm, captions leading with `fragment` / `retyped` / `excluded` in the group hue, `[is TYPE]` unchanged |
| 3, breakdown | three columns at x = 12 / 75.67 / 139.33 mm — the portrait page's own grid — each cell **58.67 x 19.37 mm**, identical to page 2's placed boxes, caption under the panel, row pitch **31.37 mm**, 4 / 5 / 5 rows, last picture bottom 176.85 inside the 287 mm band, headings at 7.5 pt |

Page 3's rows sit at pitch **31.37 mm** (`COMPACT_GAP_MM = 6.0`, the clear a caption needs from the
panel under it) and the page ends at **176.85 mm**, against the 269.1 mm the distribute-to-fill version
reached. Page 1's rows are now derived the same way: `05.build_deck` was handed
`row_h = usable_h / len(rows)`, a formula written when this page carried 8 to 12 rows — with three
panels it gave each row 85 mm for a 49.5 mm picture, and every count passed while the page read as an
empty figure with three pictures in it. `row_h` is now the widest panel's own fitted height plus its
2 mm slack, and both pages refuse if the compact block would not fit rather than silently stretching.

The same-scale claim is measured, not asserted: `cell_equality` in the manifest reads
`portrait_cell_mm == breakdown_cell_mm == [58.67, 19.37]` out of the saved file, and
`cell_source: this run's portrait page` records where the box came from.

Column sums are gated against the token counted from the rows, not from the labels:
10 = 3+1+4+2, 6 = 1+1+2+1+1, 6 = 1+1+1+2+1. The `(disposition, type)` rows went 12 → **14** because
`s-CPDN3A` and `s-CPDN3D` now appear in both `x` columns — annot10's 12 rows were the (letter, type)
space, which could not show the same type kept in one half and removed in the other.

Verified three ways: the geometry above read out of the deck, a LibreOffice raster of all three pages,
and a 1:1 digest check that each page's embedded pictures are exactly the intermediates the manifest
names (3 + 22 + 14, 0 extra).

## What the split shows

The two `x` panels look ALIKE and that is the finding: the cyan retyped arbors and the grey excluded
arbors are both long, branched, neuropil-spanning traces — the evidence quality is the same, so the
difference between them is not what the curator saw but what it turned out to be, a clock letter
against nothing clock-like. The red `fragments only` panel is the one that looks different (specks and
stubs, dorsal-lateral), which is where the letter `f` was always the weaker trace. So the figure's
argument is now: `f` is a problem with the CELL, the two `x` halves are the same cell adjudicated in
opposite directions — and only 6 of the 12 survive into `35`'s validated table.

## The gates, and what they cost

`header_fits` refused twice this round and both times the caption was shortened, not the gate: page 1 at
21.2 mm against the 21.0 mm band `05.build_deck` leaves, page 2 at 24.7 mm against 22.0. The page-2
refusal took two attempts because the string the gate scores is not the string the caller wrote —
`build_portrait_deck` appends `| grid 3 x 4 per panel` — and the width it scores is the grid's
`block_w`, not the page. The heading solver did what it was built to do: it put the three column
headings at its 7.5 pt floor rather than let a second line draw across the first row's label. If the
article wants larger headings, the lever is `GROUP_OF` (shorter words), not the solver.

## Chain

annot10 `959110ed8933…` (letter axis, 3 pages / 36 pictures) → annot11 `9ee72294356c…` (token axis,
39 pictures, rendered across a DROCAT commit) → annot12 `29ba2e7f7054…` (token axis, breakdown cells at
36 mm) → annot12 `01f66cd96985…` (the same 39 pictures with page 3's cells at page 2's size) → **annot12 `0943e51232cc…`** live, pages 1 and 3 compacted to end where their last panel does.
annot11's record folder is archived at `archive/2026-10-05_superseded-annot11-render-grade/records/`,
its deck at `archive/2026-10-05_superseded/214303/figures/`, annot10's deck at
`…/213641/figures/`, the 36 mm pass at `…/221048/figures/` and the full-page pass at
`…/222452/figures/` — all five digests verified against the files. **The re-render moved no pixels:** all 22 portrait crops
and all 17 aggregate cells hash byte-identical between annot11 and annot12, which says the straddled
commit changed nothing visible — and is still not the same as a certified tree, which is why annot12 is
the figure. Both recompositions since (page 3's cell size, then the compaction of pages 1 and 3) left every
one of those 39 picture digests unchanged: the pages moved, the pixels did not.

## Next

- If the article wants the LETTER view back beside the token view, `--modes per-type` is one flag away
  and composes into the same deck; nothing in the run forbids a page per axis.


## Follow-up (2026-10-08): this deck was renamed and grew three pages

The file this run filed, `figures/type_mapper-tmvev_unmatched-annotated.pptx`, is now
**`figures/type_mapper-validation-expansion.pptx`** (a `git mv`, so the bytes are one rename in
history), and `45` appended three pages to it — the merged male-CNS expansion by settled letter, the
26 individual profiles, and BANC's verified addition `SMP540`. Its name is now formed in one place,
`22.deck_path()`, which this script composes through, so a `22` rebuild and a `45` append cannot
disagree about which file is the deck. **A `22` rebuild drops the appended pages** (it composes from
scratch), so the order after an owner rebuild is `22 → 45`, the same relationship `38` has to `28`.

Nothing in this record's argument changed: the three pages it describes are the same pixels, and
their embedded picture digests are re-checked by `45` on every append.
