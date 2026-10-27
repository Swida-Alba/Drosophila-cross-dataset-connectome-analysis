# 2026-10-27 — MCNS cd2/d1 subgroup skeleton scene

## Question

Visualize the updated MCNS cd2/d1 annotation subgroups through DROCAT's
visualization>skeleton backend, matching the FAFB scene.

## Method

`170_mcns_cd2_d1_subgroup_scene.py` reads
`manual_groups/data/cd2_d1_regrouping/MCNS_cd2_d1_annotation.csv` and uses the
`notes` column as the current subgroup labels (m1–m7). It builds seven layers
and renders them with `VisualizeSkeleton` on `male-cns:v1.0`:

- tree legend, tube skeletons, native brain mesh, synapses skipped;
- neuron alpha 0.85;
- colours follow the FAFB scene by index: m1 `#1F77B4`, m2 `#FF7F0E`,
  m3 `#2CA02C`, m4 `#D62728`, m5 `#9467BD`, m6 `#8C564B`, m7 `#E377C2`.

The scene is `manual_groups/scenes/mcns_cd2_d1_subgroups.html`.

## Result

| subgroup | current type | neurons |
|---|---|---:|
| m1 | cd2 | 4 |
| m2 | cd2 | 4 |
| m3 | cd2 | 6 |
| m4 | cd2 | 4 |
| m5 | d1 | 4 |
| m6 | d1 | 4 |
| m7 | d1 | 2 |
| **total** | | **28** |

Scene: 8,469,533 B, sha256 `7ce58b44e8a3…`; preview
`mcns_cd2_d1_subgroups_preview.png`.

## Gates — all green

- 28 neurons across seven non-empty groups (m1–m7), no duplicates.
- All seven group labels appear in the scene HTML.
- Tree legend; scene above 1 MB.
- The annotation file is the source of truth for the groups.

## Caveats

- `notes` is used as the subgroup column; `manual_group` still holds cd2/d1.
- Colours follow the FAFB scene by index but the m/f subgroup numbers are
  independent, not homology claims.
- The scene opens in the default front view; use the View menu and zoom for
  the dorsal/top layout.
- The scene HTML is left untracked, following the existing
  `manual_groups/scenes` convention; the manifest and preview are tracked.
