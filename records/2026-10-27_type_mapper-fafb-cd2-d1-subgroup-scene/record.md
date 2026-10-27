# 2026-10-27 — FAFB cd2/d1 subgroup skeleton scene

## Question

Visualize the updated FAFB cd2/d1 annotation subgroups through DROCAT's
visualization>skeleton backend.

## Method

`169_fafb_cd2_d1_subgroup_scene.py` reads
`manual_groups/data/cd2_d1_regrouping/FAFB_cd2_d1_annotation.csv` and uses the
`notes` column as the current subgroup labels (f1–f7). It builds seven layers
and renders them with `VisualizeSkeleton` on `flywire_FAFB_v783`:

- tree legend, tube skeletons, native brain mesh, synapses skipped;
- neuron alpha 0.85;
- one colour per subgroup:
  f1 `#1F77B4`, f2 `#FF7F0E`, f3 `#2CA02C`, f4 `#D62728`,
  f5 `#9467BD`, f6 `#8C564B`, f7 `#E377C2`.

The scene is `manual_groups/scenes/fafb_cd2_d1_subgroups.html`.

## Result

| subgroup | current type | neurons |
|---|---|---:|
| f1 | cd2 | 6 |
| f2 | cd2 | 4 |
| f3 | cd2 | 2 |
| f4 | cd2 | 4 |
| f5 | d1 | 2 |
| f6 | d1 | 6 |
| f7 | d1 | 4 |
| **total** | | **28** |

Scene: 7,759,138 B, sha256 `e4f26d9e4128…`; preview
`fafb_cd2_d1_subgroups_preview.png` (front view, 62,945 B).

## Gates — all green

- 28 neurons across seven non-empty groups (f1–f7), no duplicates.
- All seven group labels appear in the scene HTML.
- Tree legend; scene above 1 MB.
- The annotation file is the source of truth for the groups.

## Caveats

- `notes` is used as the subgroup column; `manual_group` still holds cd2/d1.
- Colours are a seven-way categorical choice, not a biological palette.
- The scene opens in the default front view; use the View menu and zoom for
  the dorsal/top layout.
- The scene HTML is left untracked, following the existing `manual_groups/scenes`
  convention; the manifest and preview are tracked.
