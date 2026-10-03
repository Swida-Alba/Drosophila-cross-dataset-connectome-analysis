# 2026-10-03 — the 17 annotated `unmatched` BANC targets, rendered as scenes

**Question.** `analysis/22` asks the curator's question back at the pixels: do the three codes
(`f` fragment, `s` soma, `x` excluded) look different when each neuron is drawn the way the run
draws it — one labelled layer, whole-brain and side camera, BANC template behind?

**Script.** `analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot3 --views front,left`.
It reads **both** copies of the annotation (`user_data/tmvev_banc_unmatched_annotations.csv` and the
run folder's `validation/pool_categories_annotation.csv`) and refuses if they disagree on any
`(bodyId, branch, code)` triple — they agree on all 17.

**DROCAT route.** `visualize_skeleton.VisualizeSkeleton` → `plot_neurons()`, then module-level
`export_individuals_from_html` — the same path `04`/`12` use, with `12.build_sheet` imported rather
than restated. `dataset='banc_v888'`, tube mode, `neuron_alpha=0.5`, `brain_mesh='native'` at
`(44,160,44,0.02)`, viewport 1600×900 scale 2, webdriver export, `skip_synapse=True`,
`cache_neurons=True`. No NeuPrint call was needed: all 17 skeletons resolved from the local store.

**Two scenes, both complete.**

| scene | layers | profiles | expected |
| --- | --- | --- | --- |
| per-neuron (`granularity='legend'`) | 17 | 34 (17 × front, left) | 34 |
| by-branch (`granularity='layer'`) | 14 | 28 | 28 |

The by-branch grouping splits **one cluster name into two layers** where the codes differ:
`s-CPDN3D→CB3508 (fragment)` and `s-CPDN3D→CB3508 (soma)`, which is why a colour cannot be looked up
by target type — the first version of that line took `.iloc[0]` and would have painted one layer the
other's hue. Inventory: `data/processed/type_mapper-unmatched_annotation_layers-annot3.csv`
(14 rows, `layer,n_neurons,body_ids,color`). Colour is keyed to the **code** everywhere:
`f #d62728`, `s #1f77b4`, `x #7f7f7f`.

**Sheets.** `data/processed/type_mapper-unmatched_annotation_sheet-annot3.png` (34 cells,
5400×2052, whole-brain) and `…-annot3-tight.png` (4200×2652, content-cropped). Each caption carries
`{code} {FAFB type}->{BANC cluster} / {BANC index type}, {view} {bodyId}` — the first version passed
only the cluster name, so the code that is the whole subject of the picture appeared nowhere but in
the colour.

**What the pictures say.** The three codes are visually distinct, and one of them is not what I first
wrote it to be:

- `f` (red) — a dot and a wisp. `CB3764 720575941522052791` is 72 nm of cable; `CB2989` 68 nm.
  All nine are 68–295 nm.
- `x` (grey) — **complete-looking, densely branched neurons**: `CB1215 720575941482320579` is a real
  arbor with a long anterior process, `CB1709`/`CB2568` similar. The curator's definition, given after
  this render, is **wrong typing** — which is exactly what a good trace with a bad annotation looks
  like. My earlier gloss ("does not belong to this branch") was close in spirit but not their term.
- `s` (blue) — three of the four (`SMP229 720575941433226711`, `CB3508 720575941450021813`,
  `CB3449 720575941552883262`) carry **substantial neuropil arbors**, which refuted the gloss I had
  invented for `s` ("cell body only"). The real definition resolves it: **`s` = wrong soma location**,
  a claim about *where the soma sits*, not about how much arbor exists. Note what the scene cannot do
  here: it draws the soma but carries no ground truth for where it should be, so `s` is the one code
  this render can neither confirm nor refute — and BANC's index offers no help, holding only
  `Soma side` with no coordinate (see the annotation record).
- The unannotated remainder is not unresolved: the curator states the other 60 **fit the morphology of
  the branch**, so their `unmatched` is a ranking outcome on an arbor nobody doubts. That is the
  finding this render was built to make visible, and the sheets show it — the blanks average 647 nm of
  cable against the fragments' 102.

**Defects found in my own tooling during this run, and fixed.**

- **Wrong page.** `sorted(out_dir.glob("plot-3d_*/"))[-1]` chose the scene by *name*, and DROCAT names
  a scene from its first layer label, so `plot-3d_BANC_LPN--…` sorted **before**
  `plot-3d_BANC_excluded--…` (uppercase < lowercase). The by-branch run therefore exported the
  per-neuron page again: 34 profiles of a scene that had drawn none of its own. Fixed by diffing the
  directory around `plot_neurons()` and taking the new folder — the same lesson `17` already carries
  ("DROCAT's folder name never carries the caller's stamp").
- **A skip path that was not a skip path.** `--skip-render` pooled every `plot-3d_*` under the stamp,
  so it built a 62-cell sheet out of both scenes — half of it uncaptionable, because a by-branch
  filename carries no bodyId. Fixed to select the scene whose `viz_layer_info.csv` has exactly this
  mode's layer count, and to refuse if the profile count is short.
- **A fixed record topic**, which made two runs share one folder: the archived
  `archive/2026-10-03_superseded-unmatched-annot-2/records/2026-10-03_type_mapper-tmvev-unmatched-annotation-scene/`
  manifest holds **four** scene entries (each written twice) and the two 62-cell sheets. The topic now
  carries the stamp — the defect `01` had on 2026-10-02, caught here by the same class of check.
- Superseded generations moved to `archive/2026-10-03_superseded-unmatched-annot-{1,2}/` rather than
  deleted, per §3.

**Not changed by this run.** No claim set, no plate, no deck page: these 17 are pool members inside
the published 198, and a code on an `unmatched` target adopts nothing.

**Next steps.** (1) ~~The curator's definition of `f`/`s`/`x`~~ — given on 2026-10-03, after this
render, and recorded in `records/2026-10-03_tmvev-banc-unmatched-annotation/`: **fragments only /
wrong soma location / wrong typing**, with the unannotated remainder meaning **fits the branch**.
(2) The 60 that fit are now the interesting residue — morphologically sound pool members no source
ranked in the top-`k`, which is a connectivity question, and `22` renders any subset unchanged.
(3) The `size <= 0` rows (5 of these 77, 28 of 198 in the cell) are a DROCAT-side question, not an
article one.
