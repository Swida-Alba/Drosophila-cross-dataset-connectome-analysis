# 2026-10-27 — FAFB 720575940620032276 with the a2 and d2 populations

## Question

Render the supported-move cell FAFB `720575940620032276` (a2→d2, left)
together with the FAFB s-CPDN3a2 and s-CPDN3d2 populations.

## Method

`193_render_a2_d2_neuron.py` reads the gen-3 annotation
(`robustness_round/FAFB_sCPDN3_robustness_annotation.csv`) and builds three
tree-legend scenes through visualization > skeleton:

- **a2 + selected** — a2 population (9 other cells) plus the selected cell.
- **d2 + selected** — d2 population (7 other cells) plus the selected cell;
  the full d2 group is 8 including the selected cell.
- **a2 + d2 + selected** — both populations plus the selected cell (17 unique
  cells).

Colors: a2 `#17BECF` (cyan), d2 `#4F7A1A` (green), selected `#D62728` (red).
The selected cell is excluded from the population layers and drawn last, so it
is not duplicated. Each scene has a **mesh context** version (native FAFB
brain mesh) and a **close** version (`brain_mesh='none'`).

Preview captures use headless Chrome/SwiftShader; the close versions were
zoomed by scaling the Plotly camera eye to 0.30 via CDP because the default
camera fits the whole scene. The HTML itself remains interactive (rotate,
scroll zoom, tree-legend toggles).

## Result

The selected cell is now in d2 (the supported a2→d2 move). In the renders it
sits in the d2 arbor field and shares the bilateral tract geometry of the d2
population; the a2 population is shown for comparison. This is a visual
comparison, not a quantitative morphology claim.

Scenes and layer sizes:

| scene | layers | cells |
|---|---|---:|
| a2 + selected | a2 9, selected 1 | 10 |
| d2 + selected | d2 7, selected 1 | 8 |
| a2 + d2 + selected | a2 9, d2 7, selected 1 | 17 |

## Files

- `scenes/fafb_a2_neuron_720575940620032276.html` + `_close` (5–6 MB,
  untracked)
- `scenes/fafb_d2_neuron_720575940620032276.html` + `_close`
- `scenes/fafb_a2_d2_neuron_720575940620032276.html` + `_close`
- Matching `*_manifest.json` (layer counts, colors, annotation hash, scene
  size/SHA-256) and `*_preview.png` (mesh versions use the default camera;
  close versions use the zoomed capture).
- Script: `193_render_a2_d2_neuron.py`.

## Gates — all green

- Selected `720575940620032276` present once and its current group is d2.
- a2 group 9, d2 group 8; the selected cell is excluded from both population
  layers (a2 9, d2-others 7).
- Every layer label appears in each scene; each scene is > 1 MB.
- Six manifests and six previews written; the scene annotation hash matches
  the current gen-3 table.

## Caveats

- The scenes are skeleton-only (`skip_synapse=True`); no synapses or
  transmitter information are shown.
- The close previews are zoomed screenshots; the HTML default camera is wider
  because it frames the full scene, so use the scene controls for arbitrary
  angles.
- Scene HTML files are untracked (large); manifests and previews are tracked.
- Working generation 3 only; canonical 31-type production is unchanged.
