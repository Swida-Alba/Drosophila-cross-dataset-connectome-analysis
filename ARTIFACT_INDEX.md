# `_clock_production` artifact index — exported file → script → DROCAT call → record

Lookup table for **citing a file this repo produced**. Paste any path (an exact run folder
is best) and this map resolves it to: the script that wrote it, the DROCAT symbol it drove,
the record folder that holds its provenance, and — for every count — which *basis* that
number is on.

This was §7 of DROCAT's `docs/ARTIFACT_INDEX.md` until 2026-09-29, when it moved here so the
toolkit's shipped docs carry no pointers into a repo that repo `.git/info/exclude`s. The
cross-repo fact stays over there: which DROCAT entry point each producer here uses. The
per-artifact rows live here, beside `AGENTS.md`.

**Two path spaces.** `_clock_production/…` means this repo; an un-prefixed `src/…`, `ui/…`,
`scripts/…`, `docs/…` or `skills/…` is DROCAT-root-relative (the DROCAT root itself is
resolved only by `_clock_production/drocat_backend.py`, never hardcoded — `AGENTS.md` §1).

**Cite form.** Anything under `analysis/` is cited by **symbol or grep-able string, not line
number** — these scripts are edited in place, and a stale number routes a reader to unrelated
code (the same rule DROCAT's index applies to its three hottest files). `<producer>` is
`_clock_production/drocat_backend.py:47 PRODUCER = "type_mapper"`; record folders come from
`:52 new_record()`.

## 1. Naming grammar (what a filename here can tell you)

| Token | Meaning | Composed at |
| --- | --- | --- |
| `<producer>` | `type_mapper` for everything derived from the mapper's groups; a TM VEV plate would be a **new producer value, not a rename** (`AGENTS.md` §"Producer prefix") | `drocat_backend.PRODUCER` |
| `<stamp>` / `<ts>` | `YYYYMMDD_HHMMSS` of the run or export | passed in by the caller (`04`/`05`/`07`/`08` take `--stamp`); `09` defaults to `DEFAULT_STAMP` |
| `<mode>` | `restrictive · family · aggressive · pooling` — **inserted at ingest, never by DROCAT**, because four cells of one direction are otherwise indistinguishable in a listing | `analysis/06_tmvev_ingest.py`, `labelled()` (with `stamp_of()`, `mode_of_live()`); authority remains `parameters.json → validation_mode` |
| `<scope>` | `curated · full` — the mapper's **route scope**, written into `01`'s filenames by `01` itself (`mapping_<src>_<tgt>_<scope>_<stamp>.csv`). Unlike `<mode>` this label is added at *write* time, because a `full` export is a different measurement, not a newer generation of the curated one — and by name it sorts **after** every curated file, so `glob(...)[-1]` would take it (§6). The unlabeled 2026-09-28 generation **is** curated; that is what `15` pins and what every published claim count rests on | `analysis/01_type_mapping_clock_baseline.py` (`--scope`), read back by `08.curated_export` / `13` / `15` |
| `<COL>` | a plate column code: `MCNS` `FAFB` `BANC` — deck column order is male-CNS – FAFB – BANC (`05.COLUMNS`) | `analysis/05_profile_plate_pptx.py` |
| `<SET>` | a BANC set-comparison panel directory: `A_native` `B_mapped` `C_DN3` `D_curated` `A_or_C` `A_and_B` `A_and_C` `AC_not_B` `A_minus_C` `C_minus_A` `B_only` `A_only` — the keys of `08.SETS`, which is the authority; and `M_native` `B_mapped` `B_not_native` for `13` | `analysis/08_banc_clock_sets_vs_mapped.py`, `analysis/13_mcns_native_clock_sets.py` |
| `plot-3d_*`, `homologs_*` | **adopted shapes**, not this repo's producers — see §2.2 | adopted by hand |
| `lm_reference/<label>_<LINE>_<run-stamp>` | an **adopted DROCAT export** from the FlyLight Image Download tab: `<label>` is the curator's words for what the line marks (case preserved — `5thsLNv_LNd6` is exact-matched), `<LINE>` is the FlyLight line id `SS\d+`, `<run-stamp>` is DROCAT's own `YYYYMMDD_HHMMSS` | `analysis/19_adopt_flylight_lm_reference.py` (`--label`) |
| `full-map TM VEV/<run>` | the 2026-10-03 2×2 grid's **homed but not docked** cells: DROCAT's run name plus **both** labels — `<mode>_<scope>_<stamp>` — and a `_scope.txt` stating what `parameters.json` cannot (its `route_scope`). **Not a `<direction>/TM VEV/` cell** — see §2.2 | copied by hand 2026-10-03 (`06`'s `core_files()` + `labelled()`), scenes moved in by `11` |

A folder name is not the parameter record: the mode label is added at ingest, DROCAT's own
name carries no mode, and an adopted folder keeps whatever name the toolkit gave it. Read
the folder's own name **and** its record before quoting a dataset.

## 2. Per-artifact rows

**Where the mapping tree lives (2026-10-03).** Every `data/type_mapping/…` path below was
`data/raw/type_mapping/…` until this date, when the direction tree moved up to `data/` and every
reference in the scripts, docs, dated records and run manifests was rewritten so a pre-move
citation still resolves. The path resolves once, in `drocat_backend.TYPE_MAPPING`; `.gitignore`
gained `data/type_mapping/*` in the same move (7.6 GB of scenes must not become `git add`
candidates), and the 13 scene symlinks DROCAT keeps in `local_data/<queue>/…/visualization` were
re-pointed — verified after the move: 13 run folders · 0 dead links, 0 dangling queue links
(`AGENTS.md` §2, `records/README.md`). One archived copy deliberately did not move:
`archive/2026-09-28_pre-mapper-rerun/data_raw/type_mapping/`, because §3's archive rule keys on
`data_raw/`.

### 2.1 The type mapper — type-level pairs (`analysis/01`, `02`, `03`, `10`)

Reached headlessly through `ui.components.type_mapping_panel._compute_type_mapping`
(module-level, no UI state; **mode `exact`**, per `AGENTS.md` §0 — `contains` also matches
BANC's differently-spelled `circadian_neuron`) and the pure writers in
`comparison.mapping_visualization`.

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `_clock_production/data/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/mapping_*[_<scope>]_<stamp>.{csv,html}` | `analysis/01_type_mapping_clock_baseline.py` (`_compute_type_mapping`, then `comparison.mapping_visualization.build_bridges_csv`; `--scope FOLDER=SCOPE` with `SCOPE` one of `curated` or `full`, which writes one mapper call per scope and labels every filename with it) | the §0 clock population's type-level mapping into both volumes, as the app's own exports. `01` also computes the **claim set on DROCAT's own rule** (`flow_is_claimed` + `mapping_pool_key`) and asserts the curated side against §3's published numbers. Current heads: BANC curated **42 rows · 39 claimed flows · 198 claimed · 205 pool union** (unchanged basis); male-CNS **full** **51 · 51 · 230 claimed · 230 pool · 44 types**, against curated **43 · 204 · 205→204 · 40** on the same head — full-map is a strict target-side superset (+26, −0) but *loses* one source neuron (212 → 211 of 242), so it widens by rerouting as well as by licensing |
| `…/type_mapper_results/mapping_flywire_FAFB_v783_{banc_v888,male-cns_v1.0}_20260928_005147.csv` (the `mapping_*_<stamp>` shape with **no scope token**, and no scope token means curated) | still pinned by `analysis/12_route_lookalike_scene.py`, and force-added because it is the only versioned copy of a generation DROCAT has moved past | what every **pre-2026-10-02** number rests on: `10`'s nine A−B neurons, `08`'s four BANC sets, deck pages 1–4. **Two generations on disk is a deliberate exception to §3's newest-only rule** — a pinned-by-name script is a live reader — and the row below says which file each consumer uses |
| `…/type_mapper_results/mapping_…_{banc_v888,male-cns_v1.0}_curated_20261003_192339.csv` (**the live basis**; it **replaces** `…_curated_20261002_234058.csv` — same measurement, today's head) | pinned by name in `analysis/15_mapped_clock_type_tables.py`'s `DIRECTIONS`; `08`/`13` take the newest *curated* file by name through `curated_export()`, which drops any `_full_` file and prints what it skipped | **Re-baselined again 2026-10-03** at the user's request ("curated mode of the current type mapper"), and the two generations are **byte-identical** for both targets — same SHA-256, 42/43 rows, identical pair sets, 0 columns differing cell-for-cell, `target_body_ids` union 207/219 on both. So the re-pin moved no count: BANC **42 pairs · 198 claimed · 207 pool**; MCNS **43 · 204 · 219**, and `03 → 15 → 16 → 23` re-ran with all four published tables hash-matching their pre-run digests. What the 10-02 re-baseline found still stands: against the 09-28 generation exactly two pairs left (`s-CPDN3A→CB3612`, `s-CPDN3D→CB1791` — the rival disclosure rows, each claiming 0 neuron), none added, 0 surviving pairs changed a count, and BANC's `mapper_ambiguous_neurons` **23 → 0** (§2.8). Provenance: DROCAT `c50233e` **dirty** (5 files); the one dirty file on the mapper's *import* graph is `src/comparison/comparison_analyzer.py`, and its only hunk is inside `_run_multi_threshold_replay`, which the mapper never reaches (`_compute_type_mapping` does not mention `ComparisonAnalyzer`, and `cross_dataset_type_mapper` does not import it) — §5 still grades the run dirty on the flag alone |
| `_clock_production/data/processed/type_mapper-clock_profile_groups.json` | `analysis/03_clock_profile_groups.py` → `flow_is_claimed` + `mapping_pool_key` | the per-type **claim** groups (adopted flows only) feeding every figure; §3 keeps it untracked because `03` regenerates it |
| `data/type_mapping/banc_only_clock_neurons.csv` (force-added) + `records/<date>_…-banc-only-clock-neurons-nine/per_type_reverse.csv` | `analysis/10_banc_only_clock_neurons.py` — one `_compute_type_mapping` call per direction, both `exact`; per-neuron rows in its row-building loop | who the nine A−B neurons are: BANC's own `circadian_neuron` members that FAFB's clock does not claim, forward flow (`mapping_status`, whether `flow_is_claimed` adopted it, whether the bodyId is in that flow's target pool) beside the reverse verdict. Three distinct causes, not one: 7 sit on unadopted flows, 2 sit inside adopted flows whose pool excludes them (one of those has an empty `fafb_cell_type`) |
| `neuron_indexes/<dataset>/type_mapper_snapshot_v2.pkl` | rewritten by a cold mapper build | a **cache, not evidence** — never cite it (`AGENTS.md` §"Backend seams"; DROCAT's index §2) |

### 2.2 TM VEV — bodyId-level validation, plus the adopted neighbours (`06`, `11`)

The runs are produced by DROCAT (`scripts/RunMappingValidation.py`, or queued by
`scripts/maintenance/run_tmvev_matrix.sh`) and read back into this repo by `06` (results
core) and `11` (scenes).

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `data/type_mapping/<SRC>-to-<TGT>/TM VEV/<mode>_<stamp>/…` | `analysis/06_tmvev_ingest.py` (`labelled()` names it; `direction_of()` derives the folder from **both** datasets) | the ingested TM VEV **results core**: `validation/ expansion/ gap_fill/ mapping/ pooling/`, `report.html`, `set_coverage.json`, `parameters.json`, `morphology_calibration.json`, `pipeline_progress.jsonl`. Directions present: `FAFB-to-MCNS`, `FAFB-to-BANC`, `MCNS-to-FAFB`. Column meaning: open the run's own `_UserGuide_please_read_me.html` if it has one, else DROCAT's index §3 |
| `data/type_mapping/full-map TM VEV/type-map-validation_FAFB_to_<X>_family_<scope>_<stamp>/` | cores copied by hand from DROCAT's queue with `06`'s own `core_files()`/`labelled()`, every file SHA-1'd on both sides of the copy **and re-verified after the rename**; scenes moved in by `11`; **`06` has not run on it** | **the 2026-10-03 2×2 grid, homed and complete but NOT docked**: 4 cells `banc_v888`/`male-cns:v1.0` × `curated`/`full`, family mode — cores 110 files / 20.7 MB with 0 hash mismatches, scenes 84 folders / 2.2 GiB, all 84 `report.html` hrefs resolving in both the repo copy and through the symlink `11` left at the queue path. Each cell names **both** labels (`<mode>_<scope>_<stamp>`), because `parameters.json` cannot state a scope (§6) — and that label is deliberately `06.labelled()`-compatible: it returns a name unchanged once `_family_` is present, so a future ingest keeps the scope instead of stacking a second token. Homed here rather than docked because `06 --dry-run` resolves these 4 runs over **2 cells**, keeping only the newer `full` stamp per direction and archiving the live 09-28 curated runs. The queue path keeps DROCAT's original names, so `06` can still ingest from either side once #13 lands. Per cell: `_scope.txt` (target, scope, launch head/dirty, start/finish, run fingerprint, gate-2 `route_basis`/`via_mid` counts) and `_scenes_not_here.txt` (`06`'s note + `11`'s relocation addendum). Manifest: `records/2026-10-03_tmvev-grid2x2-staged/`; scenes manifest: `records/2026-10-03_tmvev-scenes-relocated-20261003/`; the readings: `records/2026-10-03_tmvev-grid2x2-family/` |
| `data/type_mapping/MCNS-to-FAFB/TM VEV/type-map-validation_MCNS_to_FAFB_family_20260929_144603/` | the one `family` cell of queue `local_data/tmvev-mcns-fafb-20260929` (`--source male-cns:v1.0 --types <the 42 route types>`) | **the reverse route**: 43 claimed pairs, 211 verdict rows, **107 distinct FAFB targets — all inside the 242 clock population, across all 21 types** (101 verified-tier); `in_branch_pool` 212, **holes 19**, candidates-only 32. Morph gate INACTIVE (AUC 0.482), 273 `no skeleton` skips, gap fill has **no `high` rows**. 6,659 s, of which **scenes are 4,367 s at 105 s/parent** — 2.2× a FAFB→MCNS family cell. Record: `records/2026-09-29_tmvev-ingest-tmvev-mcns-fafb-20260929/` |
| `…/visualization/plot-3d_*/branches_*.html` | `analysis/11_relocate_tmvev_scenes.py` | the 21 scenes per run, **relocated into this repo** (git-ignored) with a relative symlink left at DROCAT's queue path. Measured for the 09-28 matrix: 168 folders, 4.65 GiB, gate 168/168 `report.html` hrefs resolving in the repo copy *and* through the symlink. **Discovery now takes both shapes**, because the 2026-10-03 grid cannot be docked as a `<direction>/TM VEV/` cell (task #13): the docked pattern plus a same-kind tree one level up — `11` matches the run-folder prefix, not a folder name, which is the §-rule this repo follows for any discovery. Found 13 runs on 2026-10-03: the 9 docked cells (8 × 21 + the 40-folder MCNS→FAFB one) reporting `already relocated · 0 dead links`, and the 4 grid cells moved in — 84 folders, 2.2 GiB, 84/84 hrefs resolving both ways. Index: `records/2026-09-28_tmvev-scenes-relocated-20260928/relocation_manifest.json` and `records/2026-10-03_tmvev-scenes-relocated-20261003/relocation_manifest.json` |
| `…/TM VEV/_scenes_not_here.txt` | appended by `11`, never rewritten | the queue path the scenes came from. Serve a run folder over `http://` — macOS TCC can deny the `file://` links DROCAT's own report writes |
| `…/FAFB-to-MCNS/TM VEV/plot-3d_<dataset>_<saveas>_<stamp>[-<topic>]/` (**the CB4091 one now lives at `data/processed/CB4091_SMP217_map_back_FAFB/scene_CB_homolog_candidates/` since 2026-10-03**) | **adopted by hand** (`os.replace` + a manifest; no script owns it) from DROCAT's `<output_root>/` | a standalone `VisualizeSkeleton` scene: 7 FAFB CB-types / 44 neurons. Its `…-CB4091_homolog_candidates` label is **not** a type-mapper result — `CB4091 → flywire_FAFB_v783` returns 0 flows, and those 7 types map to CB1379/CB1537/CB1789. Index: `records/2026-09-28_type_mapper-cb4091-homolog-scene/` |
| `…/FAFB-to-MCNS/TM VEV/homologs_<src>_to_<tgt>_<query>_<stamp>/` | **adopted by hand**, same route; DROCAT-side layout in `src/comparison/profile_comparator.py` (`results/{homolog_results,bodyid_results,type_summary,type_level_results}.csv`, `profiles/`, `overlaps/`, `auto_type_mapping.json`, its own `visualization/`) | a **Find Homologs** run: MCNS `CB4091` → **`banc_v888`** (all 100 type-level rows say `banc_v888`; 35 MB, 40 files). Top candidates by jaccard CB1379 0.1929, SMP286 0.1821, CB1508 0.1594. It sits under `FAFB-to-MCNS/` because adjacency was chosen over direction-accurate placement — read **its** name, not the directory's. Index: `records/2026-09-29_type_mapper-cb4091-homologs-mcns-to-banc/` |
| `…/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (at the **direction root**, deliberately not inside `TM VEV/` — it is a derived roster, not validation output) | `analysis/23_mcns_clock_route_population_245.py` — imports `16.build()` for the 219 rather than restating its tiers, and takes the population from the MCNS→FAFB cell's `parameters.json → query_types` (newest cell over a `*/TM VEV/` glob, direction read from `parameters.json`, never from a folder name) | **the 245-neuron route population, one row per neuron**, in `16`'s exact 8 columns: `claimed 204 · pooled 15 · route_added 26` (`CB4091` 20 + `SMP217` 6), 42 MCNS types, 52 `is_native`. `route_added` is measured two ways, not asserted: 0 of the 26 appear in any FAFB clock pair's `claimed_body_ids`/`pool_target_body_ids` (all 43 pairs scanned), and the cell's `set_coverage.source.per_type` carries 40 of its 42 keys — the two missing names are the two types it excluded at stage 1. The 219 are compared row-for-row against `MCNS_native_and_mapper.csv` or the export refuses, and a re-run supersedes the previous CSV into `archive/` rather than overwriting it (§3). **Not validation output** — cite it for the population, never for a verdict and never as a claim set (B stays 204). Index: `records/2026-10-03_type_mapper-mcns-clock-route-population-245/` |
| the scene's and the run's shared type names | — | they share 4 type *names* (CB1379, CB1508, CB1537, CB2021), **not neurons**: BANC and FAFB both use CB-numbering, so a name match is not an identity match. Cite them as two artifacts, never one candidate list |
| `data/type_mapping/plot-3d_<topic>_<stamp>/` (at the **root**, not inside a direction) | **adopted by hand**, same route (`os.replace` + `scene_manifest.json`; no script owns it) | a `VisualizeSkeleton` scene of **male-CNS's clock-*named* group**: 10 layers / **52 neurons**, 14 files / 20 MB. `…_MCNS_native_clock_20260929_020628` — **"native" is not an annotation**: no value in any of the 57 columns of `neuron_indexes/male-cns_v1_0/neuron_index.parquet` contains `clock`/`circadian`, so this is a curated group, unlike BANC's real `Class == circadian_neuron` (162, `08`). All 52 ids sit **inside the 204 claim set** and the 10 types' full MCNS membership is exactly these 52 (closed). Per type it carries the name-lane/id-lane asymmetry `_plan/plan-mcns-clock-route-to-banc.md` measures: 10 BANC neurons via `malecns_cell_type` (4 of 10 names present) vs **32** via `malecns_match`+`malecns_nblast_match`. Index: `records/2026-09-29_type_mapper-mcns-native-clock-scene/` |

These three adopted shapes, plus `23`'s derived 245-row CSV, are **not validation output and must
never be cited as such**; `06` and `11` key on `type-map-validation_*`, so their globs and the
21-scenes-per-run invariant ignore them (`AGENTS.md` §2) — verified again on 2026-09-29 with the
male-CNS scene sitting at the `type_mapping/` root (`06 --dry-run` still 8 cells, `11 --dry-run`
still 8 runs · 21 folders · 0 dead links), and on 2026-10-03 with the CSV in place
(`11 --dry-run`: 13 run folders inspected, the CSV matched by nothing).

### 2.3 Profiles, plate, deck pages (`04`, `05`, `07`, `08`)

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `data/raw/skeleton_profiles/type_mapper-<stamp>/{FAFB,MCNS,BANC}/<TYPE>.png` | `analysis/04_export_clock_profiles.py` → `src/visualize_skeleton.py:837 export_individuals_from_html` | the 63 profile cells (21 types × 3 volumes), tube mode, 1600×900 at scale 2 |
| `figures/type_mapper-clock_profile_plate.pptx` + `_<n>.png` previews | `analysis/05_profile_plate_pptx.py` (geometry gate `check_geometry`, layout `plan_layout`) | deck page 1, the A4 portrait plate. A4 portrait exists nowhere in DROCAT, so `05` builds it with python-pptx from `04`'s PNGs |
| `data/raw/skeleton_profiles/type_mapper-population-<stamp>/<COL>/` + deck page 2 | `analysis/07_clock_population_panels.py` (same `export_individuals_from_html` route, `granularity='legend'`) | all 21 clock types overlaid into one profile per volume, at the plate's scale |
| `records/<date>_…-banc-clock-sets-<stamp>/banc_clock_set_membership.csv` (+summary, `banc_native_annotations.csv`, manifest) + deck page 3 | `analysis/08_banc_clock_sets_vs_mapped.py` | BANC's clock population defined **four ways** — A `Class` 162, B mapper claim 198, C `Sub Class 'DN3'` 133, D curated type names 64 — drawn as **12 panels** on a 2-column grid at 90.00 × 28.79 mm: the four definitions, then A∪C 213, A∩B 153, A∩C 82, (A∪C)−B 15, **A−C 80, C−A 51**, B−A 45, A−B 9. The last row is what makes the page close: `(A−C) ⊔ (A∩C) ⊔ (C−A)` = 80 + 82 + 51 = 213 = A ∪ C, asserted by `gate_panels` before any pixel is rendered. Membership table is 213 rows with one `in_*` column per axis and `belonged_set` as the letters it is in (`ABC`, `C`, …). `banc_native_annotations.csv` is the same 213 with only BANC's own three columns, sorted by Sub Class |
| `records/<date>_…-mcns-clock-sets-<stamp>/mcns_clock_set_membership.csv` (+summary, manifest) + deck page 4 | `analysis/13_mcns_native_clock_sets.py` | male-CNS has **no clock annotation**, so its conventional nuclei are the curated 10 type names = 52 (M). Three panels — M 52, mapped 204, mapped−M 152 — because `M ∩ B ≡ M`, `M ∪ B ≡ B` and `M − B = ∅` are measured collapses, and the gate refuses a duplicate or empty panel. The 4th grid cell is M's name-by-name FAFB claim table. No `proofread_share` here: male-CNS carries no `proofread` column |
| `data/processed/type_mapper-plate_cells_<stamp>/px_<COL>_<TYPE>.png` | `05` | the *resampled crops* the deck embeds — SHA-1 page-1 pictures against these, never against `04`'s renders |
| `data/raw/skeleton_profiles/type_mapper-banc213/BANC/<TYPE>.png` + `type_mapper-population-banc213/BANC/BANC.png` + `data/processed/type_mapper-plate_cells_banc213/px_<COL>_<TYPE>.png` + deck pages **5 and 6** | `analysis/21_banc_full_clock_pages.py` → `VisualizeSkeleton` + `export_individuals_from_html` (04's kwargs for the cells, 07's `granularity='legend'` route for the panel) | the plate and the overlay re-drawn with **BANC on its own 213-neuron clock annotation** instead of the mapper's 198 claims. Membership is `16`'s table, proved equal to `14` and to `08`'s A ∪ C (symdiff 0 on both) before any pixel, and partitioned onto the 21 §0 rows by `custom_annotation` else `fafb_mapped_type` (0 unassigned, 0 empty rows, 0 composite values). Five rows change: APDN3 7→12, l-LNv 5→6, s-CPDN3A 30→36, s-CPDN3C 20→22, s-CPDN3D 39→40, and carry `*` in the gutter with the split named in the note. male-CNS (204) and FAFB (242) are **page 1's and page 2's own bytes**, copied and hash-asserted, so 16 of the 21 BANC cells are also pixel-identical to page 1's and only the 5 changed rows differ (diff px >12: 7510 / 7085 / 3131 / 1087 / 263; the DN1pA control 0). Geometry is measured off page 1, not retyped: gate max delta **0.004 mm** (F 25.734, row 12.81, pitch 0.25, top band 13.0, gutter 34.0) |
| `records/<date>_…-banc-213-pages-<stamp>/banc213_rows.csv` (+`plate_manifest.json`, `run_manifest.json`) | `21` | the page's membership proof: 213 rows of `bodyId, fafb_row, instance, native_Class, native_Sub_Class, mapper_status, row_from, changed_vs_page1`. `row_from` says whether the row came from the mapper's mapped type or a person's curated assignment, so the six `SMP217` → `s-CPDN3A` neurons are distinguishable from the 198 claims in the table that backs the figure |
| `data/raw/skeleton_profiles/type_mapper-lookalike<N>/BANC/plot-3d_BANC_*/` + `data/processed/type_mapper-lookalike_sheet-<stamp>{,-tight}.png` | `analysis/12_route_lookalike_scene.py` → `VisualizeSkeleton.plot_neurons()` + `export_individuals_from_html` | the **14 route-only BANC skeletons** (what the FAFB→MCNS→BANC composition reaches that the direct route's 207 pool does not). Recomputes 245 / 79 / 207 / **14** from the exports and stops if any of the 14 is `circadian_neuron`. Per-neuron = per-**layer**: `granularity='body'` gives one image per layer (measured 8 for 14). Three views per neuron because a stub and an edge-on arbor are indistinguishable in one; the tight sheet crops at grey < 200 (the mesh sits at 241–255). `render_extent.csv` is the measurement: 5 of 14 are ≤ 146 px in every view and **3 of those are `proofread False`** (`LC17` carries status `TOO_SMALL`), so they are unassessable rather than sparse |

Page ownership: `05` rebuilds the deck with **one** page, `07` appends the population page,
`08`, `13` and `21` each replace only their own page(s) — so the order after any `05` run is
`05 → 07 → 08 → 13 → 21`, and `08`, `13` or `21` alone is safe to re-run. `07` refuses outright if a page
already carries its title (it can only append, so a re-run there would leave two population pages) — which
is also why `21`'s two titles start `BANC's …` rather than repeating page 1's or page 2's first line: that
guard is `startswith`, and a colliding prefix would block a future `07`.
`08`/`13`/`21` edit **in place** through `08.own_slide` — clear the slide's shapes, drop its image
relations, redraw — and `08.check_deck` then refuses any deck whose pages share a slide part. That
gate exists because the earlier drop-and-re-append corrupted the 4-page deck silently: re-running
`08` pointed page 3 *and* page 4 at `slide4.xml`, and the file still opened with every picture
intact.

### 2.4 Graph views (`09`)

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `figures/type_mapper-flow_network-<stamp>.html` + `data/type_mapping/bridges/type_mapper-flow_network-<stamp>/{_sankey,_heatmap,_xlsx,_guide}` | `analysis/09_bridge_flow_network.py` (shape A: a Net-Viz `plot-network_` run folder + edge list + layout) | the mapper's bridge **vocabulary** as one graph (5 dataset codes + 9 bridge columns, 44 edges). Direction-agnostic and every input `weight = 1`, so it is a schematic of the lanes — never a pair's mapping, never a flow quantity |
| `figures/type_mapper-mapping_graph-<stamp>.html` (+ `-layout-bak.json` beside it) | same script, shape B (`--network-html … --kind mapping_graph`) driving `src/comparison/mapping_visualization.py:3071 render_composed_mapping_html` | the panel's composed multi-pair view: **103 nodes (FAFB 21, male-CNS 40, BANC 42) over 87 edges**. Gate: the HTML's embedded node ids equal the layout's 103 keys, no diff |
| `figures/type_mapper-<kind>-<stamp>-layout-bak.json` | a viewer re-save, filed by `09`'s record | the arranged state a person left in the browser. Index it in the run's record **with the measured difference** from the `user_data/` layout — do not overwrite the curated input silently |

**`mapping_graph_` is drawn on the reach basis, not the claim basis** — see §3. Never caption
its type counts as claim counts.

### 2.5 Curated inputs (`user_data/`, tracked by design)

`user_data/` is hand-made, read-only to scripts, and **committed** (index:
`user_data/README.md`). The rows that matter for citing an artifact's inputs:

| File | Why it is here rather than regenerable |
| --- | --- |
| `clock_plate_row_order.csv` | plate row order is curation, not a code constant; `05` refuses it if it names a type outside the §0 population or omits a plated type |
| `type_mapper_bridges_edgelist.csv` + `type_mapper_bridges_layout.json` | tracked precisely because **DROCAT cannot regenerate them**; `09` refuses the pair unless the layout's node keys equal the edge list's node set |
| `type_mapper_mapping_graph_<stamp>_layout.json` | the same state for shape B's composed view |
| `mcns_double_claimed_assignments.csv` | a curation decision, backed by two cited evidence runs (a profiling run and a find-homologs run) force-added where §3 allows |
| `mcns_mapped_type_annotations.csv` | one male-CNS neuron (`105297`, `SMP227_R`) the mapping reaches but never resolves, assigned `s-CPDN3B`. Read only by `16`, and **not** an input to `03` — the claim set stays 204. Contested by `17`/`18`; see §2.9 |
| `banc_mapped_type_annotations.csv` | BANC's six `not_mapped` `SMP217` neurons assigned `s-CPDN3A`. Here because **the mapper is silent on them in both directions** (0 pools mention them; the reverse query resolves 1 type / 6 neurons and maps 0), so no DROCAT output can produce these rows — and the file grades its own evidence per neuron: 1 has a transitive FAFB-type link through male-CNS `SMP228`, 2 have rendered arbors only, 3 have BANC's `Sub Class 'DN3'` alone. `16` counts them apart, as `custom_annotations_without_mapper_evidence` |
| `banc_clock_type_set.csv` | **set D's definition** — 14 BANC `type` names, exact `==` matches, resolving to 64 neurons. Here because BANC has no column that means "the conventionally named clock nuclei": its `Class` (162) is broader and its `Sub Class` is a different axis. `08` refuses any name that resolves to 0 neurons, and asserts that `CB1215`+`PV7c11` still equals `Sub Class == 'LPN'` |
| `mcns_native_clock_types.csv` | **set M's definition** — 10 male-CNS `type` names, 52 neurons. Here because male-CNS has *no* clock column to read: a curated list is the only possible definition, and citing 52 without naming these ten names would be unciteable. `13` refuses to plate it unless M ⊆ the 204 claims holds |
| `clock_neuron_palette.csv` | **the colour of each of the 21 §0 types** — `fafb_type,family,color`. Here because a colour assignment is a design decision, not something DROCAT can produce, and because keying it to the *type name* is what makes a subset render and a full render agree. It replaces `04`'s positional 21-hue list, which was sliced by sorted index: `#000000` at position 20 landed on **s-LNv**, and DN1pA–E came out red/purple/brown/pink/grey. **It is the same 20 hex values, reassigned** — row order walks the wheel in runs (pale blue · blue, pale orange · orange, pale red · red, purple · pale purple, pale pink · pink · brown · tan · grey, indigo, pale cyan · cyan, then green→olive down s-CPDN3A-E) — and exactly one value is new: `#70883a` stands in for the retired black. `04.load_palette` is the single reader (`07` calls it) and refuses an unknown type, a black value, an empty cell, and one colour serving two types — all four measured firing. **A row edit repaints the plate, so it forces `04 → 05 → 07`, not just `05`** |

### 2.6 Native clock annotation tables (`14`)

| Pattern | Script → source | Answers |
| --- | --- | --- |
| `data/clock_native/fafb_circadian_clock.csv` (242 × 9) | `analysis/14_native_clock_annotation_tables.py` → `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet` | the §0 population as neuron rows: `bodyId, type, instance` plus `cell_type, super_class, cell_class, hemilineage, post, additional_type(s)`. 21 types, `instance` filled for all 242 |
| `data/clock_native/mcns_native_clock.csv` (52 × 8) | same script → `neuron_indexes/male-cns_v1_0/neuron_index.parquet` + `user_data/mcns_native_clock_types.csv` + `13`'s membership CSV | male-CNS's conventional clock nuclei by their own names, **with the composite names separated**: `fafb_clock_type` carries the FAFB clock type each neuron is claimed for, so `5thsLNv_LNd6` splits 2/2 into `5th-LNv` (`12254`, `13531`) and `LNd_CRY+_ITP+` (`11901`, `14633`) — the same assignment `user_data/mcns_double_claimed_assignments.csv` reaches from the profiling and find-homologs evidence |
| `data/clock_native/banc_clock_annotated.csv` (213 × 13) | same script → `datasets/banc_v888/banc_v888_allneurons_neuron_df.parquet` | every BANC neuron touched by **any** of `Class == 'circadian_neuron'` (162), `Sub Class == 'DN3'` (133), APDN3 (12), `Sub Class == 'LPN'` (7), with one boolean per criterion. **The union is exactly A ∪ C = 213**: APDN3 and LPN sit wholly inside `Class`, so BANC's four named annotations add no neuron beyond its own two axes. `type == 'APDN3'` (7) is a strict subset of `Sub Class == 'APDN3'` (12) |

**Every criterion is exact `==`, and that is load-bearing here**: `contains('LPN')` on BANC's
`type` matches **107** rows, because that column holds 22 peripheral `*_lPN` names (`DA1_lPN`,
`VA4_lPN`, …) that are lateral paired neurons, not the 7-neuron clock LPN nucleus. Cross-checked
against the deck's own producers: `0 differing cells` vs `08`'s `banc_native_annotations.csv`
across `type` / `Sub Class` / `Class` on the identical 213 bodyIds, and the identical 52 vs `13`'s
set M.

### 2.7 Mapped clock type tables (`15`)

| Pattern | Script → sources | Answers |
| --- | --- | --- |
| `data/clock_mapped/fafb_clock_to_banc_v888.csv` (42 pairs) | `analysis/15_mapped_clock_type_tables.py` → `01`'s committed export + `03`'s claim manifest + BANC's own index | what the mapper decided for §0's clock population, pair by pair, into `banc_v888`: **198 claimed neurons** on the claim basis, 207 on the pool basis, per-row `claimed_body_ids` beside `pool_target_body_ids` |
| `data/clock_mapped/fafb_clock_to_mcns_v1_0.csv` (43 pairs) | same script, `male-cns:v1.0` side | the same table for the male-CNS pair: **204 claimed**, 219 pool, and **7 neurons that two FAFB clock types validly map at once** (`42274`/`94735`/`124307` by `s-CPDN3C` and `s-CPDN3D`; the four `5thsLNv_LNd6` by `5th-LNv` and `LNd_CRY+_ITP+`) |

**`15` never re-queries the mapper** — it inherits the adoption decision from `03`, which is the
run that applied `flow_is_claimed`. A re-query would let a published table move when the mapper's
cold cache rebuilds (§8's 09-27 lesson). The script refuses to write if any neuron `03` attributes
to no pair row, and the per-row sums equal the deduped unions with 0 cross-row duplicates.

**The export's `mapping_status` is not an adoption verdict** — see §6. `15` therefore ships that
column as **`pair_derivation`**, and adoption lives only in `claimed_neurons` /
`claimed_body_ids`. Measured: 139 of BANC's 198 claimed neurons sit on rows labelled
`valid_split_evidence`, and 152 of male-CNS's 204 on rows labelled `evidence_only`.


**Two target columns, because they answer different questions.** `pool_target_body_ids` is the
**selected** bridge's pool and `valid_target_body_ids` is `01`'s `all_valid_target_body_ids`, the union
over every supported bridge. Adoption is in `claimed_body_ids` only, and it is post-`03`-partition: the
override settles each double claim to one FAFB type so the 21 profile groups stay disjoint, which means
**`claimed_body_ids` cannot show that the mapper hesitated** and `valid_target_body_ids` can. For
`s-CPDN3C → SMP227` they are the starkest pair in the table — all six male-CNS neurons are in its
selected pool, `42274`/`94735`/`124307` are its valid targets, and it claims none of them. The census
keys are `double_claimed_neurons` / `double_claimed_detail`, and `15` **refuses** if male-CNS's
double-claim set is not exactly `03`'s curated-override roster (measured equal, 7 = 7; BANC's is empty).

### 2.8 Native + mapper status per neuron (`16`)

| Pattern | Script → sources | Answers |
| --- | --- | --- |
| `data/clock_native_and_mapper/BANC_native_and_mapper.csv` (213 rows) | `analysis/16_native_and_mapper_tables.py` → `14`'s native table + `15`'s pair table + `user_data/banc_mapped_type_annotations.csv` | one row per BANC neuron, sorted by `fafb_mapped_type` **then the volume's own `type`** (so a FAFB type reads as one block of target clusters), with `is_native`, `mapper_status` and `fafb_mapped_type`; the volume's own annotation columns are filled from its index on **every** row, not only on native ones: **claimed 198 · pooled 2 · evidence_reached 7 · not_mapped 6**. All 213 are native and **no neuron is mapped in that BANC does not itself call clock** — the six `not_mapped` are all `SMP217` (`Sub Class 'DN3'`, `Class` empty), the set the direct FAFB→BANC route never reaches, and the six that now carry a hand assignment to `s-CPDN3A` |
| `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` (219 rows) | same script, male-CNS side | **claimed 204 · pooled 15 · evidence_reached 0**, of which **167 are mapped-only** — male-CNS calls no clock neuron for them, and each still carries its own `type`/`instance` from the v1.0 index. The mirror image of BANC: all 52 native are claimed (`M ⊆ B`), and 152 of the 204 claims sit beyond the conventional nuclei. `fafb_clock_type` (from `14`) agrees with `fafb_mapped_type` on all 52 native rows, so read the latter |

**The mapper does not resolve every neuron to one FAFB type — and the column now says so.**
Three numbers look alike and are not interchangeable: **10** male-CNS neurons are *mentioned by several
pools* (`mapper_ambiguous_neurons`: the four `5thsLNv_LNd6` plus all six `SMP227`), **7** are *validly
mapped by two FAFB clock types* (`double_claimed_neurons`, from `15`'s all-valid column — 84060, 100133
and 105297 are pool neighbours of the conflict, not parties to it), and **8** `fafb_mapped_type` cells
actually read multi-valued (those 7 claimed rows plus `105297`, which was already multi-valued as a
pooled row). `fafb_mapped_type` is therefore the union of adoption and the all-valid union, and
`custom_annotation` is the settled letter. **The BANC count is history now**: the live basis is the 2026-10-02 re-baselining, whose
curated export drops the two rival disclosure rows, so BANC's ambiguous neurons are **23 → 0**
and every BANC cluster name lands on exactly one FAFB type — the mapper now agrees with the
cluster-split test rather than needing it (§2.1's pin row, and
`records/2026-10-02_type_mapper-baseline-20261002_234058/`). Male-CNS is unchanged at 10. `custom_annotation` carries the FAFB type a person assigned — **8 male-CNS
rows**, 7 of them from `user_data/mcns_double_claimed_assignments.csv` (an input to `03`, so it moved
the claim set) and 1 from `mcns_mapped_type_annotations.csv` (it did not) — and is empty on the other
26 — which was the finding until 2026-10-03, when the widening landed: those 26 rows are the ones
no FAFB clock flow reaches at all, while the seven it reached twice now name both types. `26`'s
`route_added` letters live in this same column. BANC now carries **6** assignments from
`user_data/banc_mapped_type_annotations.csv`, and they are a **different population**: not the 23
ambiguous but the six `not_mapped` `SMP217` neurons no FAFB pool mentions at all, which is why
`ambiguous_with_custom_annotation` stays **0** for BANC and 17 of its 23 remain unannotated — and why
`16` reports the count separately as `custom_annotations_without_mapper_evidence = 6`. The gate: an
annotation must be a type whose pool reached the neuron, and must equal `fafb_mapped_type` where the
row is claimed — **unless** the row is `not_mapped` with an empty mapped-type cell, which is the only
way a hand call can exist at all — and every annotation must be one of §0's 21 types, re-derived from
the FAFB index rather than restated here. All four refusals are demonstrated in the record.
**But rival pools are not rival answers**: testing whether each target cluster name lands on more
than one FAFB type gives **0 split names for BANC** (all 21 CB1791 → `s-CPDN3A`, both CB3612 →
`s-CPDN3D` — each cluster adopted once, none cut in half) against **2 for male-CNS** —
`5thsLNv_LNd6`, which splits correctly because the name conflates two groups, and `SMP227`, whose
six same-named neurons the mapping claims **two ways** (`s-CPDN3B` 2 / `s-CPDN3D` 3) while
`s-CPDN3C` claims **none of them** — its pair row carries 0 claimed ids and names all six only in its
pool. The sixth neuron, `105297`, is claimed by nobody and is the one a person has to place. BANC's 23
need no annotation; `SMP227` is the real ambiguity.
`custom_annotation` now carries a human assignment for what the mapper leaves unresolved — read from
**two** curated files that mean different things: `mcns_double_claimed_assignments.csv` is an input
to `03` and moved the claim set, while `mcns_mapped_type_annotations.csv` is read only here and does
**not** (so `SMP227_R` `105297` is annotated `s-CPDN3B` on its find-homologs ranking, best
`rank_union` −0.1839 vs `s-CPDN3D` −0.3406 and `s-CPDN3C` −0.3868, while still `mapper_status =
pooled` and B still 204). **That annotation is contested, and stays as it is**: `analysis/17`
(connectivity) and `analysis/18` (morphology) each read the same six two ways, and they **disagree** —
connectivity puts `105297` on the `s-CPDN3D` side (both views, logBF 32.9/21.7, and 5/5 on the cluster's
own sibling structure), morphology puts it on the `s-CPDN3B` side (5/5 on the same sibling test), while
the FAFB-facing homolog ranking the annotation quotes also says B on all three summaries. Neither
instrument is wrong about the five neurons whose placement is already adopted, so the honest reading is
that this one neuron's arbor and connectome sit on different sub-blocks — and it has the smallest gap in
the cluster on both (0.110 connectivity, 0.053 morphology). Records:
`records/2026-10-02_profiling-smp227-connectivity-smp227_4/` and
`records/2026-10-02_profiling-smp227-morphology-morph1/`. 8 of
male-CNS's 10 ambiguous neurons are now annotated; the two that are
not are claimed by `s-CPDN3B` and corroborated by their own best homolog.

`mapper_status` tiers are **disjoint and sum to §9's pool union** (207 / 219), and the script
refuses to write unless three published numbers reproduce: `03`'s claim sets neuron-for-neuron,
`10`'s nine A−B neurons (= pooled + evidence_reached, with its 7-disclosure / 2-adopted-pool
causes), and `08`'s `(A ∪ C) − B = 15` (= every BANC native row that is not claimed, matched
neuron for neuron). It is deliberately **not** keyed on the export's `mapping_status`, which is a
derivation label — see §6.

### 2.9 The SMP227 probe (`17`, `18`) — one ambiguous neuron, read four ways

The tables behind the contested `custom_annotation`. They live in their run folders, not in `data/`,
because they are a question asked once about six neurons rather than a product every figure reads.

| Artifact | Script → sources | Answers |
| --- | --- | --- |
| `records/<date>_profiling-smp227-connectivity-<stamp>/` — `smp227_best_match.csv`, `_resolution.csv`, `_calibration.csv`, `_calls.csv`, `_verdict.csv`, `_siblings.csv`, `_context.csv`, `_fafb_homologs.csv` | `analysis/17_smp227_connectivity_check.py` → `15`'s claimed blocks + `16`'s per-neuron table + the tracked find-homologs run; DROCAT `ConnectivityProfileComparer(aggregation_level='custom')` | Connectivity, three readings. **Calibration first**: of the 15 controls held out of their own groups, `group`-view recovery is B 0.973 / C 1.000 / **D 0.573** — D's 62 wrong reads all land on C, never on B — so a plurality for C is not a reading and probes are called by likelihood under their own type's control distribution. All six calls, both views, agree; five claimed placements recovered at logBF 10.1–41.3; `105297` → **D** (32.9/21.7). `_siblings.csv` is the read with no reference at all (six neurons against each other): it reproduces the mapper's 2-vs-3 partition 5/5 and puts `105297` D-side with the cluster's smallest gap (0.110). `_fafb_homologs.csv` re-reads the annotation's own evidence — B wins on max, top-3 mean and mean with the pool-size bias against it, and the same statistic is 4/5 on the known cases |
| `records/<date>_profiling-smp227-morphology-<stamp>/` — `morph_pairs.csv`, `morph_by_type.csv`, `morph_calibration.csv`, `morph_verdict.csv`, `morph_siblings.csv` | `analysis/18_smp227_morphology_check.py` → same populations; DROCAT `MorphologyProfileComparer(aggregation_level='bodyid')` for frame A, and `fetch_source_skeletons → transform_queries → score_pairs → null_baselines` for frame B (21 queries × 94 FAFB neurons, 1974 pairs, a 200-neuron null per query) | Morphology, same discipline. Calibration excludes two of its three instruments: against claim blocks `vector_v2` recovers B 5/5 and C 5/5 but **D 1/5**, NBLAST is **0/5 on D** with every read collapsing onto C (it scores the two B siblings 0.0014 apart where vector_v2 says 0.5943 — unusable on male-CNS, kept as a measured non-instrument), and cross-dataset `vector_v2` is 8/15 against a 1/3 chance floor. The sibling frame is fully calibrated (**5/5**) and says **B** for `105297` (0.6540 vs B-side against 0.6012 D-side, gap 0.053 — again the cluster's smallest). So arbor and connectome disagree about this one neuron, which is why the label stays `s-CPDN3B` with the conflict stated rather than flipped |

**The sibling test's sides come from the claim basis, not from the widened cell.** `sibling_block` and
`sibling_means` partition the six probes with `claim_partition()` over `15`'s `claimed_body_ids`,
because a neuron on two sides stops being a contrast; `16`'s `fafb_mapped_type` — which names two types
for `42274`/`94735`/`124307` since the double-claim widening — is reported beside it as
`reached_by_fafb` / `named_by_mapper`. Rebuilding the three tables the readers write from the stored
10-02 run folders gives **byte-identical CSVs** (`smp227_siblings` 15×26, `smp227_fafb_homologs` 6×23,
`morph_siblings` 12×7), with the split B ← 84060, 100133; D ← 42274, 94735, 124307; C ← none (the
curator settled all three to D). Reading the sides off the cell instead fails silently both ways: as
one value it empties the D side and prints 4 `no` where the table has 1, as a set it puts four neurons
on both sides so `vs_C` and `vs_D` measure the same group. Recipe in
`records/2026-10-03_type_mapper-double-claim-column/record.md`.

Provenance is the reason there are two connectivity stamps: `smp227_3` ran on a tree `git status -uno`
showed clean but `--porcelain` marked dirty for two untracked directories, so §5 refused it;
`smp227_4` repeats it on a genuinely clean head and **all eight CSVs reproduce byte-for-byte**. Frame A
runs are idempotent by `saveas`, so `--frames A,B --methods vector_v2,nblast` with one stamp writes a
single complete record instead of a folder per instrument.

### 2.10 Light-microscopy references (`19`) — adopted, labelled, cited for anatomy only

| Pattern | Script → producer | Answers |
| --- | --- | --- |
| `data/raw/lm_reference/<label>_<LINE>_<run-stamp>/` (ignored; 254.9 MB for the run below) + `lm_reference/README.md` (tracked) | `analysis/19_adopt_flylight_lm_reference.py` → DROCAT's **FlyLight Image Download** tab (writes to `be.output_root()`, i.e. outside both repos) | Confocal MIPs of a Split-GAL4 **driver line**, moved in with every SHA-256 verified before and after the move, and a symlink left at DROCAT's path so its own run guide still resolves. `5thsLNv_LNd_morphology_variants_LM_reference_SS36428_20261002_222902/`: 98 files (32 `multichannel_mip` + 32 `signals_mip` + **32 registered into `JRC2018_Unisex_20x_HR`** — the only kind placeable beside an EM render — + guide + a 142.7 MB summary PDF that §3's 100 MB rule bars from git), 10 slide sets over 3 dates, 20× and 63×, regions `brain/ventral/dorsal_medial/left+right_dorsal/left+right_optic_lobe`, all `-f-` (female). **What it is:** the anatomy behind the `5thsLNv_LNd6` question, whose 4 male-CNS neurons the mapping splits 2 → `5th-LNv` / 2 → `LNd_CRY+_ITP+`. **What it is not:** evidence of a mapping — no `bodyId` joins to an image, so it can no more support a FAFB↔male-CNS claim than the `plot-3d_…-CB4091_homolog_candidates` scene's label can. `19` never writes inside the run folder (`data/raw/` is append-only); the label and census live in the README and the record |

Two rules learned adopting it: the **label keeps the case of the biology name** (`5thsLNv_LNd6` is
matched by exact `==`, so a lower-cased label cannot join back to the name it describes — `19`'s first
pass did exactly that, and the fix re-verified all 98 digests after the rename), and a
**`user_data/` curation file** is the only way to make an image joinable to neurons, which nobody has
written yet.

### 2.11 The curator's codes on the grid's `unmatched` targets (`22`)

| Pattern | Script → sources | Answers |
| --- | --- | --- |
| `user_data/tmvev_banc_unmatched_annotations.csv` (77 rows) | the curator's hand codes, extracted from `validation/pool_categories_annotation.csv` inside the BANC curated cell of `full-map TM VEV/` | which of the 77 `pool_categories.csv → category == 'unmatched'` targets a person looked at, and what they called them — **with the definitions in the file itself** (`annotation_definition`): `f` fragments only (9), `s` wrong soma location (4), `x` wrong typing (4), and the blank that carries the other 60 meaning **fits the morphology of the branch**. Keyed to `(branch, neuron)`, because `unmatched` is a verdict about a pair; a bodyId on two branches aborts the render. Carries BANC's own `Cable length (nm)` beside the export's `size`, which is how the `size <= 0` defect became visible |
| `data/raw/skeleton_profiles/<producer>-unmatched-annot-<stamp>/BANC/plot-3d_*/` + `data/processed/<producer>-unmatched-annot-<stamp>/{portraits-<framing>/,bytype/,layers.csv}` + `figures/<producer>-tmvev_unmatched-<scope>.pptx` with `figures/<deck stem>/<n>.png` | `analysis/22_tmvev_unmatched_annotation_scene.py` → `visualize_skeleton.VisualizeSkeleton` / `export_individuals_from_html`; the deck composes through `05.build_deck(prs=…, save=False)` + `05.preview_file` | the unmatched targets drawn as the run draws them, front view only (a side view of a fragment is still a fragment). `--modes` picks groupings: `per-neuron` (one layer per neuron, colour = annotation class), `per-type` (one aggregate layer per mapped FAFB type, colour = that type's plate hue from `user_data/clock_neuron_palette.csv`), `grouped` (`{FAFB type} :: {class}`, the validator's own layer convention). `--framing full` keeps the exporter's whole-brain mesh frame, `content` crops to the arbor. One deck per scope: the per-type page first, then the portraits, in plate row order. `22` reads BOTH copies of the annotation and refuses on any `(bodyId, branch, code)` disagreement, blank included. Current generation `annot5` (17 coded, whole-brain) and `annot4` (all 77, content crops); `annot1`–`annot3` are in `archive/2026-10-03_superseded-unmatched-annot-{1,2,3}/`, their decks and the retired contact sheets in `archive/2026-10-03_superseded-unmatched-{decks,sheets}/`. Records: `records/2026-10-03_type_mapper-tmvev-unmatched-annotation-scene-annot{4,5}/` |

**A hand annotation goes in as an added file, never as an edit.** `pool_categories_annotation.csv` sits
beside the export with all 21 original columns unchanged, and the raw export re-hashes clean against
`records/2026-10-03_tmvev-grid2x2-staged/staging_manifest.json` (28/28 files, 0 mismatches) — which is
also why `scripts/verify_tmvev_run_exports.py` still reports 0 FAIL on that cell: its schema registry
checks the files it knows.

### 2.12 The s-CPDN3 allocation of the 26 route-added neurons (`24`)

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `data/processed/type_mapper-cpdn3-allocation-<stamp>/{allocation.csv, calibration_pooled.csv, letter_precision.csv, connectivity_calls.csv, connectivity_calibration.csv, morphology_by_type.csv, morphology_calibration.csv, morphology_likelihood.csv, coherence_<TYPE>.csv, tmvev_evidence.csv, tmvev_evidence_previous_generation.csv, tmvev_cb_top1.csv, morph_pairs_long.csv, morph_nulls.json}` | `analysis/24_route_added_cpdn3_allocation.py` — imports `17`/`18` and rebinds their `SERIES`, so the instruments are `17`'s and `18`'s rather than a second implementation: `comparison.profile_comparator.ConnectivityProfileComparer` (`src/comparison/profile_comparator.py:10146`, `17.PARAMS` verbatim), `morphology_comparison.MorphologyProfileComparer` (`:187`) and `comparison.morph_cross_dataset.{fetch_source_skeletons:387, transform_queries:450, score_pairs:505, null_baselines:727}`, plus the `family` cells' own bodyId-level columns read directly | **Per the user's evidence rule** — the `Homolog · backward` union window (top-3 by `rank_union` ∪ top-3 by `jaccard`, from `expansion/target_matches.csv → backward_topN_union`, whose glossary also says `primary_source_type` is jaccard-first): **`SMP217` (6) → `s-CPDN3A`** unanimous across every instrument in every frame (pooled-likelihood margin 109–144, TM VEV `high` fill on all six, `primary_in_branch=True`, jaccard 0.255–0.431, internal coherence **0.377** vs any reference group's own 0.128–0.171), and it matches the curator's separate BANC-side decision. **`CB4091` (20) → `s-CPDN3D` 15 / `s-CPDN3B` 5, zero C.** The finding is a **frame split**: everything measured against FAFB's own annotated s-CPDN3 neurons answers **C** (TM VEV 13/20, cross-dataset morphology 12/20), everything measured inside male-CNS against the claimed blocks answers **D** (14/26) and **never once C**. Precision settles the direction — the internal frame's D answers are 0.80–0.94 right, its C answers only 0.66–0.69, because a known s-CPDN3D control is answered C **~44 %** of the time. Reuses `17`'s multinomial-likelihood scoring over pooled views; `MCNS morph_nblast` was **excluded** (0.24 against a 0.20 floor, 64 % of reads landing on C). **No claim set moved** — an allocation table, not an adoption; adopting writes `user_data/` and cascades `03 → 15 → 16 → 23` |
| `data/processed/CB4091_SMP217_map_back_FAFB/scene_CB_homolog_candidates/plot-3d_FAFB_CB1537_CB1789_etc5_20260928_223502-CB4091_homolog_candidates/` (sidecar read by `24`; `25` moved it here from `…/FAFB-to-MCNS/TM VEV/` on 2026-10-03, 14 files re-hashed, and `24` now resolves it by name under `data/`) | `25.collect_scene()` | its 7 FAFB types are `CB1379, CB1508, CB1537, CB1749, CB1789, CB1798, CB2021`, so the user's visual inspection **did** cover the two neurons whose TM VEV backward top-1 was a `CB*` (`68760→CB1798`, `71417→CB2021`). Neither is a clock neuron: `CB1798` is 2 neurons and `CB2021` 7, both with empty `cell_type` and 0 of the 242, and both top-1s are `in_branch=False` at fill level `advice` — §9's positional-window ranking shape, not a homology |

### 2.13 The packed deliverable (`25`)

| Pattern | Script → producer | Answers |
| --- | --- | --- |
| `data/processed/CB4091_SMP217_map_back_FAFB/{CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv, README.md, mapping_evidence/…, runs/, scene_CB_homolog_candidates/, pack_manifest.json}` (**85 files / 15.5 MB**: 71 / 3.59 MB of assembled content plus the adopted 14-file / 11.9 MB CB* scene — and now the single home of `24`'s outputs, since `runs/` holds the two published readings and the morphology pair cache while the three superseded passes went to `archive/2026-10-03_superseded-cpdn3-scratch/` mirroring their path) | `analysis/25_pack_cpdn3_allocation.py` — **computes nothing**: it assembles `24`'s two run folders into one deliverable folder and refuses if the assembled allocation disagrees with the run it read (row-by-row equality against `…-cpdn3_AtoE/allocation.csv`, plus both source hashes in the manifest) | **26 rows × 35 columns, one mapping CSV with its evidence per neuron**: allocation, grade, pooled log-likelihood margin, the five independent instruments' votes, the FAFB-facing and male-CNS-facing evidence, morphology scores per letter with null shares, rival letters, non-clock top match, a counter-evidence sentence, and `adopt`/`adopt_reason` per row (`ready` ×12, `hold` ×14) — and `fafb_type_by_window_rule` beside `fafb_type_by_internal_frame` with `frames_agree`, because the two frames disagree on 14 of 26. Its own refusals: a `CB*` may never reach `fafb_allocated`, and no allocation may leave §0's 21 clock types. It is idempotent because it resolves its inputs in order — `data/processed/`, then the pack's own `runs/`, then the scratch archive — so a second run reads the pack it made and reproduces the same 26 rows |

### 2.14 The 245-neuron population published with the allocation (`26`)

| Pattern | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock_validated_expanded/MCNS_validated_245.csv` (245 × **9**, `898f676f506594be…`) | `analysis/26_mcns_validated_245.py` — assembles `23`'s population, `16`'s values and `24`'s letters; queries nothing | **The route population as one row per neuron, with `custom_annotation` carrying the s-CPDN3 allocation and `settled_type` carrying the one FAFB clock type each neuron resolves to** — `SMP217 → s-CPDN3A` ×6 (32796, 39416, 55787, 79077, 99524, 103556), `CB4091 → s-CPDN3C` ×14 and `→ s-CPDN3D` ×6, i.e. the union-window frame, on the male-CNS-internal D/B split. Shape: `16`'s eight columns in `16`'s order — the original "no more columns than `MCNS_native_and_mapper.csv`" requirement, widened by exactly one on the user's 2026-10-04 instruction — plus the derived `settled_type`. `25`'s `ready` ×12 / `hold` ×14 grade is still **not** in the CSV but in `records/…/run_manifest.json → graded_rows`, and a letter quoted without that manifest is quoted without its strength. `fafb_mapped_type` non-empty on 219 rows and **0** of the 26 ⇒ **claims stay 204** (§9's bases are not merged: no `route_added` id appears in `15`'s `claimed_body_ids`); `settled_type` is likewise not a claim — on the 26 rows it repeats `24`'s working allocation. The 219 rows are `16`'s **positionally verbatim** in its own eight columns (the derived ninth is excluded from that comparison deliberately, or the gate would compare the table with itself) — and every letter is traced to `24`'s own `runs/<reading>/allocation.csv` (`fafb_window_call`, sha `7d72d218ee64…` / `a95f3a7ccfa5…`, both readings identical) rather than to `25`'s derived CSV, which was found to change bytes between its own runs (`588eca2f… → 18feda82…`) while its letters stayed put. `custom_annotation` holds 34 values, **two provenances in one column** by design: 8 from `user_data/` through `16`, 26 from `24`; the manifest says which row came from where. `settled_type` is filled on **245/245** (basis: 34 curated + 211 sole-named, 0 blank, because every multi-valued cell here already has a pick) and its rule lives in `16.settled_type()` so `26`/`27` cannot drift — **5 of the 8 multi-valued cells settle away from their own first token** (`11901`/`14633` → `LNd_CRY+_ITP+`, `42274`/`94735`/`124307` → `s-CPDN3D`), which is §9's warning made measurable |

### 2.15 BANC's clock population with the curator's 17 revalidation failures removed (`27`)

| Pattern | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock_validated_expanded/BANC_validated_196.csv` (196 × 10, `88150edbdc1f…`) | `analysis/27_banc_validated_196.py` → `16`'s `BANC_native_and_mapper.csv` (213 rows) + `user_data/tmvev_banc_unmatched_annotations.csv` (77 dispositions) + the `family`/`curated` cell's own `expansion/target_matches.csv` as an independent witness | **213 − 17 = 196**: the 17 are the curator's `f` fragments-only (9), `s` wrong soma location (4) and `x` wrong typing (4) codes; **all 17 were `claimed`**, so this table carries **181 claims where `16` carries 198**. The 60 rows with an empty code are **kept**, because their own `annotation_definition` says the miss is the ranking, not the trace — reading an empty cell as "unverified" and dropping all 77 is the wrong reading this gate refuses. Losses by FAFB row: `s-CPDN3D` −6, `s-CPDN3A` −5, `s-CPDN3C` −3, `s-CPDN3E` −2, `LPN` −1, **`s-CPDN3B` 0 of its 16**; reach 207 → 190; 43 BANC types both sides, none emptied. Codes corroborated by BANC's own index columns, not just by eye: fragments are 68–295 nm cable (median 102 vs the kept set's 647) and all 9 carry **no** ranking columns, and one has a negative published size. Joins on `(target_bodyId, target_type)` — the annotation's `branch_source_type` is the branch under consideration, not the run's `primary_source_type` (they agree on only 22/77). `settled_type` (asked for 2026-10-04, same rule as `26`) is filled on **196/196**: 190 from a sole named type, 6 from the curator's `s-CPDN3A` on the `not_mapped` `SMP217` rows — and BANC has **no** multi-valued cell, so the double-claim branch never fires on this table; a settled letter on those 6 rows is a hand assignment with no mapper evidence, not a claim |


### 2.18 The TM VEV pipeline visualization series (`data/TMVEV_pipeline_viz_series/`)

Hand-rendered flowcharts of DROCAT's TM VEV pipeline — **not a DROCAT run and
not a data product**: no connectome data is read, and no count on these pages
is a data count. The only DROCAT code touched is the renderer
(`comparison.mapping_visualization._vispath_html` → vispath's
`VisualizePath._plot_cytoscape_network`, dagre left-to-right, round-square
nodes). Each generation is an edgelist CSV (`source,target,kind` — **no weight
column**: the 09-28 flow-network precedent), a self-contained render script
that carries the full stage names and the gating/advisory basis in the
node/edge **hover titles**, and the interactive HTML. The render scripts live
beside their deliverables at the user's instruction (2026-10-04), not in
`analysis/`, so they take no §7 row; the naming and re-render authority is the
folder's own `README.md`.

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `data/TMVEV_pipeline_viz_series/01_full_pipeline.{csv,py,html}` (10 nodes, 13 edges) | `01_full_pipeline_render.py` → `_vispath_html(layout="dagre", node_shape="round-square")` | the **full TM VEV pipeline** as audited 2026-10-04 against `src/comparison/mapping_validation.py`'s docstring: Type map, Conn scan, Morph, Tiers, Exp. bins, Gap fill, Out-map, Backward, Target matches, Pooling. Supersedes the user's `~/Downloads/TMVEV_pipeline_edgelist.csv` sketch, four of whose node names appear nowhere in the code and three of whose edges misstate dependencies (morphology scores the scan's rows; backward and out-map are parallel branches off the scan). The top-`rank_top_k` window, the AUC ≥ 0.65 self-calibration and the proposals-only fills live in the hovers |
| `data/TMVEV_pipeline_viz_series/02_production_series.{csv,py,html}` (8 nodes, 8 edges) | same renderer | the **BANC/MCNS clock production chain** on four user interventions: tiers merged into `Conn scan`, out-map into `Exp. bins`, `Pooling` removed (the production cells are `family`), and `Backward` → `Gap fill` → `Target matches` serialized **in run order** (stage 5d → 3b → 5e) into the finale `Validated pops` = `data/clock_validated_expanded/{BANC_validated_196, MCNS_validated_245}.csv`. One deliberate bypass edge `Conn scan → Validated pops` (roster): the finale is a JOIN — TM VEV evidence plus the mapper's 198/204 claim bases (15/16) plus each volume's own annotation — never a TM VEV product alone. Target matches' hover names the load-bearing fact: the union window (top-3 rank_union ∪ top-3 jaccard) over `expansion/target_matches.csv` is what `24` read to allocate the 26 `route_added` letters. Kept as the single-finale reading after the user's 2026-10-04 review split the finale (generation 03) |
| `data/TMVEV_pipeline_viz_series/03_production_series_reviewed.{csv,py,html}` (9 nodes, 8 edges) | same renderer | **generation 03 — the user-refined chain, overwritten in place seven times; the current production-series figure, every node Title Case.** Final topology: ONE chain `Type Mapping → Connectivity Comparison → Forward Expansion → Backward Matches → Connectivity Candidates → Morphology Validation → Validated Homologs`, plus the roster branch `Connectivity Comparison → Morphology Qualification → Validated Mapping`. The review round split the finale into `Validated Mapping` (BANC_validated_196, 213 − 17 failures / 181 claims, plus MCNS's 219 mapper rows) and `Validated Homologs` (MCNS's 26 `route_added` rows, the candidates/gap-fill side; the CSVs straddle the split at row level and both hovers name which rows of which file they mean). r5's interpretation — the Validated Homologs are FINALLY validated by the user's morphology estimation after the TM VEV's own LOW morph gate (the Connectivity Candidates levels encode it, high = candidates passing the bars); the program end focuses on the connectivity candidates. r7's swap put the two morphology names where the pipeline's own vocabulary sits: **Morphology Qualification** on the program's stage-5 node (where `morph_qualified` v3 is computed; the roster branch reaches Validated Mapping through it, user-end), **Morphology Validation** on the user-end node of the homologs chain (the low gate + the user's final estimation). The hovers keep the published basis beside the estimation: the letters are the window rule's connectivity reading over `expansion/target_matches.csv` (top-3 rank_union ∪ top-3 jaccard: C 14 / D 6 + A 6 — what `24` read), the internal frame answers D 15 / B 5 agreeing 12/26, both frames kept never averaged, graded ready 12 / hold 14 |
| `data/TMVEV_pipeline_viz_series/README.md` | — | the series rules: naming, re-render commands, and that every chart is a **working figure by construction** |

Basis discipline: the charts *cite* published numbers (198/204, 213→196,
219→245, the 77→60+17 revalidation) in their hovers; the citable sources stay
`15`/`16`/`26`/`27` and the records — never the figure. Record:
`records/2026-10-04_tmvev-pipeline-viz-series/` (with both in-browser
verification screenshots and the two-head render-provenance check).


## 3. Which basis a count on these files carries

Every number below is the *same query* on the *same* `circadian_clock` population, differing
only by basis. Naming a count without its basis is the failure mode this section exists to
stop (`AGENTS.md` §9).

| Count | Basis | Where it comes from |
| --- | --- | --- |
 **242** | the §0 source population (21 FAFB types) | `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`, `cell_type == 'circadian_clock'` Neuron table: `data/clock_native/fafb_circadian_clock.csv` (`14`). |
| **212** | source-side clock neurons *claimed* by a male-CNS adopted flow | `analysis/02` — so 30 clock neurons are out-map members of in-map types |
| **219 / 207** | union of the exported CSV's `*_body_ids` **pool** columns (**MCNS / BANC** — measured 2026-09-29; the earlier ordering label here was inverted) | `mapping_*.csv` pool columns, parsed with `ast.literal_eval` (the cells are Python **set literals**, so a comma split fakes orphan ids); a pool answers "how many neurons do the involved types have" |
| **205 / 204** | pool union over the pair's flows, **disclosure included** (BANC / MCNS) | `flow_is_claimed`'s complement is disclosure |
| **198 / 204** | the **claim set** — adopted flows only (BANC / MCNS) | `analysis/02_clock_claim_set_bodyids.py`. Only this basis may back "the mapping maps X neurons" |
| **7** | male-CNS neurons that **two FAFB clock types validly map at once** — `s-CPDN3C`∩`s-CPDN3D` on 42274/94735/124307, `5th-LNv`∩`LNd_CRY+_ITP+` on the four `5thsLNv_LNd6` | `15`'s `valid_target_body_ids` (= `01`'s `all_valid_target_body_ids`), asserted equal to `03`'s curated-override roster; BANC's is 0. Not 10: `16`'s `mapper_ambiguous_neurons` counts *pool mentions*, and three of those ten are pool neighbours of the conflict, not parties to it |
| **245 / 196 settled** | the count of rows carrying **exactly one** FAFB clock type in `settled_type` — male-CNS 245 of 245 (34 from a curated pick, 211 from a sole named type) and BANC 196 of 196 (190 sole, 6 curated `SMP217`) | `data/clock_validated_expanded/*.csv` (`26`, `27`), rule in `16.settled_type()`. A **labelling** basis, not a claim basis: it is 245 even though the mapping claims 204, because the 26 `route_added` settle to `24`'s working allocation and the 6 BANC rows to a hand assignment. Where nothing has settled a two-type neuron the cell is **blank**, never a guess — measured 0 blanks on both tables today, and a naive first-token read would disagree with 5 male-CNS rows |
| **196** | BANC's **validated population**: `16`'s 213 minus the curator's 17 revalidation failures (`f`/`s`/`x`); its reach-side count is 190 and its claims **181** | `analysis/27_banc_validated_196.py` → `data/clock_validated_expanded/BANC_validated_196.csv`. **This does not replace the 198 row above**: `15`/`16` are untouched, and a caption saying "BANC maps 198" cites those, not this file |
| **181** | the claims that survive the revalidation — 198 − 17, all 17 having been `claimed` | same table; per-row codes and definitions in `records/2026-10-03_type_mapper-banc-validated-196/run_manifest.json → removed_rows` |
| **245** | the **route population**: 204 claim + 15 pool-only + MCNS `CB4091` (20) + `SMP217` (6), and exactly the closure of its 42 MCNS types | `_plan/plan-mcns-clock-route-to-banc.md` §0 — the request's "255" is not reachable from any committed export. Now a neuron table: `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (`23`), whose closure check is `245 = 219 ∪ the 26`, 0 in either difference, against the MCNS→FAFB cell's own 42 `query_types`; and a published table with the allocation on it: `data/clock_validated_expanded/MCNS_validated_245.csv` (`26`), same 245 ids, `16`'s eight columns plus the derived `settled_type`, the 26 carrying a `custom_annotation` letter while `fafb_mapped_type` stays blank — **so 245 is a population basis, never a claim basis: the claims are still 204** |
| **107 / 101 of 242** | FAFB neurons the **reverse** route reaches: 107 with a verdict row, 101 at the verified tier | `MCNS-to-FAFB/TM VEV/…/validation/validation_results.csv` — all 107 are inside the 242, across all 21 clock types |
| **204 vs 219 in one run** | the MCNS→FAFB `family` cell scanned **204** sources (claim basis) while `set_coverage.source.total_queried` says **219** (pool basis) | same run folder — `CB4091`/`SMP217` (26 neurons) were excluded at stage 1 with `empty target pool`, so neither basis is 245 |
| **198(39) vs 205(42)** | BANC claim vs evidence reach, in types (`docs/AUTO_TYPE_MAPPING.md`, "Evidence reach (all flows)") | the reason `figures/type_mapper-mapping_graph-*.html` is labelled reach: the three reach-only types (LMTe01, LTe71, CB3767) are exactly 7 of the nine A−B neurons |
| **162** | BANC's own `Class == 'circadian_neuron'`, a different label in a different volume | `analysis/08` — never comparable to 198 without the A/B set arithmetic |
| **133** | BANC `Sub Class == 'DN3'` — a **column**, exact match. `contains('DN3')` would return **145** by sweeping in `APDN3` (12) | `analysis/08`, printed as `DN3_subclass_values` in its manifest |
| **64** | set **D**, the 14 conventional clock `type` names in `user_data/banc_clock_type_set.csv` — a **curation**, not a BANC label. ⊆ A (D−A = 0), ∩ C = ∅, and it adds 0 to A∪B∪C | `analysis/08`; per-name counts in its manifest's `curated_D_by_name` |
 **213** | **A ∪ C** — the widest BANC clock basis this repo publishes (A∪B is 207). Equals A∪B∪C, because **B ⊆ A ∪ C**: the mapper's 198 claims split 153 / 45 between BANC's `Class` and its `Sub Class == 'DN3'` | `analysis/08`'s membership table row count; `banc_native_annotations.csv` partitions it as DN3 133 / DN1p 27 / *(no Sub Class)* 18 / APDN3 12 / LNd 12 / LPN 7 / DN1a 4, of which **51 carry no `Class` at all** Now also a neuron table: `data/clock_native/banc_clock_annotated.csv` (`14`), whose four-criterion union is the same 213. Deck pages 5–6 (`21`) draw it as BANC's column basis and carry the split on the page: **198 claims + 7 evidence_reached + 2 pooled + 6 hand-assigned `SMP217`**; the 213 may be cited as "BANC calls these its clock neurons", never as what the mapping maps — that is the 198 row above. |
| **52** | set **M**, the 10 male-CNS conventional clock `type` names in `user_data/mcns_native_clock_types.csv` — the only definition available, since male-CNS carries no clock value in any of its 53 local index columns **nor in any of the 50 the NeuPrint server reports** (per-cell scan over all 176,422 neurons, 2026-09-30, which also found the server's data identical to the index cell for cell). All 52 are inside the 204 MCNS claims (M−B = 0) | `analysis/13_mcns_native_clock_sets.py`; same population as the adopted `plot-3d_MCNS_native_clock_*` scene — neuron table `data/clock_native/mcns_native_clock.csv` (`14`), which carries the separated FAFB names |
| **152** | the 204 male-CNS claims **minus** M — the mapping's reach beyond the conventional nuclei | `13`, panel `B_not_native` |

Also: `matched` is a target-side pool `category`, `best` is the mutual-best count in
`pair_summary.csv` (artifacts older than 2026-09-24 use the old naming); and a pool is never
a claim set.

## 4. Live records

`records/README.md` is the chronological index; this is the artifact each current record
certifies. A record whose provenance says `drocat_dirty: true` is **working, not quotable**
(`AGENTS.md` §5) — as of 2026-09-29 that is still every render-derived artifact here, because
the queue ran against DROCAT's live worktree.

| Record folder | Certifies |
| --- | --- |
| `2026-09-28_type_mapper-baseline/` | the `01` mapping exports and the 242/204/198 claim sets |
| `2026-10-02_type_mapper-baseline/` | `01` on **two route scopes** (`--scope FAFB-to-MCNS=full`), DROCAT `8dcba41` and **clean**, so quotable: BANC curated 42 rows · 39 claimed flows · **198** claimed · 205 pool (basis unchanged), male-CNS full 51 · **230** claimed · 44 types vs curated 43 · 204 · 40 on the same head. Carries the `+26/−0` target-side superset finding, the one source neuron full-map *loses* (212 → 211), the `curated_export` guard with its synthetic-folder demonstration, and the **23 → 0** BANC-ambiguity drift between the pinned generation and today's — which `15`/`16` re-ran byte-identical, so nothing published moved |
| `2026-10-02_type_mapper-baseline-20261002_234058/` | **the re-baselining**: today's curated exports become the published basis for `15` (BANC 42 pairs · 198 · 207; MCNS 43 · 204 · 219), with the pair-by-pair delta against 09-28 measured before switching (2 disclosure rows out, 0 changed counts, pool universe identical), `16`'s tables order-independent identical, and the fix for `01` writing two runs into one record folder. `drocat_dirty: true` (5 entries, none of the 48 modules the run imports) — confirmation on a clean head is seconds away, not a render chain |
| `2026-10-02_type_mapper-clock-profile-plate-full5/` | deck page 1 on the curated palette (`user_data/clock_neuron_palette.csv`), s-CPDN3 rows alphabetical, neuron alpha 0.6 / mesh alpha 0.02. 63/63 embedded pictures hash-match their cells; 21/21 rows aligned to 0.00 mm. **Not quotable**: `76777ad` dirty, and stage 04 started on `9004dda`, so page 1's pixels may span two trees |
| `2026-10-02_type_mapper-clock-population-pop2/` | deck page 2 (`pop2`): the same 21-type overlay, now reading its colours from `04.load_palette` so it cannot drift from page 1. `crop_bounds` identical to page 1's boxes, panels at exactly the plate's cell scale |
| `2026-10-02_type_mapper-banc-clock-sets-sets5/` | deck page 3 (`sets5`): the four BANC definitions (A 162 / B 198 / C `Sub Class 'DN3'` 133 / D curated 64) over **12 panels** at 90.00 × 28.79 mm, 6 rows × 2 — the two BANC definitions now partitioned in all three parts, `(A−C) ⊔ (A∩C) ⊔ (C−A)` = 80 + 82 + 51 = 213. 1231 s for 1205 neuron-draws = 1.02 s per neuron. **A grade regression to note**: `sets4` was the one render-derived page whose pixels were quotable (`df2e14e`, clean); re-cutting it here ran on a dirty tree, so page 3 is working again. `08` edits its own page in place, so a clean-head `08 --stamp sets6` re-grades it without touching pages 1–2 |
| `2026-10-02_type_mapper-mcns-clock-sets-mcns2/` | deck page 4: male-CNS set **M** (52, curated from 10 `type` names) vs the 204 claims — **M ⊆ B measured** (M − B = 0, B − M = 152), which is why the page has three panels and a name table rather than five. Re-rendered only because `05` rebuilds the deck; it now inherits `04.MESH_ALPHA` |
| `2026-10-03_type_mapper-banc-213-pages-banc213/` | deck pages **5 and 6** (`21`): the plate and the overlay re-drawn with BANC on its own **213**-neuron annotation (`16` = `14` = `08`'s A ∪ C, symdiff 0 proved before rendering) while male-CNS 204 and FAFB 242 stay page 1's and page 2's bytes. Geometry measured off page 1 to **0.004 mm**; 5 rows marked `*` (APDN3 7→12, l-LNv 5→6, s-CPDN3A 30→36, s-CPDN3C 20→22, s-CPDN3D 39→40) and 16 of 21 BANC cells byte-equal to page 1's because the 213 crop box came out identical. Column 269.3 s + overlay 245.1 s, everything else reused. **Not quotable**: `provenance.json` says `c50233e` dirty, and the two render stages ran earlier under `bda285c`/`c50233e` by DROCAT's commit times, so the chain spans trees |
| `archive/2026-10-02_pre-mcns2/records/2026-09-30_type_mapper-mcns-clock-sets-mcns1/` | the superseded page 4, **and the only copy of the male-CNS server re-verification**: cell-for-cell 0 differing cells across all 49 server-backed columns × 176,422 neurons, 0 clock hits in all 50 columns, and the working `neuprint.Client.fetch_custom` route |
| `2026-10-03_type_mapper-baseline-20261003_192339/` (+ `2026-10-03_mapped-clock-type-tables/`, `2026-10-03_native-and-mapper-clock-tables/`) | **the second re-baseline** and the tree move in one sitting: `01 --scope curated` on DROCAT `c50233e` for both targets, then `03 → 15 → 16 → 23` re-pinned onto the new export. The exports are **byte-identical** to the 10-02 generation (same SHA-256 both directions), so all four published tables came out hash-unchanged — 198/207 and 204/219, BANC 213 rows, MCNS 219 rows, route population 245 — and no deck page, plate or figure had to move. The run also carries the module-load proof that the one dirty DROCAT file on the mapper's import graph (`comparison_analyzer.py`) is edited only inside `_run_multi_threshold_replay`, which the mapping never calls. `drocat_dirty: true` either way (§5 grades the flag, not the call path) |
| `2026-10-03_type_mapper-mcns-clock-route-population-245/` | `23`: the **245**-neuron route population as one row per neuron, in `16`'s 8 columns — `claimed 204 · pooled 15 · route_added 26` (`CB4091` 20 + `SMP217` 6), 42 MCNS types, 52 `is_native`; `route_added` measured as "in no FAFB clock pool over 43 pairs" plus "one of the 2 `query_types` keys the MCNS→FAFB cell dropped from `set_coverage.source.per_type`". Same id set as the plan's 09-28 recipe, symmetric difference 0. Lives at `data/type_mapping/FAFB-to-MCNS/`, **not** inside `TM VEV/` |
| `2026-10-02_native-clock-annotation-tables/` | the three neuron tables in `data/clock_native/` (§2.6): FAFB 242, male-CNS 52 with the composite names separated, BANC 213 as the union of its four annotations — measured to equal A ∪ C exactly. Cross-checked cell-for-cell against `08`'s and `13`'s own exports: 0 differing |
| `2026-10-02_mapped-clock-type-tables/` | the two pair-level mapping tables in `data/clock_mapped/` (§2.7), then on the 09-28 pin at 44 pairs → BANC with **198 claimed** (207 pool), 43 pairs → male-CNS with **204 claimed** (219 pool), each equal to `03`'s claim manifest, and the finding that `mapping_status` is a derivation label rather than an adoption verdict |
| `2026-09-28_tmvev-ingest-tmvev-clock-matrix-20260928/` | the 8 ingested TM VEV cells, one `git_rev`, with the cross-day correction |
| `2026-10-02_native-and-mapper-clock-tables/` | the two per-neuron tables in `data/clock_native_and_mapper/` (§2.8): BANC 213 = claimed 198 · pooled 2 · evidence_reached 7 · not_mapped 6; male-CNS 219 = claimed 204 · pooled 15, 167 of them mapped-only. Tier boundaries verified against `03`, `10` and `08` neuron-for-neuron |
| `2026-10-02_profiling-smp227-connectivity-smp227_4/` | §2.9's connectivity readings, on a **clean** DROCAT head (`0f57036`, `drocat_dirty: false`) — the first quotable record in this thread, and it reproduces the dirty-head `smp227_3` byte-for-byte across all eight CSVs |
| `2026-10-02_profiling-smp227-morphology-morph1/` | §2.9's morphology readings, also `drocat_dirty: false`: two of its three instruments are excluded **by their own control calibration** (NBLAST 0/5 on D, cross-dataset 8/15 against a 1/3 floor), and the one that survives says B where `17` says D |
| `2026-10-02_flylight-adopt-ss36428-20261002_222902/` | the SS36428 LM reference adopted as the `5thsLNv_LNd` morphology-variant reference (§2.10): 98 files / 254,887,832 bytes with every SHA-256 matched across the move, the symlink back resolving, and the case-restoring rename re-verified after the fact |
| `2026-09-28_tmvev-scenes-relocated-20260928/` | `relocation_manifest.json` — 168 scene folders, 4.65 GiB, 0 dead links |
| `2026-09-28_type_mapper-flow_network-20260928_113705/` | shape A's bridge view + its tracked inputs |
| `2026-09-28_type_mapper-mapping_graph-20260928_113626/` | shape B's composed graph + its layout |
| `2026-09-28_type_mapper-banc-only-clock-neurons-nine/` | the nine A−B neurons, both mapper directions |
| `2026-09-28_type_mapper-cb4091-homolog-scene/` | the adopted FAFB scene, and why its label is not a mapper result. **Home changed 2026-10-03:** it now sits in the allocation pack at `data/processed/CB4091_SMP217_map_back_FAFB/scene_CB_homolog_candidates/plot-3d_…-CB4091_homolog_candidates/`, folder name unchanged so this record's `scene_manifest.json` still verifies all 14 SHA-256 at the new path |
| `2026-09-29_type_mapper-cb4091-homologs-mcns-to-banc/` | the adopted Find Homologs run, and that it is MCNS → BANC |
| `2026-09-29_type_mapper-mcns-native-clock-scene/` | the adopted male-CNS scene: 52 neurons / 10 clock-named types, all inside the 204 claim set — and that male-CNS carries **no** clock annotation column, so "native" is a curation, not a label |
| `2026-09-29_type_mapper-route-lookalike-scene/` | the 14 route-only BANC skeletons rendered, and that 3 of them are unproofread stubs (`render_extent.csv`) |
| `2026-09-29_tmvev-ingest-tmvev-mcns-fafb-20260929/` | the reverse route: 107 of the 242 clock neurons come back, and the two source bases (204 scanned vs 219 queried) inside one run |
| `2026-09-29_tmvev-scenes-relocated-20260929/` | the new run's 40 scenes / 0.59 GiB moved in; the direction-glob and prose-coupling breaks this exposed |
| `2026-10-03_type-mapping-tree-relocated/` | **not an analysis run** — the `git mv` of the whole `data/raw/type_mapping/` tree to `data/type_mapping/` (250 tracked files, 7.6 GB, one rename each), the `.gitignore` rules it forced (`data/type_mapping/*`, `archive/**/data/`), the 13 DROCAT symlinks re-pointed and verified 0-dangling from both sides, and the 148 path tokens + 11 `be.RAW` forms rewritten across 54 files. Same record covers the `clock_mapped`/`clock_native` folder rename (5 files) and proves both by re-running `15`/`16` with every digest unchanged |
| `2026-10-03_type_mapper-route-added-cpdn3-allocation/` | `24`: the 26 route-added male-CNS neurons allocated to an s-CPDN3 letter **on the user's own evidence rule** — the `Homolog · backward` union window (top-3 `rank_union` ∪ top-3 `jaccard`) says `CB4091 → C 14 / D 6`, `SMP217 → A 6`; the calibrated male-CNS-internal frame says `D 15 / B 5` and never C; the two agree on 12/26 and the record keeps both rather than averaging them. Includes the recorded aggregation self-correction (§7) and the precision table that shows why the internal frame's C answers are only 0.66–0.69 right |
| `2026-10-03_type_mapper-cpdn3-allocation-pack/` | `25`: the pack itself (§2.13) — 26 × 35 mapping CSV, both `24` readings and the morphology pair cache under `runs/`, the three superseded passes moved to `archive/2026-10-03_superseded-cpdn3-scratch/`, and the CB* scene adopted into `scene_CB_homolog_candidates/` with its 14 files re-hashed against `2026-09-28_type_mapper-cb4091-homolog-scene/scene_manifest.json` |
| `2026-10-03_type_mapper-mcns-validated-245/` | `26`: §2.14's table **as first published** (245 × 8) — the letters as `custom_annotation`, the claim set untouched at 204, each letter traced to `24`'s run bytes, and the `ready`/`hold` grade kept in the manifest because the CSV has no column for it |
| `2026-10-03_type_mapper-banc-validated-196/` | `27`: §2.15's table **as first published** (196 × 9) — the 17 `f`/`s`/`x` removals beside the 60 kept-on-their-definition neurons, each removal witnessed by the run's own `target_matches.csv`, 13 gates each demonstrated on a seeded defect, and the fragments measured short (median 102 nm against 647) and unscored. `16`'s digest re-verified unchanged after the write; the cell's own fingerprint is `dc24a1d` **dirty**, so the codes rest on a working-generation run |
| `2026-10-03_type_mapper-double-claim-column/` | why `fafb_mapped_type` printed **one** FAFB type where the mapper named two: `03`'s curated partition (intended) then `15` shipping only the selected bridge's pool, so `16` could only print the resolution and its own gate required it. `15` gained `valid_target_body_ids` plus a refusal tying its double claims to `03`'s override roster; `16` now unions the all-valid set in. No count moved (198/204 claims, 207/219 pool, 245 population, the 26 letters), BANC byte-identical because it has no double claim, so **no deck page was re-rendered**. Includes the `17`/`18` reader fix and its proof: three rebuilt tables byte-identical to the published 10-02 CSVs, and both rejected readings measured |
| `2026-10-04_type_mapper-cpdn3-allocation-pack/` | `25` re-published with two wrong sentences corrected: the pack README's "without adding a ninth column" (superseded by `settled_type`) and "`pack_manifest.json` hashes every file" — measured **69** digests over **85** files, the CB* scene verifying against the 09-28 manifest instead. Mapping CSV and both censuses unchanged (`18feda82…`), and `26`/`27` did not need re-running |
| `2026-10-04_type_mapper-mcns-validated-245/` | `26`'s second pass: the **ninth** column `settled_type` (245 × 9, `898f676f…`) — the rule, its four bases, why it lives in `16.settled_type()`, the measured 5-of-8 first-token disagreements, five gates demonstrated on seeded defects (including two code mutants), and what the column does *not* make the table: claims still 204, and the `ready`/`hold` grade still lives only in the manifest |
| `2026-10-04_type_mapper-banc-validated-196/` | `27`'s second pass: the **tenth** column on the BANC side (196 × 10, `88150edb…`) — 190 sole-named + 6 curated `SMP217`, 0 blank, and the finding that BANC has no multi-valued cell so the double-claim branch never fires there. Three refusals plus the case that must *not* refuse (clearing the 6 annotations leaves 6 honest blanks, basis `none`) |
| `2026-10-04_tmvev-pipeline-viz-series/` | §2.18's three hand-rendered flowchart generations in `data/TMVEV_pipeline_viz_series/` (per-file SHA-256 in `run_manifest.json`), the audit that corrected the user's sketch (four invented node names, three wrong dependencies), the four user interventions behind generation 02, the run-order serialization rationale, the roster-bypass decision, and the same-day review round that produced generation 03, overwritten in place three times at the user's instruction (finale split into `Validated mapping` / `Validated fills`; human-friendly names converged onto the pipeline's own terms — `Forward expansion`, `Backward matches`, `Morphology qualification`; two user-end verification edges; r3's topology: scan → Forward expansion directly, the roster path through Morphology, Homolog matches merged into Gap fill). No connectome data and no DROCAT pipeline call — the renders ran on a **clean** tree at both head reads (`8883cdd` → `d235e6c9`, the commit between touching nothing on the render import path), verified in-browser with screenshots kept in the record |

Superseded runs and process records sit in `archive/<date>_…/` mirroring their original path
(§3), and `.gitignore` has to match that nesting — `archive/**/data_raw/` (the single-level
`archive/*/data_raw/` once left 48 MB sitting as untracked candidates). `records/` holds the
newest only, so the table above is a 2026-09-29 snapshot: `records/README.md` is authoritative
and a new record folder can land here before this file is re-checked.

## 5. What is not in git

- The ignore rules are **prefix-specific**: `.gitignore` holds `data/raw/*`, `data/processed/*` and
  `data/type_mapping/*`, so those three trees are ignored with force-added exceptions. The four
  deliverable folders are *not* ignored and are tracked normally — `data/clock_native/`,
  `data/clock_mapped/`, `data/clock_native_and_mapper/` and `data/clock_validated_expanded/` (the
  small CSVs `14`, `15`, `16` and `26` write; `git check-ignore` exits 1 on all of them). Tracked
  exceptions elsewhere are force-added, small, and few: the per-neuron evidence CSVs above, the README
  files that label a folder's producer, and `user_data/`.
- Large run data still lives *in this repo*, ignored — `11` relocated 4.65 GiB of scenes and
  `06`'s ingest cores sit beside them; the 35 MB homologs run, the 11.9 MB CB* scene (since 10-03 inside the allocation pack at `data/processed/CB4091_SMP217_map_back_FAFB/scene_CB_homolog_candidates/`) and the
  **0.59 GiB / 40 scenes of the MCNS→FAFB cell** are the same pattern. Ignored ≠ unindexed: each
  adoption writes a per-file SHA-256 manifest into its record folder, and each `11` run writes a
  `relocation_manifest.json`.
- `data/raw/lm_reference/` is 254.9 MB of confocal MIPs and stays ignored; its run's summary PDF alone is 142,727,683 bytes, and only `lm_reference/README.md` is force-added, because the contract for what belongs in that folder is a text file a published call refers to.
- `data/type_mapping/full-map TM VEV/` holds the whole 2026-10-03 grid — **20.7 MB of result cores** (110 files, 0 hash mismatches, per-file SHA-1 in `records/2026-10-03_tmvev-grid2x2-staged/staging_manifest.json`) **plus 2.2 GiB of scenes** (84 folders across four cells, indexed by `records/2026-10-03_tmvev-scenes-relocated-20261003/relocation_manifest.json`) — and stays ignored. The cores are a **copy** of what DROCAT's disposable `local_data/tmvev-grid2x2-20261003/` still holds (so `06` can still ingest canonically from either side once #13 lands); the scenes are a **move**, with a relative symlink left at each queue path so DROCAT's own auditor still resolves them.
- Never commit a file over 100 MB; superseded material moves to `archive/`, never deleted.
- Per-adoption manifests: `relocation_manifest.json` (scenes, by `11`), `scene_manifest.json`
  and `homologs_manifest.json` (the two hand-adopted folders), `ingest_manifest.json` (`06`),
  `run_manifest.json` (`09`, `10`).
- CSVs written into this repo use `lineterminator="\n"`: a CRLF export shows as modified on
  every checkout and makes `06`'s refuse-to-downgrade gate unreadable.

## 6. Failures that are silent here (register)

Each of these produced a structurally valid file that no tool complained about, and is now
gated in the script named beside it:

| Failure | Gate |
| --- | --- |
| `report.html` copied without its `visualization/` → every scene link dead (21 links, 0 resolving, in all eight 09-28 cells) | `11` asserts each href resolves in the repo copy *and* through the symlink; run `06 → 11` as one operation |
| an ingested folder name carrying a mode label makes a **lexical** newness compare report every live run as newer, so nothing ingests | `06` compares the `YYYYMMDD_HHMMSS` stamp (`stamp_of()`), not whole names |
| a compose-only re-run flips `drocat_dirty` to false without earning it | §8 of `AGENTS.md`: grade the *renders*, not the deck |
| a layout re-save whose node set differs from the edge list's, silently drawing a different graph | `09` refuses on a node-set difference and on differing bytes |
| a no-op re-run minting a duplicate dated record folder | `11` returns before `new_record()` when nothing moved |
| a 900×900 viewport cutting wide arbors at both edges; `_compute_unified_crop_bounds` unpacked as PIL's `(left, top, right, bottom)` | `04`'s 1600×900 default + `05` refusing a cell whose content touches its frame, and `05`'s `check_geometry` |
| two panels holding the **same** neurons, or an **empty** one, drawn as a bare brain envelope — both read as a valid figure. Live here: `A ∩ D ≡ D`, `A ∪ B ∪ C ∪ D ≡ A ∪ B ∪ C`, `M ∩ B ≡ M`, `M − B = ∅` | `08.gate_panels` compares memberships and refuses before any rendering; `13` additionally proves the collapse it relies on rather than asserting it |
| a `belonged_set` chain that ends in a bare `else`: a neuron in neither A nor B was published as `A_only_native` while its own `in_A_native_circadian` said `False` | `08` now derives the code from the per-axis booleans (`ABC`, `C`, `D`), and re-checks the three A/B counts the sets2 record published |
| a preview caption silently drawn as hollow boxes: Pillow 11's `load_default()` is **Aileron**, which has no glyph for `∪ ∩ − —` and renders all four as one identical box — shipped in `figures/type_mapper-clock_profile_plate_3.png` as "A □ B" | `08.caption_font` asks a font whether two different operators actually draw differently, and only then trusts it; `ASCII_SUBSTITUTE` is the fallback, not the plan |
| a **claim basis printing one FAFB type where the mapper named two**: `03` partitions each double claim to settle it, `15` shipped only the post-partition claims, so `16`'s `fafb_mapped_type` read `s-CPDN3D` for three neurons that `s-CPDN3C` also validly maps — a structurally perfect table, tiers all correct, with the conflict nowhere visible, and `16`'s own gate *enforcing* the equality that hid it | `15` carries `valid_target_body_ids` and refuses if its double-claim set ≠ `03`'s override roster; `16` unions the two and refuses a multi-valued claimed row with no `custom_annotation`, a `not_mapped` row naming any type, or a valid target no pool mentions |
| a reader comparing that multi-valued cell for **equality** to a type: `17`/`18`'s sibling test found **no** side for the three widened probes (measured: sides B 2 / C 0 / D 0, and `correct_by_max` 4 `no` where the published table has 1) — a contrast that shrinks with no error. The other tempting fix, membership over the cell, is worse: the four double-named probes then sit on the C **and** D sides, so `vs_C` and `vs_D` average the same members and every `side` flips D→C. Neither raises | both take their sides from `claim_partition()` over `15`'s claimed ids (a partition by construction, and it refuses if it is not) and report the cell separately as `named_by_mapper` / `reached_by_fafb`. Proof, not prose: rebuilding the three tables from the stored 10-02 run folders gives **byte-identical** CSVs (`smp227_siblings` 15×26, `smp227_fafb_homologs` 6×23, `morph_siblings` 12×7); the recipe and both rejected readings are measured in `records/2026-10-03_type_mapper-double-claim-column/record.md` |
| a name in a curated list resolving to **0** neurons (BANC writes `DN1pA`, not `DN1p_A`; `Sub Class` has `DN3` **and** `APDN3`; male-CNS has `LN-DN2` but no `DN2`) | `08.curated_ids` refuses on a zero-row name and prints the per-name census; C is an exact `==` match with the `contains` candidates printed (`DN3_subclass_values`) |
| a grid formula that charges the gaps *between* rows but not the last row's caption — it planned a 14-panel page 7 mm past the page bottom and still reported numbers | `08.place()` returns `overflows` and both `08` and `13` stop before writing |
| **two deck pages sharing one slide part.** Re-running a script whose page is not last used to be refused; the obvious fix (drop the slide, append a new one, move it back) made python-pptx hand the new slide a partname another page already owned, so pages 3 and 4 both resolved to `slide4.xml` and the male-CNS page's content was gone. The file still opened, still had 4 pages, and every picture still hashed right | `08.own_slide()` edits the existing slide in place (shapes cleared, image rels dropped) instead of remove-and-append, and `08.check_deck()` asserts before every save that no two pages share a `part.partname` and every page has a title. Verified idempotent: two consecutive re-runs leave 4 distinct parts and page 4 byte-identical |
| **two runs, one record folder.** `01`'s record topic was fixed at `<producer>-baseline`, so the second run of the day overwrote the first's `run_summary.json` in a folder already committed with prose describing it — the mixed-scope figures vanished from the versioned copy while `record.md` still quoted them. Same class as `05`'s date-only `archive_superseded()` path | `01`'s record topic now carries the export stamp (`-baseline-<stamp>`), one folder per run; the two 2026-10-02 runs are separated again, each with its own summary |
| reading the mapper export's **`mapping_status` as an adoption verdict**: it is not one. `flow_is_claimed` (`src/comparison/mapping_visualization.py:73`) asks only whether the target type is in the decision's `mapping_target_types`, so a row labelled `valid_split_evidence` / `evidence_only` can still be adopted — measured, **139 of BANC's 198** and **152 of male-CNS's 204** claimed neurons sit on such rows. Taking the label for the verdict would understate the mapping by two-thirds of itself | `15` renames the column to `pair_derivation` in the derived table (the raw export keeps its own name) and carries adoption only in `claimed_neurons` / `claimed_body_ids`; the claim totals are checked equal to `03`'s and the write refuses on any unattributed neuron |
| a dataset id left implicit: DROCAT's tree carries `banc_v626` beside `banc_v888` and `male-cns_v0_9` beside `male-cns:v1.0`, so "BANC" or "MCNS" in a filename or a query can resolve to a release this article never used | the produced tables name the version in the filename (`fafb_clock_to_banc_v888.csv`, `fafb_clock_to_mcns_v1_0.csv`), every script docstring states the full id, and `AGENTS.md` §1 bans mixing versions unless that is the documented point |
| a **positional** palette: `04` sliced a 21-hue list by *sorted type name*, so hue assignment was an accident of alphabetical order — index 20 (`#000000`) landed on **s-LNv**, and the five DN1p neighbours came out red/purple/brown/pink/grey. Every cell rendered fine; only reading the plate showed a black nucleus and a family with no visual kinship | `user_data/clock_neuron_palette.csv` keys colour to the **type name**, and `04.load_palette` is the single reader (`07` calls it, so the population page cannot drift from the plate). It refuses a type with no entry, a black value, an empty cell, and one colour serving two types — all four measured firing on doctored copies. **The fix was a reassignment, not a redesign**: the same 20 hexes, walked so each family gets one contiguous run, with `#70883a` standing in for the retired black |
| a dataset-currency check that **"finds" 176,872 changes which do not exist**: string-diffing `neuron_indexes/male-cns_v1_0/neuron_index.parquet` against its NeuPrint source differs on 3 of 49 columns for serialization reasons alone — the server answers `somaLocation`/`tosomaLocation` as GeoJSON Points where the index keeps `[x,y,z]`, and sends `supertype` as `28708` against the index's `28708.0` | normalize both before reporting anything (extract the coordinate triple; compare numerically), then the measured result is **0 differing cells** across all 49 server-backed columns × 176,422 neurons, with identical bodyId sets. The recipe, the working client route (`neuprint.Client.fetch_custom` — the `/api/datasets` and `/api/dataset/<ds>/cypher` paths 404 for *every* dataset including `hemibrain:v1.2.1`, so a 404 there means the route is wrong, never that a dataset is gone) and the 0-hit clock scan over all 50 columns are in `archive/2026-10-02_pre-mcns2/records/2026-09-30_type_mapper-mcns-clock-sets-mcns1/record.md` |
| **a mode label that makes a different measurement look like a newer one.** `08`/`13` deliberately take `sorted(glob("mapping_…_*.csv"))[-1]` — the newest export — because a pinned stamp ages out silently. Once `01` wrote the route scope into the name, `…_full_20261002…` sorted **after** every curated file (`c` < `f`, and digits before letters), so deck pages 3 and 4 would have been recomputed on the full-map universe with nothing complaining, while `15`'s pins kept the published 198/204 and the two halves of the article quietly disagreed | `08.curated_export()` — the single selector `08` and `13` both use: keeps unlabeled (historical curated) and `curated_` files, drops anything containing `_full_`, **prints each drop**, and raises when nothing curated is left; `15` refuses a pin whose name carries `_full_`. Demonstrated on a synthetic three-file folder: plain `[-1]` picks the full file, the guard picks the curated one and logs the skip. The general rule: when a filename gains a *qualitative* label, audit every "take the newest" consumer, because name order is not time order |
| **a scene chosen by name rather than by existence.** `sorted(glob('plot-3d_*/'))[-1]` picked the per-neuron page for the by-branch export, because DROCAT names a scene after its FIRST layer label and `LPN--…` sorts before `excluded--…` (uppercase < lowercase). The export then reported exactly the profile count it expected — 34 — because it had re-exported the other scene's layers. Nothing in the count could reveal the substitution | `22` diffs the output directory around `plot_neurons()` and takes the folder that is new, then asserts the page's own `viz_layer_info.csv` holds this mode's layer count. Same family as `17`'s "DROCAT's folder name never carries the caller's stamp": **select a run's artefact by what appeared, not by what it is called** |
| **`06`'s cell key dropping a qualitative dimension.** Its key is `(direction, mode)` and `mode_of_live()` reads only `parameters.json["validation_mode"]`, so a queue that spans two `route_scope`s reads as two cells, not four: measured `06 --dry-run` on the 2026-10-03 grid printed `4 completed run(s) over 2 cell(s)` and picked **only the newer `full` stamp per direction** — the two `curated` cells would have been discarded without a word, and `archive_cell()` would have evicted the live 09-28 curated family runs as "the cells they replace", i.e. the published basis' evidence leaving `data/raw/…/TM VEV/` | Run `06 --dry-run` and **read the cell count against the run count** before any ingest; if they differ, a dimension is missing from the key and the queue must be homed outside `TM VEV/` until the key carries it — 2026-10-03 used `data/type_mapping/full-map TM VEV/`, §2.2; task #13. The same trap in its older form: two modes of one direction sharing a listing |
| **a TM VEV run folder that cannot say which `route_scope` produced it.** `parameters.json` carries 54 keys in the 2026-10-03 cells and *the identical key set* in their 09-28 twins — no key matching either `route` or `scope` — `grep -rl route_scope` over a whole cell returns no file, and the cell log never echoes the flag. Two cells differing only in scope would therefore dock to the same `(target, mode)` cell key and one would silently replace the other, which is the same class as the mode-label sort trap two rows above | The discriminator is `mapping/mapping_export.csv`'s two scope columns, added with `route_scope`: a curated cell reads `route_basis == {'direct': all}` with `via_mid` empty (cell 1: 39 rows × **34 columns**), while the 09-28 export is **32 columns and has neither**, so the check only exists on this generation. It is a *corroborating* check, not an identity: a full cell that happened to route everything directly would pass the curated test, so the scope must come from the launch record (`grid_summary.tsv`'s `scope` column) and `06`'s cell key must carry it — task #13, and plan gate 2 as rewritten |

## 7. How to check this index

DROCAT's cite checker reaches this repo, run from the DROCAT root:

```
python scripts/maintenance/verify_doc_cites.py --docs _clock_production
```

It walks every `*.md` here — this file, `AGENTS.md`, `records/`, `archive/` — asserts each
`path:LINE` cite resolves, and that the symbol named next to it is within ±3 lines. Measured
2026-09-29: **15 cites, 13 ok, 2 stale**, and both stale ones are in
`archive/2026-09-26_records-trim/…/record.md`, which states what the panel looked like on
2026-09-26 and is not rewritten (§3 append-only; the panel has since moved ~+300 lines). This
file contributes 3 cites and 0 stale.

The reason the count is so low is deliberate: rows above cite **symbols and grep-able strings**
for anything that moves — every `analysis/` script and DROCAT's hottest files. Bare `:NNNN`
cites are invisible to that checker (`CITE_RE` needs a path before the colon), so a new row
should name the function, not the line. Column-level meaning of a DROCAT run's own files is
still the run's `_UserGuide_please_read_me.html`; the toolkit-wide map is
`docs/ARTIFACT_INDEX.md`, whose §7 now points here.
