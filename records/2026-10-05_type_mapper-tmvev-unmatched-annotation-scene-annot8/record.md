# 2026-10-05 — `22` annot8: the deck on the curator's final pass, and the grid guard that made the layout a decision

**Question.** The curation moved from 18 coded neurons to 22, and 10 of them now carry a
`human_verified_type` — six a type of AGENTS.md §0, four a name tagged `(non-clock)`. What does the
portrait deck look like once the figure has to hold all of that, and what does the layout inherit?

**Script.** `python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot8 --modes
per-neuron,per-type --scope annotated --framing full --views front --grid 3x8`, then the same command
with `--skip-render` after the first pass had drawn `4 x 6`. A render, not a recomposition: the
population changed, and `--skip-render` selects a scene by layer count, so `annot7`'s 18-layer scene
cannot serve a 22-neuron page.

**Datasets / versions.** `banc_v888`; source cell
`data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`;
palette and row order from `user_data/`. **DROCAT `007b862c` with `drocat_dirty: true`** — two files
open in a sibling session, `src/comparison/mapping_validation_report.py` and
`tests/core/test_mapping_validation_report.py`. Measured rather than assumed, per §8: that module is
imported by `scripts/RunMappingValidation.py` and by nothing under `src/visualization/` or
`ui/components/visualize_skeleton.py`, so these pixels do not depend on a dirty file — but §5 does not
grade *which* files are dirty, so the deck is a **working figure**, and the page says so because the
grade is derived from `be.provenance()` rather than asserted in a string.

## The grid could not be inherited, and that is the guard working

`annot7`'s note line states `3 x 6` = 18 slots. `stated_grid()` would have handed that to a rebuild, and
`place_deck` **refused**:

```
[22] --grid 3x6 holds 18 cells, not 22 — widen the grid rather than spill onto a second page
```

That refusal is the point of the annot5 lesson: the layout lives in the figure, and a rebuild must
either honour it or say why it cannot. The two 24-slot candidates, measured before choosing:

| grid | slots | cell (mm) | trailing gaps | why |
| --- | --- | --- | --- | --- |
| `4 x 6` | 24 | 42.8 × 24.0 | 2 | first pass — widest cells |
| **`3 x 8`** | 24 | 41.1 × 23.1 | 2 | **taken**: keeps the three-column rhythm of every generation since `annot4` |

Verified out of the saved deck, not from the run's prints: 8 rows × 3 columns, each caption block
clearing the next row's picture by **3.25 mm** on all eight rows, last row's bottom at 257.6 mm inside
the 287 mm band. The page now states `grid 3 x 8`, so the next `--grid auto` rebuild inherits *that*.

## What the figure says

| | |
| --- | --- |
| population | 22 coded of 77: **10 `f` + 12 `x`**, no `s` row left (the letter was retired on the final pass) |
| page 1 | **8** per-type rows — `LPN 1, DN1pA 1, DN1pC 1, DN1pE 1, s-CPDN3A 6, s-CPDN3C 3, s-CPDN3D 6, s-CPDN3E 3` (was 6 rows / 18) |
| page 2 | 22 portraits, whole-brain frame, hue still keyed to the failure class |
| captions | **10 carry `[is …]`**: `[is DN2]`, `[is DN1pC]`, `[is DN1pD]` ×2, `[is s-CPDN3A]`, `[is s-CPDN3D]`, and four `(non-clock)` names printed verbatim — `[is SMP202 (non-clock)]`, `[is SMP531 (non-clock)]`, `[is CB0386 (non-clock)]`, `[is SMP344a (non-clock)]`. ASCII throughout, so the preview canvas draws them whole |
| scene labels | the DROCAT scene and the deck agree word for word (per-neuron scene `…_e58d57_20261005_192319`, 22 layers / 22 profiles; per-type scene `…_192415`, 8 / 8) — which is why this had to be a render: a reused scene would carry labels the page no longer matches |
| note line | `[is TYPE] = the mapping was rejected and a person verified TYPE by eye (10 of these)` — the count is derived from the rows; the `(non-clock)` tag is what tells a reader that four of the ten are NOT clock assignments, and `16`'s roster holds those names in its manifest, never in `custom_annotation` |
| deck | `figures/type_mapper-tmvev_unmatched-annotated.pptx` `7e63906f4f8c…`, 2 pages / **30** pictures (`replaced_a_deck: true`, nothing pruned). `annot7`'s deck → `archive/2026-10-05_superseded/192447/figures/` (`eb13714dada9…`); this run's own `4 x 6` pass → `…/192707/figures/` (`d46e1ef0c1ab…`) |
| two-copy gate | `22`'s `(bodyId, branch, code)` check on the curated file and the run folder's copy: 77 = 77, no difference either way (the run copy was re-synced for the 7 moved letters before this render); raw export still `a061de544b56…` |

## What this does not settle

`21`'s 213-roster plate page and `28`'s validated pages are still on the older basis: `21` would now
plate 6 neurons on a corrected type (3 more than `annot7`'s), and `28`'s `VALIDATED` basis still names
`data/clock_validated_expanded/BANC_validated_198.csv` — which was archived the same evening that the
parallel session published `BANC_validated_197.csv` (197 rows / 182 claims, `4264af9`), so `28` cannot
run until that basis, its pins and deck pages 3–4 move. Note the reading `21` will draw: the four `(non-clock)` neurons still plate on
`fafb_mapped_type`, because a rejection with no clock answer keeps the row the mapper claimed — so that
page shows as clock a neuron the curator says is not one. That is a decision for the next render, not a
defect in this deck. See `records/2026-10-05_banc-revalidation-final-pass/`.
