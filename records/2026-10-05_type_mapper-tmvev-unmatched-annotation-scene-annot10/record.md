# 2026-10-05 — `22` annot10: every page on the curator's axis — two class panels, two portrait grids, two type columns

**Question.** annot9 put the curator's two classes on page 1 and left the rest of the deck organised by
anything but them: 22 portraits in one `3 x 8` grid, and no type breakdown at all. If `f` and `x` are two
kinds of failure, the figure should read that way on **every** page. Four asks, in order, each of which
moved the layout rather than the data:

| ask | what it became |
| --- | --- |
| page 2 as 10 + 12, ordered fragments-then-typing | the portraits sorted by class inside the plate's anatomical order |
| one more page of type breakdown, from page 1 | a third page: the 12 `(class, mapped FAFB type)` rows |
| separate the 22 images into two panels, two grids | `--portrait-order class` now draws **two grids on one page**, each under a heading painted in its class hue |
| the type breakdown in two cols | the third page is **one column per class**, not one 12-row list |

**Script.** `python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot10 --modes
per-class,per-neuron,class-by-type --scope annotated --framing full --views front --grid 3x4
--portrait-order class --skip-render`

**Datasets / versions.** `banc_v888`; source cell
`data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`;
palette and row order from `user_data/`. **The pixels and the compose are different runs of DROCAT**: the
three scenes were rendered at `20261005_203028`/`_203059`/`_203156` on `2154785e` with
`drocat_dirty: false` (annot9's clean render, reused whole), while the recompositions ran later on a tree
that had moved — a sibling session committed `351d91c` (pair-report display work, nothing on
`visualize_skeleton`'s path) partway through this round, so the last build reads
`pixels from the 20261005_203028..203156 renders, composed on DROCAT 351d91c clean`. The caption used to
carry one word for the pair, which is how a clean render gets published as an unquotable figure and a
dirty one as a clean: the two are now named separately.

## What was added to the script

| site | what it now does |
| --- | --- |
| `deck_parts["aggregates"]` + `page_plan` | annot9's one-slot limitation is gone: aggregates are a LIST and pages compose in `--modes` order, so `per-class,per-neuron,class-by-type` draws the panels, the portraits, then their breakdown — each page under the one it opens up |
| new mode `class-by-type` | keys `(class, type)` sorted by `CLASS_ORDER` then the plate's row rank, label `fragments only :: s-CPDN3A`, ink the type's plate hue; gated to **partition** the 22 rows exactly |
| `build_portrait_deck(..., bands=)` | pages × bands with a running `cursor`: a heading box per class in its hue, `band_top += PANEL_HEAD_MM`, and an overflow refusal if a band's last row passes `PAGE_H_MM - BOTTOM_MM`. A first version reset `band_top` per band, which would have started both grids at the same y — no count could see it |
| `build_class_columns_deck(...)` | the breakdown page's own grid: one column per class, **equal row height across columns** so a panel in the 4-row column is the size of one in the 8-row column, 34 mm label + aspect-fitted panel, heading in the class hue, per-column bottom refusal |
| a column-sum gate | each column's rows must sum to the class counted from `rows` (10 = 3+1+4+2, 12 = 1+1+1+1+3+2+2+1), not to its own labels — a grouping that lost a type would otherwise shrink the panel above it silently |
| `header_fits(width, box_h, title, note)` | measures chars/line from the box width and the pt size (05's own arithmetic) and refuses before drawing. Applied to all three page kinds; `28` carries the same rule for the same reason |

## What the deck holds

Read back out of the saved file — `959110ed8933…`, **3 pages / 36 pictures** [2, 22, 12]:

| page | geometry measured from the deck |
| --- | --- |
| 1, `per-class` | unchanged from annot9: `fragments only` (10, `#d62728`) over `wrong typing` (12, `#7f7f7f`), 150 × 49.5 mm |
| 2, portraits | two grids, `3 x 4` **per panel** (the note line states `grid 3 x 4 per panel`, so a future `--grid auto` inherits it through `stated_grid()`); band 1 at 32.0–154.5 mm, band 2 at 164.5–287.0 mm, row 27.62 mm, headings `fragments only - 10 neurons` / `wrong typing - 12 neurons` |
| 3, breakdown | columns at x = 12 and 111 mm, each 87 mm wide: 34 mm label + 3 mm gap + a 50 × 16.5 mm panel; row 29.25 mm, 4 rows left and 8 right, last image bottom 280.6 mm inside the 287 mm band |

All three headers were re-rasterised through LibreOffice (`soffice --convert-to pdf` + `pdftoppm`), not
just the changed one: page 2's note is 3 lines in a 22 mm box and page 3's title wraps to 2, and the
preview canvas draws the title line only.

## What the round caught in itself

The header gate that annot10 introduced had **never executed** when it was written: it referenced
`top_band_mm` inside `build_bytype_deck`, a name that exists only as `05.build_deck`'s parameter, and the
post-build resize used `Pt`, which that function does not import. `py_compile` passed both times; the
first real build crashed on page 1. `python -m pyflakes` then found a third — `ImageDraw` undefined in
the new column builder — before that page was ever drawn. A gate is code too, and a syntax check cannot
see an undefined name.

The gate then earned its keep on the very next edit: lengthening the grade clause pushed page 2's note to
a 4th line and the run **refused** — `the portrait page's header needs 24.7 mm of the 22.0 mm band (2
title + 4 note lines) — the rest would draw on the first row`. The fix was to shorten the caption, not to
loosen the gate.

## Chain

`cc4ea849b464` (annot9, 2 pages) → `050fd7d94a90` (3 pages, single-column breakdown) → `e2548bad9992`
(two portrait grids) → `64a813cbea45` (two-column breakdown) → `cb08131c701c` (grade clause split into
pixels-and-compose, its stamp span mis-sliced as `.._203156`) → `8256c961b7c3` (slice fixed) →
**`959110ed8933` live** (the `n BANC` count drawn on the breakdown page's preview canvas). The six
superseded decks are at
`archive/2026-10-05_superseded/{203234,203915,205145,205635,205703,210327}/figures/`, each digest verified
against the file it replaced. The refused build placed no deck, which is the point of a pre-build gate.
That last step's whole delta is one text node: comparing the two zips entry by entry, only
`ppt/slides/slide2.xml` differs, and within it only the grade clause — DROCAT had moved to `351d91c`
clean, so the caption re-measured. No picture moved.

## Concurrency, measured

Through the first four passes PowerPoint held the deck open
(`figures/~$type_mapper-tmvev_unmatched-annotated.pptx`, 20:22), so **a save from that window would have
overwritten whatever the script placed at the live path**. The lock is gone as of the last build (21:03,
`ls figures/` shows no `~$…pptx`), so `959110ed8933…` is the script's bytes and nothing else has written
them. The same app (or whatever writes them) has left ` 2` copies beside two files in `analysis/`
(`22_… 2.py`, `24_… 2.py`), untracked and read by nothing: `load_mod` takes an exact filename.

## What the deck embeds

`check_deck` counts pictures; the stronger claim was verified by hand against the manifest's own paths —
page 2's 22 embedded digests are exactly the 22 `portraits-full/px_<bodyId>.png` files (22 matched, 0
extra) and page 3's 12 are exactly the 12 `bytype/<class>_<type>.png` cells (12 matched, 0 extra, 12
distinct digests). Folding that 1:1 digest check into `check_deck` is the obvious next hardening; it is
not done here.

## Next

- The 12-row breakdown is the whole `(class, type)` space of these 22 neurons; if the article wants the
  *volume* reading too, `per-type` is one mode flag away and now composes into the same deck.
- Page 3's left column ends at 158 mm with 4 rows against the right column's 8. Equal row height was
  chosen over filling the page, so a panel in either column is comparable — but a 6/6 split (two rows
  lifted from the long column) is the alternative if the whitespace reads as unfinished.
- Task #11: `21`/`28`'s plates still await a render on a committed DROCAT tree.
