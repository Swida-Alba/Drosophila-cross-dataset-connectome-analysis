# 2026-10-26 — d1/d2 swap and the `s-CPDN3a1` label format

## Question

Swap the d1 and d2 group names, and remove the hyphen between `s-CPDN3` and
the subtype suffix so labels read `s-CPDN3a1`, not `s-CPDN3-a1`. Regenerate
the 31-type annotations, DN3 heatmaps, scenes and plate pages.

## Method

- `148_swap_d1_d2.py` swapped d1↔d2 in the canonical MCNS, FAFB and BANC
  tables, re-ordered the d1/d2 row blocks to the group order, updated the
  MCNS grouped-matrix copy, and saved the pre-swap assignment in
  `manual_groups/data/d1d2_swap/source_groups_pre_swap.csv`.
- `144` was made CB3767-aware (the missing BANC cell follows its FAFB peers,
  now d1) and its 12 s-CPDN3 labels changed to `s-CPDN3a1 … s-CPDN3e2`.
- `144` → `145` → `146` → `147` were rerun in order for annotations, DN3
  matrices/heatmaps, 31-layer scenes/profile images, and the two deck pages.

## Results

Source d1/d2 counts after the swap:

| dataset | d1 | d2 |
|---|---:|---:|
| MCNS | 10 | 8 |
| FAFB | 12 | 7 |
| BANC | 8 | 1 |

In the 31-type annotation BANC d1 is 9 because the CB3767 cell
(`720575941487532610`) follows the FAFB peers into d1; it has no profile, so
the BANC DN3 matrix has d1 8 / d2 1 and 128 scored cells.

Labels: the 12 s-CPDN3 types are now `s-CPDN3a1`, `s-CPDN3a2`, `s-CPDN3ab1`,
`s-CPDN3b1`, `s-CPDN3bd1`, `s-CPDN3c1`, `s-CPDN3cd1`, `s-CPDN3cd2`,
`s-CPDN3d1`, `s-CPDN3d2`, `s-CPDN3e1`, `s-CPDN3e2`. No `s-CPDN3-` form
remains in the data or figures.

DN3 matrices: MCNS 173, FAFB 171, BANC 128 cells; the existing
171/169/126 APDN3+s-CPDN3 subsets match to 2.2e-16. All six heatmaps were
regenerated.

31-layer tree scenes:

| scene | neurons | bytes | sha256 |
|---|---:|---:|---|
| `scenes/clock_31types_MCNS.html` | 245 | 21,332,065 | `ffb476cac251…` |
| `scenes/clock_31types_FAFB.html` | 242 | 21,318,828 | `65c1b8e1f993…` |
| `scenes/clock_31types_BANC.html` | 198 | 42,190,705 | `3c6df006e354…` |

Deck: 14 pages, 87,245,896 bytes, sha256 `c8ee63ca1ddb…`. Page 6 now reads
`s-CPDN3d1` 10 MCNS / 12 FAFB / 9 BANC and `s-CPDN3d2` 8 / 7 / 1; page 5 is
unchanged apart from regenerated profiles.

## Gates — all green

- Source bodyIds and non-group fields preserved; d1/d2 counts swap exactly.
- 31-type annotations total 245/242/198 and use 31 unique labels with no
  hyphenated `s-CPDN3-` form.
- DN3 matrices are symmetric/unit-diagonal and reproduce the reference
  subsets to 2.2e-16.
- Six heatmaps and three tree scenes contain the new labels.
- Deck has 14 pages; pages 5/6 carry 42/51 pictures; old pages keep their
  image sets.

## Caveats

- BANC's CB3767 cell has no profile: 9 annotated d1 cells, 8 scored.
- The older 16-group manual skeleton scenes keep their pre-swap d1/d2
  labels; the 31-type scenes and the deck are current.
- The new plate pages keep page 4's column scale; the original 21-type page
  remains denser.
- Scene HTMLs are untracked large renders; hashes are in
  `data/clock_validated_31types/scenes_manifest_combined.json`.
