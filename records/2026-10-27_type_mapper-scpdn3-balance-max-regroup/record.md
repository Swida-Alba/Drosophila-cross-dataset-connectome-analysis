# 2026-10-27 — balance-max s-CPDN3 regrouping: bodyId heatmaps and skeleton scenes

## Question

Apply the recommended balance-max regrouping (12 switch-supported + 7
switch-mean-only moves) and show the resulting bodyId heatmaps and skeleton
scenes for MCNS and FAFB.

## Method

- `187_apply_balance_max.py` applies the 19 moves (MCNS 10, FAFB 9) to the
  working s-CPDN3 grouping: 12 supported + 5 linker-supported mean-only + the
  unlinked CB4091 pair (80536, 55950). It writes full 159/157-cell annotation
  tables with `group_before`, `group_after`, side, move tier, margin and
  linker verdict.
- `188_balance_max_heatmaps.py` draws before/after bodyId combined S matrices,
  ordered by group then L→R, with group-colour strips, soma-side strips, group
  counts in the labels and red (supported) / orange (mean-only) markers on the
  moved cells.
- `189_balance_max_scenes.py` renders every s-CPDN3 group as a layer through
  visualization > skeleton (13 layers, tree legend, tube skeletons, native
  brain mesh) for both volumes. Previews were captured with headless
  Chrome/SwiftShader at 1800×1100 via a local HTTP server.

## Result

Counts after the regroup (L/R in `balance_max_group_counts.csv`):

| group | MCNS | FAFB |
|---|---:|---:|
| a1 | 20 | 20 |
| a2 | 9 | 9 |
| ab1 | 12 | 12 |
| b1 | 16 | 17 |
| bd1 | 8 | 8 |
| c1 | 14 | 12 |
| cd1 | 17 | 15 |
| cd2 | 11 | 12 |
| d3 | 10 | 9 |
| d1 | 10 | 10 |
| d2 | 8 | 8 |
| e1 | 12 | 13 |
| e2 | 12 | 12 |

Left/right: MCNS max 1 / sum 3; FAFB max 2 / sum 11. No group exceeds its
dataset's pre-existing maximum.

Moves:

- MCNS: a1→ab1 (77612 L, 76624 R), c1→cd2 (60330 R, 105610 L), e2→e1
  (144835 L), cd1→bd1 (80536 L, 55950 R), plus the supported cd1→d3 (58554 L),
  d3→cd2 (75568 L) and e2→e1 (64828 R).
- FAFB: a1→ab1 (610128082 R, 630642380 L), c1→cd2 (627299940 R, 629548764 L,
  606742027 L, 624010829 R), cd1→d3 (630152076 L), e2→e1 (619354673 R),
  a2→d2 (620032276 L). No FAFB mean-only moves were selected.

Deliverables:

- Heatmaps: `figures/cd2_d1_regrouping/sCPDN3_balance_max_heatmap_MCNS.png/svg`
  and `…_FAFB.png/svg` (before/after, group and side strips, markers).
- Scenes: `scenes/mcns_scpdn3_balance_max.html` (13,829,155 B) and
  `scenes/fafb_scpdn3_balance_max.html` (12,681,847 B), each with 13 layer
  rows; the tree legend lists every group and count. Previews:
  `…_preview.png`. The default camera is the scene-wide view; zoom in in the
  page for the somata and tracts.
- Scene HTML files are **untracked** (large); their manifests and previews are
  tracked and carry size/SHA-256 and group counts.

## Gates — all green

- 159 MCNS / 157 FAFB cells; 19 moves (MCNS 10, FAFB 9; 12 supported + 7
  mean-only).
- Every move's old group matches the working annotation and every new group is
  an s-CPDN3 group.
- Counts match the expected vectors; L/R max/sum match (MCNS 1/3, FAFB 2/11).
- Heatmaps written for both volumes; scene HTML > 1 MB and every layer label
  present; previews written.

## Caveats

- This updates the **working** s-CPDN3 grouping. The canonical 31-type tables,
  decks and production heatmaps still carry the old labels; propagating this
  grouping is a separate production run.
- `d3` remains working-only and is absent from the canonical 31-type table.
- The 80536/55950 CB4091 pair is the unlinked part of the set: no FAFB linker
  partner, connectivity-only. It is included because the pair restores MCNS
  cd1 L/R balance and lowers the count gap to 8.
- Six residual per-group count gaps remain (c1 +2, cd1 +2, b1 −1, cd2 −1,
  d3 +1, e1 −1); they are structural under the fixed supported set.
- The heatmap display clips S at 0.8; matrix values are unchanged. The default
  3D camera is zoomed out for 13 layers; use the scene controls to inspect
  morphology.
- Connectivity-only reassignment; no morphology was checked for the moved
  cells beyond the rendered skeletons.
