# `clock-production` — Project Rules

Article-facing analysis of the *Drosophila* connectome data, run on the DROCAT
toolkit. These rules carry over unchanged in intent from the `clock-connectome`
skeleton (commit `5b4288a`), adapted for living inside the DROCAT checkout as a
separate repository. Follow them in every session working here.

> **Renamed 2026-10-11: `_clock_production` → `clock-production`.** A plain
> filesystem rename; git history is unaffected and no remote exists (§6). All
> *live* references were updated the same day — every doc in this repo,
> `analysis/53`'s provenance strings, `analysis/20`'s comment, the `_plan/`
> commands, DROCAT's `local_data/drive_*.py` drivers and the
> `data/processed/type_mapper-banc03-deck-snapshot/stage_*.sh` rerun scripts.
> Generated files (records/ manifests, archive/ parameters, run reports)
> still cite the old absolute path as **historical provenance — leave them**;
> a re-run refreshes them naturally. The sibling folder `_clock_production/`
> should not exist: if you see one beside this repo, it is a stale husk
> recreated by a tool anchoring the old cwd — safe to delete once nothing
> holds it open. DROCAT's `pyproject.toml` lists the new name.

## 0. The source population (article axiom)

- **Clock neurons = every FAFB neuron whose `cell_type` is `circadian_clock`** in
  `flywire_FAFB_v783`: **242 neurons across 21 distinct `type` values**, matching
  the clock inventory of Zandawala et al. 2024 (*Nat Commun*),
  `background_research/papers/clock/2024-NatCommun-Zandawala_Synaptic_connectome_of_the_Drosophila_circadian_clock.pdf`.
  Every article figure starts from this set; do not substitute a hand-picked
  subset or a different dataset's clock label without saying so in the record.
- The 21 types: `5th-LNv, APDN3, DN1a, DN1pA–E, DN2, LNd_CRY+, LNd_CRY+_ITP+,
  LNd_CRY-, LPN, l-CPDN3, l-LNv, s-CPDN3A–E, s-LNv`.
- Re-derive the axiom rather than trusting this file — it is a two-line read of a
  pull-built index that can be rebuilt:

  ```python
  d = pd.read_parquet('neuron_indexes/flywire_FAFB_v783/neuron_index.parquet')
  c = d[d.cell_type == 'circadian_clock']          # 242 rows, 21 c['type'].nunique()
  ```

- Read bodyIds as **strings** (`dtype=str`, `dtype=object`). The mapper's own
  index already stores them as `object`; a float widen silently rounds 18-digit
  FAFB ids (§9).
- When querying the mapper for this population use match mode **`exact`**, never
  `contains`: BANC carries a differently-spelled `circadian_neuron` label that
  `contains` also matches, which changes the row set.

## 1. Data & analysis tool: DROCAT (mandatory)

- All connectome data grabbing and analysis goes through the local DROCAT
  toolkit. **Its location is defined once**, in `drocat_backend.py` — never
  hardcode a DROCAT path in an analysis script.
- Do NOT reimplement DROCAT functionality (NeuPrint/FlyWire queries,
  pathfinding, similarity search, NeuronBridge mapping, plotting). Use DROCAT's
  scripts, backend modules, or its bundled agent skills (`drocat-usage`,
  `drocat-backend`, `type-mapping-validation`).
- **Never copy a DROCAT module into this repo, and never edit DROCAT's pipeline
  code from an article session.** A local fork of `mapping_validation` is how a
  published number stops being reproducible. If a pipeline behaviour blocks a
  figure, fix it in DROCAT as its own commit, then re-record provenance here.
- Dataset versions matter. Record which dataset every analysis used (e.g.
  `flywire_FAFB_v783`, `hemibrain_v1_2_1`) and never mix versions within one
  analysis unless the mixing is intentional and documented.

## 2. Repository layout

```
clock-production/
├── AGENTS.md        # these rules
├── README.md        # front door: git model, how to reach the backend
├── drocat_backend.py# the only module that resolves DROCAT (+ provenance)
├── ARTIFACT_INDEX.md# cite a produced file → script → DROCAT call → record → basis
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

## 3. Data rules

- `data/raw/` is append-only: written once by an export script, then never
  edited, renamed or deleted. Corrections happen downstream in
  `data/processed/`, never in place. The one permitted *name* change is `06`'s
  mode label: an ingested TM VEV folder is named `…_<mode>_<stamp>` while DROCAT's own
  run folder is `…_<stamp>`, because four cells of one direction are otherwise
  indistinguishable in a directory listing. The label is added **at ingest**, never
  afterwards, and `parameters.json → validation_mode` remains the authority over any
  name. (The 09-28 migration of the already-ingested generation used `git mv`, so each
  file is one rename in history and no content changed — re-verified by re-hashing all
  228 core files against DROCAT's queue.)
- Everything in `data/processed/` must be reproducible by a script in
  `analysis/`. No manual spreadsheet edits of derived data.
- Every raw file gets provenance in its run record: which DROCAT script, which
  dataset version, when, with which parameters.
- **Only final-used data lives in the main folders.** Superseded runs — pilots,
  re-renders, an older snapshot of anything the newest file replaces — move to
  `archive/<date>_<what-supersedes-it>/` mirroring their original path, never
  deleted and never left beside their replacement. Data changes; the main
  `data/` and `records/` trees hold the newest only, and `archive/` is the history.
  Use `git mv` for tracked files so the move is one rename in history.
- Connectome exports are large, so the **bulk prefixes under `data/` are git-ignored** — the rule is
  prefix-specific (`data/raw/*`, `data/processed/*`, `data/type_mapping/*`), not `data/*`, so the
  small deliverable folders `data/clock_{native,mapped,native_and_mapper,validated_expanded}/` are
  tracked normally (measured with `git check-ignore`, which exits 1 on all of them). Small text
  tables (< ~1 MB) inside an ignored prefix that a published result depends on
  may be force-added with `git add -f` — that exception exists because a force-
  added table is the only versioned copy of a run DROCAT has since moved past.
  Cited evidence folders that a curation decision rests on are force-added whole
  (the profiling run and the find-homologs run behind
  `user_data/mcns_double_claimed_assignments.csv` are 7.2 MB and 94 MB on disk,
  with their results core — 300 KB of CSV and JSON — tracked).
- **Large run data lives HERE and stays OUT of git.** The `data/` ignore rule is the
  mechanism, not a reason to leave evidence in DROCAT's disposable `local_data/`: a TM VEV
  run's 21 scene folders (0.4-1.2 GB per run) were relocated into their ingested run folder
  by `analysis/11`, which leaves a symlink at the old queue path so DROCAT's own auditor
  still resolves them. Ignored ≠ unindexed: every such relocation writes
  `records/<date>_…/relocation_manifest.json` with per-run folder counts, bytes and the
  link-resolution result.
- Never commit a file over 100 MB: GitHub rejects the push, and the only way
  out is a history rewrite.

### `user_data/` — manually prepared data

- Holds hand-curated files that neither DROCAT nor project scripts produce:
  curated neuron lists, annotations, experimental metadata, literature-extracted
  values. Files that ARE DROCAT exports belong in `data/raw/`, not here.
- Prefer small plain-text formats (`.csv`, `.tsv`, `.md`, `.json`), each under
  ~1 MB. Larger files stay out of git and are referenced by location in
  `user_data/README.md`.
- Analysis scripts treat `user_data/` as **read-only input**: they may read it
  but never write to it; outputs go to `data/processed/`.
- Every file gets a row in the index in `user_data/README.md`. Unlike
  `data/raw/`, these files ARE committed — they are hand-made and not regenerable.

## 4. Analysis script rules

- Scripts live in `analysis/`, named `NN_topic.py` to preserve intended run
  order (`01_fetch_clock_neurons.py`, `02_upstream_partners.py`).
- Each script starts with a docstring stating the question it answers, its
  inputs (`data/raw/...`, `user_data/...` or direct DROCAT queries), its
  outputs (`data/processed/...`, `records/...`), and the DROCAT/dataset versions
  it targets.
- Paths relative to this project root, through `drocat_backend`. The only
  absolute path is the DROCAT root, resolved in that one module
  (`DROCAT_ROOT` env var overrides, for the Windows clone).
- Deterministic: set random seeds; print the key parameters at run start.
- Every run calls `be.write_provenance(record_dir)` so the record carries the
  DROCAT sha, branch, dirty flag and interpreter that produced it.

## 5. Records rules

- Every analysis run is documented in a `YYYY-MM-DD_short-topic/` folder holding
  `record.md` (date, question, script(s) run, dataset + version, key parameters,
  main results, decisions, next steps) and `provenance.json`.
- **Where that folder lands depends on what the run produced.** A run whose
  product is current goes in `records/`. A run that was scaffolding for a later
  one — a measurement that only corrected a number, a manifest another script
  regenerates, a render that was replaced — goes to
  `archive/<date>_<what-supersedes-it>/records/`, listed under "archived process
  records" in `records/README.md` with the reason. `records/` never holds a result
  a newer one has replaced.
- Deliverables are not records: the deck and its previews go to `figures/` (newest
  only; `05` supersedes the previous set into `archive/`), cropped cells and other
  regenerable intermediates go to `data/processed/`, and neither inflates a record
  folder.
- Write the record at the time of the run. A follow-up run updates the same
  folder or opens a new one — never leave a run undocumented.
- `records/README.md` is the chronological index of run folders, newest last.
- `drocat_dirty: true` in a provenance file means the run used an uncommitted
  DROCAT tree, so its numbers tie to no commit: a working figure, not a
  quotable one, until DROCAT is committed and the run repeated.

## 6. Git rules

- This folder is its **own repository** (`clock-production`), with history
  unrelated to DROCAT, and DROCAT ignores it through `.git/info/exclude`. So:
  `git` commands here must run with this folder as the working directory —
  a `git add` from the DROCAT root cannot reach it, and must never be made to.
- Commit analysis scripts, records, `user_data/` and these rules; never anything
  under `data/` except the force-add exception in §3.
- Commit in small steps with messages describing the analysis step
  (`01: fetch clock neuron list from flywire_FAFB_v783`).
- No remote is configured. When this is published it goes to the DROCAT GitHub
  repository as a standalone branch, never merged into `v4.5.0`
  (see `README.md`).

## 7. Reusable operations

*What* each operation produced, and the basis of any count on those files, is in
`ARTIFACT_INDEX.md` (this file's §7 is the command and its outputs; that index is the
file-level map DROCAT's `docs/ARTIFACT_INDEX.md` §7 now points here for).

Every analysis operation asked for so far, with the command that repeats it and
the files it produces. Interpreter paths: §"Running" in `README.md`; `DROCAT_ROOT`
overrides the parent checkout.

| # | Operation | Command | Outputs |
| --- | --- | --- | --- |
| 01 | Type-map the §0 clock population into both volumes (the app's own exports) | `python analysis/01_type_mapping_clock_baseline.py` | `data/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/mapping_*_<stamp>.{csv,html}` (producer marked `type_mapper` in `run_summary.json`), `records/<date>_type_mapper-baseline/` |
| 02 | Recompute the **claim set** (adopted flows only) vs the pool union | `python analysis/02_clock_claim_set_bodyids.py` | process record → `archive/2026-09-26_records-trim/records/2026-09-26_clock-claim-set-vs-pool-union/` |
| 03 | Per-type membership for plates and figures, applying the curated male-CNS assignment and scoring it against the cited evidence | `python analysis/03_clock_profile_groups.py` | `data/processed/<producer>-clock_profile_groups.json`; process record archived with 02's |
| 04 | Render profiles through visualization → skeleton's backend | `python analysis/04_export_clock_profiles.py --skeleton-mode tube --stamp <name>` | `data/raw/skeleton_profiles/<producer>-<stamp>/{FAFB,MCNS,BANC}/<TYPE>.png` (63 cells, ignored); its run manifest is archived. Since 2026-10-10 the mesh alpha is PER COLUMN (`04.mesh_alpha(column)`): 0.02 FAFB/MCNS, **0.03 BANC** — and crops/clip gates cut at `04.content_threshold(column)`, **12 for every column**: the cut means "neurons plus the visible mesh", and the mesh-anchored box is what keeps the brain outline whole in the plates (a neuron-only cut — 60 was tried 2026-10-10/11 — shears the 0.03 mesh's lateral lobes off; the user caught it, record addendum). `--skeleton-mode` defaults to `line`, which bakes DROCAT's line-mode warning banner into every export — the plate is `tube`, always pass it (no ink threshold separates a banner from neurons) |
| 05 | Minimal-crop the cells and build the A4 portrait plate — add `--single-page` for all 21 rows on one page | `python analysis/05_profile_plate_pptx.py --stamp <name> [--single-page] [--gap-mm 0.25]` | `figures/<producer>-clock_profile_plate.pptx` + `figures/<producer>-clock_profile_plate_<n>.png` (previous set → `archive/<date>_superseded/`), `records/<date>_<producer>-clock-profile-plate-<stamp>/{record.md,plate_manifest.json,provenance.json}`, cells → `data/processed/<producer>-plate_cells_<stamp>/` |
| — | **TM VEV** (the other producer): validate §0's mapping at bodyId level over the whole opposite universe. Runs in DROCAT, strictly sequentially, ~6 h for 2 targets × 4 modes | `cd <DROCAT> && PY=<drocat python> scripts/maintenance/run_tmvev_matrix.sh --targets "male-cns:v1.0,banc_v888" --modes "restrictive,family,aggressive,pooling" --types circadian_clock --out local_data/tmvev-clock-matrix-<date>` | `<queue>/{manifest.tsv,queue.log,<label>.log,type-map-validation_FAFB_to_<X>_<stamp>/}` — read with `scripts/verify_tmvev_run_exports.py <queue>` |
| 06 | Ingest finished TM VEV runs into this repo (results core; scenes follow via `11`, which must be run after it) | `python analysis/06_tmvev_ingest.py --queue local_data/<queue-dir> [--dry-run]` | `data/type_mapping/<SRC>-to-<TGT>/TM VEV/<mode>_<stamp>/{validation,expansion,gap_fill,mapping,pooling}/… + report.html + set_coverage.json + parameters.json + _scenes_not_here.txt`, previous run of the same cell → `archive/<date>_pre-<stamp>/<HHMMSS>/data_raw/…`, `records/<date>_tmvev-ingest-<queue>/{ingest_manifest.json,provenance.json}` |
| 07 | Overlay all 21 clock types into one panel per volume and add it as a new deck page, at the plate's scale | `python analysis/07_clock_population_panels.py --stamp <name> [--no-page] [--neuron-alpha 0.2]` | `data/raw/skeleton_profiles/<producer>-population-<stamp>/<COL>/{page HTML, profile, <COL>.png}`, a new LAST page on `figures/<producer>-clock_profile_plate.pptx` + its `_<n>.png` preview, `records/<date>_<producer>-clock-population-<stamp>/` |
| 08 | BANC's clock population defined **four ways** — `Class=='circadian_neuron'` (A 162), the 198 the FAFB clock claims (B), `Sub Class=='DN3'` (C 133) and the curated 14 type names (D 64) — as **12 panels** on a 2-column grid: A, B, C, D, **A∪C 213**, A∩B 153, A∩C 82, (A∪C)−B 15, **A−C 80, C−A 51**, B−A 45, A−B 9, which closes the partition A∪C = (A−C) ⊔ (A∩C) ⊔ (C−A) on the page | `python analysis/08_banc_clock_sets_vs_mapped.py --stamp <name> [--no-figures] [--no-page]` | `records/<date>_<producer>-banc-clock-sets-<stamp>/{banc_clock_set_membership.csv, banc_clock_set_summary.csv, run_manifest.json, provenance.json}`, `data/raw/skeleton_profiles/<producer>-banc-sets-<stamp>/<SET>.png` (+ `preview.png` under `--no-page`), its page on `figures/<producer>-clock_profile_plate.pptx` + the `_<n>.png` preview |
| 09 | Ingest an exported **graph view** plus the curated state that makes it reprovable — shape A: a Net-Viz `plot-network_` run folder + edge list + layout; shape B: a type-mapping **panel** `mapping_graph_<stamp>.html` + its saved layout (`--network-html … --kind mapping_graph`) | `python analysis/09_bridge_flow_network.py [--stamp <YYYYMMDD_HHMMSS>] [--dry-run]` or `… --network-html <html> --layout <json> --kind mapping_graph [--layout-dest user_data\|figures]` | `figures/<producer>-<kind>-<stamp>.html` (the view; `--layout-dest figures`, which shape B has used since 2026-10-05, files that layout **beside it** as `<same>-layout-bak.json` so the figure ships as a pair — index the beside-view file in the run's record with its **measured difference** from the arrangement it replaces, and remember the view's own embedded positions are the export's auto-layout grid, never the saved arrangement: measured 0 of 103 agree), for shape A also `data/type_mapping/bridges/<producer>-flow_network-<stamp>/{_sankey,_heatmap,_xlsx,_guide}` and `user_data/type_mapper_bridges_{edgelist.csv,layout.json}`; for shape B on the default `--layout-dest user_data` the layout instead lands as `user_data/type_mapper_mapping_graph_<stamp>_layout.json` (tracked: hand-made inputs, so DROCAT cannot regenerate them), `records/<date>_<producer>-<kind>-<stamp>/{record.md,run_manifest.json,provenance.json}` |
| 10 | Name the **A−B neurons** — BANC's own `circadian_neuron` that FAFB's clock does not claim — and read each one in BOTH mapper directions | `python analysis/10_banc_only_clock_neurons.py` | `data/type_mapping/banc_only_clock_neurons.csv` (9×24, force-added per §3 — a published claim rests on it), `records/<date>_<producer>-banc-only-clock-neurons-nine/{per_type_reverse.csv, record.md, run_manifest.json, provenance.json}` |
| 11 | Relocate a TM VEV run's **scenes** into its ingested folder (they were skipped by `06`, which left every `report.html` scene link dead) | `python analysis/11_relocate_tmvev_scenes.py [--dry-run] [--run <substring>]` | `…/TM VEV/<run>/visualization/plot-3d_*` (git-ignored), a symlink back at the queue path, an append-only addendum in each `_scenes_not_here.txt`, `records/<date>_tmvev-scenes-relocated-<stamp>/{relocation_manifest.json,record.md,provenance.json}` |
| 12 | Render a **named set of BANC skeletons** for inspection, with the set recomputed from the committed exports rather than typed in (built for the 14 route-only neurons of `_plan/plan-mcns-clock-route-to-banc.md` §2) | `python analysis/12_route_lookalike_scene.py [--stamp <name>] [--mode per-neuron\|by-type] [--views front,left,top] [--skip-render]` | `data/raw/skeleton_profiles/<producer>-<stamp>/BANC/plot-3d_*/` (+ `individual_profiles/` PNGs), `data/processed/<producer>-lookalike_sheet-<stamp>{,-tight}.png`, `records/<date>_<producer>-route-lookalike-scene/{lookalikes.csv,render_extent.csv,scene_manifest.json,record.md,provenance.json}` |
| 13 | male-CNS's **native clock set M** against the 204 FAFB claims, as deck page 4 | `python analysis/13_mcns_native_clock_sets.py --stamp <name>` | `records/<date>_<producer>-mcns-clock-sets-<stamp>/{mcns_clock_set_membership.csv, mcns_clock_set_summary.csv, run_manifest.json, provenance.json}`, `data/raw/skeleton_profiles/<producer>-mcns-sets-<stamp>/{M_native,B_mapped,B_not_native}.png`, deck page 4 + its `_<n>.png` preview |
| 14 | Export the **native clock annotation tables** for all three volumes as citable CSVs | `python analysis/14_native_clock_annotation_tables.py --stamp <name>` | `data/clock_native/{fafb_circadian_clock.csv (242), mcns_native_clock.csv (52, composite names separated), banc_clock_annotated.csv (213 = the union of Class 'circadian_neuron', Sub Class DN3/APDN3/LPN)}`, `records/<date>_native-clock-annotation-tables/{record.md, run_manifest.json, provenance.json}` |
| 15 | Export the FAFB `circadian_clock` **type-mapping results** per target volume on the claim basis, without re-querying the mapper, carrying both target columns the export offers | `python analysis/15_mapped_clock_type_tables.py --stamp <name>` | `data/clock_mapped/{fafb_clock_to_banc_v888.csv (42 pairs, 198 claimed / 207 pool, 0 double claims), fafb_clock_to_mcns_v1_0.csv (43 pairs, 204 / 219, **7 neurons validly mapped by two FAFB types**)}` — per pair `claimed_body_ids` (adoption, after `03`'s partition) **beside** `valid_target_body_ids` (`01`'s all-valid union, where a double claim is still visible), `records/<date>_mapped-clock-type-tables/{record.md, run_manifest.json, provenance.json}` |
| 16 | Combine the native annotation and the mapper status into **one row per neuron** per target volume, with `fafb_mapped_type` = every FAFB clock type that maps it (`03`'s adoption ∪ `15`'s all-valid union) and `custom_annotation` = a FAFB **type** (a settled letter, or one a person verified by eye) while the tenth column `match_annotation` = one of the BANC revalidation **dispositions** (`unmatched_fragments` / `unmatched_excluded` / `retyped_clock`, plus the retired `unmatched_soma_location`) — the curator's letter `x` **splits** into the last two through `16.token_for()`, so consumers read `16.disposition_tokens()` and never the letter map: a token alone invalidates a mapping and settles nothing; `retyped_clock` is the only token that arrives with a type, and settles on it | `python analysis/16_native_and_mapper_tables.py --stamp <name>` | `data/clock_native_and_mapper/{BANC,MCNS}_native_and_mapper.csv` (BANC 213 = 198 claimed / 2 pooled / 7 evidence_reached / 6 not_mapped; MCNS 219 = 204 claimed / 15 pooled, 167 mapped-only), plus `custom_annotation` for the neurons a person settled (MCNS 8: the 7 double claims below plus `105297`; BANC 6 `SMP217`); BANC's 22 dispositions come from `user_data/tmvev_banc_unmatched_annotations.csv` (10 `f` + 12 `x` on the curator's final 2026-10-05 pass, which retired the letter `s` — its three rows are `x` now; all 22 sit on `claimed` rows); **6 of them carry a human-verified §0 type in `custom_annotation`** (`DN2`, `DN1pC`, `DN1pD` ×2, `s-CPDN3A`, `s-CPDN3D`) and are tokened `retyped_clock`, 4 are an `x` answered by a `(non-clock)` name (`SMP202`, `SMP531`, `CB0386`, `SMP344a`) and 2 by nothing, so those 6 are `unmatched_excluded` and settle blank — `27` keeps the 6, removes the 16; `custom_annotation` is therefore typed on **12** rows (the 6 corrections plus the 6 `SMP217`), and the four non-clock names, which cannot be a clock-type column, are published in the run's manifest instead; MCNS's 26 `route_added` rows in `23`'s table are the ones no FAFB clock flow reaches at all, `records/<date>_native-and-mapper-clock-tables/{record.md, run_manifest.json, provenance.json}` |
| 21 | Append the roster pair to the deck — the plate and the population overlay drawn with **each mapped volume on its own `16` roster**: BANC on its **213**-neuron annotation (= `14` = `08`'s A ∪ C) and male-CNS on the **219** neurons the mapping reaches (204 claims + 15 pool-only), instead of page 1's 198/204 claims; only FAFB is reused byte-for-byte from `full5`/`pop2` | `python analysis/21_banc_full_clock_pages.py --stamp banc213 [--dry-run \| --no-page \| --skip-render \| --force-render]` | `data/raw/skeleton_profiles/<producer>-<stamp>/{BANC,MCNS}/` (21 cells each + scene + `render_params.json`, whose facts are now keyed **per column** — `column_seconds_<COL>`, `marker_<COL>_neurons/_layers/_basis` — because one shared key set let BANC's marker vouch for male-CNS's pixels), `<producer>-population-<stamp>/{BANC,MCNS}/<COL>.png`, `data/processed/<producer>-plate_cells_<stamp>/px_<COL>_<TYPE>.png`, deck **page 2** (the overlay page it appends is dropped by `28` into page 4; the order map is `ARTIFACT_INDEX.md` §2.3) + its preview, `records/<date>_<producer>-banc-213-pages-<stamp>/{record.md, banc213_rows.csv, mcns219_rows.csv, plate_manifest.json, run_manifest.json, provenance.json}` |
| 22 | Draw the **22 curated `unmatched` BANC neurons** the way the validation run draws them — three disposition panels, one portrait per neuron, and those panels broken down by mapped FAFB type | `python analysis/22_tmvev_unmatched_annotation_scene.py --stamp annot12 --modes per-class,per-neuron,class-by-type --scope annotated --framing full --views front --grid 3x4 --portrait-order class [--skip-render]` | `data/raw/skeleton_profiles/<producer>-unmatched-annot-<stamp>/BANC/plot-3d_*` (ignored), `data/processed/<producer>-unmatched-annot-<stamp>/{portraits-<framing>/,bytype/,layers.csv}`, **`figures/<producer>-validation-expansion.pptx`** (renamed by the user on 2026-10-08 from `<producer>-tmvev_unmatched-annotated.pptx`; `22.deck_path()` is the one place the name is formed, and `45` appends the expansion pages to it) + `figures/<deck stem>/{1,2,3}.png`, `records/<date>_<producer>-tmvev-unmatched-annotation-scene-<stamp>/{annotation_scene_manifest.json, record.md, provenance.json}` — the axis every page groups on is the **token** `16.token_for()` decides, never the curator's letter, because on this population `x` is two opposite acts (6 kept, 6 removed) and one panel for both would argue against the curation the figure reviews; BOTH copies of the codes are re-read and must agree on all 77 `(bodyId, branch, code)` triples **including the 55 blanks** (a check on the 22 coded rows alone cannot see a lost annotation); the breakdown page takes its cell millimetres from the portrait page it opens up — passed by that page, or measured out of the live deck — and `check_cell_equality()` reads both back from the saved bytes; a stated `--grid` is inherited from the live deck's own note line rather than re-solved; every header passes `header_fits` before it is drawn, because a python-pptx box does not clip | 
| 23 | Write the **245**-neuron route population as one row per neuron, in `16`'s format | `python analysis/23_mcns_clock_route_population_245.py [--dry-run]` | `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (245 rows, `claimed 204 · pooled 15 · route_added 26`), `records/<date>_<producer>-mcns-clock-route-population-245/{route_population_manifest.json, provenance.json}` |
| 24 | Allocate the 26 `route_added` neurons to a FAFB s-CPDN3 letter, with the calibration that says how far each call may be read | `python analysis/24_route_added_cpdn3_allocation.py [--letters A,B,C,D] [--skip-conn DIR --skip-morph DIR] [--evidence-only]` | `data/processed/<producer>-cpdn3-allocation-<stamp>/` (allocation + pooled calibration + `letter_precision.csv` + coherence + TM VEV evidence), `records/<date>_<producer>-route-added-cpdn3-allocation/{allocation_manifest.json, record.md, provenance.json}` |
| 25 | Pack that allocation into one self-contained deliverable folder with a single evidence-bearing mapping CSV — assembles only, computes nothing | `python analysis/25_pack_cpdn3_allocation.py` | `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/{CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv, README.md, mapping_evidence/, runs/, scene_CB_homolog_candidates/, pack_manifest.json}` — the FAFB `CB*` scene `24` argued from lives **inside the pack** now (adopted to `FAFB-to-MCNS/TM VEV/` on 09-28, moved 10-03, folder name unchanged so the 09-28 `scene_manifest.json` still verifies), and `collect_scene()` looks at both addresses, requires exactly one, and re-hashes the 14 bytes either way, `records/<date>_<producer>-cpdn3-allocation-pack/{pack_manifest.json, record.md, provenance.json}` |
| 26 | Publish the **245**-neuron route population with the allocation in `custom_annotation` and the one type each neuron settles to in `settled_type` — `16`'s nine columns (its `match_annotation` published empty for this volume, and a gate refuses any token there), the 219 positionally verbatim, plus the derived tenth | `python analysis/26_mcns_validated_245.py [--dry-run]` | `data/clock_validated_expanded/MCNS_validated_245.csv` (245 × 10: 204 claimed + 15 pooled + 26 `route_added` annotated `SMP217→s-CPDN3A` ×6 / `CB4091→s-CPDN3C` ×14 + `s-CPDN3D` ×6, `fafb_mapped_type` empty on all 26 so **claims stay 204**; `settled_type` filled on 245/245 — 34 from the annotation, 211 from a sole named type, and **5 of the 8 multi-valued cells settle away from their own first token**), `records/<date>_<producer>-mcns-validated-245/{run_manifest.json, record.md, provenance.json}` — the manifest carries the `ready`/`hold` grade the CSV has no room for, each letter traced to `24`'s own `allocation.csv` rather than to `25`'s derived CSV, and the settled column's basis census |
| 27 | Remove the rejections nobody corrected from BANC's 213-neuron clock population — keep the neurons whose empty code means "the miss is the ranking, not the trace", **and keep the ones the curator re-typed by eye**, which settle on the human type. On the curator's final pass of 2026-10-05 — **22 coded** (10 `f` + 12 `x`; the letter `s` retired, its rows re-coded), the `x` splitting into 6 `retyped_clock` and 6 `unmatched_excluded`, 4 of the excluded by a `(non-clock)` name — a real run was frozen behind the old pin until the user authorised the re-pin the same evening: **16 removals → 197 rows / 182 claims**, published as `BANC_validated_197.csv` (the frozen 18-coded/3-corrected `BANC_validated_198.csv` is archived at `archive/2026-10-05_superseded-validated-198/`) | `python analysis/27_banc_validated_197.py [--dry-run]` | `data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv` (197 × `16`'s 10 columns + the derived `settled_type`: 182 claimed + 2 pooled + 7 evidence_reached + 6 not_mapped — the 16 were all `claimed`, so this table reads 182 where `16` reads 198; no BANC type empties, `s-CPDN3B` loses nothing, `s-CPDN3C` loses 1 rather than 3, `DN1pE` and `LPN` each lose 1 and keep the rest; 185 rows settle on the mapper's sole type, 6 on the curator's `s-CPDN3A`, **6 on a human-verified correction** (basis `human_retyped`: `DN2`, `DN1pD` ×2, `DN1pC`, `s-CPDN3A`, `s-CPDN3D` — 6 rows settle away from their cell's first token), and BANC has **no** multi-valued cell so the double-claim branch never fires here), `records/<date>_<producer>-banc-validated-197/{run_manifest.json, record.md, provenance.json}` — a WORKSPACE intermediate since the user aligned the folders (the published copy is archived at `archive/2026-10-05_superseded-validated-197/`); the manifest holds the removed rows with their codes, each removal is witnessed by the run's own `expansion/target_matches.csv`, and since 10-04 it cross-checks `16`'s disposition tokens (token-per-code, counts equal); since 10-05 the survival gate is stated on the right column — a row may reach this table with a token ONLY if that token is `16`'s `retyped_clock`, decided through `16.token_for(code, human_verified_type)` rather than by the type column merely being non-empty, because a `(non-clock)` name is an exclusion and not a correction — and `27`'s own `run_manifest.json` publishes both lists (`removed_rows`, `retained_retyped_rows`) |
| 28 | Add the **validated-basis** plate (male-CNS 245 / FAFB 242 / BANC 198, placed and coloured by `settled_type`) and the **nine-snapshot** page (3 bases × 3 volumes of population overlays at **1.6×** the plates' millimetres), then drop the two single-basis overlay pages the grid subsumes, put the three plates and the grid at the front, and rewrite pages 1-4's head boxes to one title line plus one note line, each note **gated to the two lines its band can hold** (measured chars-per-line from the box width and the pt size, not left to a render) | `python analysis/28_validated_plate_and_grid.py --stamp validated1 [--dry-run \| --no-page \| --skip-render \| --force-render]` | `data/raw/skeleton_profiles/<producer>-<stamp>/{MCNS,BANC}/` (21 cells each) and `<producer>-population-<stamp>/{MCNS,BANC}/`, `data/processed/<producer>-plate_cells_<stamp>/px_<COL>_<TYPE>.png`, deck **pages 3 and 4** plus the **reordered deck** (order map in `ARTIFACT_INDEX.md` §2.3) and re-emitted previews `figures/<producer>-clock_profile_plate/{1..6}.png`, `records/<date>_<producer>-validated-plate-and-grid-<stamp>/{record.md, validated_rows.csv, plate_manifest.json, run_manifest.json, provenance.json}`. Page 4's nine captions are `m neurons / k native types`, and `panel_populations()` returns both from ONE id set per panel — a `/ 21 types` would state the FAFB row count where the reader is looking at BANC's 43 own labels — refusing any panel whose ids are not in the table that names them. It re-derives `16.settled_type()` over all 441 rows and refuses on any disagreement, and refuses to reorder if a title it orders by is missing or a page would be dropped |
| 29 | Count **how deeply each volume's clock population is annotated**: the class / sub-class-label / fine-typed / fine-annotated categories as overlapping counts, the exclusive combinations that sum to the population, and the `type → Class → Sub Class` priority tiers — with the column test of every number printed beside it | `python analysis/29_annotation_breakdown.py [--dry-run] [--volumes BANC,MCNS]` | `data/clock_native_and_mapper/{BANC,MCNS}_annotation_breakdown.csv` (BANC 50 count rows: Class 162 · Sub Class 195 over 6 labels + 18 blank · fine typed 52 · fine annotated 64, exclusive cells 48/16/0/0/96/2/51/0, tiers **64 / 98 / 51**; male-CNS 24 rows: 52 fine typed ⊂ 204 claimed ⊂ 219, 10-name census), `records/<date>_<producer>-annotation-breakdown/{record.md, run_manifest.json, provenance.json}`. The name sets come from `user_data/*_clock_type_set.csv` through `08.curated_ids()` and are never restated; it refuses if `14`'s basis stops reproducing BANC's 213, if the tiers stop closing to the population, or if a named male-CNS neuron is not a claim |
| 30 | Give **every row of `31`'s tier ladders** a panel — one page per volume, laid out at the grid page's image size — drawing the row's own neurons wherever it names neurons, reusing the panels the deck already draws where the set is identical, and **replacing** the two pages this script first built from `29`'s breakdown tables | `python analysis/30_annotation_tiers_plate.py [--stamp bt1] [--dry-run \| --skip-render] [--volumes BANC,MCNS]` | deck **pages 7 and 8** of `figures/<producer>-clock_profile_plate.pptx` + previews `figures/<producer>-clock_profile_plate/{7,8}.png`, `data/raw/skeleton_profiles/<producer>-tiers-<stamp>/` (7 scenes + one-shared-box panels, ignored), `records/<date>_<producer>-annotation-tiers-plate/{record.md, plate_manifest.json, provenance.json}`. The grid page's panel millimetres, gutter, caption height and first-row top are **measured out of the deck**, never retyped, and the grid is solved for the largest uniform panel that holds every row on one page (BANC 2 × 6 at 91.4 × 28.99 = 1.85×, male-CNS 2 × 2 at 91.4 × 53.19 = 2.596×, same aspect); reuse requires **exact bodyId-set equality** against `08`'s and `13`'s own membership CSVs (6 + 2 rows, because the ladder's `t0`/`t1` rows ARE those populations), the neuron set comes from `31`'s sidecar rather than re-derived rules, each caption names its row's **partition group** or says `not a partition row`, a page refuses if a grouped set stops summing to the population, and pages this run does not own must keep their picture digests — compared **per page keyed by title**, since the drop moves indices |
| 31 | Rewrite `29`'s depth reading as **tier ladders** — the two admission columns, the disjoint admission partition, and a granularity partition of the same population — for both volumes, with every requested number re-measured before it is published | `python analysis/31_annotation_tiers.py [--dry-run] [--volumes BANC,MCNS]` | `data/clock_native_and_mapper/{BANC,MCNS}_annotation_tiers.csv` (BANC 12 rows: ungrouped `t0` Class 162 / DN3 133 / DN1p 27 / union 213, `t1` admission **82 / 80 / 51 / 0**, `t2` granularity **66 / 14 / 127 / 6**; male-CNS 4 rows: **52 typed / 152 map-claimed / 15 map-reached** plus 1 nested pooled-multi count), `data/processed/<producer>-annotation_tier_sets.json`, `records/<date>_<producer>-annotation-tiers/{record.md, run_manifest.json, provenance.json}` — its manifest also carries `declined_apdn3_witness`, the bodyId-level answer for the 5 `Sub Class == 'APDN3'` neurons no flow adopts. **A row carries a `group` name only if it may be summed**: each group must sum to the population, be pairwise disjoint by bodyId, and cover it, which is what lets an overlapping `t0` count sit beside a disjoint `t1` one without a reader adding them. Two asked-for numbers moved under measurement and the `rule` column says so: **66 = the curated 64 ∪ the 2 `SLP463` rows the mapper calls DN2** (an annotation and a mapping result in one tier, by request; `29`'s 64 stays the annotation-only figure) and **127 = `DN3`'s 133 minus the 6 unmapped `SMP217`**, lifted into their own tier so the four rows partition 213 |

| 32 | Write BANC's **verified population** as one row per neuron — `23`'s shape on the BANC side: the 213 roster verbatim plus the neuron a person verified OUTSIDE every mapper flow | `python analysis/32_banc_verified_population.py [--dry-run]` | `data/type_mapping/FAFB-to-BANC/BANC_clock_verified_population_214.csv` (214 rows: 213 + 1 `verified_added`; the curation is `user_data/banc_verified_additions.csv`), `records/<date>_<producer>-banc-verified-population-214/{banc_verified_population_manifest.json, record.md, provenance.json}` — gates: `16`'s build reproduces the committed 213, the bodyId is exactly one BANC-index row of the curated `banc_type`, it is in no roster/validated/removed/retyped set, no `15` pair mentions it (claimed/pool/valid scanned), no disposition judged it, and the witness cell saw it with an EMPTY `pool_category` and a backward top-1 equal to the claimed type on every branch |
| 33 | Assemble the **map-back evidence** for that one neuron per instrument, at `24`'s discipline and n=1 | `python analysis/33_smp540_map_back_evidence.py [--stamp <name>] [--dry-run] [--skip-conn]` | `data/processed/type_mapper-smp540-map-back-<stamp>/` (tmvev_cells, backward branches, window evidence, connectivity affinity + LOO, morphology, homologs context, index columns, summary.json), `records/<date>_<producer>-smp540-map-back-evidence/{evidence_manifest.json, record.md, provenance.json}` — the window rule is `24`'s, imported with SERIES rebound (the move `24` itself makes on `17`/`18`); connectivity is one filtered pass over the BANC synapse table (per-neuron lookups, §9-sound) with a leave-one-out over the claimed five as the only possible calibration; morphology is EXTRACTED (`§1`), never recomputed; `adopt` is `25`'s rule on these instruments, counter-evidence carried in the summary |
| 34 | Pack that evidence into ONE self-contained deliverable folder — assembles only, computes nothing (`25`'s contract at n=1) | `python analysis/34_pack_smp540_map_back.py [--dry-run]` | `data/processed/BANC_candidate_SMP540_map_back_FAFB/{SMP540_to_FAFB_DN1pD_mapping.csv (1 × 40, source sha256 in the row), README.md (the bounded reading: window never strong, the homonym counter-reading, the examinee rivals, the n=5 LOO), pack_manifest.json, mapping_evidence/ (9 tables), scene_DN1pD_branch/ (the curated run's DN1pD branch scene copied and per-file hashed — probe at viz_layer 4 beside its top-1 source)}`, `records/<date>_<producer>-smp540-map-back-pack/{pack_manifest.json, record.md, provenance.json}` — untracked per §3, like the pack it mirrors |
| 35 | Publish the **validated table with the verified addition** — `26`'s shape on the BANC side: `27`'s rows verbatim + 1 row, claims untouched | `python analysis/35_banc_validated_plus_verified.py [--dry-run]` | `data/clock_validated_expanded/BANC_validated_198.csv` (198 × 11 = roster MINUS 27's certified removals PLUS 1 `verified_added` settled `DN1pD` basis `curated`, claims 182; the recomposed base must reproduce the archived 197 cell for cell; **the name is the archived morning cut's name — a different table**, the manifests disambiguate), `records/<date>_<producer>-banc-validated-198-verified/{run_manifest.json, record.md, provenance.json}` — the base is sha-certified against the 197 run's manifest, the pack's letter is traced to `33`'s run bytes, the settled column is re-derived over every row by `16.settled_type()`, and the grade lives in the manifest only; `28`'s `VALIDATED["BANC"]` carries the new tiers (a re-run of `28 --dry-run` is the consumer gate) |

| 36 | Per-type **left/right symmetry** of the deck's page 1–3 populations — `symmetry = |left − right| / (left + right)`, one row per (page, type), one file per dataset, sides from each volume's own index | `python analysis/36_symmetry_per_type.py [--dry-run]` | `data/symmetry_per-type/{FAFB,MCNS,BANC}_symmetry_per_type.csv` (63 rows each: 3 pages × 21 types), `records/<date>_<producer>-symmetry-per-type/{symmetry_manifest.json, record.md, provenance.json}` — bases: page 1 = `03`'s adopted claims, page 2 = `21`'s plated rosters (committed rows CSVs), page 3 = the published validated tables by `settled_type`; sides: MCNS instance `_L`/`_R` corroborated against `somaSide`, BANC's `Soma side` (the 6 empty-sided SMP217 reported `unclassified`, outside every denominator), FAFB position x against a gap-found midline (gated; the `5th-LNv` anchor is report-only — v783 annotates 2); every (page, dataset) total gated to the published count. A symmetry figure, not a claim |

| 37 | Assign a side to BANC's side-unannotated clock neurons by **skeleton-populated density**, validated on the labeled neurons' density distributions | `python analysis/37_banc_unclassified_side_assignment.py [--dry-run]` | `data/symmetry_per-type/BANC_unclassified_side_assignment.csv` (6 rows: `bodyId,type,n_nodes,assigned_side_density,assigned_side,confidence`), `records/<date>_<producer>-banc-unclassified-side-assignment/{side_assignment_manifest.json, record.md, provenance.json}` — feature: share of cached-skeleton nodes (`morphology.find_similar_raw_cache`, DROCAT's loader) left of a threshold; the threshold AND the axis-to-label orientation are FIT on the 207 labeled neurons — the fit found the raw x axis runs OPPOSITE to the index's `Soma side` labels (direct orientation scores 24/207; inverted 207/207, threshold 446,270 nm) — and the honest error is the split-half CV (mean 0.9906, worst 0.9320 over 400 folds). `36` consumes the file for empty-sided neurons only; `CB3508`'s confidence 0.006 says its arbor straddles the threshold |**One-page mode (`--single-page`).** Height binds, so the cell width is solved

| 38 | Write the left/right counts onto deck **pages 1-3** (one `left\|right` caption per cell) and add the **symmetry swarm page** after page 4's grid — nine groups (3 page bases × 3 datasets), one point per type, mean ± sd per group, swarms in the brain-mesh hues | `python analysis/38_symmetry_counts_and_swarm.py [--dry-run]` | the annotated deck (189 `lr_count:*` boxes; pictures digest-verified unchanged) + new page 5, `figures/type_mapper-clock_profile_plate/{1..9}.png`, `data/processed/type_mapper-symmetry-swarm-<stamp>/{symmetry_swarm.svg (text editable per the user's SWARM_BAR_PLOT_SPEC), symmetry_swarm.png}`, `records/<date>_<producer>-symmetry-counts-and-swarm/{run_manifest.json, record.md, provenance.json}` — `28`'s `DECK_ORDER` carries `38`'s title as its one OPTIONAL page (`reorder(optional=())`), so `28` alone stays safe to re-run; an owner rebuild wipes the boxes, and the `lr_count` names refuse a double-write |from the page rather than the column budget: 21 rows at the male-CNS aspect

| 39 | The **statistics of the symmetry among the three datasets**, per page basis, with a post-hoc test whose p values `38` marks on the swarm figure | `python analysis/39_symmetry_statistics.py [--dry-run]` | `data/symmetry_per-type/symmetry_statistics.csv`, `records/<date>_<producer>-symmetry-statistics/{statistics_manifest.json, record.md, provenance.json}` — repeated measures (the same 21 types in all three datasets): Friedman omnibus per basis, Wilcoxon signed-rank post-hoc (zero-differences dropped, usable n reported), Holm within each basis's 3 comparisons AND a global Holm over all 9, Kendall's W effect size, Shapiro-Wilk as the ANOVA refusal; findings: BANC differs from MCNS/FAFB on the claims and roster bases (Holm p = 0.0065/0.0315 and 0.0151) and the differences soften to ns on the validated basis |(1.716, the shortest and therefore the tallest fitted cell) give **21.98 mm cells,

| 40 | Page 4's nine population panels as **rendered tree-legend scene HTMLs** in `figures/` — the same neuron sets, the same per-type colours, `legend_mode='tree'`, synapses skipped | `python analysis/40_page4_population_scene_htmls.py [--dry-run] [--only page3_BANC …]` | `figures/type_mapper-page4-population-scenes/{page1,page2,page3}_{MCNS,FAFB,BANC}.html` (UNTRACKED: nine ~20–44 MB self-contained scenes ≈ 275 MB, every sha256 in the record), working scenes under `data/raw/skeleton_profiles/type_mapper-population-scenes-<stamp>/` (ignored), `records/<date>_<producer>-page4-population-scenes/{scenes_manifest.json, record.md, provenance.json}` — the same `VisualizeSkeleton` pass as `21.render_overlay` with exactly one difference (`legend_mode='tree'` vs `'layer'`); the nine neuron sets are the panels' own, cited to `03`'s groups / `21`'s rows CSVs / the validated tables |
| 41 | The validated **`SMP227` split as an interactive network**: `SMP227 → its six male-CNS bodyIds → the two FAFB clock types`, drawn by DROCAT's own Net-Viz backend headless and styled from the **exported view state** the user named, with the curated edge list moved in beside it | `python analysis/41_smp227_validated_network.py [--edgelist PATH] [--skip-move] [--no-browser-gate] [--dry-run]` | `data/clock_validated_expanded/MCNS_validated_SMP227_network-<stamp>.html` (9 nodes / 12 edges, all weight 1 → width is schematic, `09`'s caveat; **offline**, 0 external refs) beside `SMP227_validated_edgelist.csv` (moved out of `~/Downloads`, sha-verified) — the view is **versioned** (`41.versioned_name`, one stamp per name) and filing it archives every earlier generation of the same base (`archive_prior_generations`), working render `data/raw/network_scenes/plot-network_smp227-validated-<subject>_<stamp>/` (ignored), `records/<date>_<producer>-smp227-validated-network/{run_manifest.json, record.md, provenance.json}` — `vispath_pkg.VisualizePath` via `visualize_network()` (the tab's class, no Sankey/heatmap asked for); **style imported, never retyped**, from `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json` (`groupDefaults` hues `MCNS #1f77b4`/`FAFB #ff7f0e` @ 0.6, modal 45×20 `nodeGeometry`, the uniform `edgeStyles` base, `globalStyles` round-square/nodeSize 30/fontSize 8/arrowSize 4/`log_e`; its 26 hand-set borders and its 103-node spacing are NOT taken), the state baked through §2.20's `tier_ladders_render.apply_on_load`; gates: the list must equal `26`'s `settled_type` rows (3 `s-CPDN3B` / 3 `s-CPDN3D`) and the letters must be §0 types re-derived from the index, and a **headless-Chrome gate measures what the viewer paints** (positions ≤0.5 px, fills, shapes, sizes, the graph box inside the canvas). `drocat_backend.VISPATH` is new — the path DROCAT prepends for its own tabs. Since 2026-10-08 the gated read is `41.read_rows(edgelist)`, which `main()` calls and `45`'s `smp227` deck block calls too, so the network and the deck pages are one derivation (`47.read_rows()` plays the same role for `45`'s `double` block); the extraction was proved by `--dry-run`, because the live `20261007_173315` view is quotable and a refactor of code is not a reason to re-draw pixels. `48` widened the shared path with three optional parameters, each defaulting to what the first four figures do so their bytes are unchanged: `render_network(weight_unit=…)` (the hover's unit word — `48`'s weights are neuron counts), `build_state/bake_view_state(edge_weight_labels=…)` (the viewer's "Edge Weights" toggle) and `edge_geometry=` (per-edge width bypasses in the baked state). `49` added a fourth, `measure_label_px(all_widths=…)`, for a figure whose nodes are not on a uniform pitch. **Its own view is no longer live:** on 2026-10-09 `41`'s `20261007_173315` generation and its backup retired into `49`'s merged figure, while `SMP227_validated_edgelist.csv` and `read_rows()` stay exactly where they are — `45`'s deck block and `48`'s cross-check read the LIST, never the view, which is what let the view go without touching either consumer (measured before the move). Re-running `41` would file a fresh generation beside the merged figure, so it is a superseded producer of a view now: run it only to re-derive the list, and retire the view again. See §2.33 |
| 42 | The **expanded `CB4091` / `SMP217` allocation** as an edge list and one network: the table's 26 `route_added` neurons — reached by no FAFB clock flow — drawn from `settled_type` alone, rival frame not drawn, grade in the hover (user's three decisions of 2026-10-06) | `python analysis/42_expanded_cpdn3_network.py [--stamp NAME] [--no-browser-gate] [--dry-run]` | `data/clock_validated_expanded/CB4091_SMP217_validated_edgelist.csv` (52 edges / 31 nodes, weight all 1 → width schematic) and `MCNS_validated_CB4091_SMP217_network-<stamp>.html` (**offline**, versioned like `41`'s view), working render `data/raw/network_scenes/plot-network_expanded-cpdn3-*_` (ignored), `records/<date>_<producer>-expanded-cpdn3-network/{run_manifest.json, record.md, provenance.json}` — the list is **derived, not curated** (unlike `41`'s), so it carries its own `source_group`/`target_group` and `edge info`/`source info`/`target info` columns and is byte-stable across re-runs; gates: ids set-equal across `23`/`25`/`26`, each letter agreed three ways (`settled_type` == `custom_annotation` == `25`'s `fafb_type_by_window_rule`), `fafb_mapped_type`/`match_annotation` empty on all 26 **and the table's claims re-measured at 204 after the derivation** (§9: an allocation is not a claim), letters re-derived from §0, and `hold 14 / ready 12` set-equal to `frames_agree == DISAGREE`; **`41`'s render/payload/bake/view gates are imported, never copied**, and the layout is authored (gap 70 px, not `41`'s 90, or the fit solves to a 5.8 px label) with a 0.6 zoom floor that refuses |
| 43 | Re-draw the **four existing network views** on the current vispath backend as new timestamped copies — layout and styles inherited, one live generation per family | `python analysis/43_rerender_network_views.py [--stamp NAME] [--only SUBSTR …] [--no-browser-gate] [--dry-run]` | `<family dir>/<source stem with every timestamp folded out>-<stamp>.html` — **exactly one stamp per name, idempotently** (the rule now lives in `41.versioned_name`, shared by `42`/`43`/`44`; the user set it on 2026-10-07, so a re-run replaces the stamp rather than stacking `-…-2026…`). Each family has ONE live generation: `43` resolves its source with `41.newest_view(dir, base)` and archives the generation it re-drew (`archive_prior_generations`, sha taken before the move): `data/clock_validated_expanded/{MCNS_validated_SMP227_network, MCNS_validated_CB4091_SMP217_network}-<stamp>.html`, `figures/type_mapper-flow_network-pptsafe-<stamp>.html`, `figures/type_mapper-mapping_graph-<stamp>.html`, working renders `data/raw/network_scenes/plot-network_rerender-*_<stamp>/` (ignored), `records/<date>_<producer>-rerender-network-views/{run_manifest.json, record.md, provenance.json}` — **an inheritance run, not a re-derivation**: the graph payload is carried over element for element and the view state comes from the file's own baked `__SAVED_LAYOUT__` or its `-layout-bak.json`; `41`'s `render_network` / `payload_arrays` / `load_tier_library` / `FIT_ON_LOAD` / `browser_measure` are imported, never copied. Gates: the state's position ids set-equal the source's nodes; the backend drew the same graph (node id set + edge `(source,target,weight)` multiset) before the source arrays are written verbatim and re-parsed to prove it; 0 external refs; headless Chrome at ≤0.5 px of the inherited positions with the **rendered** box inside the canvas. Deliberately NOT inherited and recorded per view: `zoom`/`pan` (they frame the exporter's own window) and node order where the panel export and vispath disagree. See §2.27 |
| 44 | Export a **layout backup** for each live network view, through the viewer's own Export Layout button (Export Graph behind `--with-graph`), and prove the backup restores the figure | `python analysis/44_export_network_backups.py [--view SUBSTR …] [--with-graph] [--no-restore-gate] [--dry-run]` | `<view stem>-layout-bak.json` beside **every live view** — seven files as of the 2026-10-09 merge pass, re-exported five times that day and still seven after `46`'s header-route pass — a header row adds NODES to one family (its BANC view went 56 → 60 nodes, backup 43,049 → 45,817 B), it does not create one, so `FAMILIES` did not move: `49`'s merged view (5thsLNv-first, like `48`'s sibling), `42`'s CB4091/SMP217 view, `46`'s BANC view, `48`'s two type-level views and the two `figures/` views (the family table has been edited at every step of this: `46`/`47` joined 2026-10-08, `48`'s pair replaced its single base on 2026-10-09 when it split, and `49` **replaced two entries with one** when it merged them — a retired base left in the table makes `newest_view()` raise `family … has no live view`, so the `--dry-run` over the whole set is the check that table and folder agree) (the graph export is **opt-in** via `--with-graph` — the user keeps only the layout backup, and the four graph JSONs the first run wrote were removed on 2026-10-07), `records/<date>_<producer>-network-view-backups/{backup_manifest.json, record.md, provenance.json}` — the bytes come from the page's own `exportLayout()` / `exportGraph()` handlers driven in headless Chrome (the download intercepted via `URL.createObjectURL`, never imitated), after the harness confirms the baked state has landed. Gates: v2 network-state whose `state.positions` ids equal the view's nodes and whose legacy `layout` map matches them to 1e-9; exported colours equal the state's; **restore gate** — `applyNetworkState()` of the exported state back onto the live view itself, with its baked `__SAVED_LAYOUT__` scripts cut out, reproduces every position within 0.5 px with the same colours/shapes/sizes — the target is the view rather than the archived source, so the proof survives the retention move; **and for a figure whose ink is its data (`48`'s two views), the authored `edgeGeometry` widths are re-measured coming back, ≤0.05 px per edge** — a backup that restored positions but flattened the widths would certify a figure whose ink contradicts its data; and under `--with-graph` the graph's node ids and edge `(source,target,weight)` multisets are gated equal to the view and `probability` is absent because the handler deletes it. Regenerable backups, not evidence. The restore target is the view itself with its baked `__SAVED_LAYOUT__`/fit scripts stripped, so only the exported state can put the arrangement back — no dependence on the archived originals. A family is added HERE, never backed up by its own producer — two backup paths is how one view gets two backups. The layout-only default was first actually executed on 2026-10-08, three gates deep (see §7's "a `--dry-run` proves the plan, not the run"). And when a family is **re-drawn**, its backup retires with the view: `41.archive_prior_generations()` moves `<stem>-layout-bak.json` (and any `-graph.json`) into the same archive folder as the generation it describes, through `be.archive_superseded_all()`, so a live folder never holds a stale arrangement beside a new one — measured 2026-10-08 when `46`'s view grew its upstream layer (48 → 56 nodes) and its `200855` backup moved with it, and again 2026-10-09 for `48`'s single generation, which retired by explicit `git mv` before its split. See §2.28 |
| 45 | Rename `22`'s deck to the article's **validation-expansion** figure and APPEND the other half of the expansion to it: male-CNS's 26 `route_added` neurons merged, one panel per settled letter, then one portrait each with `26`'s grade in the caption, and BANC's verified addition `SMP540` framed twice | `python analysis/45_validation_expansion_pages.py [--stamp NAME] [--framing full\|content] [--grid 4x4] [--blocks route,addition,double] [--out-deck PATH] [--render-only \| --skip-render \| --no-page]` | `figures/type_mapper-validation-expansion.pptx` (8 pages, 76 pictures: annot12's 3/22/14, then `route`/`addition`'s 3/26/2, then `double`'s 2/4) + `figures/<deck stem>/{4,5,6}.png`, `data/raw/skeleton_profiles/<producer>-validation-expansion-<stamp>/{MCNS,BANC}/plot-3d_*` and `data/processed/<producer>-validation-expansion-<stamp>/{bytype/,portraits/,addition/}` (ignored), `records/<date>_<producer>-validation-expansion-pages-<stamp>/{expansion_pages_manifest.json, record.md, provenance.json}` — **an append, not a rebuild**: the deck is opened from disk, three pages are added, and every pre-existing page's ordered list of embedded-picture digests is compared before and after (plus the previews' bytes), so annot12's clean-`e005a35` pixels keep their grade and the run cannot silently re-draw `22`'s pages. `22` composes from scratch, so after an owner rebuild the order is `22 → 45` (the `38`-after-`28` relationship), and `find_titles()` refuses a second append. The deck's name is formed in ONE place, `22.deck_path()`, and this script refuses if the old `tmvev_unmatched-annotated.pptx` still sits beside the new one; the 26 ids must be set-equal across `26`'s table, `42`'s filed edge list and `25`'s pack table, and the addition is one `verified_added` row equal to the curated file and graded from `33`/`34`'s own bytes (`adopt ready`, window never strong). Four builders were widened rather than copied: `22.build_portrait_deck` takes a caption vocabulary (male-CNS groups are letters, not dispositions), `22.build_bytype_deck` takes `column=` (an MCNS page must not print `n BANC`), `22.deck_path()` replaces the in-file name, and **`05.build_deck` takes `slide_start=`** because it numbered previews from its own first page — an appended aggregate would have written `1.png` over the deck's real page-1 preview. `--render-only` exists for the case that bit: the deck was open in PowerPoint, so the scenes (84.9 / 47.5 / 10.9 s, kept in each scene's `render_params.json`) render and gate before anything in `figures/` is touched. `--blocks` is what let the `5thsLNv_LNd6` pages be added on a second run without re-rendering the first five: a block whose titles are already in the deck refuses the run rather than appending a partial copy, and the new block reads its population through `47.read_rows()` so the deck and the network are one derivation. `--out-deck` exists so a block's compose can be EXECUTED against a scratch copy (a refused live run leaves that path untested, and untested is how a wrong call arity ships); a scratch or render-only run writes its own record topic, because the first probe reused the real run's `--stamp` and overwrote its manifest. A **third** pass on the same evening added `smp227` (pages 9-10: `SMP227`'s six neurons, 2 panels + 6 portraits) through `41.read_rows()`, which is what made the deck **8 → 10 pages / 84 pictures** and four-grade; `45.read_smp227()` re-derives each settlement through `16.settled_type()` and found that **4 of the 6 are named by more than one FAFB type** (basis `curated` ×4, `mapper_unique` ×2) and **1 is `pooled`, not `claimed`** — so every caption carries `[also validly: …]` and `105297` carries `[pooled, not a claim]`, because a settled letter alone would report one name where the mapper named two (§9, met on `41`'s own population). Working pages: DROCAT `55d6a62` / `5711d0d` / `36ad234` dirty. See §2.30 | 
| 46 | The **22 curated BANC `unmatched` neurons as an edge list and one network** — `mapped FAFB type <- native type <- bodyId -> outcome` (the directions the user set on 2026-10-09: the NEURON is the subject, so its two left-hand arrows run away from it and only the outcome hop flows right; the columns did not move, because a hub in the middle band is the one arrangement that reads outward without crossing back), where the LEFT column is the FAFB clock type whose flow claims the neuron (`15`'s own pair table, not `16`'s union), the right-hand node is the letter the curator verified by eye (6), the named non-clock cell with a `(non-clock)` suffix (4), `unknown (non-clock)` (2) or `DN3 fragments` (10) — the BANC mirror of `42`, standalone (no deck page). **The list and the view now OPEN with a header route** (the user, 2026-10-09): `mapped FAFB type <- BANC type <- BANC bodyId -> validated FAFB type` written as **edge rows and drawn as nodes** rather than as a comment line or the page title, so four role nodes joined by the three arrows that sentence contains — the route IS the figure's spine, so each hop names a class of data edges (15 / 22 / 22) and gate 12 refuses a hop standing for no ink; the user is re-laying the row out by hand, so it is placed legibly (one row 130 px above the columns, centred on the columns' x span, spaced by its own measured label pitch) rather than designed | `python analysis/46_banc_unmatched22_network.py [--stamp NAME] [--dry-run]` | `data/clock_validated_expanded/BANC_validated_unmatched22_edgelist.csv` (**renamed 2026-10-10**, the user's "unify their names, too": the list and its view now share the stem `BANC_validated_unmatched22` — the view's shape is the family's, so the LIST moved and the quotable `20261009_111337` view did not; a pure `git mv`, bytes `18d707609727…` unchanged, and `46`'s `CSV_NAME` plus `52`'s `LIST_46` follow) (62 edges / 60 nodes = the header route's 4 role nodes on 3 arrows, then 8 mapped FAFB types + 15 native types + 22 neurons + 11 outcome nodes; the 15 upstream edges are **(native type, FAFB type) pairs** with their witness bodyIds in `edge info`, weight all 1 → width schematic) and `BANC_validated_unmatched22_network-<stamp>.html` (**offline**, versioned by `41.versioned_name`; live generation `20261009_111337` (the header-route + `DN3 fragments` cut, DROCAT `2fa5f7d` **clean** → quotable; its 59-edge / 56-node `20261009_021500` list, view and backup retired together into `archive/2026-10-09_superseded/111023/data/clock_validated_expanded/`, each byte re-hashed against `git show HEAD:`, because §3 forbids editing a filed list in place; the `20261008_214500` generation is at `archive/2026-10-09_superseded/020952/` and the earlier 48-node three-column predecessor at `archive/2026-10-08_superseded/214353/`), working render `data/raw/network_scenes/plot-network_banc-unmatched22_<stamp>/` (ignored), `records/<date>_<producer>-banc-unmatched22-network/{run_manifest.json, record.md, provenance.json}` — the upstream labels carry a **`(mapped)` suffix** because vispath paints a node's ID as its label and the raw claimed letters collide with BANC's own native `DN1pA` and with three settled letters (`DN1pC`/`s-CPDN3A`/`s-CPDN3D`); gate 8 is three-way over the suffixed sets and the manifest publishes the raw collisions the suffix prevents, and the suffix costs no geometry (`s-CPDN3C (mapped)` = 76.0 px against the bodyId's 80.1 px, so `GAP_X`/`SIDE_DX` stand) — gates: the 22 are set-equal across `16`'s roster, the curated file and `27`'s manifest (16 removals + 6 retypes, disjoint); the token is **re-derived through `16.token_for`** and censored against `16`'s published `dispositions_by_token`; all 22 are `claimed` rows; a retype is drawn only if `35`'s published table still keeps it on that letter (the rejected mapper letter rides in the hover), an exclusion only if `35` dropped it, and the four non-clock names equal `16`'s manifest `human_verified_nonclock_names` + the tag; the native type agrees between `16` and the BANC index, and so does **`Sub Class` over all 22 rows in both directions** — because the fragment node is NAMED `DN3 fragments` (the user's rename), which is a claim about ten neurons, so the witness is BANC's own index column and not `16`'s copy: measured all ten are `DN3` (`CB1791`×3, `CB2438`, `CB3508`, `CB3764`×2, `CB3765`, `CB2901`, `CB2989`), while the DISPOSITION token stays `unmatched_fragments`, because renaming a token would put the figure out of vocabulary with the tables that publish it; **no label is shared by two layers** (the three type layers AND the four header roles are pairwise disjoint as drawn — measured disjoint here); the upstream layer is gated to `15`'s pair table, not to `16`'s union: each claimed letter must sit in that pair's `claimed_body_ids` (§9's claim-vs-pool line), no witness may be claimed by two FAFB types, **no native type may be claimed by two letters** (measured 15 natives → 15 distinct pairs, which is what makes one edge per pair loss-free), and `15`'s own `target_type` for the pair must equal the native type the edge LEAVES from (all 22 agree, so the arrow is the mapper's published statement rather than this script's reading of an annotation); colour is dataset side with the two failure classes kept separate, all five hues imported (`BANC #2ca02c`/`FAFB #ff7f0e` from the style state's own `groupDefaults`, `fragments #d62728`/non-clock `#7f7f7f` from `22.GROUP_HUE`, and the header group takes that same state file's **`edgeStyles` base** `rgb(100,116,139)` → `#64748b` — the one colour in the file no *node* group uses, so the legend cannot read as a fifth dataset, and gate 12 refuses if the two ever coincide); `41`'s render/payload/bake/view gates are imported, and its `read_style_state` gained a `groups` argument so a fourth view asks the SAME file for a hue rather than typing one. **Gate 10 counts the ARROWS** (15 `native -> mapped FAFB`, 22 `neuron -> native`, 22 `neuron -> outcome`, and the header's three: `BANC type -> mapped FAFB type`, `BANC bodyId -> BANC type`, `BANC bodyId -> validated FAFB type`) in the rendered payload and refuses if any class is drawn both ways or the multiset differs from the filed list's — **and it now also compares the payload's `(source, target)` multiset against the list's endpoint for endpoint**, because a kind census cannot see a header arrow swapped with its own reverse; that equality was measured over all 59 data edges of the filed view BEFORE it was written as a gate. Every other gate in this family is direction-blind (payload, positions, fills, shapes, fit), and `47` measured that vispath may flip a pair, so a reversal the renderer undid would otherwise ship arrows that contradict the CSV; the gate's first version compared the counter against its own reversal and so refused a CORRECT figure (see §7). **Gate 12 is the header's own**: the list must OPEN with the three arrows in the order written, no role node may appear in a data row, all four must sit in the `HEADER` group with the state file's line ink and a kind of their own, and each arrow must stand for a class the figure actually draws — a legend may not point at ink that is not there. **The gap is measured, not chosen**: `measure_label_px()` asks headless Chrome's canvas how wide the widest label is at the state's `fontSize` (80.1 px for an 18-digit bodyId at 8 px) and refuses unless `GAP_X`/`SIDE_DX` clear it with air — `42`'s 70 px copied in had put the labels on top of each other, invisible to the browser gate, which measures node boxes — and the header row is spaced by ITS OWN measurement rather than by `GAP_X`, because its four labels differ by 32 px among themselves (68.5 / 39.6 / 48.5 / 71.6 px), so the pitch is the widest adjacent PAIR plus air (74.05 px): `49`'s lesson that a uniform pitch sized to the widest label is the wrong question when nodes are not on a grid. Working figure: DROCAT `55d6a62` dirty at the three-column pass, `36ad234` dirty at the four-column one, `287c630` dirty at the reversed-arrows cut; **quotable from `2fa5f7d` clean** at the header-route cut, whose style source is a sibling's dirty file but on keys this figure does not read (the eight `globalStyles` keys, `groupDefaults`, `edgeStyles`, the node (w,h) multiset and all 103 positions are equal to HEAD) | 
| 47 | The **`5thsLNv_LNd6` double claim as an edge list and one network**: the four male-CNS neurons the mapper validly names for BOTH `5th-LNv` and `LNd_CRY+_ITP+`, drawn with the claimed edge solid and the valid-but-not-claimed edge faint — the case AGENTS §9 names, where `settled_type` alone would misreport the mapper | `python analysis/47_5thslnv_lnd6_double_claim_network.py [--stamp NAME] [--dry-run]` | `data/clock_validated_expanded/5thsLNv_LNd6_double_claim_edgelist.csv` (12 edges / 7 nodes = 1 type + 4 neurons + 2 letters, weight all 1) and `MCNS_validated_5thsLNv_LNd6_network-<stamp>.html` (**offline**, versioned by `41.versioned_name`) with its `44` layout backup, working render `data/raw/network_scenes/plot-network_5thslnv-lnd6-double-claim_<stamp>/` (ignored), `records/<date>_<producer>-5thslnv-lnd6-double-claim/{run_manifest.json, record.md, provenance.json}` — gates: the four ids are the same four in `26`'s rows, both pairs' `valid_target_body_ids` in `15`, `16`'s roster and `03`'s curated assignment; every row is DOUBLE-named (a cell naming one letter is not this case); the claims partition 2 + 2 and are disjoint; the settlement agrees four ways (`26.settled_type` == `16.custom_annotation` == the curation == membership in that pair's `claimed_body_ids`) and the other letter is valid-but-unclaimed — which is the faint edge; **`26`'s claim count re-measured at 204**, because eight edges are not eight claims (§9); both letters re-derived from §0. The two edge classes share the style file's single base colour and differ only in opacity (0.6 / 0.22), and the browser gate measures exactly two painted line styles in a 4 faint / 8 solid split. **`edgeStyles` are keyed by the rendered endpoints, not the CSV row order** — vispath reorders (measured: `42`'s `edge_0` is `103556 -> s-CPDN3A` while row 0 is `CB4091 -> 18681`), so an index-keyed style would land on the wrong edges, invisible while every style is uniform. `45` draws this population's deck pages from `47.read_rows()`, so the two cannot drift. Working figure: DROCAT `5711d0d` dirty. **Its view retired on 2026-10-09 into `49`'s merged figure** (with its backup, into `archive/2026-10-09_superseded/015110/`, each byte re-hashed against `git show HEAD:`), while `5thsLNv_LNd6_double_claim_edgelist.csv` and `read_rows()`/`build_edges()` stay live and are what `49` imports to rebuild these very rows. **`49`'s successor pass then dropped the faint edges** (the user asked for the settlement only), so `49` now reads `47`'s list to SUBTRACT its own `claim:valid only` set: this remains the only figure that draws the union. See §2.31, §2.33 |
| 48 | The **simple, type-level version of the male-CNS validation mapping**, as **TWO figures split by basis** (the user's request of 2026-10-09): no intermediate bodyIds, one edge per `(MCNS type → FAFB type)` pair, the **neuron count as the weight** — ① the validation session, `5thsLNv_LNd6` + `SMP227` (every edge a mapping result), ② the expansion, `CB4091` + `SMP217` (every edge `24`'s window allocation) | `python analysis/48_mcns_type_level_network.py [--stamp NAME] [--only validation,expansion] [--dry-run]` | `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_type_level_edgelist.csv` (4 edges / 6 nodes / **10 neurons** = 9 `claimed` + 1 `pooled`, weights 2/2/3/3) and `MCNS_expansion_CB4091_SMP217_type_level_edgelist.csv` (3 edges / 5 nodes / **26 neurons**, all `route_added`, weights 14/6/6), each beside its `MCNS_…_type_level_network-<stamp>.html` (**offline**, live generation `20261009_001500` on a **clean** DROCAT, `edgeWeightLabels` ON so the count prints and the hover unit reads `neuron(s)`) and its `44` backup; working renders `data/raw/network_scenes/plot-network_mcns-type-level-{validation,expansion}_<stamp>/` (ignored); ONE record for both, `records/<date>_<producer>-mcns-type-level-networks/{run_manifest.json, record.md, provenance.json}`, with a `figures` entry per figure (a date-keyed folder holds one manifest — §7). The single mixed list this replaced is at `archive/2026-10-09_superseded/010240/data/clock_validated_expanded/` with its backup, each byte re-hashed against `git show HEAD:`. Gates, per figure on its own rows: the census is `26`'s own (every row re-derived through `16.settled_type()`, subject row counts 4+6 / 20+6, no bodyId under two subjects), the 2/2 and 3/3 and 14/6/6 are read back from `47.read_rows()`/`41.read_rows()`/`42`'s filed list neuron for neuron, `26`'s claims re-measured at 204, and **one basis per figure** — a row of the other class stops the run, which is the gate the split exists to make possible (the distinction no longer lives only in a hover). Two things a weighted edge makes new in this family, both measured: the renderer's `linear` scale is **min-max normalised over the data's own range** (`updateEdgeWidths`, vispath.py:11088-11097), so it paints rank rather than count and pins the smallest weight to the floor — the figures therefore author `width = 0.35 px × weight` as a per-edge style **bypass** in the baked state's `edgeGeometry` (the field that already carries the mapping graph's hand-set node widths through `44`), keyed by rendered endpoints, and gate the painted ink plus a proportionality ratio (1.50 ink for 1.50 count; 2.333 for 2.333). **The scale is ABSOLUTE, not per-figure:** the single list anchored it at `5 px × w/max(w)`, and splitting made that a false statement, since a max-relative law would paint the validation figure's 3-neuron edge as thick as the expansion figure's 14-neuron one — measured as authored, 2 → 0.7, 3 → 1.05, 6 → 2.1, 14 → 4.9 px across the two pages; and the two crossing edges' midpoint labels sat at **exactly the same point**, so the type column is staggered 40 px and `label_clearance_hits()` refuses any two edge-label midpoints within 20 px on both axes — `46`'s "a size check cannot see a label", one level further along. Quotable: DROCAT `287c630`, `drocat_dirty: false`. See §2.32 |
| 49 | **`41`'s and `47`'s networks merged into one edge list and one view** (the user's request of 2026-10-09), then **reduced to what `26` settles** the same day: `5thsLNv_LNd6` and `SMP227` on ONE row of ten neurons under their two types and over their four FAFB letters, on `41`'s layout rule, **one letter edge per neuron** — and since 2026-10-10 the pair is **name-unified and opens with a header route** (the user: "unify the file naming"; "add a header route like" `46`'s): `MCNS type -> MCNS bodyId -> settled FAFB type`, the route naming THIS figure's spine, so the last role reads `settled` — every outcome here IS `26`'s settled letter, where `46`'s `validated` covers non-clock names and fragments; each figure states its own basis | `python analysis/49_smp227_5thslnv_merged_network.py [--stamp NAME] [--no-retire] [--no-browser-gate] [--dry-run]` | `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_edgelist.csv` (**renamed 2026-10-10** from `5thsLNv_LNd6_SMP227_validated_edgelist.csv`, `48c7cee2a3de`, so the list and view share the stem the way `48`'s pair already files; the predecessor retired to `archive/2026-10-10_superseded/174812/`, re-hashed vs `git show HEAD:`) — **22 edges / 19 nodes** = the header route's 3 role nodes on 2 arrows as the FIRST two rows (each hover carrying the class its hop stands for, 10 + 10, re-measured against the rendered payload), then 2 types + 10 neurons + 4 letters in `47`'s eight-column shape; sha `35f8848bc65d` — beside `MCNS_validated_5thsLNv_LNd6_SMP227_network-<stamp>.html` (**offline**, live generation `20261010_180000`, `d8d2fcc73016`; 19 nodes ≤0.5 px, zoom 1.40, rendered box 61…1259 × 96…726 in 1320×822, **3 fills** — MCNS/FAFB plus the header's line-grey `#64748b` — and **exactly ONE painted edge style over 22 edges**, the header arrows being the figure's own ink) and its fresh `44` backup (16.1 kB, restore 19/19 ≤0.5 px), working render `data/raw/network_scenes/plot-network_5thslnv-lnd6-smp227-merged_<stamp>/` (ignored), `records/<date>_<producer>-5thslnv-smp227-merged-settlement-only/{run_manifest.json, record.md, provenance.json}` — **names and row order both run `5thsLNv_LNd6` first**, matching `48`'s type-level sibling: the first pass named the files SMP227-first while the page draws 5thsLNv first, so two figures of one population pair disagreed about which is which. **The merge is the union minus exactly the non-settlements**: each population's pairs are still set-equal to its OWN filed list, and the subtraction is measured rather than typed — the dropped set must be `47`'s own `claim:valid only` rows read out of its list (4 of them), so no *claim* can be quietly dropped to tidy the picture. Because that scoping is by node set, the two node sets are gated DISJOINT first. Both halves arrive through their source's own gated reader (`41.read_rows()`, `47.read_rows()` + `47.build_edges()`), so the merged list and the two source lists cannot drift, and `47`'s four-way settlement gate is imported rather than restated. **`exclusively` is enforced twice**: the list gives every neuron exactly one letter edge equal to `26`'s `settled_type`, and `edge_styles_for` refuses a RENDERED `neuron -> letter` edge whose letter is not the settled one (the endpoint keying `47` needed for style order, turned into the gate) — with the census re-measured as 2 / 2 / 3 / 3 so the user's expectation is checked against the table, not agreed with. **The layout was measured out of both filed views before being kept**: they already shared one convention (`GAP_X` 90, `BAND_Y` 150, type on top, neurons on one row ordered by their letter, each letter at the mean x of the neurons it claims), so the merge applies the RULE to ten neurons — SMP227's six keep their order and pitch and only shift (x −225…+225 → −45…+405), `s-CPDN3B` stays left of `s-CPDN3D`, and the letter order comes from `user_data/clock_plate_row_order.csv`, never from code. **What the figure therefore does not show**: `union_not_drawn` replaces the first pass's `asymmetry_measured` — the asymmetry is gone (both halves draw settlements only) but EIGHT of the ten neurons are validly named by more letters than they are wired to (9 relations: `124307`/`42274`/`94735` also `s-CPDN3C`, `105297` by `B;C;D`, and each `5thsLNv_LNd6` neuron by the letter it was not claimed for) and `s-CPDN3C` is not even a node here, so the page must not be read as the mapper's whole answer: the union rides in every hover with the words "further valid letter(s) NOT drawn here", and `47`'s own list and view stay filed as the figure that draws it (§9). Gates also: 10 neurons are `26`'s rows for the two types (6 + 4) re-derived through `16.settled_type()` (`mapper_unique` ×2, `curated` ×8), claims re-measured at 204, the 10 are **9 `claimed` + 1 `pooled`**, all four letters re-derived from §0, weights all 1 → width schematic, no node boxes overlap, **no two same-band labels touch** (`measure_label_px(all_widths=True)`, letters at group means are not on a uniform pitch — `46`'s lesson), and the browser measures 19 nodes ≤0.5 px with **exactly ONE painted edge style over 22 edges**. Since the third pass the gate count is twelve: **gate 11 is `46`'s direction census ported** — arrows counted by kind pair on the rendered payload (10 `type -> neuron` + 10 `neuron -> settled letter` + the header's 2), refused if any class is drawn BOTH ways, compared against the filed list's census, and then **endpoint for endpoint**, because a kind census cannot see one header arrow swapped with its own reverse; **gate 12 is the header's own** — the list OPENS with the two arrows in the order written, no role node touches a data row, both ends declare `HEADER`, the role names and ink collide with no data label or hue (a node id IS the painted label), and each arrow must stand for a class the figure actually draws. The header row is placed by `46`'s rule (`HEADER_DY` 130 px imported — same node geometry — centred on the data span, pitch **70.45 px solved from its own measured labels** 40.9/49.8/63.1 px, not from `GAP_X`). Both `41`'s and `47`'s generations retired WITH their backups into `archive/2026-10-09_superseded/015110/` (four bytes re-hashed against `git show HEAD:`), while both source edge LISTS stayed live — measured first: `45`'s deck blocks and `48`'s cross-checks read the lists, never a view. `49`'s own first generation (list + view + backup, `58efde597634` / `27631cc75c40` / `34d69259a7a2`) retired likewise into `archive/2026-10-09_superseded/023225/`, and since the third pass **the run retires its own prior generation** (`archive_prior_generations` on its own base, `46`'s retention rule): the `023500` view + backup moved to `archive/2026-10-10_superseded/175501/` (`8103fb444838` / `754a1f5f48e6`, both = HEAD — the backup's digest had moved from `77029230998a` because `51`'s pass re-exported it timestamps-only). **Grades: the 20261010_180000 header-route generation is a working figure on DROCAT `d02369e` dirty** (the same tree as today's `51`/`52`/`53` passes; none of it on this figure's read path); **the retired `20261009_023500` settlement cut stays quotable on `2fa5f7d` clean** for the data claim it made — the header route changes ink and rows, not the ten settlements. The visual pass learned a capture lesson the record keeps: the browser gate measures in CANVAS coordinates but the Net-Viz page offsets that canvas 323 px down, so a naive headless screenshot cuts the letter band while every gate passes — size the window to the canvas's page rect first. See §2.33 |
| 50 | **The crop review** (the user, 2026-10-09, after inspecting the plate and the validation-expansion decks): where each brain's **midline** actually is — measured from the rendered profiles, not assumed from the frame — what the current crop is really doing, and what five candidate frames would cost. The user's missions: ① find the midline per volume and mark a test image, ② a crop of the top 2/3 of the **template's** height and midline ± 1/3 of its width, symmetric about that line, ③ the skeleton's own box + **2 % of the source image** per margin, ④ (added after ①-③ were drawn) the outline rectangle of **all validated clock neurons except `l-LNv`**, padded as in ③, ⑤ (same day) a frame per **plate block** — `wide` and `dorsal`, the user's own two lists — fitted to each block's **combined silhouette** and made symmetric about the midline. **Nothing is re-rendered and `04`/`05` are untouched** — the test is independent, and the reusable rules live in **`crop_guide.md`** | `python analysis/50_cropping_test.py [--only FAFB,MCNS,BANC] [--ref-type 5th-LNv]` | `data/raw/cropping_test/midline_<VOLUME>_group-5th-LNv.png` (all three volumes) + `midline_<VOLUME>_single-<id>.png` (male-CNS, BANC) + `cropping_test.pptx` (106 slides: 91 one-per-source strips, 3 cost tables, 5 midline slides, 6 mission-⑤ block panels, + a legend) — all **git-ignored per §3**, a test rather than a deliverable — `midline_measurement.json` beside them, and **`crop_guide.md` at the repo root (TRACKED)** as the standalone, reusable record of the rules, `records/<date>_<producer>-cropping-midline-test/{record.md, midline_measurement.json, provenance.json}` — the midline is the axis that best maps the template silhouette onto its own mirror image, fitted on the ink present in ≥90 % of a volume's 21 cells: a single cell's fit wanders 2–4 px and **dilating the neuron skirt out of the mask does not tighten it** (measured at 2, 4 and 6 px), which is why the consensus is the estimator and the per-cell fits are the cross-check. Measured: **FAFB x=1614 = 0.5067 of the template's width, male-CNS 1605 = 0.5024, BANC 1530 = 0.4450**. BANC is the reason to fit at all: its dorsal template's right optic lobe reaches ~63 px further than its left, so the silhouette's bbox centre sits 102 px and the image centre 70 px away from the brain's own line, while the **foramen** — the largest white hole the silhouette encloses, an independent landmark — lands 1 px from the fit. The fraction is the portable quantity and is tested, not asserted: projected onto the cropped single-neuron portraits it agrees with their own fits to 1 px. The premise was measured with the crop's own function: `05.content_bbox` equals the box of >12-level ink to within **0 px on every edge of all 63 cells** (the mesh at alpha 0.02 clears that threshold wherever its triangles overlap), so the crop is the brain outline and **median 73 % of a cell's area carries no neuron ink** (crop ÷ skeleton box 1.3× to 20.2×); no neuron is clipped, so ② and ③ can be argued on what exists. Two limits reported rather than routed around: FAFB has **no** single-neuron source on disk and the male-CNS/BANC portraits are already cropped to the mesh box, and all 63 `individual_profiles/front_<TYPE>.png` are **byte-identical to their type-group file** (`04` keys a profile by its trace label), so "per layer" is not a second kind of image. `05.content_bbox` and `08.caption_font` are imported, never copied, and no DROCAT call is made — the run reads pixels. **Missions ②③④**: the three fixed frames are published per volume as boxes *and* as fractions of the template's own extent, and applied to **91 source images** (all 21 type-group cells per volume + the 6 male-CNS and 22 BANC single-neuron portraits), three schemes each = 273 crops, one strip PNG per source image, in `data/raw/cropping_test/{crops,marked,strips,groups}` with `summary_<VOL>.png` cost tables, `groups/<VOL>__{wide,dorsal}_{silhouette,members}.png` and a 105-image-slide `cropping_test.pptx` (crops are named `<VOL>__<kind>_<layer>__<scheme>.png`, so a scheme is greppable across the 333 crops). Measured cost: **mission ② truncates skeleton ink in 8/21 (FAFB), 6/21 (male-CNS), 6/21 (BANC) cells and the worst is `l-LNv` in every volume (52.5 / 56.8 / 65.0 % of its ink), the next-worst cell loses ≤ 5.6 %**; ③ cuts nothing (asserted); ④ cuts only the layer it excludes (30.5 / 23.7 / 60.3 %). Median area kept of the frame — today 13.2/16.0/17.8 %, ② 6.9/7.3/8.1 %, ③ 5.6/6.2/5.4 %, ④ 11.3/12.4/9.6 %. **The `l-LNv` exclusion is what makes ④ a frame rather than a picture of the brain**: the box narrows 1337→948 / 1271→909 / 1562→1007 px and its area falls from ~18-19 % of the frame to 9.6-12.4 %, because `l-LNv` spans both lateral halves; the next widest layer, published so the next exclusion is measured, is **`APDN3`** (it sets the left edge in all three volumes). Mission ④'s population is named by the renders' own markers (`26`'s 245, `35`'s 198, `03`'s 242 measured against §0's 242 expected) and cross-checked against the table that settles each neuron, which the run refuses to contradict. Three gates caught real defects here and each changed the code: a **box-convention** mismatch (`bbox` returned x0,x1,y0,y1 while the crop code assumed PIL order — AGENTS §7's trap, now a single convention with the cross-check as the proof), a volume-level frame applied in **render pixels to a differently-cropped portrait** (936 px nonsense drift), and a **group cell anchored on its own skirt-inflated mesh box** (1-2 px shift), after which the rule is that a frame travels as a fraction of the template, the projection must be an exact identity on the renders it was measured from (0 px over 63), and a portrait's projected **midline** must match its own mirror fit (0 px on 6/6 male-CNS, 1 px on 22/22 BANC). **Mission ⑤ keeps the user's lists as PREFIXES** (`LNd_`, `DN1p`) resolved against each volume's own layer names by `resolve_group`, which refuses a token that matches nothing, and the two blocks are gated to be **exactly mission ④'s population** (9 + 11 = the 21 renders minus `l-LNv`, disjoint) — a per-block frame is only honest if no letter is cropped by a box never measured for it. Symmetry takes the **wider** lateral extent and mirrors it, so a block frame can only ever ADD: the cost is published as `added_px_on_the_short_side` (1/14, **70**/8, 18/0 px — worst 6 % of that frame) and the gate is that none of the 60 member crops loses a pixel of its own ink, which holds. Three findings: **the wide block's silhouette IS mission ④'s box in all three volumes** (the dorsal layers set no extreme at all, so ⑤-wide differs from ④'s padded frame only by the widening symmetry asked for); **the dorsal frame nests strictly inside the wide one**, so the two blocks are not two halves of one area and their aspects differ (1.79/1.60/2.37 against 2.42/2.25/2.79) — a layout fact for `05`, whose columns share one box per column; and a member's own box centre sits a median 9.5 px — at most 41.5 px, male-CNS `APDN3` — off the line against frames 1027–1153 px wide, which is what makes a mirrored frame fair rather than a fudge (the first reading of that number sorted a SIGNED offset and reported 27 px; a maximum is taken on `abs`). One gate printed a wrong answer before it printed a right one: `bbox()` returns tuples while the report stores lists, so `wide_silhouette_equals_population_box` (that key; it was `..._m4_box` when the gate was fixed) reported `False` over equal boxes — §7's 'suspect the checker that refuses a correct artifact' applies to a printed boolean as much as to a refusal. **Then the schemes were NAMED** (the user, same day: "name and index these crop schemes properly, so I can assign the usage easily"): a scheme is named for **what its box is fitted to**, never for the mission that asked for it — `mesh` (today's crop, the baseline, not selectable), `anatomical`, `skeleton`, `population`, `block-wide`, `block-dorsal` — each carrying `fits`/`scope`/`rule`/`pad`/`cuts`/`selectable`/`usage` in `50.CROP_SCHEMES`, which `main()` publishes verbatim into the JSON as `_scheme_index` and which `crop_guide.md` opens with as a table, so code, measurement and guide are one derivation. **`usage` is PROPOSED until the user assigns it** and nothing in the pipeline reads it: naming a crop is what makes it assignable, and an unassigned usage must not read as a decision. Mission numbers survive only as `asked_as` and in the guide's headings. The rename reached every surface the vocabulary appears on — JSON keys (`crop_schemes.population`, `block_groups`, `skeleton_clamped_px`, `relation_to_population`), all 333 crop filenames, the drawn box labels and cost tables, and the run's own error messages — and backticks came OUT of drawn text, because PIL and PowerPoint paint them literally. Two defects only looking caught: the cost table's 16-char scheme column ran `population(-l-LNv)` straight into its count, and the on-image legend read as `\`mesh\``. **Then `50` was widened for the gallery that consumes it** (fifth pass): `block_groups.<block>.as_fraction_of_template` (the block frames had been published only in render pixels, while §4's whole argument is that the FRACTION travels), `block_of()` (a lookup, because `resolve_group`'s roster expansion cannot answer "which block is this?" — called with one name it trivially succeeds), a `schemes=`/`rgb=` parameter on `mark_boxes` (it looped `SCHEMES`, so a block frame could not be marked without copying the function), and `crop_schemes.ink_measure`, which is where a quoted number was found to be unreproducible: the plan said the arbor holds "1.6×/3.0×" the core from two spot samples, and the first implementation returned **10.95× with a NEGATIVE box growth** because it subtracted `consensus()`'s BAND mask, which calls a neuron's core pixel "template" wherever the mesh also passes — the fix is a second consensus counting ANY ink above `05`'s threshold (`consensus(files, share, mask_of=…)`), and measured across all 28 portraits the ordering is the REVERSE of the two samples: male-CNS median 2.25× (1.49–3.13, box ≤13 px), BANC median 1.57× (1.09–3.47, ≤3 px). Proved additive: the JSON diffed before/after reports **0 changed values, 0 removed keys, 15 added**, then exactly 2 leaves (one string) after the floor-not-ceiling caveat was added. DROCAT `2fa5f7d`, `drocat_dirty: false` through the fourth pass, `true` on the fifth (a sibling session moved the toolkit) and on the sixth, which repaired a malformed `ink_measure.rule` STRING the docs sweep read back out of the JSON — 2 leaves changed, both that string, no number moved, and DROCAT had by then moved to `e642ce3`, so `provenance.json` names the last run's tree while the record's sections name each pass's |
| 51 | **BANC's two no-flow settlements as an edge list and one network** — `SMP540` (`720575941461367507`) → `DN1pD`, ONE neuron that `35` admits as `verified_added` and `33` graded from six TM VEV cells, drawn `type → bodyId → letter`; and `SMP217` → `s-CPDN3A`, SIX neurons that `35` carries as `not_mapped` on a curator's `custom_annotation` with no token and no mapper value, drawn `type → letter` **with no bodyId nodes** (the user's shape of 2026-10-10: "add SMP217 of BANC to the edge list, as SMP217 -> s-CPDN3A, without bodyId nodes … keeping the existed SMP540 layout"). The mirror of `42` and the other half of the curation `46` drew: `46` is the 22 neurons the curator REJECTED, this is the ones the curator ACCEPTED past the mapper. **Neither route has a `mapped FAFB type` node** — `fafb_mapped_type` is empty on all seven rows (`32` measured all 42 FAFB→BANC clock pairs and all 77 dispositions for SMP540; `16` publishes the six as `not_mapped`), so a left-hand hop would name ink the figure does not draw, and the absence is stated in the hover in words (`46`'s gate-12 rule in the other direction). | `python analysis/51_smp540_smp217_verified_network.py [--stamp NAME] [--dest-dir PATH] [--no-browser-gate] [--dry-run]` | `data/clock_validated_expanded/SMP540_SMP217_validated_edgelist.csv` (3 edges / 5 nodes, `42`'s eight columns, sha `df46449d9b5b`) beside `BANC_validated_SMP540_SMP217_network-<stamp>.html` (offline, live generation `20261010_132550`, sha `285d4a91ad94`) and its `44` backup; working render `data/raw/network_scenes/plot-network_smp540-smp217-verified_<stamp>/` (ignored), `records/<date>_<producer>-smp540-smp217-verified-network/{record.md, run_manifest.json, provenance.json}`. **The weight is the neuron count (1, 1, 6) and the ink carries it**, authored as a per-edge style bypass at `48.PX_PER_NEURON` = 0.35 px per neuron — imported, never retyped, because a scale anchored inside one figure is a claim about that figure — painted 0.35 / 0.35 / 2.1 px with the ratio re-measured (6.00 ink for 6.00 count), which REPLACES the previous generation's "every weight is 1, so width is schematic". **SMP217 has no instrument and no grade** and the figure says so in `edge info` and in `manifest.grade.smp217`, because two arrows of one layout otherwise read as two equally evidenced hops; and male-CNS has an `SMP217 → s-CPDN3A` group of six too (`42`, `45`, `52`'s page 11) whose neurons arrived through `24`'s window rule — same name, same letter, same count, different volume and different evidence, which is why the six ids are published rather than the count alone. Gates: the six are EXACTLY the table's `not_mapped` class, checked both ways; `16`'s roster agrees column for column over eight columns; `31`'s tier rule (`Sub Class == 'DN3' AND fafb_mapped_type == ''`) is RE-DERIVED on that roster and must return these six ids; the BANC index agrees on `type` and `Sub Class` for all seven neurons with a missing value read as the empty string (the checker was wrong, not the data — `str(None)` is `'None'`); the letter five ways for SMP540 and four for SMP217, both re-derived from §0; claims re-measured at 182; node names pairwise disjoint as drawn (vispath paints a node's id as its label); no node box overlaps and no same-band label touches (`46.overlap_report`, `49.label_clearance`, imported — a second row makes both possible); and the arrows compared endpoint for endpoint. **THE LAYOUT IS KEPT, AND MEASURED AS KEPT**: SMP540's three positions read back out of the retired predecessor's baked state are equal (`-102.1, 0`, `0, 0`, `102.1, 0`), the new pair sits at `±102.1, y 130` in the SAME two columns with the middle left empty because this route draws no neurons, and the run REFUSES if adding the second subject widens the first row's pitch (measured: it does not — the 18-digit id at 80.1 px still dominates). THE RENAME: the script is `git mv`'d to `51_smp540_smp217_verified_network.py` and the outputs to the two names above, because a name stating one subject while the file holds two is a false claim; `41.archive_prior_generations` keys on the view's own base so it cannot retire a rename, which is why the run refuses while any predecessor is live and the three old files were retired as their own act to `archive/2026-10-10_superseded/132457/`, each byte hashed against `git show HEAD:` first. `44.FAMILIES` is re-pointed and `44` wrote the new backup (5 nodes back within 0.5 px, all 3 authored widths within 0.05 px). Grade: DROCAT `d02369e`, `drocat_dirty: true` — a working figure. See §2.34 |
| 52 | **The crop schemes drawn on the neurons they are assigned to, as pages of the validation deck** — a rendered group aggregate and a per-neuron row for each of 59 named neurons under four framings (`mesh`, `population`, `skeleton`, and the neuron's own `block-wide`/`block-dorsal`) (the user, 2026-10-09: first "visualize the following neurons using the corresponding block-wide or block-dorsal, mesh, skeleton", then "I mean an aggregated visualization per-group … the pptx should be in A4 layout like `type_mapper-validation-expansion.pptx` and you should write these visualizations to this validation pptx file directly"; then 2026-10-10: "the neurons should use the palette of 21 types in `figures/type_mapper-clock_profile_plate.pptx` … Except the DN3 fragments, keep the current red for it" and "use neuron alpha = 0.8 in these renderings"; then, same day, "add the SMP217 of BANC to @figures/type_mapper-validation-expansion.pptx as a new group of BANC") | `python analysis/52_crop_scheme_gallery.py [--stamp NAME] [--out-deck PATH] [--blocks groups,rows] [--skip-render] [--only SUBSTR] [--no-page] [--dry-run]` | **APPENDED to `figures/type_mapper-validation-expansion.pptx`** — the deck is **19 pages**: TWO group pages (11-12: male-CNS's 8 groups, BANC's 8, one ROW per group and four COLUMNS for the framings) and seven per-neuron row pages (13-19, 59 rows), 300 pictures on the pages this run owns, previews `{11..19}.png`, deck `sha256` in the manifest — plus `data/processed/<producer>-crop-scheme-gallery-<stamp>/{crops,aggregates,gallery_rows.csv}` (ignored) and `records/<date>_<producer>-crop-scheme-gallery/{record.md, run_manifest.json, provenance.json}` plus one sidecar per superseded pass (`run_manifest-<stamp>[-<n>]-<tag>.json`), which `be.preserve_prior_manifest()` now writes automatically because a date-keyed folder holds ONE manifest and the fifth pass had quietly replaced the fourth's. The standalone A4-landscape gallery this script first shipped (11 pages, 212 crops, `b1eab65a15c1`) is retired whole to `archive/2026-10-09_superseded/223100/figures/`, 12 files each re-hashed byte-identical to `git show HEAD:`. **THE 59 IDS AND THE 16 GROUPS ARE BOTH DERIVED, NOT TYPED** — `MCNS_validated_245` by `type`/`mapper_status`/`settled_type`, `BANC_validated_198` by `match_annotation == retyped_clock`, the one `verified_added` row and (2026-10-10) `type == SMP217`, `46`'s filed list for the ten `DN3 fragments` — and the gate runs both ways, the SMP217 group specifically gated to be EXACTLY the table's `not_mapped` class. **Its key names its basis — `BANC · SMP217 (curated, no flow) → s-CPDN3A` — because male-CNS carries a row called `SMP217 → s-CPDN3A` whose six neurons arrived through `24`'s window rule**: same name, same letter, same count, different volume and different evidence, and a page that let them read alike would report an allocation where there is only an eye. **The user's group list is finer than any column**: only `5thsLNv_LNd6` cannot be read off a table ({13531,14633} together, then 11901 and 12254 alone — by settled LETTER it would pair 13531+12254), so `DOUBLE_CLAIM_GROUPS` is DECLARED and gated to partition the table's rows AND to be the `_L`/`_R` instances the `instance` column says, which keeps a declaration a rule that a roster change can break loudly. **AN AGGREGATE IS RENDERED, NOT COMPOSITED** (2026-10-10, and the reason is that both things the user asked for are render-time properties): 18 scenes through `VisualizeSkeleton` → `export_individuals_from_html(granularity="legend")` with `04`'s mesh and framing — 2 portrait scenes (36 + 23 layers, one per neuron) and 16 group scenes where every member is a layer **sharing one legend name**, so the exporter collapses them into one profile while each keeps its own colour (`07`'s trick), which is how a mixed-letter group honestly shows two hues and why the max-deviation merge and its `overlap_px` caveat are gone. Colour comes from `user_data/clock_neuron_palette.csv` through `04.load_palette()` (it refuses a type with no entry and one colour serving two types; `05` separately refuses a render whose recorded palette sha differs from that file — **the pixels carry the palette they were drawn with**, which is why recolouring existing PNGs was not an option); `neuron_alpha = 0.8`, while `04` plates at 0.6 and `22` draws at 0.5 (`45` moved to 0.8 the same day on the user's instruction), so **every image is certified against its own scene's `render_params.json`** for alpha, column, dataset and layer count and an absent or mismatched field refuses (`21`'s marker rule applied to an opacity). The ten fragments keep `22.GROUP_HUE["unmatched_fragments"]` = `#d62728` by instruction — and that is also the palette's `LNd_CRY-`, stated because it makes a red panel ambiguous against the plate wherever both appear. **The precondition the merge used to measure is now a gate on the render**: the aggregate's mesh box must EQUAL the box its members' profiles share (male-CNS 1332x790 at (35,30,1299,758), BANC 1899x627 at (38,31,1854,595) — measured identically on the fourth and fifth passes, so the equality, not the absolute box, is the invariant), or a row and the aggregate containing it would be cropped by different frames. **One block per group is enforced** (a group spanning two blocks would need two frames on one panel). Gates carried from the rows: aggregate skeleton box contains every member core box, every member's core AND arbor box inside the group's `population` and `block` crops after clamping, projected midline within the 6 px floor (worst **1 px over the 59 rows**, **3 px over the 16 aggregates** — the fourteen-neuron `CB4091 → s-CPDN3C` scene — and the manifest now publishes both as `midline_drift_px_worst_rows` / `..._aggregates`, because one field named `midline_drift_px_worst` carried the row number beside an aggregate claim). **The append is additive by measurement, not by intent, and a RE-RUN REPLACES rather than stacks**: the new pages are appended and the script's own old ones dropped AFTERWARD (drop-first hands python-pptx a partname a live slide still owns), the ten `22`/`45` pages' ordered embedded-picture digest lists are identical before and after (84 pictures) and their previews byte-identical, no title appears twice, previews beyond the last page are pruned (they are named by POSITION), and the checks key on title because a drop shifts every index — through `05.page_pictures`/`05.first_lines`/`05.drop_pages`, the identity helpers that moved OUT of `45` and the drop rule OUT of `28` on this pass, since two definitions of one contract across scripts appending to one deck is how they drift (both proved byte-identical over the live decks before the delegation). **Layout numbers are measurements**: row height 18 mm because 20 mm stranded a 2-row page (10/7/7/6/10/**2**/11) while 18 mm packs 10/7/7/12/6/11 with the crop still 39.6 mm wide; the page size is read back out of the target deck rather than hardcoded, so a portrait deck cannot be given a landscape layout; and `22.header_fits` refused an 85-character title (and later a 4-line note) against what the band holds at 186 mm, so the TITLE and NOTE were shortened rather than the band grown. **Twelve defects**, five from EXECUTING the compose path a `--dry-run` cannot reach or from looking (1-5), four from the render pass (6-9), three from the fifth pass (10-12): **two deck pages drew the same picture** because the composites were named `<vol>__<n members>__<block>` and the two 3-neuron male-CNS groups are both `MCNS__3__block-dorsal` — the second overwrote the first, so a name two things can share is not an identity; `group_slug()` names by group now and the run gates that no two groups' crops are byte-identical unless their members are. The first replace deleted the NEW row pages and kept the OLD ones, because `drop_pages` resolved titles through a dict and the rebuilt pages repeated the old titles — the helper now takes the FIRST match in document order and reports an ambiguous title rather than resolving it silently. An aggregate measured by a second, narrower instrument than a row (`KeyError: 'aspects'`, then `'core_px'`) until both go through `measure_one` — §7's return-shape trap in a new guise; a scratch `--out-deck` outside the project crashing on `relative_to(PROJECT)`, which `45` already records and this script now handles through one `rel()` helper; and **the probe run overwriting the deliverable's `run_manifest.json`**, because a date-keyed record folder holds one manifest — the manifest was restored from git and a probe now writes its own `…-probe-run` topic. Then the render pass: `GROUP_HUE` is keyed by the TOKEN (`unmatched_fragments`), not a short name; deleting a function by slicing between two `def` anchors also deleted `group_slug`, which lived between them (pyflakes caught it — a removal must be checked for what it SPANS, not only what it names); the hue was set inside the render function, so `--skip-render` died on `KeyError: 'hue'` and `certify()` was handed a scene directory where it expected a column, because a property that belongs to the neuron must be set on the population path, not on the act that drew it; and **the page's own note had gone stale in the page itself** — the first rendered compose still printed "composited into one image", which the previous pass made true and this one made false, so `header_fits` was re-run over every candidate title after the note grew. Then the fifth pass: **the run replaced its own folder's manifest** (same date, same topic) and only `git show HEAD:` brought the fourth's back — the fix is `be.preserve_prior_manifest()`, called by `52` and `45`, publishing `same_folder_previous_run` with digest/bytes/mtime and naming each sidecar uniquely, which a third pass of one stamp would otherwise have destroyed by collision; **`groups_of_more_than_one` read `len(aggs)`**, so the manifest said 16 where the same run's log printed 9 for one fact (an aggregate is drawn for a singleton too) — now one computation read by both, and the recompose that republished the manifest left all 384 picture digests identical, which is what lets a paper fix be stated as a paper fix; and **`find_portrait()` with its `PORTRAIT_DIRS`/`NAMED_FALLBACK` was still in the file**, dead since the render pass made every image its own — pyflakes cannot see an uncalled function, and a lookup that can only find pre-0.5 pixels is a surface describing its own absence. This pass RENDERS: 18 scenes, ~7 minutes, and nothing above these pages is re-drawn. See §2.35 and `crop_guide.md` §10-§12 |
| 53 | **The settled-type label map exported as the toolkit's named deliverable pair and re-validated against its three sources** (the user, 2026-10-10: "write the label mapper csv AND json to `data/clock_validated_expanded/` named `LabelMapper_clock_FAFB-MCNS-BANC.{csv, json}` … cite the source files … and run one more round of the label mapper data validation, based on these three source files") — the mapping behind every clock driver run since 10-08 existed only as the DROCAT-side driver's `clock_settled_type_label_map.json`; this files it IN the repo in BOTH grammars `LabelMapper` loads, from ONE pivot of `data/clock_native/fafb_circadian_clock.csv` (§0, 242, `type`), `MCNS_validated_245.csv` (`settled_type`) and `BANC_validated_198.csv` (`settled_type`) — sources named in `groups_meta.sources` and sha-pinned in the manifest (MCNS `9084fe22cd9b…`, BANC `b54416237de9…`, the digests their own index rows carry) | `python analysis/53_labelmapper_clock_export.py` | `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json` (38,497 B, `drocat_custom_groups/v1`, raw dataset keys, bodyIds as STRINGS, source+target identical) and `.csv` (legacy `std_label` grammar, 21 rows in §0 order, semicolon-joined members, sanitized columns the loader unsanitizes exactly), plus `records/<date>_type_mapper-labelmapper-clock-fafb-mcns-banc/{export_manifest.json, record.md, provenance.json}`. Gates — refuse rather than write: row counts exact, 0 duplicate bodyIds per source AND 685 unique across sources, 0 blank labels, labels within §0's 21 and all present per source. Gates after writing: `verify_json_format`/`verify_csv_format` valid; BOTH files load through the real `LabelMapper` and 685/685 `get_label(dataset, bodyId)` return the source row's label; member sets pivot==JSON==CSV on all 63 cells; reverse maps prove dataset disjointness; the driver generation reproduced exactly (the equivalence that licenses the drivers' existing citation); 3 spot lookups both mappers. ALL GATES GREEN first run and on re-run (deterministic except `groups_meta.updated_at`). Grade: **working record** — DROCAT `d02369e` dirty; content pinned by source digests, repeat on a committed tree before quoting. See §2.36 |
| 54 | **The clock populations' connectivity profiles compared, within and across all three volumes, on the settled-type label map** (the user, 2026-10-10: "drive the UI>similarity>{connectivity, morphology}>comparison inter- and intra-dataset, with the clock neurons' label mapping") — one headless `ConnectivityProfileComparer.run()` (the Comparison panel's multi-dataset mode): `datasets = [male-cns:v1.0, flywire_FAFB_v783, banc_v888]` in the repo's column order, `custom_mapping_file` = `53`'s deliverable pair (rows = the 21 settled labels, each holding that volume's own members), `group_partners_by_mapping = True` (partner keys folded through the same map — FAFB folds **0** entries because its clock partner types ARE the label names, male-CNS 227, BANC 103), `skip_bodyId_level = True` (the label level is the product), panel defaults otherwise | `python analysis/54_connectivity_clock_comparison.py [--stamp settled685] [--skip-run]` | `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261010_225142/` (47 MB: `intra_dataset/<ds>/results/similarity_{metric}_{direction}.csv` 21 × 21 per volume, `cross_dataset/all_types/results/` 21 labels × 3 dataset pairs, `profiles/`, heatmaps, `report.html`; the results core — 63 files — sha-pinned in the manifest, the renders ignored per the folder's §3 rule, `data/profiling_and_comparison/README.md` force-added), `records/<date>_type_mapper-connectivity-clock-comparison-settled685/{record.md, run_manifest.json, provenance.json}`. **Why the custom-group lane and not the tier-0 `label_mapping_file` overlay** (first tried, archived to `archive/2026-10-10_superseded/225400/`): tier-0 pooled the right rows but the inter-dataset ANCHORS are keyed per query item through `_build_anchor_profiles`, whose `_looks_like_pattern` routes any token containing `+` down the regex branch — so `LNd_CRY+` / `LNd_CRY+_ITP+` were pattern-matched, their licensed BANC names (`LNd_b`/`LNd_a`) are not rows, and the cross overview came out **19 × 3**; custom groups anchor by group name with no licensing and all 21 form, and the gate now refuses a cross overview that is not 21 rows. Headline (Jaccard overall): male-CNS ↔ FAFB is the most similar pair for **all 21 labels** (median 0.365) against FAFB↔BANC 0.250 and MCNS↔BANC 0.237; strongest cell `LNd_CRY+` MCNS↔FAFB 0.512, weakest `DN2` MCNS↔BANC 0.100. One BANC member carries no profile — `720575941487532610` (a settled `s-CPDN3C` member) has ZERO connection rows in the whole banc_v888 cache — gated, not assumed: the run refuses if any member without a profile has even one connection row in its dataset's cache. `54.gate_label_map()` is the shared consumer gate (`55` imports it): the map must re-pivot to its three sources exactly before anything runs. Grade: **working record** — DROCAT `5cded7d8` dirty. **Second pass, same evening on the user's "they should include the bodyId-level data": `skip_bodyId_level=False` — per dataset the N × N per-neuron matrices `bodyid_similarity_{metric}_{direction}.csv` (245/242/197², METRIC first in the filename, tree-legend axes gated to be exactly the settled members) and the 21 × 21 `type_avg_bodyid_similarity_*`; the cross overview stays label-level (the backend's multi-dataset inter view is anchor-level by design). All 45 label matrices came out BYTE-IDENTICAL to the first pass, and that folder is archived to `archive/2026-10-11_superseded/001900/` (63 tracked files as `git mv` renames); that folder itself was then superseded the same night — **third pass on the landed DROCAT fixations (`6fbe2d4`/`91febbf`)**: the profiler's `_axis_label` upgrades resolved bodyIds to `{bodyId}_{label}({native})` whenever a user label mapper is loaded, and the custom-group drive loads exactly that mapper, so the SAME call re-run produces label-axed per-neuron matrices (`profiling_…_20261011_135428`; the `…_000409` folder archived). The gate now demands the parenthetical exactly when the settled label differs from the native type — measured MCNS 213/245, BANC 168-in-matrix (the zero-connection member has no axis), **FAFB 0** (its labels ARE the native types and the landed format drops the parenthetical when they agree); three checker bugs refused correct artifacts before printing a right answer (int-vs-string id lookup; a global formatted floor; the expectation counting the no-axis member). See §2.37 |
| 55 | **The same population's morphology compared, within and across all three volumes** (the user, same request as `54`) — intra: one `MorphologyProfileComparer.run()` per volume with the label map as `custom_mapping_file` (21 label rows, forces aggregation `custom`), method `vector_v2` only (the Find-Similar space, the only scorer defined cross-dataset; NBLAST not run), `max_members_per_type 50` / `max_total_neurons 300` (largest label 39, largest population 245), BANC carrying its documented provisional-scores warning (gated present in `user_warning_notes.txt`); cross: ONE `CrossDatasetMorphComparer.run()` over all three volumes — the panel's own 3-dataset dispatch — with the **685 bodyIds as the query** (bodyId tokens resolve dataset-locally, so type-name resolution against NATIVE names — BANC's `DN1pC` is `SMP530` — is bypassed and each volume contributes exactly its settled population), `null_k 200` per ordered pair, `visualize = False` (matrices are the deliverable) | `python analysis/55_morphology_clock_comparison.py [--stamp settled685] [--phase intra,cross,both]` | THREE intra run folders `data/profiling_and_comparison/morphology_comparison_{MCNS,FAFB,BANC}_…` (`group_level/group_similarity_vector_v2.csv` 21 × 21, `bodyid_level/`, `members.csv`) and `morph_cross_MCNS_FAFB_BANCv888_…_20261010_225318/` (157 MB: `overview.csv`, `members_summary.csv`, per ordered pair `<SRC>_to_<TGT>/results/{morph_type_matrix.csv, morph_bodyid_matrix.csv, morph_bodyid_scores.csv, null_baseline.json}` — **all six** pairs, `report.html`), plus the script's own **`derived_label_level/<pair>_label_mean_vector_v2.csv`** — each pair's bodyId scores averaged over the label map's member pairs (21 × 21, 441/441 cells covered on every pair), marked derived, never citable as the backend's output, `records/<date>_type_mapper-morphology-clock-comparison-settled685/{record.md, run_manifest.json, provenance.json}`. Headline: intra label cohesion median MCNS 0.633 / BANC 0.679 / FAFB 0.522 (weakest labels `DN1pB` / `s-CPDN3D` / `5th-LNv` 0.151 — v783's two `5th-LNv` are not shape-neighbours); cross matched-label `l-CPDN3` is the most shape-conserved label in all six pairs (0.479–0.739), BANC→MCNS sits AT its null p95 (0.291 vs 0.350) while the pairs INTO FAFB clear theirs widest, and A→B ≠ B→A is now measured rather than disclosed. Gates: the intra `members.csv` refuses any non-`compared` member (a NaN cell would understate the matrix); `members_summary.csv` re-measures 245/242/198. The bodyId level was already intrinsic here (the bodyId × bodyId matrix is what both backends aggregate from), so the user's "include the bodyId-level data" round RE-CERTIFIED rather than re-ran: `55` gained `--verify-only` plus per-neuron gates — every intra `bodyid_similarity_*.csv` square over exactly that volume's settled members (245/242/198, axis labels parsed back to bodyIds; an unknown id refuses) and every cross `morph_bodyid_matrix.csv` exactly |source| × |target| — all green over the live folders with no number moving. **Third pass on the landed fixations** (`91febbf`): both backends take `label_mapping_file` — the intra runs pass it beside `custom_mapping_file` (axes formatted; `members.csv` gains a `label` column gated equal to the preset per bodyId) and the cross run passes it alone (label-axed bodyId axes; **`morph_labeltype_matrix.csv` per pair — the backend's own 21-label folding, gated equal to `55`'s derived label means**; `overview.csv` gains a `label` column). Re-run 2026-10-11 13:55 into new folders; the 10-10 generation and the one refused 13:29 pass archived. Grade: **working record** — DROCAT dirty in the Paths lane only (this read path is the committed fixations); BANC vector quality is also provisional toolkit-side. See §2.38 |
| 56 | **Top+front pair pages for the banc03 plate copy** (the user, 2026-10-11, reviewing the copies: "write pages of the top views + front views, inserted after the current pages 2 and 3, with the duplicated front views in pages 2 and 3") — one page inserted after each of pages 2 (21's roster plate) and 3 (28's validated plate) of `figures/type_mapper-clock_profile_plate_banc03.pptx`, each cell = the page's own FRONT cell (re-embedded byte-for-byte) | the TOP view of the SAME scene | the main deck and the expansion copy untouched | `python analysis/56_top_front_plate_pages.py` | deck 9 → **11 pages** (order 1, 2, NEW, 3, NEW, 4..9 via the `sldIdLst`), previews `{1..11}.png` re-emitted through `28.preview_slide`, tops raw under `data/raw/skeleton_profiles/type_mapper-topfront-banc03/` and cropped under `data/processed/type_mapper-plate_cells_topfront-banc03/` (both ignored), `records/<date>_type_mapper-topfront-plate-pages-banc03/{record.md, run_manifest.json, provenance.json}`. **The tops are NOT new renders**: `export_individuals_from_html` re-renders any view from a scene page's own payload with the dataset's cameras, so each column's tops come from the VERY scene folder that produced the page's front cells (`full5/FAFB`, `banc213-banc03/{MCNS,BANC}`, `validated2-banc03/{MCNS,BANC}` — 5 export passes × 21 types) and are cropped by `05.crop_column` at `04.content_threshold` — the fronts' own rule. Gates: 63 cells per page map 1:1 onto 21 rows × 3 columns; every row's printed "n MCNS / n FAFB / n BANC" equals the table behind that page's column (roster / claims / validated) — so the tops carry exactly the cells' populations; front embeds byte-identical to the source cells; top embeds byte-identical to the crop files; no picture overlaps; the originals' digest multiset unchanged and each at its mapped new index. Pair height solved at **8.03 mm** (63 % of the source cell height — the cost of front|top sharing one row across three volumes at A4 width). Two lessons kept: a multiset gate must normalise tuple ORDER on both sides (the sha-sorted new tuples vs shape-order slide tuples refused a correct deck), and the first pass crashed on a dropped constant AFTER the exports — idempotent export caches made the re-run free, which is why every expensive step in this script skips when its outputs exist |
12.81 mm rows, 0.25 mm pitch** — about 1 px between consecutive male-CNS images,
which is the floor the article asked for. FAFB (10.94 mm) and BANC (6.97 mm) centre
inside the same row, so each column keeps its own aspect and nothing is stretched;
the block (label + 3 columns = 104 mm) is centred on the page. `--gap-mm` and
`--top-band-mm` override the defaults, and the build fails loudly if the rows
cannot fit rather than spilling onto a second slide.

**Producer prefix.** `drocat_backend.PRODUCER = "type_mapper"` namespaces
everything derived from the mapper's groups, because the TM VEV version of these
plots will carry validated groups instead: renders live under
`data/raw/skeleton_profiles/<producer>-<stamp>/`, the group manifest is
`data/processed/<producer>-clock_profile_groups.json`, the plate is
`figures/<producer>-clock_profile_plate.pptx` + `_<n>.png`, and the record folder
is `records/<date>_<producer>-clock-profile-plate-<stamp>/`. A TM VEV plate is a
new producer value, not a rename of these files. What is *not* prefixed:
`user_data/clock_plate_row_order.csv` and the §0 population, which both producers
share, and the evidence runs, which are their own producers.

**What `06` copies and why:** a TM VEV run's *results core* is ~1-3 MB (the CSVs,
`report.html`, `set_coverage.json`, `parameters.json`, `morphology_calibration.json`,
`pipeline_progress.jsonl`) and its `visualization/` is **0.4-1.2 GB** — one folder per
parent type, 21 of them — so `06` skips it and **`analysis/11` must be run right after**,
which relocates the scenes into the run folder (git-ignored, §3) and leaves a symlink at the
queue path; the run folder gets a
`_scenes_not_here.txt` naming the queue path they came from (serve a run folder over
`http://`, since macOS TCC can deny the `file://` links DROCAT's own report uses). A cell is **(target, mode)**: `06` ingests the
newest run per cell, archives the run it replaces under
`archive/<date>_pre-<stamp>/<HHMMSS>/data_raw/…` — the move-time nests because two cells
archived on one day would otherwise collide on the same path, and `.gitignore` has to
match that depth (`archive/**/data_raw/`; the single-level `archive/*/data_raw/` left 48
MB of archived runs sitting as untracked candidates — and since 2026-10-03 the sibling rule
`archive/**/data/`, because `archive_superseded()` mirrors the *original* path, so a superseded
copy of anything under `data/` arrives as `archive/<date>_superseded/<HHMMSS>/data/…`), and
**refuses to downgrade** a cell
whose live run is newer than anything in the queue (an old queue cannot overwrite a new
result).
Re-running it on the same queue is a no-op that re-hashes every copied file. The local
folder name carries the mode before the timestamp (`…_BANC_family_20260928_053740` from
DROCAT's `…_BANC_20260928_053740`) — that is why the refuse-to-downgrade guard compares
the **`YYYYMMDD_HHMMSS` stamp**, not whole names: `restrictive` sorts after `2026…`
lexically, so a string compare between a labelled live folder and an unlabelled queue
name would report every live run as newer and ingest nothing. It records
each run's own `input_fingerprint.git_rev`/`git_dirty` because **a queue runs against
DROCAT's live worktree, so its cells are not necessarily one tree** — read provenance
per run, never "HEAD certified" for a matrix. Launching after the commits land is what
makes them one tree (the 09-28 matrix: eight cells, all `8bd99e6`); see §8.

**How 07 gets a whole population into one profile at the plate's scale:** give all 21
type layers ONE `custom_layer_name` and call `export_individuals_from_html(
granularity='legend')` — at that granularity the profile key is the trace label, so the
layers collapse into a single profile while each neuron keeps its own colour, and the
exporter/viewport/camera/mesh are exactly 04's, so the plate's crop box reproduces its
framing (measured: drawn extent within 0–2 px of a plate cell). Two alternatives fail:
`export_views=['front']` is pinned to a 1200×900 viewport and came out a **non-uniform**
rescale of the plate (x 0.534 against y 0.412), and `export_png_webdriver()` waits for an
element of class `plotly` while DROCAT's pages carry `plotly-graph-div`, so it times out
on every page the toolkit writes. `07` also proves the append was additive: page 1's 63
pictures still hash-match their cells.

**Who owns which deck page:** `05` rebuilds `figures/<producer>-clock_profile_plate.pptx`
from scratch and leaves it with **one** page; `07` appends the population page; `08`
replaces **its own** page in place (dropping the last slide and re-adding it), so a change
to its panel set never forces a 05→07 rebuild. So the order after any 05 run is
`05 → 07 → 08 → 13 → 21 → 28 → 38`, and `08`, `13`, `21`, `28` or `38` alone is safe to re-run (38's count boxes live on 05/21/28's pages, so an owner rebuild wipes them and 38 must follow; 38's lr_count names make a double-write refuse). Each append is
verified additive: page 1 still holds 63 pictures that hash-match their plate cells, and
`21` re-checks the other pages' embedded digests against the deck it opened. `21` owns **two**
pages and `28` owns **two** more, each found by exact title through `08.own_slide`, so a re-run
replaces them rather than appending extras; their titles must not *begin* with page 1's or page 2's
first line, because `07`'s append guard is `startswith` and would otherwise refuse to run. `30` owns
the two annotation-tier pages at the end of the deck (positions 7 and 8), and `28`'s
`DECK_ORDER` lists them as `p30.TITLES[...]` — imported, not retyped, because `30` finds its own
pages by exact title; `30` re-reads that map through `28`'s module on every run and prints either
`both titles listed` or the gap, so the two scripts cannot drift apart by prose. When `30`'s page
**basis** changes (it was built on `29`'s breakdown tables, and now on `31`'s tiers) the old pages are
*dropped by their exact titles* through `28.drop_pages` — imported, because the page-drop rule lives
in one file — and only **after** the new ones are appended, so `add_slide` is never handed a partname
a dropped page still owns. A deck page is then identified for the before/after picture check **by
title, not by index**: a drop-and-append shifts indices exactly as a reorder shifted part names, and
duplicate titles refuse the run.

**`28` also owns the deck's page set and its front matter, which makes it a three-part operation.**
It drops, by title, the two single-basis overlay pages that page 4 now carries (`07`'s and `21`'s —
their panel files stay, because page 4 embeds them); it rewrites pages 1-4's head box into one title
line plus one note line; and it moves `<p:sldId>` entries (never delete-and-re-append) into `1 / 2 / 3 /
4 =` the three plates then the nine-snapshot grid, `5-6 =` the older pages, and then **re-emits every
page preview**, because `figures/<stem>/<n>.png` is named by position and a reorder or a drop leaves
each caption pointing at some other page's image. Its own pages are addressed
by title, so the reorder is idempotent; it refuses if a title it orders by is absent or if a page would
be left out. The invariant that proves a reorder is content-neutral is a **multiset of per-page picture
digest lists**, not a partname map — saving renumbers slide parts, so partnames are not stable across a
reorder (measured: `slide5.xml` became `slide2.xml`).

**Row order is curated data, not a code constant:** `user_data/clock_plate_row_order.csv`
lists the 21 types in plate order (anatomical grouping — lateral LNv first, the DN1p
series together, the CPDN3 blocks last). `05` refuses it if it names a type outside
the §0 population or omits a plated type, so a typo cannot silently drop a row.
Colours are unaffected:

they are keyed to the type, not the row position, so a reordered plate keeps the
same colour per type as every other artifact. Re-ordering needs only `05` — the
63 renders in `data/raw/skeleton_profiles/<producer>-<stamp>/` are untouched. The
one failure a reorder can cause is a label over another type's cells, and geometry
cannot detect it: SHA-1 each embedded picture against
`data/processed/<producer>-plate_cells_<stamp>/px_<COL>_<TYPE>.png` (the deck embeds
the *resampled crop*, not the render) and confirm every band holds the three cells of
its own labelled type in `05.COLUMNS` order.

**Plate spec the article settled on (04/05 defaults):** tube mode; viewport
1600×900 at scale 2; `brain_mesh` = `native` — the tab's own default, `ui/config.py:539` —
with `vnc_mesh=False` and `mesh_roi=[]`; `neuron_alpha` from
`04.NEURON_ALPHA` (**0.6** as of 2026-10-02; the overlay pages keep their own 0.2,
because ~200 arbors share one frame there);
**column order male-CNS – FAFB – BANC** (the reference volume sits between the two
it is mapped onto, `05.COLUMNS`); and a per-dataset brain outline hue so the
columns are identifiable by their template — male-CNS `#1F77B4`, FAFB `#FF7F0E`,
BANC `#2CA02C`, all at `04.MESH_ALPHA` (**0.02** — 4 levels off white, which is what keeps the
template out of `05.content_bbox`'s 12-level crop threshold; a heavier outline would make every
cell crop to the whole brain instead of the arbor), which `07`/`08`/`13` import
instead of restating so the four pages cannot drift apart.
`brain_mesh_color` takes the alpha
*embedded* (`rgba(...)` or an `(r,g,b,a)` tuple): there is no `brain_mesh_alpha`
field, and 04 converts the hex for you. One shared **minimal** content box per
column (never padded to a square), then aspect-fitted into a slot whose height is
derived from the columns' own aspects.

**Column scaling (`05.plan_layout`), aspect preserved throughout — no stretching:**
male-CNS is scaled down until its **height equals FAFB's** (its 1.718 aspect makes it
the tallest at equal width, so it shrinks to ~86% of FAFB's width), BANC is drawn
**20% larger** than its own equal-width fit, and the base width F (FAFB's width) is
then solved so the rows exactly fill the page height at `--gap-mm` pitch. At the
current crop aspects that gives F = 25.73 mm: male-CNS 12.81 × 22.01, FAFB
12.81 × 25.73, BANC 9.79 × 30.88 mm, row 12.81 mm, 21 rows filling 274.0 mm of
usable height with a 0.25 mm pitch. Measured back out of the saved deck, not just
predicted. Multi-page mode instead takes F from the width budget and derives the
rows per slide.

Useful switches on 04: `--types A,B` (subset; colours stay stable because the
palette is sliced from the global type order), `--columns MCNS,FAFB,BANC` (which datasets to render; the plate's column order is 05's),
`--viewport 1600x900`, `--views front`, `--auto-crop`, `--neuron-alpha 0.5`,
`--brain-mesh none|native`, `--skeleton-mode line|tube`.

**Run order:** 04 and 05 read `data/processed/<producer>-clock_profile_groups.json`, which
§3 keeps untracked because 03 regenerates it — so a fresh clone runs 01 → 02 → 03
before 04/05. The plate's cropped intermediates land in
`data/processed/<producer>-plate_cells_<stamp>/` and the deck in `figures/` — a record folder
holds only `record.md`, its manifest and `provenance.json`.

**Four things here fail silently, so they are gated rather than remembered:**

- *Viewport.* A 900×900 render **cuts** wide arbors at both side edges; a crop
  cannot recover it. 04's default viewport is 1600×900 and 05 refuses to plate a
  cell whose content touches its frame.
- *Crop order.* `_compute_unified_crop_bounds` returns
  `(row_min, row_max, col_min, col_max)`, not PIL's `(left, top, right, bottom)`.
  The wrong unpacking still yields a structurally valid deck, with every cell a
  sliver — check the reported `square=` numbers, not the slide count.
- *Intermediates.* Cells are named `<TYPE>.png` in every column, so 05 namespaces
  them by column and aborts if one type's three cells hash equal.
- *Line mode.* It bakes an advisory banner into every exported profile and
  DROCAT labels it non-export-quality; plates are rendered in tube mode (63
  profiles ≈ 8 min).
- *Square padding.* Padding each cell to a square to force "same size" wastes
  more than half the row on vertical white space, because a brain outline is
  ~1.7–3.2:1. Cells share one minimal crop box per column and are then
  aspect-fitted; "same size" means same box within a column, not square.
- *Millimetre truncation.* `fit()` returned `int()` of a millimetre value, which
  silently cut every cell by up to 1 mm (male-CNS 12.00 instead of 12.81) and
  widened the row pitch. Lengths stay floats until python-pptx converts them.
- *Archive clobbering.* `archive_superseded()` wrote to a date-only path, so a
  second re-run overwrote the first superseded deck. The path now carries a time
  component, and two successive supersedes coexist (verified).
- *Ingested report scene links.* `report.html` links its scenes **relatively**
  (`href='visualization/plot-3d_…/branches_….html'`), so copying it without `visualization/`
  yields a structurally valid report whose every scene link is dead — measured 21 links,
  0 resolving, in all eight 09-28 cells, and no tool complained. `analysis/11` is the fix and
  it **asserts** every href resolves both in the repo copy and through the symlink it leaves
  behind; run `06 → 11` as one operation.
- *A direction derived from the target alone.* Both `06` and `11` keyed the TM VEV direction off
  `target_dataset`, so a `male-cns → FAFB` run had nowhere to dock: `06` refused loudly, but `11`'s
  `FAFB-to-*` glob simply **did not see it** and reported "nothing to relocate — 8 runs, 0 dead
  links" over 40 dead links. Fixed 2026-09-29 (`direction_of` + `*/TM VEV/`). The general rule: a
  repo that has directions must enumerate them by glob, never by a list of targets, and a
  "nothing to do" line is only evidence if the discovery set was printed.
- *Two scripts joined by prose.* `11` located the queue path by matching the literal sentence
  `Open them from …/visualization` inside `_scenes_not_here.txt`, but commit `7535c2c` — which
  introduced `11` — also reworded `06`'s note to `they are at …`, so the two never agreed inside
  that commit. It stayed invisible because the 09-28 notes predate the reword; any run ingested
  after it fails as `no scene dir at None`. The note is now read by its **path**, not its phrasing.
  Any cross-file contract should be matched on structure (a path, a key), because prose gets edited
  without consulting the reader.
- *Preview canvas.* One shared preview canvas makes the slides overprint each
  other and the labels look garbled — that is a preview defect, not a deck one.
  05 writes `figures/<producer>-clock_profile_plate_<slide>.png`, one canvas per slide, and
  the deck is inspected through it because the geometry gates cannot see a layout
  that merely numbers correctly. The preview draws the title line only, not the
  provenance note beneath it — the deck carries both, so do not read the preview
  as the whole header. `08` is the exception: its canvas draws the panel captions
  too, because an unlabelled five-panel comparison cannot be reviewed at all.
- *Preview typography.* PIL's built-in bitmap font has no glyphs for `— ∩ −` and
  substitutes silently: `"A ∩ B — both"` rendered as `"A B∩B both"`. Preview captions go
  through `08.ASCII_LABEL`; python-pptx text boxes are unaffected, so only the canvas
  needs the ASCII form.
- *Reading a deck page back by geometry.* `21` first found the plate's row gutters by box
  size (8 mm tall, >20 mm wide). Page 1's **header** box is 8.00 × 116.62 mm, so the gutter
  measured 116.62 mm, `05`'s `plan_layout` inherited it, F solved to 21.40 mm against page
  1's 25.73, and the scale gate failed as a layout crisis that was really a mis-read shape.
  Identify a shape by what it *says* (first paragraph ∈ the 21 type names), never by its
  dimensions, and refuse when a row has no such label.
- *"a new render must change every pixel" is not a gate.* `21`'s post-save check failed any
  BANC cell that equalled page 1's and so fired on 16 legitimate ones: the 213 crop box came
  out byte-identical to `full5`'s (`[615, 1181, 713, 2551]`) and the camera is
  content-independent, so an unchanged layer re-draws to the byte. The gate now asserts the
  exact split — identical **iff** that row's membership is unchanged — which is both stricter
  and the measurement that proved the framing had not moved.
- *A reused stage reporting 0.0 s.* When `--skip-render` reuses a render, the manifest must
  not record the stage as free. The seconds now live in the render directory's own
  `render_params.json` (`column_seconds`, `overlay_seconds`, `rendered_at_drocat`) and are
  read back on reuse, so a re-compose cites what drew the pixels instead of hiding it.
  Two volumes sharing one stamp directory then overwrite each other's single key — measured: a
  107.4 s male-CNS column read back as the BANC column's 256.2 s — so the keys are per stage
  (`column_seconds_<COL>`, `overlay_seconds_<COL>`) and a missing key reads as `null`, never as a
  plausible wrong number.
- *A comparison that can never be true.* `28`'s file digest truncated to 16 hex chars and its page
  check to 12, so a page that embedded its 63 cells exactly "did not embed the cells it was built
  from". A check that always fails is worse than none, because the next author fixes the page instead
  of the predicate; compare through one helper (`blob_digest()`), not two truncations.
- *An invariant keyed on slide part names across a reorder.* Saving renumbers parts
  (`slide5.xml` → `slide2.xml`), so the map changes while nothing about the pages does, and the run
  told me to restore a correct deck from git. Prove a reorder with a multiset of per-page picture
  digest lists.
- *A python-pptx text box does not clip.* Page 1's header box is 8 mm tall and holds a 14 pt title
  plus a multi-sentence note; the note wrapped (its box was only `block_w` = 116.6 mm wide), the
  overflow drew straight on through the first two rows of profiles, and it collided with the row
  gutters and the column headers. Every numeric gate passed and every preview canvas looked clean,
  because `05`'s canvas draws the title line only. Found by rendering the deck through LibreOffice —
  `soffice --headless --convert-to pdf` then `pdftoppm` — which is now the check for any page whose
  header changes. `28`'s front-matter pass keeps the answer: full-width box, one title line, one note
  line, column headers at the band's bottom.
- *Moving the file it is about to edit.* `30` first called `be.archive_superseded(deck)` — which
  `path.replace()`s the deliverable into `archive/` — and then opened the path it had just moved:
  `PackageNotFoundError`, and the deck another session was editing existed only in `archive/`. That
  helper is for a file written from scratch; a script that **appends to a shared deck** must copy the
  pre-edit bytes aside (`30.copy_to_archive()`) and leave the live file in place. The recovery was a
  byte-for-byte `mv` back, verified by slide count and per-page picture digests.
- *A glyph probe that fails only at large sizes.* `08.caption_font()` decides whether a TTF can draw
  `∪`/`∩` by rasterising them into a **fixed 48 × 24 canvas**, so any requested size above ~18 px
  overflowed it, the two bitmaps compared equal, and the function silently returned `load_default()`'s
  10 px font — a panel that asked for an 82 px numeral got 10 px and read as blank. The probe canvas
  now scales with the size; measured census 9 → 120 px all resolve to DejaVuSans with
  `unicode_ok=True`. Ask the capability of the font at the size you will use, never at a default.
- *Preview captions wider than their column.* One long `"label  counts"` line ran out of the
  22 mm male-CNS box over the FAFB caption; the deck's own text boxes wrap, so only the
  canvas showed it. Draw canvas captions centred and measured (`textlength` against the
  column width), and look at the canvas.
- *A render marker that vouches for the wrong volume.* One stamp directory can hold two volumes, and
  `render_params.json` kept a single `column`/`basis`/`neurons` set — the last writer won. Measured:
  `validated1`'s marker said `BANC`/196 after male-CNS's 245-neuron column had drawn there, so any
  "the marker says it is this basis" check would have been reading another volume's certificate. The
  keys are per column now (`marker_<COL>_neurons`, `_layers`, `_basis`) and `21`'s `marker_owns()`
  refuses a reuse it cannot witness — absent or ambiguous redraws, it does not assume. The same fix
  applied to the run record: `rendered_this_run` was `secs is not None`, which reported every reused
  stage as freshly drawn (measured: a reused 87.9 s male-CNS column recorded as this run's work).
- *"A cell is identical to page 1's iff that row's membership is unchanged" needs the framing gated
  first.* It held exactly for BANC (16 identical, 5 redrawn, crop box byte-equal). On male-CNS's 204 →
  219 re-draw the crop box and camera are still equal and 16 cells are still byte-identical, but
  `s-CPDN3A` and `s-CPDN3E` — rows that gained no neuron — moved by **171 and 317 pixels** out of
  ~400k ink: DROCAT re-simplifies a tube mesh for a scene holding more neurons. The rows that really
  grew moved by 2,164 / 8,547 / 10,730. So `21` now gates the crop box for equality (that is the
  comparability claim), refuses any changed row drawn byte-identical (the neurons never entered the
  scene), and allows an unchanged row ≤ 1,000 differing pixels, naming each one in the manifest.
- *An "I changed only my own pages" check keyed on position.* `21` compared page digests by index and
  excluded nothing, so once `28` had moved its plate page to position 2 the gate reported the run's OWN
  page as damage. Ownership is a set of pages, not a suffix of them; the count gate now reads
  `before + appended`, taken from `own_slide`'s `replaced_existing_page`. **The same defect reached
  `45`'s preview check on 2026-10-10, from the other side**: it asserted that every preview on disk
  before the append is byte-identical after, which held for six years of appends only because each one
  wrote at positions BEYOND the old last page. Rebuilding the deck in owner order (drop the run's own
  pages, re-append at the same positions) put new pixels into `10.png` — this run's own page — and the
  additive check refused the rebuild. The invariant is "a preview this run did not write is
  unchanged", so the check now skips `range(n_before + 1, page)` and publishes `previews_redrawn`
  beside `previews_foreign_unchanged`; `52` already skipped its own positions, which is the tell that
  a check written for one append shape silently means something else for another.

- *An id cell split on the wrong delimiter.* `15` writes its `*_body_ids` cells `;`-joined while
  `01`'s raw export writes Python **set literals**. Splitting `15`'s `APDN3→LMTe01` cell on `,`
  returned **1** valid target where there are 4, so the first probe of the 5 declined `APDN3`
  neurons read as a near-empty edge case and nothing raised. `31`'s `ids_of()` accepts both forms,
  and the witness publishes the id **lists**, so a mis-parse moves a listed set rather than only a
  number — the shape that a count alone cannot show.
- *A layout decision held only in prose.* `22`'s annot5 portrait grid is a stated `3 x 6` (the
  2026-10-03 record says so), but the flag that sets it defaults to `auto`, so the 2026-10-05
  `--skip-render` rebuild of the same 17 neurons re-solved it from the pixels and drew **three**
  pages. Every picture and gate passed; only the page count disagreed with the figure it replaced.
  The grid is now read back out of the live deck's own note line (`stated_grid()`), which carries
  `| grid 3 x 6`, and a rebuild inherits it — measured: the next `--grid auto` run reported
  `deck unchanged` and archived nothing. The same defect one level up, in a SIZE claim: `22`'s
  breakdown page was asked to match the portrait page's cell size, and the easy way — pass `58.67,
  19.37` as arguments — states a fact about another page's layout instead of taking it. The box is
  now threaded (`build_portrait_deck` returns what it fitted into; `portrait_cell_box()` measures it
  out of the live deck when a run builds no portrait page) and `check_cell_equality()` reads both
  pages' placed boxes back out of the SAVED file and refuses past 0.02 mm, so the claim is re-measured
  every build. Note the two details that made the check honest: it compares the LARGEST placed box, not
  the modal one, because a cell is aspect-fitted and a stub draws smaller on either page; and the page
  that cannot fit its rows at the inherited size refuses with "fewer rows per column, not a smaller
  cell", so the shared size is the thing that never gives. The third form of the same defect is a
  row height **derived from the band**: `22`'s panel page passed `05.build_deck`
  `row_h = usable_h / len(rows)`, which is correct at 12 rows and at 3 gives each row 85 mm for a
  49.5 mm picture — every numeric gate passed, the preview canvas drew it, and only the render
  showed an empty figure with three pictures in it. A page's row height is its panel's fitted
  height plus the clear its caption needs (`COMPACT_GAP_MM`), and the page ends where its last
  panel does; filling the band is not a property to preserve.
- *A layout that lives in the browser instead of the file.* vispath mints the
  viewer's `LAYOUT_STORAGE_KEY` from the render timestamp, so regenerating an
  interactive HTML changes one line and silently strands whatever arrangement was
  saved under the old key — measured on
  `data/TMVEV_pipeline_viz_series/03`: 24,430 lines, exactly 1 difference, and the
  figure still looked perfect. A viewer-exported v2 state is therefore both a
  committed sibling and a render input, baked in through the shared `apply_on_load`
  helper (imported from §2.20's library, never copied) and gated on the state's
  ids equalling the node set plus its POSITIONAL `edgeStyles` (`edge_0..N`)
  numbering the edges; that a reader's own saved state still overrides the baked
  default at 250 ms is a measured property of the pipeline, not an assumption.
- *Archive-then-fail leaves the deliverable moved away.* `38` called `be.archive_superseded(deck)`
  and only THEN ran its first post-save gate, which crashed on a wrong attribute — leaving
  `figures/` with no deck and the pre-38 bytes in `archive/`. The 30-lesson (do not move the file
  you are about to edit) extends to ordering: anything that can raise belongs BEFORE the move, or
  the move belongs after every gate. Recovery was a plain `mv` back from the archive plus a fixed
  gate, then a green re-run (which superseded the restored copy again, as designed).

- *A return shape that only the reuse path exercises.* `21`'s `render_overlay` grew a third
  return field (`drew`) on its reuse path, and both callers unpack three — but the FRESH-render
  path still returned two, and nothing failed until a basis change forced a fresh overlay render
   (every run since `validated1` had reused it). The crash came one stage after the pixels were
  drawn, so the plate cells survived in the stamp folder and a `--skip-render` recompose could
  have recovered them — but the overlays had never rendered at all, so the fix (`return wrote[0],
  secs, True`) had to be followed by a full pass. Pyflakes ran clean over both files: a wrong
  arity is not a lint finding. Any return-shape change must walk EVERY return statement of the
  function, not just the path being edited.

- *A gate that never ran is not a gate — and `py_compile` cannot see it.* `22`'s annot10 round added a
  `header_fits` check to `build_bytype_deck` referencing `top_band_mm` (a parameter of `05.build_deck`,
  not a name in that function) and then `Pt`, which that function does not import. Both compiled clean;
  the first real build crashed on page 1. `python -m pyflakes <script>` then found a third —
  `ImageDraw` undefined in the column builder — before that page was ever drawn. A guard written into a
  branch the current figure does not exercise is unexecuted code: run the pyflakes pass over a script
  after editing it, and build the page the gate is meant to protect. The same round is also the proof the
  gate works: lengthening a caption pushed page 2's note to a 4th line and the run refused (24.7 mm
  against the 22.0 mm band), so the caption was shortened rather than the gate loosened.
- *One grade word on a two-grade figure.* A `--skip-render` recomposition is graded on the tree that
  COMPOSES, while its pixels belong to an earlier render — `22` annot10's deck carries annot9's clean
  `2154785e` render recomposed first on a dirty `2154785e` and then, after a sibling commit, on a clean
  `351d91c`. One word for the pair publishes a quotable render as an unquotable figure and the reverse,
  exactly the trap §7 already records for "a reused stage reporting 0.0 s". The caption now names both
  acts: `pixels from the <scene stamps> renders, composed on DROCAT <sha> <dirty|clean>`.
- *A vocabulary built from the wrong key.* `16.DISPOSITIONS` maps the curator's **letter** to a token,
  and on the 2026-10-05 final pass one letter (`x`) means two tokens: `retyped_clock` when the curator
  names a type of §0 beside it, `unmatched_excluded` when they name nothing clock-like. Every consumer
  that did `set(DISPOSITIONS.values())` — `21`'s plate guard, `29`'s coverage counts, `27`'s roster
  cross-check — silently omitted the 6 corrected neurons and counted them as rejections, and nothing
  raised because three is a plausible census. `16.disposition_tokens()` is now the only vocabulary and
  `16.token_for(code, verified)` the only classifier; a consumer that wants the letter map is a bug.
  Its near-miss is the worse half: `27`'s removal rule asked only whether `human_verified_type` was
  **filled**, so the 4 rows the curator verified as non-clock types (`SMP202`, `SMP531`, `CB0386`,
  `SMP344a`) would have been *kept* — the strongest rejection of the set reading as a correction.
  Measured pair: the filled-column rule keeps 10 and removes 12, the token rule keeps 6 and removes 16.
  A `(non-clock)` tag is therefore part of the data model, not prose: `16` reads it, writes the name to
  the manifest instead of the roster, and aborts on an **untagged** name outside §0.
  The same defect reached a FIGURE: `22` grouped every deck page on the curator's letter, so its
  "wrong typing" panel held the 6 `retyped_clock` (kept, on a type verified by eye) and the 6
  `unmatched_excluded` (removed) as one class — a panel that drew two opposite outcomes in one hue, in
  the file that exists to review the curation. Fixed on `annot12` by keying the figure's vocabulary on
  the token (`GROUP_*`, through `16.token_for`, refusing on any token it has no words for) and
  **deleting** the letter maps rather than leaving both. The measurable cost of the old key: the
  `(class, type)` breakdown had 12 rows where the `(disposition, type)` space has 14, because one FAFB
  type can be kept in one half of `x` and removed in the other — a grouping the letter could not
  express at all.
- *A gate comparing whole dictionaries, which a retired value breaks.* `27` asserted the file's
  per-code definitions equalled its full `CODE_DEFINITION` map; when the curator retired `s` (its three
  rows became `x`) that equality could never hold again, and the run reported "a code carries … not the
  recorded one" over a file that was entirely consistent. Checked code by code instead: an unknown code
  refuses, a known code whose rows say something else refuses, and a recorded code with **no** rows is
  printed as retired. A comparison that a legal edit can break is not a gate — it is a future bug.

- *A view that passes every gate and opens blank.* `41`'s first export had the right payload — 9
  nodes, 12 edges, the imported hues, the round-square shape key, 0 external references — and drew
  **nothing**: the current Net-Viz template dropped the init's `cy.fit(null, 50)` for "no auto-fit
  on load" and forces `fit: false` on every layout, so the async layout lands the nodes after the
  premature fit and the page sits at zoom 5 on the model origin. The cited 09-28 figure still
  auto-fits, which is why "it looks like that file" was not the gate. A view state is therefore
  authored (three origin-centred bands + `zoom: 1.0`) and baked through §2.20's `apply_on_load`,
  and the run finishes by driving headless Chrome over the **filed bytes** — positions within
  0.5 px, fills, shapes, sizes, the graph box inside the canvas. Measure what the viewer paints,
  not what the payload claims.
- *A size check cannot see a position error.* `42`'s 31-node view passed that whole gate set and opened **clipped at the left edge**: the template's init centres the *model origin*, not the authored box, so `pan.x` sat at 50.5 while the box spanned model x −707.5..707.5. The bake now appends a fit step (wait for the state's positions to land, then `cy.resize(); cy.fit(elements, 60)` — the viewer's own Fit action), and the gate asserts the **rendered** bounding box is inside the canvas. Frame a figure by where it draws, not by whether it would fit.
- *A path the run itself retires.* `41` moved the curated edge list, then re-read the source path
  for the manifest's sha256 — `FileNotFoundError`, after the move and after the figure had been
  filed. Same round: `edges.itertuples()` rows are namedtuples, so the manifest's `row["target"]`
  raised `TypeError`; and `"#{:06x}".format(100, 116, 139)` is one placeholder eating three
  arguments, which reported the correct edge colour `#64748b` as a mismatch against `#000064`. A
  checker that disagrees with a correct artifact is worse than no checker — the next author fixes
  the artifact. Re-point every path you invalidate, and a gate's own arithmetic is code too
  (`python -m pyflakes` cannot see any of the three).
- *A naming rule that lives in one script only.* `43` was given the single-stamp rule and `41`/`42`
  kept filing a plain name, so every family had **two** live views (the plain `41` output and `43`'s
  stamped copy beside it) and "keep only the newest htmls" had no referent. The rule now sits in `41`
  (`versioned_name` / `newest_view` / `archive_prior_generations`) and `42`/`43`/`44` import it, so one
  family has one live generation by construction. The related trap is a verification keyed on a path
  that housekeeping retires: `44`'s restore gate first applied the exported state to the view's
  *source* file, which after the archive move means the backup can only be proved against a file in
  `archive/`. It now targets the live view with its baked `__SAVED_LAYOUT__` scripts cut out, so the
  proof reads one file and survives the move.
- *A refactor whose untouched path was never run.* `45` grew a `--blocks` list, and the rewritten block bodies unpacked `scene_for`'s 2-tuple where it returns 3 — the new block executed, the two old ones would not, and nothing said so until a `--dry-run`-clean refactor met a real run. The fix is a hook, not a hope: `--out-deck PATH` composes a block against a scratch copy of the deck, so `route`/`addition` were re-executed and reproduced `3 → 6 pages, 70 pictures, pre-pages unchanged` after the change. The same hook then wrote its manifest into the REAL run's record folder, because it reused that run's `--stamp` and `be.new_record` keys on it — a test that edits a record is worse than no test, so scratch and render-only runs now get their own topics and the clobbered manifest was restored from git.
- *A preview named by the builder's own page count.* `05.build_deck` wrote its canvas to
  `figures/<stem>/<n>.png` with `n` counted from 1 inside that call, which is right when it owns the
  deck and wrong the moment another script appends after a page: `45`'s aggregate page is slide 4 and
  would have overwritten the deck's real page-1 preview while every count in the run still passed —
  the same defect `28` records for a reorder, reached from the other direction. `build_deck` now
  takes `slide_start` (default 1, so `05`'s own decks are unchanged) and `22`'s aggregate builder
  passes the page it is drawing. `22` never showed the bug only because its second aggregate page
  goes through `build_class_columns_deck`, which already had the parameter: **a builder that grows a
  page kind has to re-audit which of its helpers assume they are first.**
- *A `--dry-run` proves the plan, not the run.* `44`'s layout-only default was committed after a
  dry-run only, and the dry-run returns before the browser harness and before the manifest write —
  so three defects in that path sat there until the next real execution: the capture harness still
  called `exportLayout()` **and** `exportGraph()` while the gate expected one blob
  (`expected 1 export(s), got n=2`), graph gate 3 then ran against `graph = None`
  (`node set differs (0 vs 48)`), and the manifest field `live_views` was a Python `set`, which
  `json.dumps` refuses. Each failure was only reachable in the order the others hid it, which is
  why a flag that changes what a harness *does* has to be executed, not enumerated. Fixing it also
  moved a guard's dependency: `state_colors` had to come OUT of the new `if graph is not None:`
  block, because the restore gate compares repainted fills against it — a guard that swallows a
  name another gate reads fails with `NameError: cannot access free variable`.
- *A naming rule applied to one script only.* `43` folded the timestamps out of its own output names
  while `41`/`42` still filed a **plain** name, so each of those two families had two live views at
  once — `MCNS_validated_SMP227_network.html` and `…-20261007_173315.html` — and "the newest htmls"
  was not a decidable question. The rule now lives once, in `41` (`versioned_name` / `newest_view` /
  `archive_prior_generations`), and `42`/`43`/`44` import it. The corollary a re-render earned: a
  versioning cleanup is not a reason to re-draw. Running `41` to *prove* the naming change re-cut the
  generation on a DROCAT tree that had gone dirty again, which would have replaced quotable `173315`
  figures with working ones for a naming reason; the rollback restored the committed bytes
  sha-verified, deleted the new artefacts, and the naming was verified by `--dry-run` instead. Grade
  is a property of the render, so a naming or retention change moves files, never pixels.
- *A date-keyed record folder holds ONE manifest.* `be.new_record(topic)` keys on
  `YYYY-MM-DD_<topic>`, so a second run of the same topic on the same day writes into the first
  run's folder and replaces its `run_manifest.json`. Measured twice on 2026-10-08: `44 --view 5thsLNv`
  wrote a one-view manifest over the five-view one, and `46`'s four-column re-render replaced the
  three-column manifest of the same evening (recovered with `git show HEAD:…` and filed as
  `run_manifest-<stamp>-first-pass.json`). A retention rule that retires a view must also retire the
  sidecar describing it — `41.archive_prior_generations()` now moves `<stem>-layout-bak.json` with
  its generation through `be.archive_superseded_all()`, which exists because calling
  `archive_superseded()` twice can straddle a second boundary and land a view and its backup in two
  `<HHMMSS>` folders. Either way: when a run re-draws something an earlier record already documented,
  write ONE record for both generations, or give the second run its own topic — a folder whose
  manifest describes only the newest pass silently un-documents the first. **It happened a third time
  on 2026-10-10, to a script that had just learned the lesson**: `52`'s fifth pass landed in the fourth
  pass's folder and replaced its manifest, and the recovery was again `git show HEAD:…`. The rule is
  now code — `be.preserve_prior_manifest(record, name, tag)` moves the file it is about to overwrite to
  `run_manifest-<stamp>[-<n>]-<tag>.json` and returns its digest, bytes and mtime for the new manifest
  to publish as `same_folder_previous_run`; `52` and `45` call it at their write sites. The `-<n>` is
  not decoration: a third pass of ONE stamp would otherwise land on the sidecar the second pass
  preserved, so the name is unique per preservation rather than per stamp — which is the same defect
  this bullet describes, one level down, and it was found by running the helper three times rather
  than by writing it.
- *iCloud renames a file it believes is in conflict, and an archive mirror loses its name.* This
  repo lives under `~/Documents`, which has Desktop & Documents sync enabled (`CLOUDDESKTOP` in
  `MobileMeAccounts`). Measured 2026-10-10: two of the three decks `be.archive_superseded()` moved
  inside ten minutes came back as `type_mapper-validation-expansion 2.pptx` — the helper's
  `path.replace()` did land on the canonical name, and the sync renamed the incoming file afterwards,
  so the archived deliverable no longer mirrors its original path (§3) and a citation to it does not
  resolve. The same artifact is sitting in `archive/2026-10-05_superseded/201656/figures/` and on a
  `__pycache__/*.pyc`, so it predates this session and nobody had looked. The LIVE deck was safe —
  verified by digest against its own manifest (`826f61491308`, 43,099,328 B, MATCH) — so the exposure
  is archive NAMES, not bytes; the two files were renamed back and their digests re-verified
  unchanged. Rule: after moving a large binary into `archive/`, check the resulting NAME as well as the
  digest, and verify a deliverable against the sha its run published rather than trusting that a
  container on disk is the file the run wrote.
- *A node label is the node's identity in this renderer.* vispath paints a node's **id** as its text
  (`custom_labels` is an edge-only feature), so two layers that share a string draw as ONE node —
  `46`'s upstream layer met that on `DN1pA` (FAFB's type and BANC's own native name for the same
  neuron it re-typed) and on three settled letters, and the `(mapped)` suffix is what keeps the
  figure's four columns honest. The general form: when a new layer reuses an existing vocabulary,
  measure the raw intersections, put them in the manifest, and gate the suffixed sets disjoint —
  a colour difference is not a disambiguation if the payload merges the nodes first.
- *A style name is not a style law — read the function that runs.* `48` puts a neuron count on each
  edge, so the user chose a linear width scale over the style file's `log_e`; the first cut authored
  `edgeWidthScale: linear` and predicted widths from `calculateEdgeWidth`, and **its own gate
  refused**. The function that runs on load is `updateEdgeWidths` (vispath.py:11088-11097), which
  maps `mapData(scaled_width, min, max, 0.2·edgeWidth, edgeWidth)` over **the data's own range** for
  every non-log method — so the smallest weight always paints the floor (measured: 14 → 3.0, 6 →
  1.4, 3 → 0.8, 2 → 0.6 px) and the ink encodes rank, not count; `log_e` fixes its range at weights
  1..10000 and compresses 14:2 into 1.31:0.88 px. The figure now authors `5 px × w/max(w)` per edge
  as a cytoscape style **bypass** in the baked state's `edgeGeometry` (the field `44` already uses
  for the mapping graph's hand-set node widths), keyed by rendered endpoints, and gates the painted
  ink plus the ratio. The general form: when a rendering carries a claim, read the code path that
  produces the pixels and gate the pixels — a name in a settings dict is a suggestion.
- *Two labels can share a point that no node box occupies.* `46` learned that a node-box overlap
  check cannot see a label; `48` met the same trap one level further along, on EDGES. Its
  `SMP227 → s-CPDN3D` and `CB4091 → s-CPDN3C` cross, and because vispath paints an edge label at the
  midpoint the two counts landed at **exactly** the same coordinate (y = 180 for both, from the
  authored positions), so `14` and `3` rendered as one glyph. Widening the row pitch did nothing —
  the coincidence is structural, not marginal. The type column is now staggered 40 px and
  `label_clearance_hits()` refuses any two edge-label midpoints within 20 px on both axes. If a
  figure prints text at a computed position, gate that position.
- *A direction is the one property every gate in this family is blind to.* `46`'s arrows were
  reversed on 2026-10-09 and nothing that already ran could tell: the payload gate compares node ids
  and edge counts, the browser gate compares positions, fills, shapes and sizes, and the fit cannot
  see which end carries the head. So `46` grew gate 10, which counts the rendered edges by
  `(kind of source, kind of target)` and refuses if a class is drawn both ways or the multiset
  differs from the filed list's — needed because `47` measured that vispath may flip a pair, so a
  reversal the renderer quietly undid would ship arrows contradicting their own CSV. The gate's
  FIRST version was the worse bug: it compared the counter against its own reversal, which fires on
  any directed graph (`a -> b` reversed is `b -> a`, which a one-directional figure never contains),
  and it refused a correct figure while printing the exact 15/22/22 split that was wanted. The fix
  was read out of the refusal's own output, not out of the artifact. Two rules in one: when a check
  disagrees with a measured-correct artifact, suspect the check; and prove a new predicate against
  the wrong hypotheses (five pairs swapped, the whole reversal lost, one edge short) before trusting
  its silence.
- *A scale anchored inside a figure is a claim about that figure.* `48` first drew one list, so its
  width law was `5 px × weight / max(weight)` — self-normalising, and correct while every edge shared
  one page. Splitting it into a validation figure (max weight 3) and an expansion figure (max weight
  14) kept the numbers and made the statement false: the 3-neuron edge would have painted 5 px, the
  same ink as the 14-neuron edge, in the sibling figure whose whole point is that those are different
  quantities. No gate catches that, because each figure is internally proportional. The law is now
  absolute — `0.35 px × weight`, shared by both pages, so the ink means the same thing wherever it is
  read — and the cost is stated rather than hidden: a 2-neuron edge is a 0.7 px hairline and the
  largest ink (4.9 px) sits under the style file's own `edgeWidth: 3` ceiling only by luck of the
  range. General form: when a visual channel carries a quantity, the normalisation constant is part of
  the claim, so any change to the figure's **boundary** (a split, a subset, a per-panel page) must
  re-derive it, not inherit it.

**Look at the output.** Three of the four traps above produced files that passed
every numeric check; they were caught by rendering a preview and inspecting it.

**Backend seams worth knowing:** the type mapper has no CLI — 01/02/03 call
`ui.components.type_mapping_panel._compute_type_mapping` (module-level, no UI
state) and the pure writers in `comparison.mapping_visualization`. A4 portrait
exists nowhere in DROCAT (`_create_individual_pptx` is widescreen; `img2pptx`'s
`a4` preset is landscape), so 05 builds the deck with python-pptx from DROCAT's
PNGs. A cold mapper build rewrites DROCAT's own
`neuron_indexes/type_mapper_snapshot_v2.pkl`; that is a cache, not a code edit.

## 8. Reproducibility state of each artifact

| Artifact | DROCAT commit at its own run | Quotable? |
| --- | --- | --- |
| 01 mapping exports + 03 claim sets (242/204/198) | `8bd99e6`, **dirty** | no — re-run 01→03 after DROCAT commits |
| 04's 63 profile renders (stamp `full4`) | `85ceaf0`, **dirty** | no — this is the binding one: 05/07/08 all compose these pixels |
| 05 plate, deck page 1 | `f8c2005` clean compose over dirty renders | no — a clean flag on the compose does not certify the pixels |
| 07 population page (deck page 2) | `dcee2fb`, **dirty** | no |
| 08 BANC set-comparison page (deck page 3) | `6ea9952`/`8bd99e6`, **dirty** | no — but its membership table is byte-identical when rebuilt from the 09-28 export |
| 06 TM VEV ingest, **8 cells** (09-28) | every cell `8bd99e6`, **dirty** — but one tree, and the dirty set was verified at launch to be 10 files of `docs/` + `vispath`, none on the TM VEV import path | no — §5 does not grade *which* files are dirty; re-run 01→08 + 06 after the next DROCAT commit if a quotable matrix is needed |
| 06 TM VEV ingest, **MCNS→FAFB `family`** (09-29) | `7e51c97`, **dirty** — dirty set verified at launch to be 5 UI files, none reachable from the TM VEV import path (measured by module load, not by reading the diff) | no — but its 107/242 round-trip reading is reproducible from the docked run folder, and the folder is the only copy once DROCAT's `local_data/` is cleared |

`drocat_dirty: true` means the modules that produced the artifact were uncommitted at
the time, which is exactly the state §5 refuses to publish. Two traps measured on
2026-09-27/28: **a compose-only re-run can flip the flag to false without earning it**
(the deck reads clean while the renders underneath it do not), and **a queue that runs
against the live worktree is a sequence of trees**, so read provenance per run — DROCAT's
head moved five times in one day (`f8c2005 → dcee2fb → e0b148b → a63a9ab → 8bd99e6`)
while a sibling session edited the mapper, the morphology engine and TM VEV.

The second trap is avoidable and was: launching the matrix *after* the commits landed
made all eight cells record `8bd99e6`, and that alone resolved the 09-27 ladder FAIL —
BANC's run null bar and backdrop sample (n=1054) are identical across the three graded
modes on one tree, where they moved on the shifting one. So a cross-cell invariant FAIL
on a dirty queue is evidence about the queue before it is evidence about the code; re-run
on a stable head before filing it as a defect. What survived the clean re-run is a real
defect: the top-N window cut is positional rather than chain-ordered, so a perfect tie
block at the boundary can swap members between modes (the 09-28 record's single auditor
FAIL).

## 9. Data caveats already paid for

Measured against the caches on 2026-09-23; re-verify before quoting, since the
caches are rebuilt in place.

- **The BANC connectivity cache is ROI-pair granular, not neuron granular.**
  Whole-graph BANC statistics come from
  `datasets/banc_v888/banc_v888_synapse_table.parquet`; the cache is sound for
  per-neuron lookups only.
- **`cache/hemibrain_v1_2_1/connections.parquet` carried ~20.6k rows in another
  dataset's id space** — inert for id-keyed joins, corrupting for whole-table
  counts; its `cache_manifest.json` disagreed with the file too.
- **Read `validation/validation_results.csv` with `dtype={"source_bodyId": str,
  "target_bodyId": str}`.** Blank targets widen 18-digit FAFB ids to float64 and
  silently round them, emptying every join.
- **`matched` is a target-side pool `category`, not a source-side `verdict`**; the
  mutual-best pair count in `pair_summary.csv` is `best`. Never mix the two in a
  caption, and note that artifacts older than 2026-09-24 use the old naming.
- **Never state an enrichment factor without naming its null.** Uniform-random
  and degree-matched nulls differ by more than an order of magnitude on the
  clock subgraph (42× vs ~190× on hemibrain).
- **A bodyId count is meaningless without its basis.** One `circadian_clock`
  query yields 242 (the §0 population), 219/207 (union of the exported CSV's
  `*_body_ids` pool columns), 205/204 (pool union over the pair's flows, disclosure
  included) and **198/204 (the claim set — adopted flows only**, BANC/MCNS). Only
  the claim set may back an assertion that the mapping *maps* something; the pool
  figures answer "how many neurons do the involved types have". Source side has the
  same trap: MCNS claims 212 of the 242, so 30 clock neurons are out-map members of
  in-map types. `analysis/02_clock_claim_set_bodyids.py` is the recipe; DROCAT's
  own panel carries the same warning (in
  `ui/components/type_mapping_panel.py`, grep `205 vs 198` in its claim-vs-reach comment
  block — cited by string, not line: the panel has been refactored repeatedly and a line
  number here went stale within one day), which names that pair on this query.
- **A claim is not the mapper's whole answer.** `03` partitions a neuron that two FAFB clock types
  both validly map onto one of them (`apply_curated_override`, settled by
  `user_data/mcns_double_claimed_assignments.csv`), so the 198/204 claim sets are disjoint by
  construction — and a table built from the claims alone prints one type where the mapper named two.
  `15` therefore carries `valid_target_body_ids` beside `claimed_body_ids`, and `16`'s
  `fafb_mapped_type` is their union: 7 male-CNS neurons are named by two types (`42274`/`94735`/`124307`
  by `s-CPDN3C`**and**`s-CPDN3D`, the four `5thsLNv_LNd6` neurons by `5th-LNv`**and**`LNd_CRY+_ITP+`),
  0 in BANC. Say "the mapping claims N" only of the claim set; say "the mapper named two types for N
  neurons" only of the all-valid union, and read `custom_annotation` — not the first token of a `;`
  cell — for the settled letter, **and only when that value is a FAFB type name**: since 2026-10-05
  the column holds types only, because a *disposition* (`unmatched_fragments` / `unmatched_excluded` /
  `retyped_clock`, and the retired `unmatched_soma_location` — BANC's revalidation of a mapping) has
  its own tenth column, `match_annotation`. **One curator letter, four tokens:** the letter `x` splits
  on what the curator's second column says, and `16.token_for()` is the single place that decides — a
  type of §0 beside it makes the row `retyped_clock`, while a name tagged `(non-clock)` or no name at
  all makes it `unmatched_excluded`. Consumers must read `16.disposition_tokens()`, never
  `DISPOSITIONS.values()`: the latter is letter-keyed, so it omits `retyped_clock` and would count
  every corrected neuron as a rejection. The two acts are therefore separately readable, which is the
  point: **a token alone settles nothing** (`16.settled_type()` → blank, basis `curator_invalidated`,
  and `21` plates the neuron on `fafb_mapped_type`), while **a token beside a type is a correction** —
  the curator rejected the mapper's letter and verified one by eye — and settles on it with basis
  `human_retyped`, even though that type is not one whose pool reached the neuron. `27` removes the
  16 uncorrected rejections and keeps the 6 corrected ones; its 197-row table is a WORKSPACE
  intermediate (`data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv`; the copy
  published 2026-10-05 evening after the authorised re-pin is archived at
  `archive/2026-10-05_superseded-validated-197/`), and the published table is `35`'s
  `BANC_validated_198.csv` — the roster minus those removals plus the one verified addition,
  claims 182 (the frozen 18-coded/3-corrected morning cut of the same name is archived at
  `archive/2026-10-05_superseded-validated-198/`). The 4 neurons the curator verified as *non-clock*
  types are removals there, not retypes. A token left in
  `custom_annotation` raises, and `26`/`27` publish exactly the settled reading as a column,
  `settled_type`
  (the annotation, else the sole named type, else blank; the rule is `16.settled_type()`, imported by
  both so the two tables cannot drift), and measured on the published male-CNS table **5 of its 8
  multi-valued cells settle away from their own first token**. Note the third figure too: `16`'s `mapper_ambiguous_neurons` counts
  *pool mentions* (10 male-CNS), which is neither number; rival pools are not rival answers.
  A test that needs **disjoint** groups — `17`/`18`'s sibling contrast — must take its sides from
  `claimed_body_ids`, never from this union: measured on the stored run folders, reading the widened
  cell as one value empties the D side and turns 2 `yes` + 1 blank into `no` (4 `no` where the
  published table has 1), and reading it as a set puts the same
  four neurons on both sides so the comparison measures a group against itself. Neither raises.
- **Subgraph edge overlap cannot validate a mapping over a dense class** — on the
  clock sets, observed presence and the within-branch-pool null differed by less
  than two points.
- **Annotation depth nests, and it nests differently in each volume** (`29`). On BANC the name tier is
  a **strict subset of the Class tier** (`fine annotated − Class = 0`, 64 of 64), so the three
  annotation columns give a **two-step** ladder — 64 named / 98 Class-only / 51 that only
  `Sub Class == 'DN3'` reaches — and on male-CNS the chain is 52 named ⊂ 204 claimed ⊂ 219 with no
  residue at all, because its roster carries no `Class`/`Sub Class` column to residue against. So
  category counts at different levels **must not be summed or compared across volumes**: Class 162 +
  Sub Class 195 + fine annotated 64 is not 621 neurons, it is 213 counted three ways. Read the
  `combination` or `tier` block of `data/clock_native_and_mapper/<VOLUME>_annotation_breakdown.csv`
  for a disjoint number, and the `category` block only with its column test. Two more readings that
  look like one: the 143 BANC neurons with an accession id as their only `type` are named by the
  **mapping**, not by BANC (`fafb_mapped_type`, not an annotation), and the remaining 6 (`SMP217`)
  have a curator's assignment and no name from either source.
- **A tier is a partition only when the row says it is** (`31`).
  `data/clock_native_and_mapper/<VOLUME>_annotation_tiers.csv` carries two kinds of row: one naming
  a `group` (`admission`, `granularity`; male-CNS `tiers`) — those must sum to the population, be
  pairwise disjoint by bodyId and cover it, and the run refuses otherwise — and ungrouped counts
  (BANC's `t0` 162 / 133 / 27 / 213, male-CNS's single pooled row naming three FAFB letters at once)
  that sit **beside** a ladder and may never be added to it. Two numbers depend on a stated choice,
  and the choice lives in the row's `rule`: **66 = the curated 64 names ∪ the 2 `SLP463` rows the
  mapper calls `DN2`** — a granularity tier may mix an annotation with a mapping result only while
  saying so, and `29`'s 64 stays the annotation-only figure — and **127 = `Sub Class == 'DN3'`'s 133
  minus the 6 unmapped `SMP217`**, which get their own tier so the four rows close to 213. "Coarse"
  there means *how the identity arrives* (a FAFB letter where the volume's own names stop), not that
  the evidence is weak: its `curator_coded` column counts the rows that carry a revalidation token,
  which is `27`'s business, not a tier's — on the final 2026-10-05 curation that is 18 of the 127
  coarse DN3, 2 of the 66 annotated and 2 of the 14 coarse DN1p, and the 6 unmapped `SMP217` there are
  the curator's *types*, not tokens, which is why the column cannot be summed down the ladder.
- **A neuron the mapper never mentions can still belong to a clock type — and the emptiness is
  structural, not an oversight** (`32`–`35`). BANC `SMP540` (`720575941461367507`) is the top
  backward / gap-fill(`high`) candidate of FAFB `DN1pD` in **all six** BANC TM VEV cells, yet its
  `pool_category` is EMPTY in every one — the run saw the neuron and never pooled it — so it is in
  no pool, no claim, no disposition file, and no roster: no downstream act could ever reach it. A
  backward/gap-fill hit with an empty `pool_category` is therefore a **near-miss class to grep for
  before asserting "the mapping says nothing"** (it also hits the `examinees` files as the
  ahead-target of rival branches). The verified-addition chain (`32` population → `33` evidence →
  `34` pack → `35` validated table, the BANC mirror of `23`–`26`) is how such a neuron enters a
  published table: tier `verified_added`, `fafb_mapped_type` and `match_annotation` blank,
  `settled_type` by `16.settled_type()` (basis `curated`), claims untouched. Two readings ride
  along and must never be silently dropped: **the name homonym** — BANC `SMP540` vs FAFB's own
  non-clock type `SMP540`, and BANC's `fafb_nblast_match` column actually names a FAFB `SMP540`
  neuron as the best NBLAST match while `fafb_match` says `auto:SMP537` (the type `DN1pD` validly
  claims) — and **the grade**: `adopt ready` rides the unanimous backward top-1 + connectivity rank
  1 of 21 (cosine 0.9996, LOO own-rank 1.6), never the window, which is `DN1pD` in all six cells
  but never strong (best rank_union −0.34). And the count-name trap once more: the live
  `BANC_validated_198.csv` (197 + 1 verified, claims 182) is a different table from the archived
  morning cut of the same name — cite the manifest sha, not the filename.
