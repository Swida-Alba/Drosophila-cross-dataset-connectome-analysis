# 2026-10-26 — final group names, BANC mapping, tree-legend skeleton scenes

## Question

Rename the C/D groups (`cd1+cd11→cd1`, `cd2+cd21→cd2`, `c11→bd1`), map
BANC onto the same names, and visualize each dataset with DROCAT
visualization>skeleton in tree-legend mode.

## Method

- MCNS/FAFB: pure rename of the current unified labels; snapshot the
  pre-rename assignment per bodyId to `data/renamed/source_groups_unified.csv`
  before rewriting.
- BANC: the filled table has coarse C/D groups c1 (12) and cd2 (31). For each
  BANC C/D cell, take its native CB fine type (`banc_clock_annotated.csv`) and
  look up which FAFB group carries that CB in `alternative_type(s)`. A unique
  FAFB group wins. CB3508 is the only split CB (FAFB cd1 1 / cd2 6) and takes
  the majority (`cd2`). Non-C/D names already match.
- Scenes: `visualize_skeleton.VisualizeSkeleton` with
  `legend_mode='tree'`, `skeleton_mode='tube'`, `skip_synapse=True`, native
  brain mesh, neuron alpha 0.45, one layer and colour per group. MCNS
  `male-cns:v1.0`, FAFB `flywire_FAFB_v783`, BANC `banc_v888`.
- The annotation tables are written only after all three scenes pass.

## Result

Final C/D counts:

| group | MCNS | FAFB | BANC |
|---|---:|---:|---:|
| c1 | 16 | 14 | 8 |
| bd1 | 6 | 8 | 3 |
| cd1 | 20 | 16 | 11 |
| cd2 | 18 | 16 | 21 |

BANC C/D CB map: CB2438 5→c1, CB1709 2→c1, CB2568 1→c1, CB1449 3→bd1,
CB3095 1→cd1, CB3192 7→cd1, CB3764 3→cd1, CB3508 14→cd2,
CB3626 5→cd2, CB3612 2→cd2.

Scenes in `manual_groups/scenes/`:

| scene | neurons | groups | bytes | sha256 |
|---|---:|---:|---:|---|
| `manual_groups_renamed_MCNS.html` | 171 | 16 | 15,115,903 | `af1cf792d92d…` |
| `manual_groups_renamed_FAFB.html` | 169 | 16 | 14,000,009 | `5ee6f097ec8f…` |
| `manual_groups_renamed_BANC.html` | 126 | 14 | 25,393,754 | `68a7da9114d0…` |

All three use tree legend, tube skeletons, native mesh and no synapses. The
BANC scene legend shows c1 8, bd1 3, cd1 11, cd2 21; headless Chrome
screenshot confirmed the scene renders and the legend lists every group.

Tables in `manual_groups/data/renamed/`:

- `BANC_annotations_renamed.csv` — 126 rows in clustered order, with native
  CB type, previous group and CB→group evidence.
- `BANC_CB_name_map.csv` — CB-level mapping with FAFB vote counts.
- `source_groups_unified.csv`, `name_map.csv`, `group_counts.csv`, `README.md`.

## Gates — all green

- Final group sets are exactly the 16 names in all three datasets (BANC has
  the 14 non-empty groups).
- MCNS/FAFB C/D counts match 16/6/20/18 and 14/8/16/16.
- BANC C/D counts match 8/3/11/21; all 126 BANC cells assigned.
- Every BANC C/D native CB type is present in FAFB; no unmapped cell.
- One scene HTML per dataset above 1 MB; every active group label present.
- Visualization manifest records `legend_mode=tree` where present.
- MCNS/FAFB annotations preserve every bodyId, row and non-group field.

## Caveats

- The BANC split is a type-level mapping, not bodyId homolog pairing; the
  BANC CB types are coarse and CB3508 is majority-assigned.
- The bodyId heatmaps retain the pre-rename labels (c1, c11, cd1+cd11,
  cd2+cd21); they were not rerendered in this step. Their values/memberships
  are unchanged.
- Scene HTMLs are untracked large renders; hashes and sizes are in
  `scenes_manifest.json`.
- The tree panel is client-side; WebDriver-controlled browsers hide it by
  design, but it is present in the permanent HTML.
- The earlier with-cd1/coarse BANC scenes and `manual_group_assignment_filled.csv`
  remain historical.
