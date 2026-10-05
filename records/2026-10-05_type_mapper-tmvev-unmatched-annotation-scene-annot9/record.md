# 2026-10-05 — `22` annot9: the aggregate page regrouped by what the curator found — two panels, 10 fragments and 12 wrong typings

**Question.** The deck's aggregate page grouped the failures by **where** they landed (one row per
mapped FAFB type, 8 rows on annot8). The curation's own claim is different: `f` and `x` are two kinds of
failure, not two sizes of one failure. Can the figure say that, on two panels, without losing the
portrait page that reviews each neuron?

**Script.** `python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot9 --modes
per-neuron,per-class --scope annotated --framing full --views front --grid 3x8`.

**Datasets / versions.** `banc_v888`; source cell
`data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`;
palette and row order from `user_data/`. **DROCAT `2154785e`, `drocat_dirty: false`** — a real render on
a committed tree, so this is the first generation of this deck that §5 lets be quoted. annot7 and annot8
were both rendered dirty (6 files, then 2), which is why their records call them working figures.

## What was added to the script

`--modes` gained **`per-class`**: one aggregate layer per curator letter, coloured by `CLASS_HUE` — the
one place in `22` where the ink is not the FAFB type's plate hue, because the subject of this page is the
letter, not the type. Three things came with it:

| site | what it now does |
| --- | --- |
| the grouping | `codes = [c for c in CLASS_ORDER if present]`, labels from `DEFINITION` (the curator's own words: `fragments only`, `wrong typing`), so a retired letter simply does not appear |
| a partition gate | the class groups must cover the shown rows exactly and disjointly — `sum(members) == len(rows)` and no bodyId twice — because two panels whose counts came from different populations would compare nothing |
| the page's own words | title tail, note and manifest key now travel with the grouping (`per-mapped-type` → `aggregated per mapped FAFB type` / `fafb_type`; `per-class` → `grouped by what the curator found` / `annotation_class`). Hardcoding either would mislabel the other, and the aggregate block is shared by both |

## What the page shows

Two panels, each 150 × 49.5 mm, whole-brain frame, in plate order:

| panel | hue | n | what the arbour looks like |
| --- | --- | --- | --- |
| `fragments only` | `#d62728` | **10** | specks and short stubs in the dorsal-lateral region — the trace is not a cell |
| `wrong typing` | `#7f7f7f` | **12** | long, branched arbours spanning the neuropil — a real cell, mislabelled |

That contrast is the visual half of the measurement already on the record: `f` rows are 68–294 nm of
cable (median 104) and carry **no** ranking columns, `x` rows 627–1,815 nm (median 977) and carry all of
theirs. The panels make the argument the numbers make, which is why the page exists.

Deck read back from the saved file: `figures/type_mapper-tmvev_unmatched-annotated.pptx`
`cc4ea849b464…`, **2 pages / 24 pictures** (2 panels + 22 portraits), page 2 unchanged on `3 x 8` with
the same 10 `[is …]` captions. Header checked through LibreOffice rather than the preview canvas,
because the note line changed and a python-pptx box does not clip (§7): title wraps to 2 lines, note to
2, first panel starts at 65.7 mm — no overlap.

## What this deck no longer carries

The **per-mapped-type** page is off it. That page answered "which FAFB branch did the failure land on"
and it is one command away (`--modes per-neuron,per-type`); annot8's 8 type PNGs remain under
`data/processed/type_mapper-unmatched-annot-annot8/bytype/`. If both aggregate views are wanted in one
deck, the run is `--modes per-neuron,per-type,per-class` — but only the last grouping to run fills the
aggregate slot (`deck_parts["bytype"]` is one page), so a three-mode call would silently drop the type
page's pixels into the class page's slot. That is the shape to change first if the article wants both
pages side by side.

## Concurrency, measured

PowerPoint has this deck open (`figures/~$type_mapper-tmvev_unmatched-annotated.pptx`, 19:42), and
`annot8`'s archived copy landed as `archive/2026-10-05_superseded/201656/figures/…-annotated 2.pptx` —
its bytes verify as `7e63906f4f8c…`, exactly the deck as it stood, so nothing is lost and the " 2" is a
name, not a second figure. The suffix's cause is not established here; the same " 2" pattern sits on two
untracked files in `analysis/`. What follows from it: **a save from that open window overwrites whatever
the script places at the live path**, so a re-render should be done with the deck closed.
