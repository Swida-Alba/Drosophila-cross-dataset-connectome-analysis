# 2026-10-29 — BANC top views restored to the corrected orientation

## Question

The BANC top-view cells on pages 3/7/10 were upside down relative to the BANC front
views and the MCNS/FAFB top convention. The prior fix is recorded in the camera
regeneration commits; a later plate-page/deck rebuild carried the pre-fix
orientation back into both the base banc03 deck and the 32-type copy.

## Relevant history

- **Prior fix:** `d808ad0` (BANC top views re-exported at DROCAT `b8c4115`'s
  per-family cameras), `08651a0` (pair pages with the new-camera tops),
  `8820c5c` (top-grid page), with `a4a66dc` as the pair-page origin.
- **Later rebuild/copy chain:** `f8e34a7`, `f0f5a5e`, `8b9c0a7`, `bd588d6`,
  `f6ffad5` rebuilt the base plate pages; `d869cbb`, `6c34d37` and `8801fb4`
  built the 32-type deck. The current BANC top cells are the pre-fix
  orientation in both decks.
- The fix here is display-only: flip every BANC top-view picture vertically on
  pages 3, 7 and 10. No front image, MCNS/FAFB top, table or annotation changes.

## Result

| deck | before | after | pages / pictures | flipped BANC tops |
|---|---|---|---|---|
| `type_mapper-clock_profile_plate_banc03.pptx` | `13a88f640da7…` | `e3404042fa8b…` | 14 / 584 | 21 + 21 + 3 = 45 |
| `type_mapper-clock_profile_plate_banc03_32types.pptx` | `264a9e3a1cab…` | `0b11e6fd6cd3…` | 14 / 587 | 21 + 21 + 3 = 45 |

Page 3 is the roster top view, page 7 the validated top view, page 10 the
nine-snapshot top grid. On each, the BANC top column is rightmost: 21 cells on
pages 3/7 and 3 panels on page 10.

Previews `3.png`, `7.png`, `10.png` were regenerated for both decks. Pre-flip
decks and previews are archived at `archive/2026-10-29_banc-top-flip/figures/`.
`05.check_geometry` is clean on both decks.

## Caveats

- The flip is a whole-image vertical flip of the BANC top cells; it does not
  re-render the scenes. The previous camera fix re-exported the tops; this run
  restores the visual orientation without a new DROCAT render.
- The standard 21-type deck `figures/type_mapper-clock_profile_plate.pptx` was
  not modified. A future rebuild from the base deck will inherit the corrected
  pages; a rebuild from an older source can regress this again.
- The previous L|R view convention is independent and remains as recorded in
  `2026-10-29_lr-view-flip/`.
