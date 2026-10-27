# 2026-10-27 — moved-neuron scenes grouped by assigned subgroup

## Question

Group the affected populations by their assigned s-CPDN3 subgroups instead of
native types, so the pre→post naming can be compared directly in one
interactive scene per dataset.

## Method

`196_moved_neurons_by_subgroup.py` uses the same 18 current moves (gen 4,
`720575940620032276` kept in a2).

For each dataset:

- one **green layer per affected subgroup** (`a1`, `ab1`, `bd1`, `c1`,
  `cd1`, `cd2`, `d3`), labeled with the subgroup, its role
  `[pre]` / `[post]` / `[pre+post]`, and the number of cells shown;
- every moved cell is a separate **red** layer labeled
  `moved <bodyId> <pre>→<post>`;
- all moved cells are excluded from the green population layers;
- no brain mesh, tube skeletons.

The legend is a **flat layer legend**, not the tree panel: the tree panel adds
a native-type level inside each layer (verified by expanding `a1 [pre]` and
seeing SMP217/SMP216/SMP228), which is exactly what this round removes. Each
flat row can be toggled independently.

## Result

| dataset | subgroup layers (role, cells shown) | moved | total cells | scene |
|---|---|---|---:|---:|---|
| MCNS | a1 [pre] 20, ab1 [post] 10, bd1 [post] 6, c1 [pre] 14, cd1 [pre] 16, cd2 [post] 8, d3 [pre+post] 9 | 9 | 92 | 9.96 MB |
| FAFB | a1 [pre] 19, ab1 [post] 10, c1 [pre] 12, cd1 [pre] 14, cd2 [post] 8, d3 [post] 8 | 9 | 80 | 8.41 MB |

Population counts exclude the moved cells, so a post group shows its current
group size minus the cells that moved into it (e.g., MCNS `ab1 [post] 10` of
12; FAFB `ab1 [post] 10` of 13; `cd2 [post] 8` of 12). MCNS `d3` is both a
pre and a post group, hence `[pre+post]`.

The flat legend lists the subgroup rows first and then the nine red moved
rows. Hide the red rows and enable one to inspect that cell against the green
subgroup context; the subgroup names next to the red `pre→post` label are the
pre/post naming comparison.

Previews:
`mcns_moved_neurons_by_subgroup_preview.png`,
`fafb_moved_neurons_by_subgroup_preview.png`.

## Files

- `scenes/{mcns,fafb}_moved_neurons_by_subgroup.html` — interactive scenes
  (untracked).
- Matching `_manifest.json` (subgroup roles/counts, moves, colors, scene
  size/SHA-256) and `_preview.png`.
- `a2_kept/moved_neurons_by_subgroup_scenes.csv` — per-dataset rows.
- `a2_kept/moved_neurons_by_subgroup_README.md`.
- Script: `196_moved_neurons_by_subgroup.py`.

## Gates — all green

- 9 moves per dataset; 7 affected MCNS subgroups and 6 FAFB subgroups.
- Population counts 20/10/6/14/16/8/9 (MCNS) and 19/10/12/14/8/8 (FAFB);
  total cells 92/80.
- Every moved cell is excluded from the green layers.
- Every layer label appears in its scene; both scenes > 1 MB.
- Both manifests and previews written.

## Caveats

- The flat legend replaces the tree panel so no native-type rows are shown;
  each row is still independently toggleable.
- Population counts are group size minus moved cells, not the full group
  counts in the annotation.
- MCNS `d3` appears once as `[pre+post]`; it is both a source and a
  destination for different moves.
- Moved cells are red and excluded from the green layers; no synapses
  (`skip_synapse=True`).
- Scene HTML files are untracked; manifests and previews are tracked.
- Working gen 4 only; canonical 31-type production and gen-3 group figures are
  unchanged.