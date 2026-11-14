# 2026-10-29 — 32-type plate deck: inherited 21-type validated pages at BANC 197

## Question

The canonical 32-type plate deck inherits ten 21-type pages from
`type_mapper-clock_profile_plate_banc03.pptx`; its validated pages 4/7/8/9/10 still
plated BANC **198**. Update those pages to the canonical **197** after the fragment-only
CB3767 `720575941487532610` was excluded, together with the CPND3 subtype sheet that
already carries the exclusion note.

## Scope

- `figures/type_mapper-clock_profile_plate_banc03_32types.pptx` — pages **4, 7, 8, 9, 10**
  only. Pages 1-3 (claims), 5-6 (32-type non-DN3/DN3), 11-12 (definitions) and 13-14
  (annotation tiers) are unchanged; their embedded-picture digests are identical to the
  pre-run deck.
- `figures/type_mapper-clock_profile_plate_banc03_32types/` — the folder had only
  `DN3.png`/`nonDN3.png` (the two 32-type pages); numbered previews `1..14.png` now cover
  the whole updated deck.
- `figures/type_mapper-cpdn3-subtype-crops_32types.pptx` — c1 is 7 profiled cells; its
  page 4 note now names the excluded fragment-only CB3767 **720575941487532610**.
  Previews 1-4 were refreshed from the deck.

## Changes

- **Page 4** — BANC's 21-type s-CPDN3C cell is re-rendered from the 18 remaining cells;
  row label `19 BANC` → **18 BANC**; BANC L|R `7|12` → **`7|11`**; header `BANC 198` →
  **BANC 197**. The other 62 cells are untouched.
- **Page 7** — the same BANC s-CPDN3C row's front and top cells are replaced; row label and
  L|R caption updated. The remaining 124 pictures are untouched.
- **Page 8** — BANC's validated whole-population snapshot is re-rendered at 197;
  `Validated populations 245 / 242 / 198` → **245 / 242 / 197** and
  `198 neurons / 44 native types` → **197 neurons / 44 native types**. The claims and
  roster rows remain 198 / 213.
- **Page 9** — the validated-basis symmetry frame is recomputed from the 197 table (sides
  from `BANC_validated_197_somaSide.csv`), the swarm chart is regenerated, and the note's
  Friedman/Wilcoxon text is rebuilt. The displayed p values are unchanged at three
  significant figures.
- **Page 10** — BANC's validated top-view snapshot is re-rendered at 197 and flipped
  vertically to the deck's existing top-view orientation (the DROCAT top export is the
  opposite way up; measured against page 7's old top cell).
- Deck: **14 pages / 587 pictures**, 90,659,907 B,
  sha256 `f23a298d32c091f615ca133a963d322b12a4134f864ac6376a6105b19e5cd4fc`.

## Renders

The four new images are direct DROCAT renders from `243` at the plate's settings:

- 21-type s-CPDN3C group, **18 layers**, neuron alpha 0.6, BANC mesh alpha 0.03,
  tube mode, viewport 1600×900 at scale 2; front and top exported from one scene.
- Whole validated BANC **197**, one shared legend label, neuron alpha 0.6, same mesh and
  framing; front and top exported from one scene.

Crops were taken from each image's own `05.content_bbox` and aspect-fitted to the existing
picture boxes (page 4/7 front 1400×444, page 7 top 1621×635, page 8 front 1861×590,
page 10 top 1621×635). Page 9's chart is the `_symmetry_swarm` plotter with the 197
validated frame and Holm-corrected pairwise markings.

## Gates

- 14 pages and 587 pictures; pages 4/7/8/9/10 are the only pages whose embedded pictures
  changed; pages 1-3, 5-6, 11-14 hash-identical to the pre-run deck.
- Page 4 and 7 carry `18 BANC` and `7|11`; page 8 carries `197 / 44 native types`.
- Page 9's chart is generated from the same 197 frame as its note; page 10's top view
  matches page 7's orientation.
- The 197 page3 symmetry frame is saved as `BANC_symmetry_page3_197.csv` in this record;
  the shared `data/symmetry_per-type/BANC_symmetry_per_type.csv` remains the 198 lane
  used by the untouched base/standard decks.
- LibreOffice PDF visual check of pages 4, 7, 8, 9, 10: headers, row labels, cells and the
  chart read normally; no clipped or misplaced pictures.

## Caveats

- These five pages are a **targeted patch**, not a rerun of the 21-type base chain
  (`28`/`38`/`56`/`57`). The base 21-type deck
  `type_mapper-clock_profile_plate_banc03.pptx` and the standard 21-type deck remain the
  198 lane; only this 32-type copy was updated. A future base-deck rerun at 198 would
  overwrite these pages.
- The page 8/10 whole-population snapshots are cropped to their existing picture boxes;
  the page 4/7 cells are the 21-type s-CPDN3C group at the same framing. The excluded
  fragment is absent from all five pages.
- The CPND3 deck is 4 pages, sha256 `2ed5f86563f7…`; only its page 4 note changed
  (bodyId added), and its preview 4 was re-rasterized.
- Page 8's validated count text and page 9's statistics are 197; the page 8 **claims**
  row (204 / 242 / 198) and **roster** row (219 / 242 / 213) are different bases and are
  deliberately unchanged.
- The pre-run deck and its two old previews are archived at
  `archive/2026-10-29_plate32-banc197/figures/`; the pre-bodyId CPND3 deck and its page 4
  preview are archived beside them.. The deck's orphaned pre-patch image parts
  remain in the package (the file grew 87.7 MB → 90.7 MB); they are not referenced.
- DROCAT `323572b` clean for both render and patch (`provenance.json`).

## Reproduction

```bash
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/243_render_banc197_plate_assets.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/244_patch_plate_banc03_32types_197.py
```

`243` writes the four images under
`data/processed/type_mapper-plate197-banc32type-<stamp>/`; `244` reads the cropped
`20261029_014642` set and patches the deck in place.
