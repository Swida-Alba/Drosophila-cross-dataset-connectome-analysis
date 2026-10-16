# 62 — the per-type top-3 analogues: the table, and four tree-legend pages that hold all of it

**Date:** 2026-10-16. **Script:** `analysis/62_clock_group_top3_scenes.py` — `--stage top3` →
`--stage render`.
**Study:** the revision-5 type-level pass's own package
(`data/profiling_and_comparison/clock_similar_candidates/`); plan §16, and plan §17 for this
extension.
**Datasets:** `flywire_FAFB_v783`, `male-cns:v1.0`.
**Backend:** DROCAT `2b892f9d`, branch `v4.5.0`, **dirty** → working evidence, not quotable
(AGENTS.md §5).

## Question

For each settled clock type in each volume, which three non-clock cells does the connectivity
search reach most strongly — ranked **separately by `rank_union` and by `jaccard`**, because the
pair table showed the two metrics agree broadly (Spearman 0.83 over 21,932 outsider rows) and
share nothing at the head — and can that whole ranking be inspected as anatomy rather than read
out of a table?

## What ran

| Stage | Result |
|---|---|
| `top3` | **252 rows** = 42 (volume, type) cells × 2 metrics × rank 1–3, over 177 distinct outsider cells (31 of them untyped). Every group reached ≥3 outsiders, so no slot is padded. Gates green: no missing group, no missing metric value, no analogue that is a settled clock cell, ranks monotone in their own metric. |
| `render`, first layout | 84 pages, one per (volume, type, metric), reached **33/84** before the author cancelled it. Its 34 written HTMLs and their scratch were untracked, regenerable renders, so they were deleted rather than archived; the manifest that listed them is preserved beside this record as `scenes_manifest-group-top3-{134239,134417}.json`. |
| `render`, consolidated | **4 pages, 84 legend entries each** (21 `clock · <type>` rows + 63 `<type> ▸ <rank>. <native type> · <bodyId> (<metric> <value>)` rows): FAFB 305 neurons / 29.1 MB / 157 s, male-CNS 308 / 25.1 MB / 68 s for `rank_union`; FAFB 305 / 28.6 MB / 372 s, male-CNS 308 / 27.3 MB / 64 s for `jaccard`. |

The layout change is the author's instruction ("render them as two files simply, with the legend
separating the entries"). `VisualizeSkeleton` binds **one dataset per call**, so "one page per
metric" is necessarily two pages per volume — four files, not two — and that boundary is stated
in the driver rather than papered over.

## Answer — how the two metrics differ, type by type

`leader_overlap_between_metrics` in `manifests/group_top3_manifest.json` carries the census and
the per-group list; the pages carry the anatomy.

- **14 of 42** (volume, type) cells share **no** cell between their two top-3 lists; 15 share one,
  12 share two, and exactly one — FAFB `DN1pD` — has an identical list. Only **5 of 42** agree on
  rank 1 (mean shared 1.0 of 3).
- **FAFB's `rank_union` head is negative**: its best outsider is below zero in 19 of 21 types,
  because the positive part of that metric's scale is taken up by clock↔clock pairs (508 clock-pair
  rows exceed 0). Across the whole pass only **9 of 21,932** outsider rows have `rank_union` > 0.
- **Those 9 are all male-CNS, and 8 of 9 point at untyped cells** whose `target_status` is
  `rare` or `unidirectional` (`935789`, `293154`, `354060`, `441573`). None of them was rendered by
  the search's own top-6 scene, so none carries a vector_v2 value: `rank_union`'s strongest outsider
  claim in this study is an anatomically unreadable, unannotated cell. This is the caution to carry —
  rank-based agreement rewards small profiles (mean 9.8 shared partners at its top, against 15.7 for
  `jaccard`).
- Repeated across the most types: FAFB `aMe8`, `CB3413` and `CB1548` (4 types each), male-CNS
  `MeVP14` and `aMe22` (3 each). Strongest single readings sit with `jaccard`'s leaders — FAFB
  `s-CPDN3C` → `CB3413` (0.264) and male-CNS `s-CPDN3E` → `aMe8` (0.247, vector_v2 0.4988).

## The pages, and what was verified about them

`visualization/group_top3/<metric>/<volume>_top3_all_types.html`, driven by DROCAT's
visualization→skeleton backend with `legend_mode='tree'`, `skip_synapse=True`, tube skeletons,
the volume's own native brain mesh at the figure set's alpha, `neuron_alpha=0.2` — the same kwargs
operation `40` uses. Colour is **each type's curated hue** from `user_data/clock_neuron_palette.csv`
via `04.load_palette`, shared by that type's cells and the analogues under it, so a block reads as
one family and rank stays in the name; `04`'s own guards (unknown name, reused hue, black) apply.

Every gate was checked against the run's own artifacts, not asserted:

- `viz_layer_info.csv` write-back equals the request in both directions — **84 layers and
  305/308 neurons each, zero missing** — so no legend entry silently dropped.
- the scene's own `parameters.txt` echoes `Legend Mode: tree`.
- exactly one scene HTML per call, and above the 200 KB floor (a hollow page means the geometry
  did not inline).
- the backend's advisory notes are published verbatim per page (`skeleton_mesh_simplification=0.90`
  on the tube mesh; the note states it affects rendering only).
- **live page check** (browser, DOM): the FAFB `rank_union` page shows `#drocat-legend-tree` with
  84 rows, `▶ clock · 5th-LNv (2)` … `▶ s-LNv ▸ 3. M_lvPNm37 · 720575940618404510 (RU -0.487)`,
  a `MESHES FLYWIRE (native FAFB coordinates)` row, and 390 traces. **Not verified:** pixels — the
  in-app Browser surface is a 0×0 hidden viewport, so the screenshot failed and the claim above is
  structural, not visual.

## Deliverables

- `…/clock_similar_candidates/tables/group_top3_analogues.{parquet,csv}` (252 rows, sha256
  `dc09a026…`, tracked beside the study's other pair tables) and
  `…/manifests/{group_top3_manifest,group_top3_render_manifest}.json`.
- `…/visualization/group_top3/{rank_union,jaccard}/{flywire_FAFB_v783,male-cns_v1_0}_top3_all_types.html`
  — 25–29 MB each, **left untracked** as renders (§3: bulk stays out of git); their sha256, byte
  count, entry/neuron counts and gate outcomes are in the render manifest and in
  `scenes_manifest.json` beside this record. The backend's own scene directories, including the
  `parameters.txt` and `viz_layer_info.csv` the gates read, stay under `…/group_top3/_work/`.
- This record; `provenance.json`.

## Not claimed

No qualification: the table carries no null, bar, verdict or NBLAST reading, and a high
`rank_union`/`jaccard` here is a measured connectivity resemblance, not evidence that a cell is
clock-like. The pages are inspection aids over the frozen pass — no count, table or claim moves
because of them. Everything here ties to a dirty DROCAT tree, so it is working evidence until
DROCAT is committed and the run repeated (AGENTS.md §5).
