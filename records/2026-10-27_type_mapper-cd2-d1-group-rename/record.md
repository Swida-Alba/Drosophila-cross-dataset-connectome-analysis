# 2026-10-27 — applied names for the three cd2/d1 subgroups

## Question

Apply the reviewed names and update the working grouping, comparison and
scenes.

## Method

`182_rename_cd2_d1_groups.py` renames the three working groups:

- m12 / f24 → `s-CPDN3cd2`
- m34 / f13 → `s-CPDN3d3`
- m567 / f67 → `s-CPDN3d1`

The previous three-group labels are preserved in `subgroup_3`; `subgroup_5`
and `subgroup_7` remain. The moved f5 rows stay `c1` with `moved_to`.

`180_left3_vs_other_scpdn3.py` was rerun with the new names; the pairwise
figure now uses short axis labels (cd2/d3/d1) and the other-type figure uses
compact row labels. `181_left3_cd2_d1_subgroup_scenes.py` was rerun with the
new layer names and a common colour per name across datasets.

## Result

| dataset | s-CPDN3cd2 | s-CPDN3d3 | s-CPDN3d1 |
|---|---:|---:|---:|
| MCNS | 8 | 10 | 10 |
| FAFB | 8 | 8 | 10 |

F5 remains `s-CPDN3c1` (2 cells), so FAFB has 26 cells in the three groups.

Pairwise means with the new names:

| | cd2 | d3 | d1 |
|---|---:|---:|---:|
| MCNS cd2 | 0.57 | 0.29 | 0.16 |
| MCNS d3 | 0.29 | 0.58 | 0.14 |
| MCNS d1 | 0.16 | 0.14 | 0.43 |
| FAFB cd2 | 0.63 | 0.33 | 0.17 |
| FAFB d3 | 0.33 | 0.67 | 0.18 |
| FAFB d1 | 0.17 | 0.18 | 0.46 |

Cross-dataset one-to-one means: cd2 0.352, d3 0.240, d1 0.265. The
other-s-CPDN3 comparison is unchanged numerically; only labels changed.

Scenes: MCNS 8,468,730 B and FAFB 7,642,103 B, three named layers each;
previews refreshed.

## Gates — all green

- 8/10/10 (MCNS) and 8/8/10 (FAFB); 28/26 cells.
- `subgroup_3` preserves m12/m34/m567 and f24/f13/f67.
- Both comparison tables and all three pairwise matrices carry the new names.
- Scene manifests list the three new names; all labels appear in the HTML.
- No canonical 31-type label was changed.

## Caveats

- These are **working subgroup names**; the canonical 31-type table still has
  cd2/d1 and no d3. Promoting them would create a 32-type taxonomy and require
  a full production rerun.
- The figures use short axis labels cd2/d3/d1; full names are `s-CPDN3cd2`,
  `s-CPDN3d3`, `s-CPDN3d1`.
- The f5 cells remain c1 and are outside the three-group sheet.
