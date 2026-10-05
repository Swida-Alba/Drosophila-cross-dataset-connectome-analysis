# 2026-10-05 — `22` annot7: the three corrected types ride in the caption, and the dirty flag is measured

**Question.** A curator's `x` says *the type the mapper claimed is wrong*. Until today the deck could
only show the rejection; the corrected type existed in no column anyone reads. With
`human_verified_type` now in the curated file, what does the figure say?

**Script.** `python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot7 --modes
per-neuron,per-type --scope annotated --framing full --views front` — a render, not a recomposition:
the layer labels changed, so reusing `annot6`'s scene would have drawn captions the page's own
`viz_layer_info.csv` does not carry.

**Datasets / versions.** `banc_v888`; source cell
`data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`;
palette and row order from `user_data/`. **DROCAT `6020293` with `drocat_dirty: true`** — a sibling
session has `ui/components/type_mapping_panel.py`, `src/comparison/query_resolver.py`,
`docs/AUTO_TYPE_MAPPING.md`, `docs/ui_guides/cross_dataset.html` and two tests open. Measured rather
than assumed, per §8: importing `visualize_skeleton` loads **16** DROCAT modules and the intersection
with the dirty set is **empty**, so these pixels do not depend on a dirty file — but §5 does not grade
*which* files are dirty, so the deck is a **working figure** until DROCAT commits and this is re-run.

## What changed in the figure

| | |
| --- | --- |
| caption, second line | `CB1709 720575941569161006` → **`CB1709 720575941569161006 [is DN1pD]`** (same for `CB2568`; `DN1pA …027983 [is DN2]`) |
| scene layer label | `wrong typing s-CPDN3C->CB1709 720575941569161006 [is DN1pD]` — the DROCAT scene and the deck now agree word for word (`…_0432c4_20261005_171150/`, 18 layers / 18 profiles; per-type scene `…_171238/`, 6 / 6) |
| hue and class | **unchanged**: colour still keys to the failure class, because that is what the figure argues; the correction is text, not ink |
| page note | explains the bracket and counts it from the rows: `[is TYPE] = the mapping was rejected and a person verified TYPE by eye (3 of these)` |
| the DROCAT grade | the note used to assert `run DROCAT dirty (see records/2026-10-03_tmvev-grid2x2-family)` as a literal. It is now derived from `be.provenance()` — clean heads print `drawn on DROCAT <sha> clean`, so a figure can no longer mis-state its own tree |
| deck | `figures/type_mapper-tmvev_unmatched-annotated.pptx`, 2 pages / 24 pictures, tally **fragment 10 / wrong soma 3 / wrong typing 5**, `grid 3 x 6` inherited from the page's own note line; annot6's deck → `archive/2026-10-05_superseded/171305/figures/` (`replaced_a_deck: true`, nothing pruned) |

ASCII for `[is …]` is not a style choice: the preview canvas draws caption text with PIL, whose bitmap
font has no `→` and substitutes silently (AGENTS.md §7, preview typography) — the same trap that ate
`A ∩ B — both` on an early plate preview.

**Read back from the saved deck:** 2 slides, 24 pictures, 3 captions carrying a bracket, and the note
line naming them. Both copies of the curator's codes agree before anything was drawn (77 triples, no
diff), and the raw export stayed `a061de544b56…`.

## Not this figure's job

`21`/`28` place BANC by `settled_type`, so the plate and the nine-snapshot grid still draw the 196
basis and await a render pass on 198 (dry-run green; the plate deck is open in PowerPoint) —
`records/2026-10-05_type_mapper-banc-validated-198/` names the deltas.
