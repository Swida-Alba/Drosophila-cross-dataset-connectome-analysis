# 2026-10-27 — one combined interactive scene per dataset for all moved neurons

## Question

Put all moved MCNS neurons in one visualization>skeleton HTML and all moved
FAFB neurons in another, so the interactive tree legend can inspect them one
by one.

## Method

`195_all_moved_neurons_scene.py` reads the gen-4 annotation
(`a2_kept`) and the 18 current moves (9 MCNS, 9 FAFB).

Per dataset:

- **pre populations** — current cells in the union of the pre-move groups,
  excluding every moved cell (dark green `#2E7D32`);
- **post populations** — current cells in the union of the post-move groups,
  excluding every moved cell (light green `#8BC34A`);
- **one red layer per moved neuron** (`#D62728`), named
  `moved <bodyId> <pre>→<post>`.

No brain mesh, tube skeletons, tree legend. The green layers can be toggled
off; each red row in the tree legend toggles one moved neuron, so the user can
inspect cells one by one.

## Result

| dataset | moves | pre population | post population | total cells | scene |
|---|---:|---:|---:|---:|---|
| MCNS | 9 | 59 | 33 | 101 | `mcns_moved_neurons_all.html` (10.4 MB) |
| FAFB | 9 | 45 | 26 | 80 | `fafb_moved_neurons_all.html` (8.5 MB) |

The tree legend lists the two green population layers plus nine red rows
(`moved 58554 cd1→d3`, …). Hiding all red rows and enabling one shows that
cell against the green context.

Previews: `mcns_moved_neurons_all_preview.png` and
`fafb_moved_neurons_all_preview.png` (scroll-zoomed screenshots). The HTML
default camera is wider; use the scene controls or the tree legend.

The 18 one-cell scenes from `194` remain available; these two files are the
combined interactive index.

## Files

- `scenes/{mcns,fafb}_moved_neurons_all.html` — interactive scenes
  (untracked).
- Matching `_manifest.json` (moves, pre/post groups/counts, colors, scene
  size/SHA-256) and `_preview.png`.
- `a2_kept/moved_neurons_all_scenes.csv` — per-dataset counts and paths.
- `a2_kept/moved_neurons_all_README.md`.
- Script: `195_all_moved_neurons_scene.py`.

## Gates — all green

- 9 moves per dataset; 18 total.
- Pre/post population counts 59/33 MCNS and 45/26 FAFB; total cells
  101/80.
- Every moved cell is excluded from both green layers.
- Every layer label appears in its scene; both scenes > 1 MB.
- Both manifests and previews written.

## Caveats

- The green populations are the **current gen-4 groups**, not historical
  snapshots; they include other moved cells' destinations. A group can be both
  a pre and a post group (MCNS d3), so some green cells appear in both
  population layers; the duplicates are the same geometry.
- Moved cells are excluded from the green layers; the red rows are the only
  moved cells in the scene.
- No synapses (`skip_synapse=True`); skeleton-only morphology companion.
- Scene HTML files are untracked (≈19 MB total); manifests and previews are
  tracked.
- Working gen 4 only; canonical 31-type production and gen-3 group-level
  figures are unchanged.