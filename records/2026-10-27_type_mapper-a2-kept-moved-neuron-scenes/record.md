# 2026-10-27 — keep 720575940620032276 in a2; render all current moved neurons

## Question

Keep FAFB 720575940620032276 in a2, then render every **current** moved
neuron (labeled pre→post) in red with its affected populations in green, one
scene per neuron, for morphology comparison through visualization > skeleton.

## Method

`194_render_moved_neurons.py`:

1. Builds generation 4 (`a2_kept`) by reverting the supported a2→d2 move for
   FAFB 720575940620032276. The full 159/157 tables are written with
   `group_before` (gen 3) and `group_after` (gen 4).
2. Selects the current moves: 15 kept gen-1 moves + 3 gen-3 robustness moves
   = **18** (9 MCNS, 9 FAFB). The four reverted cells (64828, 144835,
   619354673, 720575940620032276) are excluded.
3. Renders one scene per move with the skeleton backend:
   - moved neuron — red `#D62728`;
   - pre-move population — dark green `#2E7D32`;
   - post-move population — light green `#8BC34A`;
   - the moved cell is excluded from both population layers;
   - no brain mesh, tube skeletons, tree legend;
   - layer labels: `pre <group> (n)`, `post <group> (n)`,
     `moved <id> <pre>→<post>`.
4. Previews: headless Chrome/SwiftShader at 1800×1100, Plotly scroll zoom at
   the cluster center (6–10 steps depending on the total population), then a
   color-cropped contact sheet.

## Result

FAFB 720575940620032276 is back in a2. Gen-4 counts:

| group | a1 | a2 | ab1 | b1 | bd1 | c1 | cd1 | cd2 | d3 | d1 | d2 | e1 | e2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MCNS | 20 | 9 | 12 | 16 | 9 | 14 | 16 | 11 | 10 | 10 | 8 | 10 | 14 |
| FAFB | 19 | **10** | 13 | 17 | 8 | 12 | 14 | 12 | 10 | 10 | **7** | 12 | 13 |

The MCNS–FAFB count gap becomes 14 (max 2); MCNS L/R max/sum 1/3, FAFB 3/11.
The revert costs two gap units versus gen 3.

The 18 current moves are:

- **MCNS (9):** 58554 cd1→d3, 75568 d3→cd2 (supported); 77612/76624 a1→ab1,
  60330/105610 c1→cd2 (mean-only-linker); 80536/55950 cd1→bd1
  (mean-only-unlinked); 36307 cd1→bd1 (robustness).
- **FAFB (9):** 610128082/630642380 a1→ab1; 627299940/629548764/606742027/
  624010829 c1→cd2; 630152076 cd1→d3; 612148210 a1→ab1; 614519157 cd1→d3.
  (The last two are robustness moves.)

Each scene has a matching manifest with pre/post counts, colors, annotation
hash and scene size/SHA-256, plus a preview. The contact sheet shows all 18
in one image.

The earlier a2/d2 comparison scene (`2026-10-27_type_mapper-a2-d2-neuron-scene`,
commit `858004f`) is **superseded**: it showed 720575940620032276 in d2. It is
no longer in the current moved set.

## Files

- `a2_kept/{MCNS,FAFB}_sCPDN3_a2_kept_annotation.csv` — gen-4 full tables.
- `a2_kept/moved_neuron_scenes.csv` — all 18 moves, pre/post counts, scene,
  manifest and preview paths.
- `a2_kept/group_counts.csv`, `group_gaps.csv`, `README.md`,
  `run_manifest.json`.
- `figures/cd2_d1_regrouping/moved_neuron_morphology_contact_sheet.png` —
  18-tile overview.
- `scenes/{dataset}_moved_<bodyId>_<pre>_to_<post>.html` — 18 interactive
  scenes (untracked), with `_manifest.json` and `_preview.png`.
- `move_ledger/` — updated to 18 current / 4 reverted / 2 pre-round.
- Script: `194_render_moved_neurons.py`.

## Gates — all green

- 720575940620032276 is in a2 in gen 4; FAFB a2 10 / d2 7; MCNS unchanged.
- 18 current moves, no duplicates; every moved cell is in its post group.
- Every scene has both population layers and the moved cell; every label is
  present; each scene is > 1 MB.
- 18 manifests and 18 previews written; contact sheet written.
- Move ledger updated to 18 current / 4 reverted / 2 pre-round, 28 events.

## Caveats

- The pre/post populations are the **current gen-4 groups**, not historical
  snapshots; other moved cells remain in them.
- Both populations are green (dark = pre, light = post); the moved cell is red.
  The interactive tree legend toggles each layer.
- Scene HTML files are untracked (≈100 MB total); manifests and previews are
  tracked.
- Previews are scroll-zoomed screenshots; the HTML default camera is wider.
- No synapses are shown (`skip_synapse=True`); this is a morphology companion,
  not a quantitative morphology claim.
- Working generation 4 only; the canonical 31-type production and the gen-3
  group heatmaps/scenes are unchanged.