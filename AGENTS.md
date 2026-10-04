# `_clock_production` — Project Rules

Article-facing analysis of the *Drosophila* connectome data, run on the DROCAT
toolkit. These rules carry over unchanged in intent from the `clock-connectome`
skeleton (commit `5b4288a`), adapted for living inside the DROCAT checkout as a
separate repository. Follow them in every session working here.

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
_clock_production/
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
│   ├── clock_validated_expanded/# `26` male-CNS's 245 route population (9 cols) and `27` BANC's 196
│   │                # validated population (10 cols) — `16`'s columns plus the derived `settled_type`
│   │                # (`26`: 204 claims + 15 pooled + 26 allocation rows; `27`: `16`'s 213 minus the
│   │                # curator's 17 revalidation failures, so 181 claims)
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
| 04 | Render profiles through visualization → skeleton's backend | `python analysis/04_export_clock_profiles.py --skeleton-mode tube --stamp <name>` | `data/raw/skeleton_profiles/<producer>-<stamp>/{FAFB,MCNS,BANC}/<TYPE>.png` (63 cells, ignored); its run manifest is archived |
| 05 | Minimal-crop the cells and build the A4 portrait plate — add `--single-page` for all 21 rows on one page | `python analysis/05_profile_plate_pptx.py --stamp <name> [--single-page] [--gap-mm 0.25]` | `figures/<producer>-clock_profile_plate.pptx` + `figures/<producer>-clock_profile_plate_<n>.png` (previous set → `archive/<date>_superseded/`), `records/<date>_<producer>-clock-profile-plate-<stamp>/{record.md,plate_manifest.json,provenance.json}`, cells → `data/processed/<producer>-plate_cells_<stamp>/` |
| — | **TM VEV** (the other producer): validate §0's mapping at bodyId level over the whole opposite universe. Runs in DROCAT, strictly sequentially, ~6 h for 2 targets × 4 modes | `cd <DROCAT> && PY=<drocat python> scripts/maintenance/run_tmvev_matrix.sh --targets "male-cns:v1.0,banc_v888" --modes "restrictive,family,aggressive,pooling" --types circadian_clock --out local_data/tmvev-clock-matrix-<date>` | `<queue>/{manifest.tsv,queue.log,<label>.log,type-map-validation_FAFB_to_<X>_<stamp>/}` — read with `scripts/verify_tmvev_run_exports.py <queue>` |
| 06 | Ingest finished TM VEV runs into this repo (results core; scenes follow via `11`, which must be run after it) | `python analysis/06_tmvev_ingest.py --queue local_data/<queue-dir> [--dry-run]` | `data/type_mapping/<SRC>-to-<TGT>/TM VEV/<mode>_<stamp>/{validation,expansion,gap_fill,mapping,pooling}/… + report.html + set_coverage.json + parameters.json + _scenes_not_here.txt`, previous run of the same cell → `archive/<date>_pre-<stamp>/<HHMMSS>/data_raw/…`, `records/<date>_tmvev-ingest-<queue>/{ingest_manifest.json,provenance.json}` |
| 07 | Overlay all 21 clock types into one panel per volume and add it as a new deck page, at the plate's scale | `python analysis/07_clock_population_panels.py --stamp <name> [--no-page] [--neuron-alpha 0.2]` | `data/raw/skeleton_profiles/<producer>-population-<stamp>/<COL>/{page HTML, profile, <COL>.png}`, a new LAST page on `figures/<producer>-clock_profile_plate.pptx` + its `_<n>.png` preview, `records/<date>_<producer>-clock-population-<stamp>/` |
| 08 | BANC's clock population defined **four ways** — `Class=='circadian_neuron'` (A 162), the 198 the FAFB clock claims (B), `Sub Class=='DN3'` (C 133) and the curated 14 type names (D 64) — as **12 panels** on a 2-column grid: A, B, C, D, **A∪C 213**, A∩B 153, A∩C 82, (A∪C)−B 15, **A−C 80, C−A 51**, B−A 45, A−B 9, which closes the partition A∪C = (A−C) ⊔ (A∩C) ⊔ (C−A) on the page | `python analysis/08_banc_clock_sets_vs_mapped.py --stamp <name> [--no-figures] [--no-page]` | `records/<date>_<producer>-banc-clock-sets-<stamp>/{banc_clock_set_membership.csv, banc_clock_set_summary.csv, run_manifest.json, provenance.json}`, `data/raw/skeleton_profiles/<producer>-banc-sets-<stamp>/<SET>.png` (+ `preview.png` under `--no-page`), its page on `figures/<producer>-clock_profile_plate.pptx` + the `_<n>.png` preview |
| 09 | Ingest an exported **graph view** plus the curated state that makes it reprovable — shape A: a Net-Viz `plot-network_` run folder + edge list + layout; shape B: a type-mapping **panel** `mapping_graph_<stamp>.html` + its saved layout (`--network-html … --kind mapping_graph`) | `python analysis/09_bridge_flow_network.py [--stamp <YYYYMMDD_HHMMSS>] [--dry-run]` or `… --network-html <html> --layout <json> --kind mapping_graph` | `figures/<producer>-<kind>-<stamp>.html` (the view; a viewer re-save may sit beside it as `<same>-layout-bak.json` — index that in the run's record, with the measured difference from the `user_data/` layout), for shape A also `data/type_mapping/bridges/<producer>-flow_network-<stamp>/{_sankey,_heatmap,_xlsx,_guide}` and `user_data/type_mapper_bridges_{edgelist.csv,layout.json}`; for shape B `user_data/type_mapper_mapping_graph_<stamp>_layout.json` (tracked: hand-made inputs, so DROCAT cannot regenerate them), `records/<date>_<producer>-<kind>-<stamp>/{record.md,run_manifest.json,provenance.json}` |
| 10 | Name the **A−B neurons** — BANC's own `circadian_neuron` that FAFB's clock does not claim — and read each one in BOTH mapper directions | `python analysis/10_banc_only_clock_neurons.py` | `data/type_mapping/banc_only_clock_neurons.csv` (9×24, force-added per §3 — a published claim rests on it), `records/<date>_<producer>-banc-only-clock-neurons-nine/{per_type_reverse.csv, record.md, run_manifest.json, provenance.json}` |
| 11 | Relocate a TM VEV run's **scenes** into its ingested folder (they were skipped by `06`, which left every `report.html` scene link dead) | `python analysis/11_relocate_tmvev_scenes.py [--dry-run] [--run <substring>]` | `…/TM VEV/<run>/visualization/plot-3d_*` (git-ignored), a symlink back at the queue path, an append-only addendum in each `_scenes_not_here.txt`, `records/<date>_tmvev-scenes-relocated-<stamp>/{relocation_manifest.json,record.md,provenance.json}` |
| 12 | Render a **named set of BANC skeletons** for inspection, with the set recomputed from the committed exports rather than typed in (built for the 14 route-only neurons of `_plan/plan-mcns-clock-route-to-banc.md` §2) | `python analysis/12_route_lookalike_scene.py [--stamp <name>] [--mode per-neuron\|by-type] [--views front,left,top] [--skip-render]` | `data/raw/skeleton_profiles/<producer>-<stamp>/BANC/plot-3d_*/` (+ `individual_profiles/` PNGs), `data/processed/<producer>-lookalike_sheet-<stamp>{,-tight}.png`, `records/<date>_<producer>-route-lookalike-scene/{lookalikes.csv,render_extent.csv,scene_manifest.json,record.md,provenance.json}` |
| 13 | male-CNS's **native clock set M** against the 204 FAFB claims, as deck page 4 | `python analysis/13_mcns_native_clock_sets.py --stamp <name>` | `records/<date>_<producer>-mcns-clock-sets-<stamp>/{mcns_clock_set_membership.csv, mcns_clock_set_summary.csv, run_manifest.json, provenance.json}`, `data/raw/skeleton_profiles/<producer>-mcns-sets-<stamp>/{M_native,B_mapped,B_not_native}.png`, deck page 4 + its `_<n>.png` preview |
| 14 | Export the **native clock annotation tables** for all three volumes as citable CSVs | `python analysis/14_native_clock_annotation_tables.py --stamp <name>` | `data/clock_native/{fafb_circadian_clock.csv (242), mcns_native_clock.csv (52, composite names separated), banc_clock_annotated.csv (213 = the union of Class 'circadian_neuron', Sub Class DN3/APDN3/LPN)}`, `records/<date>_native-clock-annotation-tables/{record.md, run_manifest.json, provenance.json}` |
| 15 | Export the FAFB `circadian_clock` **type-mapping results** per target volume on the claim basis, without re-querying the mapper, carrying both target columns the export offers | `python analysis/15_mapped_clock_type_tables.py --stamp <name>` | `data/clock_mapped/{fafb_clock_to_banc_v888.csv (42 pairs, 198 claimed / 207 pool, 0 double claims), fafb_clock_to_mcns_v1_0.csv (43 pairs, 204 / 219, **7 neurons validly mapped by two FAFB types**)}` — per pair `claimed_body_ids` (adoption, after `03`'s partition) **beside** `valid_target_body_ids` (`01`'s all-valid union, where a double claim is still visible), `records/<date>_mapped-clock-type-tables/{record.md, run_manifest.json, provenance.json}` |
| 16 | Combine the native annotation and the mapper status into **one row per neuron** per target volume, with `fafb_mapped_type` = every FAFB clock type that maps it (`03`'s adoption ∪ `15`'s all-valid union) and the curator's settled letter in `custom_annotation` | `python analysis/16_native_and_mapper_tables.py --stamp <name>` | `data/clock_native_and_mapper/{BANC,MCNS}_native_and_mapper.csv` (BANC 213 = 198 claimed / 2 pooled / 7 evidence_reached / 6 not_mapped; MCNS 219 = 204 claimed / 15 pooled, 167 mapped-only), plus `custom_annotation` for the neurons a person settled (MCNS 8: the 7 double claims below plus `105297`; BANC 6 `SMP217`); MCNS's 26 `route_added` rows in `23`'s table are the ones no FAFB clock flow reaches at all, `records/<date>_native-and-mapper-clock-tables/{record.md, run_manifest.json, provenance.json}` |
| 21 | Append the BANC pair to the deck — the plate and the population overlay drawn on **BANC's own 213-neuron annotation** (`16`'s table, = `14` = `08`'s A ∪ C) instead of the mapper's 198 claims, with male-CNS and FAFB reused byte-for-byte from `full5`/`pop2` | `python analysis/21_banc_full_clock_pages.py --stamp banc213 [--dry-run \| --no-page \| --skip-render \| --force-render]` | `data/raw/skeleton_profiles/<producer>-<stamp>/BANC/` (21 cells + scene + `render_params.json` carrying `column_seconds`/`rendered_at_drocat`), `<producer>-population-<stamp>/BANC/BANC.png`, `data/processed/<producer>-plate_cells_<stamp>/px_<COL>_<TYPE>.png`, deck **pages 5 and 6** + `figures/<producer>-clock_profile_plate_{5,6}.png`, `records/<date>_<producer>-banc-213-pages-<stamp>/{record.md, banc213_rows.csv, plate_manifest.json, run_manifest.json, provenance.json}` |
| 23 | Write the **245**-neuron route population as one row per neuron, in `16`'s format | `python analysis/23_mcns_clock_route_population_245.py [--dry-run]` | `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (245 rows, `claimed 204 · pooled 15 · route_added 26`), `records/<date>_<producer>-mcns-clock-route-population-245/{route_population_manifest.json, provenance.json}` |
| 24 | Allocate the 26 `route_added` neurons to a FAFB s-CPDN3 letter, with the calibration that says how far each call may be read | `python analysis/24_route_added_cpdn3_allocation.py [--letters A,B,C,D] [--skip-conn DIR --skip-morph DIR] [--evidence-only]` | `data/processed/<producer>-cpdn3-allocation-<stamp>/` (allocation + pooled calibration + `letter_precision.csv` + coherence + TM VEV evidence), `records/<date>_<producer>-route-added-cpdn3-allocation/{allocation_manifest.json, record.md, provenance.json}` |
| 25 | Pack that allocation into one self-contained deliverable folder with a single evidence-bearing mapping CSV — assembles only, computes nothing | `python analysis/25_pack_cpdn3_allocation.py` | `data/processed/CB4091_SMP217_map_back_FAFB/{CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv, README.md, mapping_evidence/, runs/, scene_CB_homolog_candidates/, pack_manifest.json}` — the FAFB `CB*` scene `24` argued from lives **inside the pack** now (adopted to `FAFB-to-MCNS/TM VEV/` on 09-28, moved 10-03, folder name unchanged so the 09-28 `scene_manifest.json` still verifies), and `collect_scene()` looks at both addresses, requires exactly one, and re-hashes the 14 bytes either way, `records/<date>_<producer>-cpdn3-allocation-pack/{pack_manifest.json, record.md, provenance.json}` |
| 26 | Publish the **245**-neuron route population with the allocation in `custom_annotation` and the one type each neuron settles to in `settled_type` — `16`'s eight columns, the 219 positionally verbatim, plus the derived ninth | `python analysis/26_mcns_validated_245.py [--dry-run]` | `data/clock_validated_expanded/MCNS_validated_245.csv` (245 × 9: 204 claimed + 15 pooled + 26 `route_added` annotated `SMP217→s-CPDN3A` ×6 / `CB4091→s-CPDN3C` ×14 + `s-CPDN3D` ×6, `fafb_mapped_type` empty on all 26 so **claims stay 204**; `settled_type` filled on 245/245 — 34 from the annotation, 211 from a sole named type, and **5 of the 8 multi-valued cells settle away from their own first token**), `records/<date>_<producer>-mcns-validated-245/{run_manifest.json, record.md, provenance.json}` — the manifest carries the `ready`/`hold` grade the CSV has no room for, each letter traced to `24`'s own `allocation.csv` rather than to `25`'s derived CSV, and the settled column's basis census |
| 27 | Remove the curator's 17 revalidation failures (`f`/`s`/`x` codes) from BANC's 213-neuron clock population — keep the 60 whose empty code means "the miss is the ranking, not the trace" | `python analysis/27_banc_validated_196.py [--dry-run]` | `data/clock_validated_expanded/BANC_validated_196.csv` (196 × `16`'s 9 columns + the derived `settled_type`: 181 claimed + 2 pooled + 7 evidence_reached + 6 not_mapped — the 17 were all `claimed`, so this table reads 181 where `16` reads 198; no BANC type empties, `s-CPDN3B` loses nothing; 190 rows settle on the mapper's sole type, 6 on the curator's `s-CPDN3A`, and BANC has **no** multi-valued cell so the double-claim branch never fires here), `records/<date>_<producer>-banc-validated-196/{run_manifest.json, record.md, provenance.json}` — the manifest holds the removed rows with their codes, and each removal is witnessed by the run's own `expansion/target_matches.csv` |

**One-page mode (`--single-page`).** Height binds, so the cell width is solved
from the page rather than the column budget: 21 rows at the male-CNS aspect
(1.716, the shortest and therefore the tallest fitted cell) give **21.98 mm cells,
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
`05 → 07 → 08 → 13 → 21`, and `08`, `13` or `21` alone is safe to re-run. Each append is
verified additive: page 1 still holds 63 pictures that hash-match their plate cells, and
`21` re-checks pages 1–4's embedded digests against the deck it opened. `21` owns **two**
pages (5 and 6) and finds each by exact title through `08.own_slide`, so a re-run replaces
them rather than appending a seventh; its titles must not *begin* with page 1's or page 2's
first line, because `07`'s append guard is `startswith` and would otherwise refuse to run.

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
1600×900 at scale 2; `brain_mesh='native'` (the tab's own default,
`ui/config.py:539`) with `vnc_mesh=False` and `mesh_roi=[]`; `neuron_alpha` from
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
- *Preview captions wider than their column.* One long `"label  counts"` line ran out of the
  22 mm male-CNS box over the FAFB caption; the deck's own text boxes wrap, so only the
  canvas showed it. Draw canvas captions centred and measured (`textlength` against the
  column width), and look at the canvas.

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
  cell — for the settled letter. `26`/`27` publish exactly that reading as a column, `settled_type`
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
