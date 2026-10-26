# 2026-10-26 — manual-group skeleton scenes (MCNS, FAFB, BANC), tree legend

> **Manual-group work relocated 2026-10-26 to `workspaces/mcns_combined_isolate_20261026/manual_groups/`; paths below are historical.**

> > **FAFB scene superseded 2026-10-26 by `135`:** FAFB now has cd1 20 (15 groups). MCNS/BANC scene content is unchanged; current hashes are in the 133 scenes_manifest.

> **Superseded 2026-10-26 by `134`:** the `a3` group was renamed `a2`; eight FAFB low-margin cells were reassigned and the BANC mapper transfer was rerun. Current labels, counts and scene hashes are in `records/2026-10-26_type_mapper-manual-group-a2-margin-repair/`.

## Question

Visualize the current manual MCNS groups in each dataset with the DROCAT
visualization>skeleton backend and a tree legend: MCNS manual groups, filled
FAFB groups, and filled BANC groups.

## Method

`VisualizeSkeleton` (`src/visualize_skeleton.py`, the backend of the
Visualization > 3D Skeleton tab) was called once per dataset with:

- `legend_mode="tree"`, `skip_synapse=True`, `skeleton_mode="tube"`;
- native brain mesh, `vnc_mesh=False`, `mesh_roi=[]`;
- one `neuron_layers` entry per manual group, `custom_layer_names` = group
  labels, one colour per group;
- `neuron_alpha=0.45`, `cache_neurons=True`, `cache_synapses=True`,
  `export_views=False`, `show_fig=False`.

Inputs: current `data/annotations.csv` for MCNS; filled
`manual_group_assignment_filled.csv` for FAFB/BANC (FAFB nearest for formerly
unmapped cells; BANC via FAFB–BANC mapper rows). The scenes therefore show the
filled groups, not the explicit-unmapped 131 version.

## Scenes

| scene | dataset | neurons | groups |
|---|---|---:|---:|
| `manual_groups_MCNS.html` | male-cns:v1.0 | 171 | 15 |
| `manual_groups_FAFB.html` | flywire_FAFB_v783 | 169 | 14 |
| `manual_groups_BANC.html` | banc_v888 | 126 | 12 |

MCNS groups: APDN3a 4, APDN3b 2, APDN3c 4, APDN3d 2, a1 22, a3 9, ab1 10,
b1 16, c1 22, cd1 20, cd2 18, d1 8, d2 10, e1 10, e2 14.

FAFB groups (no cd1): APDN3a 4, APDN3b 2, APDN3c 4, APDN3d 2, a1 22, a3 10,
ab1 13, b1 18, c1 25, cd2 25, d1 7, d2 12, e1 12, e2 13.

BANC groups (no APDN3b/APDN3c, cd1): APDN3a 4, APDN3d 8, a1 28, a3 3, ab1 4,
b1 13, c1 9, cd2 33, d1 1, d2 8, e1 7, e2 8.

## Outputs

`data/profiling_and_comparison/figures/manual_group_scenes/`:

- `manual_groups_MCNS.html` — 15,115,878 bytes,
  sha256 `800116581cf372ca46f407509f2d344a33bbbf33c90b7c55f330147e29dd09fc`
- `manual_groups_FAFB.html` — 13,999,928 bytes,
  sha256 `e6b186a8cbd15206d2bc7e179a492b81bbcbae1e9bbeb171aaa83246d31b4300`
- `manual_groups_BANC.html` — 25,393,907 bytes,
  sha256 `a14aa054ad232be5f02d2b72665c24dee3c7e2748d45f473c7fe53a16ce5e6df`
- `README.md` — scene index.

The three HTMLs are large self-contained renders and remain untracked; the
record folder's `scenes_manifest.json` stores their sha256, sizes, groups and
work directories.

## Gates — all green

- Expected neuron counts: MCNS 171, FAFB 169, BANC 126; no unassigned row.
- One scene HTML per dataset, each above 1 MB, containing every active group
  label.
- Each backend `visualization_manifest.json` records `legend_mode: tree`.
- The Qoder in-app browser (non-WebDriver) shows the tree panel
  `#drocat-legend-tree` with group rows, counts, and expand triangles for all
  three scenes.
- The 3D scene and native brain mesh render in the browser; the default front
  view is zoomed out but interactive.

## Caveats

- The tree legend is a client-side panel. The backend deliberately
  early-returns while `navigator.webdriver` is true, so Selenium/WebDriver
  screenshots show the native fallback legend even though the page is a tree
  page. A normal browser (or the Qoder in-app browser) shows the tree.
- FAFB/BANC use the filled 132 assignment, not the conservative
  131 explicit-unmapped view. BANC d2 is created by the mapper transfer.
- The scenes are intra-dataset views of the reference populations; they are
  not a cross-dataset alignment or a bodyId homolog claim.
- Scene HTML sizes total ~52 MB; they are intentionally not committed.
