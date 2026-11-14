# 2. Repository layout

**Planning-location addendum, 2026-10-15:** the user requested `todo-list/` at the
clock-production root for pending plans and implementation handoffs.
`todo-list/README.md` indexes them; the main project README links to that index.
These are prospective work documents, separate from produced artifacts in
`ARTIFACT_INDEX.md` and dated analysis records. The clock-candidate plan and its
handoff were moved here from the parent DROCAT `_plan/`; literature/article
structure drafts remain in the parent's `background_research/`. The historical
layout section below remains intact.

Moved verbatim from `AGENTS.md` section "2. Repository layout" on 2026-10-11 so that `AGENTS.md`
stays under the project-doc byte budget (see `document-size-budget.md` here). Every line below is
unchanged from that section; only this header was added.

---

## 2. Repository layout

```
clock-production/
├── AGENTS.md        # these rules
├── README.md        # front door: git model, how to reach the backend
├── drocat_backend.py# the only module that resolves DROCAT (+ provenance)
├── ARTIFACT_INDEX.md# cite a produced file → script → DROCAT call → record → basis
├── DROCAT_issue_<topic>.md
#                 # at most ONE open issue report to DROCAT's maintainer at the root;
#                 #   it is a deliverable, not a record (§5). Once DROCAT implements it,
#                 #   the report moves to `archive/<date>_implemented-<topic>/` with the
#                 #   finding kept as the only copy, and `records/README.md` says why
#                 #   (precedent: the 2026-10-11 LabelMapper axes report, filed and
#                 #   archived the same day). None open at the root as of 2026-11-14:
#                 #   the 14 filed reports sit in `archive/2026-11-14_DROCAT-issue-reports/`,
#                 #   so the next filing takes the root again. Index of what is open:
#                 #   `drocat-skills.md`.
├── analysis/        # analysis scripts (Python, driving DROCAT)
├── data/
│   ├── raw/         # immutable exports from DROCAT — never edit by hand
│   ├── type_mapping/<direction>/{type_mapper_results, TM VEV}/
│   │                # the mapping workspace (moved out of raw/ on 2026-10-03 — see below)
│   ├── clock_native/            # `14`: each volume's own clock annotation as CSV
│   ├── clock_mapped/            # `15`: the mapper's pair tables (renamed from mapped_clock/)
│   ├── clock_native_and_mapper/ # `16`: one row per neuron, native + mapper status
│   │                # `29`: `<VOLUME>_annotation_breakdown.csv` — how deeply that roster is
│   │                # annotated (one row per COUNT, each carrying the column test that made it)
│   │                # `31`: `<VOLUME>_annotation_tiers.csv` — the same population as tier ladders;
│   │                # a row is summable only when it names a partition group (§7 row 31)
│   │                # + the tier-ladder FLOWCHARTS (`<VOLUME>_<NNN>_tiers_edgelist.csv` +
│   │                # `<VOLUME>_<NNN>_tiers.html`, the merged `MCNS<-FAFB->BANC_map_tiers.csv`
│   │                # -> `MCNS-FAFB-BANC_map_tiers.html`, and the two render scripts — since
│   │                # 2026-10-04, all three figures BOTTOM-UP from the FAFB source with ONE
│   │                # shared vocabulary: `tier_ladders_render.py` is the library, the merged
│   │                # render imports it) — hand-drawn sketches rendered through the vispath
│   │                # renderer; NOT a data product: every count (including name-embedded
│   │                # ones) is gated to the tables above at render time and the render
│   │                # refuses on drift; `ARTIFACT_INDEX.md` §2.20 is the index
│   ├── clock_validated_expanded/# ONE published validated file per volume (the MCNS rule, user-aligned
│   │                # 2026-10-05): `26` male-CNS's 245 (10 cols) and `35` BANC's 198-verified (11 cols) —
│   │                # `16`'s columns plus the derived `settled_type` (`26`: 204 claims + 15 pooled + 26
│   │                # allocation rows; `35`: `16`'s roster MINUS the 16 removals certified in `27`'s run
│   │                # manifest PLUS 1 `verified_added` row (SMP540, settled DN1pD) — the SAME FILENAME as
│   │                # the archived morning cut, a different table; the manifests disambiguate). NO
│   │                # intermediate validated table lives here: `27`'s 197 is a workspace intermediate
│   │                # (data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv), like `23`'s route
│   │                # population; its published copy is archived (archive/2026-10-05_superseded-validated-197/).
│   ├── TMVEV_pipeline_viz_series/# hand-rendered TM VEV pipeline flowcharts (`NN_*_{edgelist.csv,
│   │                # render.py,html}`, since 2026-10-04) — NOT a DROCAT run and not a data product:
│   │                # the only DROCAT code touched is the vispath HTML renderer; hover titles carry
│   │                # the full basis; `ARTIFACT_INDEX.md` §2.18 is the index
│   ├── profiling_and_comparison/
│   │                # `54`/`55`: the headless Similarity>Comparison exports over the settled 685
│   │                # (connectivity `profiling_*`, morphology intra `morphology_comparison_*`,
│   │                # cross `morph_cross_*`). The PREFIX IS GIT-IGNORED like `data/type_mapping/*`;
│   │                # each run's results core (376 files today) is force-added and sha-pinned in
│   │                # its record, and the folder's own README states the layout + the five reading
│   │                # rules the witnesses imposed (pick a `profiling_*` by its `parameters.json`,
│   │                # never by name order; a null bar is not citable; a morphology folder is per
│   │                # method). `ARTIFACT_INDEX.md` §2.37/§2.38
│   │   └── similarity_statistics/
│   │                # `58` + `59`: the cohesion STATISTICS DELIVERABLE — one self-contained folder
│   │                # (README.md + tables/ + figures/) so the numbers, the pictures and the method
│   │                # note travel together and live with the per-neuron matrices they were computed
│   │                # from. Force-added WHOLE (16 files, 2.8 MB, none near §3's 100 MB ceiling):
│   │                # the ignore rule covers it, so this is §3's small-table exception applied to a
│   │                # deliverable rather than a run artifact. Newest generation only — a re-run
│   │                # replaces these files in place and the superseded manifests go to `archive/`.
│   │                # `ARTIFACT_INDEX.md` §2.40/§2.41
│   └── processed/   # derived files — regenerable by scripts in analysis/
├── figures/         # the current deliverables (deck + per-slide previews)
├── user_data/       # manually prepared data (curated by hand, not from DROCAT)
├── records/         # one dated folder per *deliverable* run
└── archive/         # everything superseded, mirrored by path
```

`figures/` holds the newest deliverable under its plain name; `05` moves a
previous deck and its previews to `archive/<date>_superseded/` rather than
overwriting them. `records/` holds a folder per run **whose product is current** —
process runs and replaced renders go to `archive/` with their record (see §3, §5).

`data/type_mapping/` separates its producers on purpose:
**It sits at `data/`, not under `data/raw/`, since 2026-10-03** — a direction tree is a workspace a
script *walks* (`06` re-reads a live cell to refuse a downgrade, `11` re-reads it to relocate scenes,
`23` reads a cell's `parameters.json` as an input), not a one-way export drop. The path is resolved
once, in `drocat_backend.TYPE_MAPPING`; the `.gitignore` rule moved with it, and dated records were
rewritten so old citations still resolve (`records/README.md` carries the redirect).
`type_mapper_results/` is the cross-dataset type mapper (`analysis/01`, type-level
pairs with bodyId pools), `TM VEV/` is reserved for
`scripts/RunMappingValidation.py` (bodyId-level validation of that mapping), and
`bridges/` is direction-agnostic — the mapper's bridge *vocabulary* as graphs
(`analysis/09`), never citable as a pair's export. Each folder carries a README stating
which producer writes it and which filename shape belongs to which — the three must never
be cited as each other.

**A `<direction>` is `<SRC>-to-<TGT>`, derived from BOTH datasets** (`06`'s `SHORT_OF` /
`direction_of`), because docking a `male-cns → FAFB` run under `FAFB-to-*` would state the wrong
producer direction. Present: `FAFB-to-MCNS/`, `FAFB-to-BANC/`, and since 2026-09-29
`MCNS-to-FAFB/` — the reverse route, whose question is what the claimed male-CNS neurons say *back*
about FAFB. Any tool that walks directions must glob `*/TM VEV/`, never a per-target list: `11`'s
`FAFB-to-*` glob sat over 40 dead scene links and still reported "0 dead links" (§7 register).

**Three adopted shapes sat in `data/type_mapping/` by the user's choice (2026-09-28/29),
not by producer design:** `plot-3d_*` inside `FAFB-to-MCNS/TM VEV/` (a standalone skeleton
scene — the CB4091 one, moved into the allocation pack on 2026-10-03), `homologs_*` in the same
folder (a Find Homologs run), and
`type_mapping/plot-3d_<topic>_<stamp>/` (`plot-3d_MCNS_native_clock_20260929_020628`) **at the
type_mapping root**, because a male-CNS render belongs to no direction. They are *not* TM VEV
output
and must never be cited as validation evidence — `06` and `11` key on `type-map-validation_*`, so
their globs and the per-run scene invariant (21 parents for a FAFB `circadian_clock` cell, 40 for
the MCNS→FAFB one) ignore all three (re-verified 2026-09-29 after the new direction landed: `06
--dry-run` still resolves the 09-28 queue's 8 cells under `FAFB-to-*`, and `11` now walks
**9 runs** — 8 × 21 folders + the 40-folder MCNS→FAFB run — with 0 dead links). Note also that
`homologs_MCNS_to_BANC_*` sits under a `FAFB-to-MCNS/` directory: adjacency was chosen over
direction-accurate placement, so **read the folder's own name and its record before quoting
its datasets.** And a folder called *native clock* is not evidence of an annotation: male-CNS
carries no clock label in any column of its index (`AGENTS.md` §9), so that set is a curation.
