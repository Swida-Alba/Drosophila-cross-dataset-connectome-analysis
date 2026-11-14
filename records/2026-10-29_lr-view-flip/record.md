# 2026-10-29 — L|R counts flipped to the user's front view in both 32-type decks

## Question

The plate and CPND3 decks draw front views of the brain. FAFB's L|R annotations
are already in the user's front view (image-left = L), but MCNS `somaSide` and
BANC curated `soma_side` are anatomical brain-side labels: when the front view
faces the reader, those sides appear reversed in the image. Make the displayed
L|R counts match the image by flipping MCNS and BANC, leaving FAFB and all
underlying annotations unchanged.

## Changes

- `figures/type_mapper-clock_profile_plate_banc03_32types.pptx`
  - Pages **1, 2, 3, 4, 7**: every MCNS and BANC `L|R` caption has its two
    numbers swapped — **42 per page** (21 rows × two flipped volumes), **210**
    captions total. FAFB's 63 captions per page are unchanged.
  - Example: page 4 BANC s-CPDN3C `7|11` → **`11|7`**; MCNS s-CPDN3C
    `17|19` → **`19|17`**. Row membership and the images are untouched.
- `figures/type_mapper-cpdn3-subtype-crops_32types.pptx`
  - Page **2** (`skeleton view`): all **34** MCNS/BANC `L|R` cell captions
    swapped (17 rows × two flipped volumes); FAFB cells unchanged.
  - Page **4** (`counts`): all **36** MCNS/BANC table cells swapped, including
    the `All 17 types` row. Examples: BANC c1 `7 (4L / 3R)` → **`7 (3L / 4R)`**;
    MCNS a2 `9 (5L / 4R)` → **`9 (4L / 5R)`**; BANC total `126 (65L / 61R)` →
    **`126 (61L / 65R)`**. FAFB cells are unchanged.
  - Page 2 note: now says the L|R count is in the user's front view
    (image-left = L).
  - Page 4 note: now distinguishes the source sides (MCNS `somaSide`, FAFB
    hemisphere, BANC curated `soma_side`) from the displayed user-view L/R.
- The source tables, side assignments, images, scene renders, heatmaps,
  networks and symmetry statistics are **not changed**. The page-9 symmetry
  quantity `|L−R|/(L+R)` is invariant under the display swap.

## Verification

- Plate: 14 pages / 587 pictures, 90,659,892 B, sha256
  `264a9e3a1cab3c3531653fbd723c151ebe58c640f7828e11e715e8945579793e`.
- CPND3: 4 pages / 153 pictures, 21,018,764 B, sha256
  `0e7fbef99cc8c1b74c52e63255f2021de3f346838831be79642ef2aa9ff70fdc`.
- Every MCNS/BANC caption is its pre-run value reversed; every FAFB caption is
  byte-identical to the pre-run deck. CPND3 page 4's MCNS/BANC cells and total
  are reversed; FAFB cells are unchanged.
- `05.check_geometry` clean on both decks.

## Previews and archive

- Plate previews `1, 2, 3, 4, 7` and CPND3 previews `2, 4` were regenerated
  from the saved decks; pages whose content did not change keep their existing
  previews.
- Pre-flip decks and previews:
  `archive/2026-10-29_lr-view-flip/figures/`.

## Caveats

- This is a **display convention** fix only. The canonical source tables still
  store the anatomical sides (MCNS `somaSide`, BANC curated `soma_side`), so a
  downstream table or analysis that prints L/R from those files remains
  brain-side unless it applies the same view flip.
- The plate deck's top-view pages (3 and 7) carry the front-view row count;
  the top images are the same population and framing, but their left/right
  orientation is not separately labelled. The displayed count is the
  front-view count the user requested.
- FAFB values were already in the user's front view and were not touched.
