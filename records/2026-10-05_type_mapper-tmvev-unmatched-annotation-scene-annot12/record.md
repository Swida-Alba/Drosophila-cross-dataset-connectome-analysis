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
| `build_class_columns_deck` | sizes itself to the column count: 2 columns keep annot10's measured 12 mm gutter / 34 mm label / 50 mm panel, 3 columns take their width out of the LABEL (8 mm gutter, 18.67 mm label, 36 mm panel), and a panel below 30 mm refuses |
| a heading-size solver + two new refusals | a column heading is a non-clipping box too: 10 pt over 56.67 mm holds ~31 chars and "wrong typing, retyped by eye - 6 neurons" is 40, so the size steps down to a 7.5 pt floor and then refuses; a row label that would wrap onto its own count refuses; the manifest records `heading_pt` and `layout_mm` |

## What the deck holds

`figures/type_mapper-tmvev_unmatched-annotated.pptx` **`29ba2e7f7054…`**, 3 pages / **39** pictures
[3, 22, 14], measured out of the saved file:

| page | geometry |
| --- | --- |
| 1, panels | `fragments only` 10 (`#d62728`) / `wrong typing, retyped by eye` 6 (`#17becf`) / `wrong typing, excluded` 6 (`#7f7f7f`), each 150 mm wide, labels at 64.5 / 152.5 / 240.5 mm |
| 2, portraits | three grids on one page, `3 x 4` per panel: headings at 26.0 / 155.5 / 223.2 mm, captions leading with `fragment` / `retyped` / `excluded` in the group hue, `[is TYPE]` unchanged |
| 3, breakdown | three columns at x = 12 / 76.7 / 141.3 mm (56.67 wide, 18.67 label + 2 gap + 36 panel), row 49.4 mm, 4 / 5 / 5 rows, last picture bottom 268.2 inside the 287 mm band, headings at 7.5 pt |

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
39 pictures, rendered across a DROCAT commit) → **annot12 `29ba2e7f7054…`** live. annot11's record folder
is archived at `archive/2026-10-05_superseded-annot11-render-grade/records/`, its deck at
`archive/2026-10-05_superseded/214303/figures/`, and annot10's deck at
`archive/2026-10-05_superseded/213641/figures/` — all three digests verified against the files. **The re-render moved no pixels:** all 22 portrait crops
and all 17 aggregate cells hash byte-identical between annot11 and annot12, which says the straddled
commit changed nothing visible — and is still not the same as a certified tree, which is why annot12 is
the figure.

## Next

- `21`/`28`'s plates still await a render on a committed tree (task #11), and `28`'s BANC page is now on
  `35`'s 198-verified basis.
- If the article wants the LETTER view back beside the token view, `--modes per-type` is one flag away
  and composes into the same deck; nothing in the run forbids a page per axis.
