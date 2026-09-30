# 2026-09-29 — the male-CNS "native clock" scene (52 neurons / 10 types), adopted at the `type_mapping/` root

**Asked for:** move `…/DROCAT_data/plot-3d_MCNS_native_clock_20260929_020628/` into
`_clock_production/data/raw/type_mapping/` and index it.

**New path:** `data/raw/type_mapping/plot-3d_MCNS_native_clock_20260929_020628/` — 14 files,
20,121,464 bytes, git-ignored under `data/raw/*` (§3) and indexed file-by-file with a SHA-256 in
`scene_manifest.json`. Under the 100 MB cap, so it *could* be force-added if a citation ever
rests on it; left ignored like the other adopted scenes.

## What it is

A **VisualizeSkeleton** viewer page, not a mapping or validation export: `male-cns:v1.0`, tube
mode, plotly, freeze view, `brain_mesh='native'`, `neuron_alpha=0.2`, synapse cones, saved as
`l-LNv_s-LNv_etc8` at stamp `20260929_020628`. **10 layers / 52 neurons**, six exported view PNGs
plus the 11.6 MB page, the guide, `parameters.txt`, `viz_layer_info.csv`,
`visualization_manifest.json` and the per-neuron table.

| MCNS type | neurons | also in the 204 FAFB-claimed set | BANC neurons via the `malecns_cell_type` **name** lane | BANC neurons via the `malecns_match`/`nblast` **id** lane |
| --- | --- | --- | --- | --- |
| DN1pA | 8 | 8 | 2 | 2 |
| l-LNv | 8 | 8 | 1 | 6 |
| s-LNv | 8 | 8 | **0** | 11 |
| LNd_c | 6 | 6 | 1 | 1 |
| 5thsLNv_LNd6 | 4 | 4 | 0 | 4 |
| DN1a | 4 | 4 | 1 | 1 |
| DN1pB | 4 | 4 | 3 | 3 |
| LNd_b | 4 | 4 | 2 | 3 |
| LPN_a | 4 | 4 | 0 | 1 |
| LPN_b | 2 | 2 | 0 | 0 |
| **Total** | **52** | **52** | **10** (4 of 10 types present) | **32** (curated 10 + nblast 30) |

The two lanes are the ones `_plan/plan-mcns-clock-route-to-banc.md` measures for the whole
population: this scene is exactly its clock-named subset, and it reproduces the same asymmetry —
`s-LNv` contributes 11 BANC neurons through the id lane while its *name* is absent from BANC's
annotation column entirely.

## Why "native" in the name needs care

**male-CNS has no clock annotation.** Measured across all 57 columns of
`neuron_indexes/male-cns_v1_0/neuron_index.parquet`, no value in any column contains `clock` or
`circadian` (and no `type` is clock-named). So unlike BANC's genuine `Class == circadian_neuron`
(162, `analysis/08`), this set is a **hand-picked group of clock-*named* MCNS types** — l-LNv,
s-LNv, DN1a, DN1pA/B, LNd_b/c, LPN_a/b, 5thsLNv_LNd6 — not a label the dataset carries. Cite it as
"a curated male-CNS clock-named group", never as MCNS's own clock class.

And it is a **subset of the mapper's claims, not an independent view of them**: all 52 ids are
inside the 204-neuron FAFB→MCNS claim set (union of `FAFB-to-MCNS` in
`data/processed/type_mapper-clock_profile_groups.json`, which re-measures 204 exactly as `02` did),
and all 52 are inside the 219 pool union. Against the mapper's 10 `mapping_status == mapped`
target types, 8 names agree; the scene adds `LPN_a`/`LPN_b` and drops `SLP463`/`aMe13`.

The 10 types are also **closed**: their full male-CNS membership is exactly these 52 neurons, so
the page renders each type complete rather than a per-neuron selection.

## Verified after the move

`os.replace` on the same APFS volume (`disk3s5`) — a rename, not a copy: **14 files before = 14
after, names and byte sizes identical**, and the source directory is gone. The guide's single
relative link resolves and the viewer page is self-contained (0 unresolved refs, 0 `file://` or
absolute links). One line of `parameters.txt` still records DROCAT's old
`Output Directory: /Users/apple/Local/connection_data/DROCAT_data` — that is the run's own log, and
§3 forbids editing raw, so it stays as written.

**Provenance** (`provenance.json`): DROCAT `c4e96f4` on `v4.5.0`, **dirty** — but the dirty flag
describes the tree at *indexing* time, and nothing here is a pipeline computation: the only
data-derived claim in this record is the 52-id roster, which was re-read from the committed
`male-cns_v1_0` index, so it does not inherit the dirty caveat. The rendering *code* underneath the
page does, in the §5 sense: treat the pixels as working, not as quotable evidence.

**Neighbours unaffected:** `analysis/06` and `analysis/11` key on `type-map-validation_*`, and this
folder sits at the `type_mapping/` root rather than inside a direction, so neither glob sees it —
re-verified after the move (`06 --dry-run` still resolves 8 cells; `11 --dry-run` still 8 runs ·
21 scene folders · 0 dead links).

## Correction, 2026-09-30 — the column count above is wrong

The paragraph at "male-CNS has no clock annotation" says **57 columns**. Measured again while
building `analysis/13`: `neuron_indexes/male-cns_v1_0/neuron_index.parquet` has **53** columns and
`datasets/male-cns_v1_0/male-cns_v1_0_allneurons_neuron_df.csv` has **51**. Neither is 57; the 57 was
counted from neither file and is not reproducible. **The finding itself survives** — no value in any
of the 53 columns contains `clock` or `circadian`, re-scanned cell by cell on 2026-09-30 — so the
sentence stands and only its number is corrected here, in the append-only spirit of §3 rather than by
rewriting the original.

Two other facts that were scene-local then are dataset-wide now: the same ten type names resolve to
the same 52 unique bodyIds (176,422-row index, `type` exact match), all 52 still inside the 204
FAFB→MCNS claims, and they carry `status == 'Traced'` for all 52 with `class == 'ol_bilateral'` on 8 —
male-CNS has no `proofread` and no `region` column, which is why `13`'s manifest records `status`
where `08`'s records a proofread share.

The population this scene showed unnamed now has one: `user_data/mcns_native_clock_types.csv` is its
definition, and deck **page 4** (`analysis/13_mcns_native_clock_sets.py`) compares it against the
mapping. So this folder is no longer the only citation for the 52 — it stays the evidence that the
scene was handed over and adopted, and the record above about "native" being a curation is now
reinforced by having a curated file to point at.
