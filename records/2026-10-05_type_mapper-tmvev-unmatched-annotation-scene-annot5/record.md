# 2026-10-05 — `22` annot5 recomposed: the re-coded neuron captions as a fragment, and a grid the page had to keep for itself

**Question.** `user_data/tmvev_banc_unmatched_annotations.csv` codes `720575941492682471`
(`s-CPDN3C → CB2438`) as `f` now, not `s`. `figures/type_mapper-tmvev_unmatched-annotated.pptx`
draws that neuron's portrait with the class in its caption, its hue and its place in the row order,
so the figure — and only the figure — had to be re-composed.

**Script.** `analysis/22_tmvev_unmatched_annotation_scene.py`, three calls:

```
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot5 --modes per-neuron,per-type \
       --scope annotated --framing full --views front --skip-render            # drew 3 pages: wrong
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot5 --modes per-neuron,per-type \
       --scope annotated --framing full --views front --grid 3x6 --skip-render  # the figure as cited
python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot5 --modes per-neuron,per-type \
       --scope annotated --framing full --views front --skip-render            # guard proof: no-op
```

No pixels were drawn: `--skip-render` rebuilds from `annot5`'s own 10-03 scenes
(`plot-3d_…_202705` per-neuron with 17 layers, `plot-3d_…_202803` per-type with 5), so the skeletons
are exactly the ones the 2026-10-03 record describes.

**Datasets / versions.** `banc_v888` index for native `type`/`Class`/`Cable length (nm)`; the curated
cell `data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`;
colours from `user_data/clock_neuron_palette.csv` through `04.load_palette`; row order from
`user_data/clock_plate_row_order.csv`. DROCAT `6020293`, **clean** — which does **not** make this
deck quotable: §5's compose-vs-render trap applies exactly, the flag flipped because nothing was
rendered, while the pixels underneath were drawn by dirty `c50233e` (the 10-03 record grades them).
A quotable deck needs `22` re-run **without** `--skip-render` on a committed head.

## What the recomposition changed

| | |
| --- | --- |
| caption + hue | `…682471` now reads **`fragment  s-CPDN3C->CB2438`** in the fragment red `#d62728`; it read `wrong soma …` in the soma blue `#1f77b4` |
| row order | `CLASS_ORDER = ["", "f", "s", "x"]` within a plate row, so the portrait takes the `f` slot of the `s-CPDN3C` block — page 2 now runs `wrong typing, fragment ×3, wrong soma, wrong typing, …` with the tally **fragment 10 / wrong soma 3 / wrong typing 4** (was 9/4/4) |
| per-type page | unchanged: `LPN 1, s-CPDN3A 5, s-CPDN3C 3, s-CPDN3D 6, s-CPDN3E 2` — 17 neurons, and the type a neuron failed on is not what was re-coded |
| embedded pictures | all 22 are the same files; `place_deck` still reported `replaced a changed deck`, because a `.pptx` entry whose *text* changed is a changed deck (`pptx_identity` compares entry names + CRCs) |
| deck | 2 pages, 22 pictures, previews `figures/type_mapper-tmvev_unmatched-annotated/{1,2}.png`; the 10-03 deck at `archive/2026-10-05_superseded/151631/figures/` |

**Both copies of the curator's codes agree before anything was drawn**: `agree()` measured 77
`(bodyId, branch, code)` triples on each side, no difference either way, including the 60 blanks.
The run folder's `validation/pool_categories_annotation.csv` was edited with this file, and the raw
`pool_categories.csv` is untouched (`a061de544b56…`, §3).

## A defect this run hit, and the guard it earned

`--grid` defaults to `auto`, which solves the grid from the measured aspect — and annot5's stated
`3 x 6` was recorded only in prose (the 10-03 record) and in the page's own note line. The first call
above therefore re-solved it and drew **three** pages of the same 17 neurons, with every picture,
caption and geometry gate passing. `22` now reads the grid back out of the live deck
(`stated_grid()`), so an unspecified `--grid` inherits the layout the figure declares: the third
call printed `keeping the grid the page declares`, produced the same 2 pages, reported
**`deck unchanged`** and archived nothing — which is also the proof that the second call's bytes are
reproducible from these pixels.

The three-page intermediate is filed at `archive/2026-10-05_superseded/151645/figures/` rather than
deleted, because that is what §3 says a re-render is; it is not a generation anyone cited. `05.prune_previews`
removed the stranded `3.png` in the same call.

## Next

The `-all` deck (all 77, `annot4`) is archived and was not regenerated — its per-neuron captions
carry the old letter for this neuron, and `22 --stamp annot4 --modes per-neuron,grouped --scope all
--framing content --views front --skip-render` would rebuild it from pixels still on disk if the
article wants it back.
