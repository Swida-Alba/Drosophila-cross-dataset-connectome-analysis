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
| `render`, first layout | 84 pages, one per (volume, type, metric), reached **33/84** before the author cancelled it. Its 34 written HTMLs and their scratch were untracked, regenerable renders, so they were deleted rather than archived; the manifests that listed them are preserved beside this record as `scenes_manifest-group-top3-{134239,134417}.json`. |
| `render`, second layout | 4 pages, one per (volume, metric), **84 flat legend rows** each (`clock · DN1a (4)` then `DN1a ▸ 1. …`). Delivered and DOM-checked, then superseded in place by the third layout the author asked for. |
| `render`, as delivered | **4 pages, one per (volume, metric), each a 21-root tree**: root = the clock type, and under it a `clock` branch (that type's own cells) and a `similars` branch (its top-3 outsiders) with the rank and the similarity tagged on the bodyId leaf — `43565_MeVP14_L (#2 RU -0.205)`. FAFB 305 neurons (29.1 MB / 168 s `rank_union`, 28.6 MB / 159 s `jaccard`), male-CNS 308 (25.1 MB / 63 s, 27.3 MB / 71 s). Census per page: **21 roots, every root exactly `['clock','similars']`, 63/63 similar leaves tagged, all 305/308 leaves carrying a sort key.** |


Both layout changes are the author's instruction: first "two files simply, with the legend
separating the entries", then "collapse the top-3 to the per-type group … a root, with a branch
for leaves of clock neurons of the type, a branch for similars, with rank and similarity tagged at
the bodyId-level legend". `VisualizeSkeleton` binds **one dataset per call**, so "one page per
metric" is necessarily two pages per volume — four files, not two — and that boundary is stated in
the driver rather than papered over.

**How the branch rows are made, and the two failures the page gate caught.** The tree legend's
middle row is normally the neuron's native type; it becomes `clock` / `similars` through
`_drocat_legend_type_overrides`, the same caller override DROCAT's own mapping-validation scenes
use to stamp `query · APDN3` rows, and a root merges from the two layers `DN1a :: clock` /
`DN1a :: similars` because the backend splits a layer name at `' :: '`. Two things went wrong
before it worked, and both were caught by the gate that reads the **emitted page** rather than the
caller's kwargs:

- The constructor's comment documents those maps as `bodyId -> label`, but a probe scene
  (`/tmp/probe_legend_keys.py`) showed the backend looks them up with the loaded neuron's **name**
  — `'5thsLNv_LNd6_R (12254)'`, and `'None (935789)'` for an untyped male-CNS cell. A caller-side
  `LegendMap` peels the bodyId off whatever key arrives. Its first version then crashed the render
  mid-page, because the backend does `if nid in mp: return mp[nid]`: `__contains__` was normalized
  and `dict.__getitem__` was not, so a name key passed the test and raised `KeyError`. `__missing__`
  closes that. No DROCAT file was touched (§1) — the disagreement is recorded here and the shim
  lives in this driver.
- The next attempt rendered native-type rows anyway: `dict(plan["branches"])` had rebuilt a plain
  dict and thrown the normalization away. That is what the page census reported as 21 roots whose
  branch shapes were `['5thsLNv_LNd6','MeVP14','None']` instead of `['clock','similars']`.

A cell that is a similar under more than one root is the one thing the maps cannot express — they
are keyed per bodyId for the whole page, so a leaf can carry one tag. Rather than show a leaf the
rank belonging to some other root, the tag enumerates every membership
(`293154_None (#1 5th-LNv RU +0.141 · #1 LNd_CRY+_ITP+ RU +0.028 · #1 l-CPDN3 RU -0.222 · …)`),
and the count of such cells is published per page: 6 (FAFB `rank_union`), 14 (male-CNS
`rank_union`), 22 (FAFB `jaccard`), 10 (male-CNS `jaccard`).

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
visualization→skeleton backend with `legend_mode='tree'`, `skip_synapse=True`, tube skeletons, the
volume's own native brain mesh at the figure set's alpha, `neuron_alpha=0.2` — the same kwargs
operation `40` uses. Colour is **each type's curated hue** from `user_data/clock_neuron_palette.csv`
via `04.load_palette`, shared by that type's `clock` and `similars` branches, so a root reads as one
family and the rank lives in the leaf tag; `04`'s own guards (unknown name, reused hue, black) apply.

Every claim below is read back out of the run's own artifacts, not asserted from the kwargs:

- `viz_layer_info.csv` equals the request in both directions — **42 layers and 305/308 neurons per
  page, zero missing** — so no branch or cell silently dropped.
- the scene's own `parameters.txt` echoes `Legend Mode: tree`.
- the **page itself is parsed**: every `trace.meta.drocatLegend` row is read out of the HTML, and the
  gate requires 21 roots, `['clock','similars']` under each, all 63 similar leaves carrying their
  `(#rank RU ±value)` tag, and a sort key on every leaf. This is the gate that caught both failed
  attempts described above — a legend claim true only of the caller's intent is worth nothing here.
- exactly one scene HTML per call, above the 200 KB floor (a hollow page means the geometry did not
  inline); the backend's advisory notes are published verbatim per page
  (`skeleton_mesh_simplification=0.90` on the tube mesh, which the note itself says affects
  rendering only).
- **live browser check, pixels included** (the earlier DOM-only limit is closed): the folder was
  served on `127.0.0.1:8731` for the check — the connected browser refuses `file://` — and the
  male-CNS `rank_union` page was opened in real Chrome. The panel boots with 21 collapsed roots
  (`▶ 5th-LNv 5`, `▶ APDN3 15`, …, each with its own hue swatch, `MESHES JRCFIB2022M (brain)/(VNC)`
  pinned last, no `#drocat-legend-fallback`); expanding `5th-LNv` shows exactly `clock 2` →
  `12254_5thsLNv_LNd6_R`, `13531_5thsLNv_LNd6_L` and `similars 3` →
  `293154_None (#1 5th-LNv RU +0.141 · …)`, `30431_MeVP14_L (#2 RU -0.434)`,
  `43565_MeVP14_L (#2 DN1a RU -0.205 · …)`. A screenshot at 2560×1267 confirms the geometry and the
  brain/VNC meshes paint with all eyes on. The tab was returned to `about:blank` and the temporary
  server stopped; the pages themselves are unchanged by the check.

## Deliverables

- `…/clock_similar_candidates/tables/group_top3_analogues.{parquet,csv}` (252 rows, sha256
  `dc09a026…`, tracked beside the study's other pair tables) and
  `…/manifests/{group_top3_manifest,group_top3_render_manifest}.json`.
- `…/visualization/group_top3/{rank_union,jaccard}/{flywire_FAFB_v783,male-cns_v1_0}_top3_all_types.html`
  — 25–29 MB each, **left untracked** as renders (§3: bulk stays out of git); their sha256, byte
  counts, root/branch/tag censuses and gate outcomes are in the render manifest and in
  `scenes_manifest.json` beside this record. The backend's own scene directories, including the
  `parameters.txt` and `viz_layer_info.csv` the gates read, stay under `…/group_top3/_work/`.
- This record; `provenance.json`.

## One more cut: the pairs whose `rank_union` is above zero

`--stage positives` → `--stage render --layout positives`. The metric's own positive scale is
the finding: **517 of 36,387 pair rows exceed zero, and 508 of them are clock-to-clock pairs** —
a settled clock cell resembling another one. Only **9 rows reach outside the roster**, all
male-CNS, over **5 cells in 6 groups**, and **none of the 5 carries a vector_v2 value**, because
the search's own top-6 scene never rendered any of them. Stored as
`tables/rank_union_positive_pairs.{parquet,csv}` with a `scope` column
(`clock-partner` / `outsider`), a `rank_in_group_scope`, both metrics, cosine, shared partners,
partner counts and the best vector_v2 value per cell; gates refuse a row that is not above zero,
a scope split that does not add up, an "outsider" that names a clock cell, or a missing metric.

`visualization/rank_union_positive/male-cns_v1_0_outsider_positives.html` (7.8 MB, 15 neurons,
11 s) draws the outsider side only: root = the querying type, `clock` = the cells that produced
a positive, `similars` = the outsiders, value tagged at the leaf
(`935789_None (RU +0.369)`, `293154_None (5th-LNv RU +0.141 · LNd_CRY+_ITP+ RU +0.028)`). The
clock-partner rows stay in the table on purpose — a partner is itself a clock cell, and the
legend maps hold **one branch label per bodyId for the whole page**, so putting both roles on one
page would silently drop one of them. FAFB gets no page: its 232 positive rows are all
clock-to-clock, and the run records that as `no_outsider_row_exceeds_zero` rather than emitting
a blank scene.

Two things this cut's first renders caught, both by the page-parsing gate rather than by eye:
a partner reached from two query cells of the same root was being planted **twice in one branch**
(`[935789, 935789]`), now one leaf per (root, cell) carrying the best value; and the tag check
had been hard-coded to the top-3 shape (`(#rank …`), which reported 0 tagged leaves on a page
whose leaves were in fact tagged `(RU +0.369)` — the marker is now passed per layout.

Verified as the others are: the emitted page parses to 6 roots with `clock`/`similars` stamps on
all 15 leaves and 6/6 similar leaves tagged, `viz_layer_info.csv` matches the request, and the
page was opened in a real browser (`127.0.0.1:8732`, tab returned to `about:blank`, server
stopped) where the panel shows the six roots, their tagged leaves and the brain/VNC mesh rows.
One display rule worth knowing: the panel prints a branch row only where a root holds two or more
distinct stamps, so a root with a single clock cell and a single similar shows those leaves
directly under the root — the stamp is on every leaf (`type: clock|similars` in the trace meta),
the extra row is the panel's own economy.

## The agreement set: cells both metrics put in the same type's top-3

`--stage shared` → `--stage render --layout shared`. The two rankings disagree at the head, so
the interesting residue is where they *do* agree: **42 (volume, type, cell) agreements over 40
distinct cells in 28 of the 42 groups** — 23 rows / 22 cells / 15 groups in FAFB, 19 / 18 / 13 in
male-CNS — and only **11 of the 42 sit at the same rank in both**. Agreement on a cell rarely
means agreement on its place: FAFB `s-CPDN3C` puts `CB3413` at Jaccard #1 and #2 but #3 for both
under `rank_union`, and male-CNS `5th-LNv` has `293154` at RU #1 and J #2.

Stored as `tables/group_top3_shared.{parquet,csv}` — one row per agreement with both ranks, both
values, `rank_agrees`, cosine and partner counts per metric, the cell's own type/instance/status,
and the best vector_v2 value — plus `manifests/shared_manifest.json`, which publishes the 14
groups with **no** agreement by name (`flywire_FAFB_v783/5th-LNv`, `…/DN1pB`, `…/DN1pC`,
`…/LNd_CRY+`, …) so the absence is a stated result rather than a missing row.

`visualization/group_top3_shared/<volume>_agreed_analogues.html`: FAFB 15 roots / 205 neurons /
21.2 MB / 121 s, male-CNS 13 roots / 138 neurons / 17.2 MB / 51 s. Root = the clock type,
`clock` = that type's own cells, `shared` = the agreed cells, each leaf tagged with both readings
(`720575940637381466_CB3413_L (J #1 +0.264 · RU #3 -0.194)`).

**Three defects this cut found in the tooling, not in the data.** All three were caught by
counting, and two of them were bugs in checks that had been passing:

- `wide.dropna(how="any")` was meant to mean "in both lists" and silently deleted the untyped
  cells and every cell with no vector_v2 value — 6 of the 42 agreements. The join now tests the
  rank/value columns only, and the legitimately-blank descriptive columns are counted and
  published (`target_type`: 3, `target_instance`: 2) instead of refused.
- The agreement gate said "no empty cells anywhere", which is false of any honest table of
  candidates. It now refuses a blank in the columns that *define* the agreement and reports the
  rest.
- The page census counted leaves whose branch was literally named `similars`, so on a page whose
  branch is `shared` it reported `0 of 0 tagged` and **passed**. The census is branch-agnostic
  now (any non-`clock` branch is the partner branch), the gate refuses a page with no partner
  leaves at all, and the tag check takes the markers per layout — which is how it then reported
  the truth: 23/23 and 19/19 tagged.
- `groups_without` compared `"dataset/group"` strings against `(dataset, group)` tuples, so it
  subtracted nothing and claimed all 42 groups were gaps. Fixed; 28 + 14 = 42 reconciles.

Also changed on the way: the render manifest is now **one per layout**
(`{top3,positives,shared}_render_manifest.json`), because three renders of one study were
overwriting each other's record of what had been drawn.

Verified in the browser as the others were — the FAFB page over `127.0.0.1:8733` (tab returned to
`about:blank`, server stopped) shows the 15 roots, and expanding `s-CPDN3C` gives `clock 32` and
`shared 2` with the two tagged `CB3413` leaves and the brain outline painted.

## Not claimed

No qualification: the table carries no null, bar, verdict or NBLAST reading, and a high
`rank_union`/`jaccard` here is a measured connectivity resemblance, not evidence that a cell is
clock-like. The pages are inspection aids over the frozen pass — no count, table or claim moves
because of them. Everything here ties to a dirty DROCAT tree, so it is working evidence until
DROCAT is committed and the run repeated (AGENTS.md §5).
