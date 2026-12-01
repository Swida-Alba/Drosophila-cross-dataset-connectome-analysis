# `clock-production` artifact index — exported file → script → DROCAT call → record

Lookup table for **citing a file this repo produced**. Paste any path (an exact run folder
is best) and this map resolves it to: the script that wrote it, the DROCAT symbol it drove,
the record folder that holds its provenance, and — for every count — which *basis* that
number is on.

This was §7 of DROCAT's `docs/ARTIFACT_INDEX.md` until 2026-09-29, when it moved here so the
toolkit's shipped docs carry no pointers into a repo that repo `.git/info/exclude`s. The
cross-repo fact stays over there: which DROCAT entry point each producer here uses. The
per-artifact rows live here, beside `AGENTS.md`.

**Two path spaces.** `clock-production/…` means this repo; an un-prefixed `src/…`, `ui/…`,
`scripts/…`, `docs/…` or `skills/…` is DROCAT-root-relative (the DROCAT root itself is
resolved only by `clock-production/drocat_backend.py`, never hardcoded — `AGENTS.md` §1).

**Cite form.** Anything under `analysis/` is cited by **symbol or grep-able string, not line
number** — these scripts are edited in place, and a stale number routes a reader to unrelated
code (the same rule DROCAT's index applies to its three hottest files). `<producer>` is
`clock-production/drocat_backend.py:47 PRODUCER = "type_mapper"`; record folders come from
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
| `<VOLUME>` | `BANC` / `MCNS` as the prefix of a **plain-named deliverable** in `data/clock_*/` — a file prefix, *not* a dataset version: the datasets are `banc_v888` and `male-cns:v1.0`, and a citation that says "MCNS" without its version is ambiguous beside `male-cns_v0_9`, which also sits in DROCAT's tree | `14`, `15`, `16` (`<VOLUME>_native_and_mapper.csv`), `26`, `27`, `29` (`<VOLUME>_annotation_breakdown.csv`), `31` (`<VOLUME>_annotation_tiers.csv`) |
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
| `clock-production/data/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/mapping_*[_<scope>]_<stamp>.{csv,html}` | `analysis/01_type_mapping_clock_baseline.py` (`_compute_type_mapping`, then `comparison.mapping_visualization.build_bridges_csv`; `--scope FOLDER=SCOPE` with `SCOPE` one of `curated` or `full`, which writes one mapper call per scope and labels every filename with it) | the §0 clock population's type-level mapping into both volumes, as the app's own exports. `01` also computes the **claim set on DROCAT's own rule** (`flow_is_claimed` + `mapping_pool_key`) and asserts the curated side against §3's published numbers. Current heads: BANC curated **42 rows · 39 claimed flows · 198 claimed · 205 pool union** (unchanged basis); male-CNS **full** **51 · 51 · 230 claimed · 230 pool · 44 types**, against curated **43 · 204 · 205→204 · 40** on the same head — full-map is a strict target-side superset (+26, −0) but *loses* one source neuron (212 → 211 of 242), so it widens by rerouting as well as by licensing |
| `…/type_mapper_results/mapping_flywire_FAFB_v783_{banc_v888,male-cns_v1.0}_20260928_005147.csv` (the `mapping_*_<stamp>` shape with **no scope token**, and no scope token means curated) | still pinned by `analysis/12_route_lookalike_scene.py`, and force-added because it is the only versioned copy of a generation DROCAT has moved past | what every **pre-2026-10-02** number rests on: `10`'s nine A−B neurons, `08`'s four BANC sets, deck pages 1–4. **Two generations on disk is a deliberate exception to §3's newest-only rule** — a pinned-by-name script is a live reader — and the row below says which file each consumer uses |
| `…/type_mapper_results/mapping_…_{banc_v888,male-cns_v1.0}_curated_20261003_192339.csv` (**the live basis**; it **replaces** `…_curated_20261002_234058.csv` — same measurement, today's head) | pinned by name in `analysis/15_mapped_clock_type_tables.py`'s `DIRECTIONS`; `08`/`13` take the newest *curated* file by name through `curated_export()`, which drops any `_full_` file and prints what it skipped | **Re-baselined again 2026-10-03** at the user's request ("curated mode of the current type mapper"), and the two generations are **byte-identical** for both targets — same SHA-256, 42/43 rows, identical pair sets, 0 columns differing cell-for-cell, `target_body_ids` union 207/219 on both. So the re-pin moved no count: BANC **42 pairs · 198 claimed · 207 pool**; MCNS **43 · 204 · 219**, and `03 → 15 → 16 → 23` re-ran with all four published tables hash-matching their pre-run digests. What the 10-02 re-baseline found still stands: against the 09-28 generation exactly two pairs left (`s-CPDN3A→CB3612`, `s-CPDN3D→CB1791` — the rival disclosure rows, each claiming 0 neuron), none added, 0 surviving pairs changed a count, and BANC's `mapper_ambiguous_neurons` **23 → 0** (§2.8). Provenance: DROCAT `c50233e` **dirty** (5 files); the one dirty file on the mapper's *import* graph is `src/comparison/comparison_analyzer.py`, and its only hunk is inside `_run_multi_threshold_replay`, which the mapper never reaches (`_compute_type_mapping` does not mention `ComparisonAnalyzer`, and `cross_dataset_type_mapper` does not import it) — §5 still grades the run dirty on the flag alone |
| `clock-production/data/processed/type_mapper-clock_profile_groups.json` | `analysis/03_clock_profile_groups.py` → `flow_is_claimed` + `mapping_pool_key` | the per-type **claim** groups (adopted flows only) feeding every figure; §3 keeps it untracked because `03` regenerates it |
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
| `…/FAFB-to-MCNS/TM VEV/plot-3d_<dataset>_<saveas>_<stamp>[-<topic>]/` (**the CB4091 one now lives at `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/scene_CB_homolog_candidates/` since 2026-10-03**) | **adopted by hand** (`os.replace` + a manifest; no script owns it) from DROCAT's `<output_root>/` | a standalone `VisualizeSkeleton` scene: 7 FAFB CB-types / 44 neurons. Its `…-CB4091_homolog_candidates` label is **not** a type-mapper result — `CB4091 → flywire_FAFB_v783` returns 0 flows, and those 7 types map to CB1379/CB1537/CB1789. Index: `records/2026-09-28_type_mapper-cb4091-homolog-scene/` |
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

### 2.3 Profiles, plate, deck pages (`04`, `05`, `07`, `08`, `13`, `21`, `28`, `38`)

**Deck order — the one place a page's position is written down.** `28` reorders the deck and drops the
pages the grid subsumes, so positions move when it runs; every row below cites a position from this map,
and a page is addressed by its title (`08.own_slide`'s key), never by its number. `28` also owns the
**front-matter wording**: it rewrites the head box of pages 1-4 into a one-line title plus a one-line
note, because python-pptx text boxes do not clip and `05`/`21`'s long provenance notes drew over the
first two rows of profiles (seen in a LibreOffice render, not in any preview canvas).

**The banc03 copies (2026-10-10/11).** The user set BANC's mesh alpha to 0.03 and had both decks
regenerated **as copies, not replacements**:
`figures/type_mapper-clock_profile_plate_banc03.pptx` (+ `…_banc03/{1..9}.png`) and
`figures/type_mapper-validation-expansion_banc03.pptx` (+ `…_banc03/{1..19}.png`) — rebuilt through
the full owner chains at the `-banc03` stamps, page maps identical to the tables below, BANC meshes
at `04.mesh_alpha("BANC")` = 0.03. The originals at the plain paths are byte-identical to their
pre-run state (30/30 SHA-256 against the pre-run snapshot). `records/2026-10-11_type_mapper-banc-mesh-alpha-0.03/`
is the summary record; its five-trap list (the line-mode banner, the per-column content threshold,
page 1's box as the follower crop, the set census, `52`'s same-alpha consensus) is the register for
any future mesh-alpha change. The crop threshold stays 12 for EVERY column (mesh-anchored — the
addendum records the neuron-only cut truncating the plate's BANC brains, caught 2026-10-11).

**2026-10-29 — BANC 197 and the 11th fragment (banc03 expansion copy).** Pages 11–19 were rebuilt
through `52` against `BANC_validated_197.csv`: **60 rows / 16 groups / 388 pictures**, BANC at mesh
alpha 0.03. The `BANC · DN3 fragments (borrowed)` group now has **11** members — the ten curated
unmatched fragments plus the validated-table exclusion CB3767 `720575941487532610` (`s-CPDN3C`,
`block-dorsal`, status `removed (validated fragment exclusion)`, read from the 198 provenance) — so
page 12 reads 11 neurons and page 18 12 neurons (the 11 fragments + SMP540). Pages 1–10 are
byte-identical (embedded pictures and previews); the deck is 43,381,985 B,
`a7367d5b3509…`. The first three pages remain `22`'s curator-22 review with **10** curated
fragments; the validated exclusion exists only in the crop-scheme group, not in the curator's
portrait grids. Previous deck + all 19 previews: `archive/2026-10-29_banc03-deck-197/figures/`.
Record: `records/2026-10-29_type_mapper-validation-expansion-banc03-197/`.

| Position | Title (first line) | Owner | Basis of its BANC / male-CNS content |
| --- | --- | --- | --- |
| 1 | *Circadian clock types across three connectomes* | `05` (header wording: `28`; cells annotated by `38`) | mapper claims — MCNS 204, BANC 198. Every cell carries its `left\|right` count (`38`, from `36`'s file) |
| 2 | *BANC's 213-neuron clock annotation plated on the 21 types* | `21` (header wording: `28`; cells annotated by `38`) | the **roster** basis: BANC's own annotation — 213 = A ∪ C — beside male-CNS's `16` roster — 219 = 204 claims + 15 pool-only. Only FAFB is page 1's pixels |
| 3 | *Validated clock populations plated on the 21 types* | `28` (cells annotated by `38`) | validated — MCNS 245 (`26`), BANC 198-verified (`27`+`35`), by `settled_type` |
| 4 | *Nine population snapshots: three bases, three volumes, one scale* | `28` | 3 bases × 3 volumes of overlays, at **1.6×** the plates' mm. Row gutters read 204/242/198, **219**/242/213, 245/242/**198**, and each panel is captioned `m neurons / k native types` — k counts the volume's OWN labels over the same id set (40/21/39, 40/21/43, 42/21/43), not the 21 FAFB rows the colours key to. Every one of those numbers is derived, never typed |
| 5 | *Left/right symmetry of the page 1-3 populations* | `38` | the nine dataset-x-basis populations of page 4 as a swarm: one point per type (21 per group), bar = mean, errorbar = +/- sd, swarms in the brain-mesh hues; data = `36`/`37`, figure per the user's SWARM_BAR_PLOT_SPEC (SVG text editable) |
| 6 | *BANC clock: its own annotation vs the FAFB mapping* | `08` | BANC's four definitions, 12 panels |
| 7 | *male-CNS clock: the conventional nuclei vs the FAFB mapping* | `13` | male-CNS curated M = 52 vs the 204 claims |
| 8 | *BANC clock annotation tiers: two partitions of its 213, one panel per row* | `30` | 12 panels, one per row of `BANC_annotation_tiers.csv`: 6 reuse `08`'s set panels by exact set equality, 5 draw the row's own neurons from 5 scenes (240 neuron-draws), 1 is BANC's `neither` = 0 drawn crossed. 2 x 6 at 91.4 x 28.99 mm = 1.85x page 4 |
| 9 | *male-CNS clock annotation tiers: typed, map-claimed, map-reached over 219* | `30` | 4 panels, one per row of `MCNS_annotation_tiers.csv`: 2 reuse `13`'s M and B − M, 2 draw from 2 scenes, none is a count panel. 2 x 2 at 91.4 x 53.19 mm = 2.596x page 4 |

**Gone from the deck, still on disk:** *Clock population, all 21 types overlaid* (`07`) and *BANC's own
clock population, 213 neurons overlaid* (`21`) — page 4 holds both, so `28` drops them by title. Their
panel files (`type_mapper-population-pop2/`, `type_mapper-population-banc213/`) are page 4's inputs, so
no content is lost; re-running `07` or `21` re-adds the page and `28` drops it again.
Since 2026-10-04 also gone: *BANC annotation breakdown: every count of 29 as one panel* and *male-CNS annotation breakdown: every count of 29 as one panel* — `30`'s own first pages, replaced by the tier pages above. `29`'s CSVs and its sets sidecar stay published (§2.16) and its 36 scenes stay under `data/raw/skeleton_profiles/type_mapper-breakdown-bd1/`, git-ignored; the deck bytes holding those two pages are in `archive/2026-10-04_superseded/140322/figures/`.

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `data/raw/skeleton_profiles/type_mapper-<stamp>/{FAFB,MCNS,BANC}/<TYPE>.png` | `analysis/04_export_clock_profiles.py` → `src/visualize_skeleton.py:837 export_individuals_from_html` | the 63 profile cells (21 types × 3 volumes), tube mode, 1600×900 at scale 2 |
| `figures/type_mapper-clock_profile_plate.pptx` + `_<n>.png` previews | `analysis/05_profile_plate_pptx.py` (geometry gate `check_geometry`, layout `plan_layout`) | deck page 1, the A4 portrait plate. A4 portrait exists nowhere in DROCAT, so `05` builds it with python-pptx from `04`'s PNGs |
| `data/raw/skeleton_profiles/type_mapper-population-<stamp>/<COL>/` + the grid's first row | `analysis/07_clock_population_panels.py` (same `export_individuals_from_html` route, `granularity='legend'`) | all 21 clock types overlaid into one profile per volume, at the plate's scale |
| `records/<date>_…-banc-clock-sets-<stamp>/banc_clock_set_membership.csv` (+summary, `banc_native_annotations.csv`, manifest) + deck page 5 | `analysis/08_banc_clock_sets_vs_mapped.py` | BANC's clock population defined **four ways** — A `Class` 162, B mapper claim 198, C `Sub Class 'DN3'` 133, D curated type names 64 — drawn as **12 panels** on a 2-column grid at 90.00 × 28.79 mm: the four definitions, then A∪C 213, A∩B 153, A∩C 82, (A∪C)−B 15, **A−C 80, C−A 51**, B−A 45, A−B 9. The last row is what makes the page close: `(A−C) ⊔ (A∩C) ⊔ (C−A)` = 80 + 82 + 51 = 213 = A ∪ C, asserted by `gate_panels` before any pixel is rendered. Membership table is 213 rows with one `in_*` column per axis and `belonged_set` as the letters it is in (`ABC`, `C`, …). `banc_native_annotations.csv` is the same 213 with only BANC's own three columns, sorted by Sub Class |
| `records/<date>_…-mcns-clock-sets-<stamp>/mcns_clock_set_membership.csv` (+summary, manifest) + deck page 6 | `analysis/13_mcns_native_clock_sets.py` | male-CNS has **no clock annotation**, so its conventional nuclei are the curated 10 type names = 52 (M). Three panels — M 52, mapped 204, mapped−M 152 — because `M ∩ B ≡ M`, `M ∪ B ≡ B` and `M − B = ∅` are measured collapses, and the gate refuses a duplicate or empty panel. The 4th grid cell is M's name-by-name FAFB claim table. No `proofread_share` here: male-CNS carries no `proofread` column |
| `data/processed/type_mapper-plate_cells_<stamp>/px_<COL>_<TYPE>.png` | `05` | the *resampled crops* the deck embeds — SHA-1 page-1 pictures against these, never against `04`'s renders |
| `data/raw/skeleton_profiles/type_mapper-banc213/{BANC,MCNS}/<TYPE>.png` + `type_mapper-population-banc213/{BANC,MCNS}/<COL>.png` + `data/processed/type_mapper-plate_cells_banc213/px_<COL>_<TYPE>.png` + deck page **2** | `analysis/21_banc_full_clock_pages.py` → `VisualizeSkeleton` + `export_individuals_from_html` (04's kwargs for the cells, 07's `granularity='legend'` route for the panel) | the plate and the overlay re-drawn with **BANC on its own 213-neuron clock annotation** instead of the mapper's 198 claims. Membership is `16`'s table, proved equal to `14` and to `08`'s A ∪ C (symdiff 0 on both) before any pixel, and partitioned onto the 21 §0 rows by `custom_annotation` else `fafb_mapped_type` (0 unassigned, 0 empty rows, 0 composite values). Five rows change: APDN3 7→12, l-LNv 5→6, s-CPDN3A 30→36, s-CPDN3C 20→22, s-CPDN3D 39→40, and carry `*` in the gutter with the split named in the note. male-CNS (204) and FAFB (242) are **page 1's and page 2's own bytes**, copied and hash-asserted, so 16 of the 21 BANC cells are also pixel-identical to page 1's and only the 5 changed rows differ (diff px >12: 7510 / 7085 / 3131 / 1087 / 263; the DN1pA control 0). Geometry is measured off page 1, not retyped: gate max delta **0.004 mm** (F 25.734, row 12.81, pitch 0.25, top band 13.0, gutter 34.0) |
| `records/<date>_…-banc-213-pages-<stamp>/banc213_rows.csv` (+`plate_manifest.json`, `run_manifest.json`) | `21` | the page's membership proof: 213 rows of `bodyId, fafb_row, instance, native_Class, native_Sub_Class, mapper_status, row_from, changed_vs_page1`. `row_from` says whether the row came from the mapper's mapped type or a person's curated assignment, so the six `SMP217` → `s-CPDN3A` neurons are distinguishable from the 198 claims in the table that backs the figure |
| `data/raw/skeleton_profiles/type_mapper-validated1/{MCNS,BANC}/<TYPE>.png` + `type_mapper-population-validated1/{MCNS,BANC}/BANC.png`, `data/processed/type_mapper-plate_cells_validated1/px_<COL>_<TYPE>.png` + deck pages **3 and 4**, and the **reordered deck** | `analysis/28_validated_plate_and_grid.py` → `p21.render_column` / `p21.render_overlay` (04's kwargs, 07's `granularity='legend'` route) | page 3 is the plate on the **validated** populations: male-CNS **245** (`26`: 204 claims + 15 pooled + 26 route-added) / FAFB 242 (`full5`'s bytes) / BANC **196** (`27`: 213 − the curator's 17 revalidation failures), every neuron placed and coloured by `settled_type` — re-derived through `16.settled_type()` over all 441 rows with **0 disagreements** and the basis censuses (curated 34/6, mapper-unique 211/190) reproduced. 8 gutters move and carry `*`. Same crop boxes as the pages beside it (male-CNS `[522,1252,965,2237]`, BANC `[615,1181,713,2551]`), so the scale gate holds page 1's mm to **0.004 mm**. Page 4 is the three bases × three volumes of overlays, **9 panels at 1.6× the plates' millimetres** (uniform, so the nine stay comparable with each other; 1 plate mm = 1.6 grid mm, stated in the note; rows 1-2 legitimately share the male-CNS and FAFB bytes, so 9 shapes carry 6 distinct images). Then the deck is reordered `1-4` = the three plates + the grid, `5-6` = the older pages; the two single-basis overlay pages (`07`'s and `21`'s, subsumed by the grid) are **dropped by title**; the head box of pages 1-4 is **rewritten** to one title line plus one note line, because python-pptx boxes do not clip and the long provenance notes were drawing through the first two rows of profiles; and all six previews are re-emitted |
| `records/<date>_…-validated-plate-and-grid-<stamp>/validated_rows.csv` (+`plate_manifest.json`, `run_manifest.json`) | `28` | the two pages' membership proof in one table: 441 rows of `volume, bodyId, settled_type, settled_basis, mapper_status, instance, fafb_mapped_type, custom_annotation`. `settled_basis` separates a curator's letter from the mapper's sole named type, so a plate can be read back to *why* a neuron sits where it does |
| `data/raw/skeleton_profiles/type_mapper-lookalike<N>/BANC/plot-3d_BANC_*/` + `data/processed/type_mapper-lookalike_sheet-<stamp>{,-tight}.png` | `analysis/12_route_lookalike_scene.py` → `VisualizeSkeleton.plot_neurons()` + `export_individuals_from_html` | the **14 route-only BANC skeletons** (what the FAFB→MCNS→BANC composition reaches that the direct route's 207 pool does not). Recomputes 245 / 79 / 207 / **14** from the exports and stops if any of the 14 is `circadian_neuron`. Per-neuron = per-**layer**: `granularity='body'` gives one image per layer (measured 8 for 14). Three views per neuron because a stub and an edge-on arbor are indistinguishable in one; the tight sheet crops at grey < 200 (the mesh sits at 241–255). `render_extent.csv` is the measurement: 5 of 14 are ≤ 146 px in every view and **3 of those are `proofread False`** (`LC17` carries status `TOO_SMALL`), so they are unassessable rather than sparse |

Page ownership: `05` rebuilds the deck with **one** page, `07` appends the population page,
`08`, `13`, `21` and `28` each replace only their own page(s) — so the order after any `05` run is
`05 → 07 → 08 → 13 → 21 → 28`, and `08`, `13`, `21` or `28` alone is safe to re-run. `07` refuses outright if a page
already carries its title (it can only append, so a re-run there would leave two population pages) — which
is also why `21`'s two titles start `BANC's …` rather than repeating page 1's or page 2's first line: that
guard is `startswith`, and a colliding prefix would block a future `07`.
`08`/`13`/`21`/`28` edit **in place** through `08.own_slide` — clear the slide's shapes, drop its image
relations, redraw — and `08.check_deck` then refuses any deck whose pages share a slide part. That
gate exists because the earlier drop-and-re-append corrupted the 4-page deck silently: re-running
`08` pointed page 3 *and* page 4 at `slide4.xml`, and the file still opened with every picture
intact.
`28` runs last and owns two things beyond its own pages: it **drops** the two single-basis overlay pages
(`07`'s and `21`'s) that page 4 subsumes, addressed by title and tolerant of their absence, and it
**rewrites the head box of pages 1-4** into a one-line title plus a one-line note. The second is not
cosmetic: python-pptx text boxes never clip, so `05`'s multi-line provenance note drew straight through
the first two rows of profiles on page 1 — invisible on every preview canvas that draws only the title
line, and caught only by rendering the deck through LibreOffice. The provenance each page already carried
is parsed forward from its own text, and the column headers are nudged to the bottom of the band so the
note cannot land on them.

### 2.4 Graph views (`09`)

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `figures/type_mapper-flow_network-<stamp>.html` + `data/type_mapping/bridges/type_mapper-flow_network-<stamp>/{_sankey,_heatmap,_xlsx,_guide}` | `analysis/09_bridge_flow_network.py` (shape A: a Net-Viz `plot-network_` run folder + edge list + layout) | the mapper's bridge **vocabulary** as one graph (5 dataset codes + 9 bridge columns, 44 edges). Direction-agnostic and every input `weight = 1`, so it is a schematic of the lanes — never a pair's mapping, never a flow quantity  Beside it, `figures/type_mapper-flow_network-20260928_113705-pptsafe.html` (1.94 MB) is the **same figure re-saved so it renders without a network**: measured against the tracked view the graph payload is identical (14 nodes, 44 edges, same edge-multiset digest `d66d1926c50d`, same baked positions), while the tracked file's 10 CDN `<script src=…>` loads (cytoscape 3.28.1, dagre, layout-base, cose-base, cose-bilkent, klay) are INLINED — 0 external references in the copy — which is what PowerPoint's embedded browser and an offline clone need. Two things it is not: not a second graph, and not `09`'s output (no script under `analysis/` writes a `-pptsafe` name; it is a save through DROCAT's own viewer, and that is why its page code is NEWER than the 09-28 export — 70 `waypoint` mentions against 0, the ring-selection overlays the current Net-Viz template carries, and a `<title>` of `Type Mapper Bridge Flow Network` where the tracked file still says `Neural Pathway Network - Selected Paths`). The earlier scratch of the same save (`_bowtest.html`: same payload, old title, also 0 external refs) was deleted 2026-10-05, so this is the one copy |
| `figures/type_mapper-mapping_graph-<stamp>.html` **with its arranged layout beside it** as `<same>-layout-bak.json` (`--layout-dest figures`, since 2026-10-05) | same script, shape B (`--network-html … --kind mapping_graph`) driving `src/comparison/mapping_visualization.py:3071 render_composed_mapping_html` | the panel's composed multi-pair view. Live figure: stamp `20261003_230026` — **103 nodes (FAFB 21, male-CNS 40, BANC 42) over 85 edges**, and those 85 are exactly `15`'s published pair tables (BANC 42 + male-CNS 43, 0 diff either side). Gate: the HTML's embedded node ids equal the layout's 103 keys, no diff — the only gate `09` can honestly run on the pair, because a view's embedded auto-layout agrees with its own saved layout on 0 of 103 positions |
| `figures/type_mapper-<kind>-<stamp>-layout-bak.json` | `09 --layout-dest figures` for the mapping graph since 2026-10-05; the flow-network one is a viewer re-save filed by `09`'s record | the arranged state a person left in the browser — the file that re-opens the graph **as seen**, since the exported HTML holds the auto-layout grid instead (x ∈ {0, 1200, 2400}, one column per dataset; y in multiples of 70). Measured in a browser: **0 of 103** positions match before an import, **103 of 103** after — through the bundle's `state` member, which is the only shape `applyNetworkState` accepts (the outer bundle moves nothing and raises nothing), and the legacy `layout` map agrees with `state.positions` on all 103. Index it in the run's record with the measured difference from the arrangement it replaces; `--layout-dest user_data` (the default) still writes it as a curated input, which is where shape A's bridge layout lives |

**`mapping_graph_` is drawn on the reach basis, not the claim basis** — see §3. Never caption
its type counts as claim counts.

**The 85-where-09-28-drew-87 difference is the curated re-baseline, not a type that left.** The 09-28
export drew the `s-CPDN3A`/`s-CPDN3D` × `CB1791`/`CB3612` **2×2 cross** of `valid_split_evidence`
rows; the curated generation keeps its diagonal (`A→CB1791`, `D→CB3612`), so a duplicate partner was
dropped, both BANC names stay on the graph, the node set is identical (symmetric difference 0), and
the only text that moved is those four nodes' hovers. Both curated generations (`20261002_234058`,
`20261003_192339`) give the same 85 edges — the figure cannot name its own mapping generation, so a
caption that needs the generation cites the pair table. See `§4` and the run record.

### 2.5 Curated inputs (`user_data/`, tracked by design)

`user_data/` is hand-made, read-only to scripts, and **committed** (index:
`user_data/README.md`). The rows that matter for citing an artifact's inputs:

| File | Why it is here rather than regenerable |
| --- | --- |
| `clock_plate_row_order.csv` | plate row order is curation, not a code constant; `05` refuses it if it names a type outside the §0 population or omits a plated type |
| `type_mapper_bridges_edgelist.csv` + `type_mapper_bridges_layout.json` | tracked precisely because **DROCAT cannot regenerate them**; `09` refuses the pair unless the layout's node keys equal the edge list's node set |
| `type_mapper_mapping_graph_<stamp>_layout.json` — **no longer here** (2026-10-05) | shape B's arranged state is filed **beside its view** instead, by `09 --layout-dest figures` (§2.4), and the 09-28 copy moved with its figure to `archive/2026-10-05_superseded-mapping-graph/user_data/`. Shape A's two bridge rows above stay curated inputs, because DROCAT can regenerate neither the hand-assembled edge list nor the arrangement |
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
| `data/clock_native_and_mapper/BANC_native_and_mapper.csv` (213 rows) | `analysis/16_native_and_mapper_tables.py` → `14`'s native table + `15`'s pair table + `user_data/banc_mapped_type_annotations.csv` + (since 2026-10-04) `user_data/tmvev_banc_unmatched_annotations.csv` | one row per BANC neuron, sorted by `fafb_mapped_type` **then the volume's own `type`** (so a FAFB type reads as one block of target clusters), with `is_native`, `mapper_status` and `fafb_mapped_type`; the volume's own annotation columns are filled from its index on **every** row, not only on native ones: **claimed 198 · pooled 2 · evidence_reached 7 · not_mapped 6**. `custom_annotation` holds **types only**: the 6 `SMP217` hand assignments (`s-CPDN3A`) plus the 6 types the curator verified by eye. The verdicts on mappings are the tenth column, `match_annotation`, with **22 tokens** written from `user_data/tmvev_banc_unmatched_annotations.csv` — `unmatched_fragments` 10 / `unmatched_excluded` 6 / `retyped_clock` 6, all on `claimed` rows. The curator's letters are only three (`f` 10, `x` 12, and `s` **retired** on the final 2026-10-05 pass, whose three rows became `x`), so **one letter writes two tokens**: `16.token_for()` gives `retyped_clock` to an `x` whose `human_verified_type` names a type of §0 and `unmatched_excluded` to one that names nothing clock-like. A consumer therefore reads `16.disposition_tokens()` (four values) and never `DISPOSITIONS.values()` (three, letter-keyed — it silently counts every corrected neuron as a rejection). The split is the point: a token alone settles nothing (basis `curator_invalidated`), a `retyped_clock` row settles on the human type (basis `human_retyped`) — `DN2`, `DN1pC`, `DN1pD` ×2, `s-CPDN3A`, `s-CPDN3D` — and `27` removes 16 and keeps 6. Four of the `x` rows were answered by a name **outside** the clock, tagged `(non-clock)` in the curated file (`SMP202`, `SMP531`, `CB0386`, `SMP344a`); those names are **not** written into `custom_annotation`, because a clock-type cell reading `SMP202` would state a clock assignment — they are published per bodyId in the run manifest under `human_verified_nonclock_names`. A token is not a type: `settled_type` returns blank for it (basis `curator_invalidated`) and `21` plates the neuron on `fafb_mapped_type` instead, which keeps pages 5–6's census exactly as published — except the corrected rows, which plate on the human type. **`21` now prints that list and files it in its census as `plated_on_corrected_type`, so this index no longer carries the per-row moves** (the render is pending, and a count quoted here would be the previous curation's). Digest `80dabfb4…` → `81023873…` with **17 differing cells, all in that column**; re-run 2026-10-05 to `a51c6865…` with **1 differing cell**, the re-code above, and male-CNS's table byte-identical (`fc11f0450eb4…` on both runs). **The live file is then hand-edited, not re-run: `69fdc75b4159…`** — three of its `custom_annotation` cells now hold a disposition **and** a FAFB type (`unmatched_excluded; DN1pD` on `720575941569161006`/`720575941442149071`, `unmached_excluded; DN2` on `720575941442027983`, that token misspelled), the first cells ever to carry both classes of this column. Measured against it: `16.build()` still runs (its both-kinds gate tests *exact* token membership, so a `;`-joined cell walks past it) while `16.settled_type()` raises on all three, `27` refuses naming them, `29`/`31` pass without asking what the two parts mean, and **a `16` re-run writes bare `unmatched_excluded` on all three — the assignments have no producer and no `user_data/` source yet.** Record and the two readings it forces: `records/2026-10-05_banc-human-verified-type-assignments/`. Two re-runs followed: the schema split (`1660648d2cd4…`, `custom_annotation` types / `match_annotation` tokens, which replaced that hand-edit by *deriving* both columns from the curator's file), and the curator's final pass (`33f14dc41c93…`, stamp `20261005_final_curation`): **13 cells over 10 rows** — 3 rows gain their corrected type and 3 keep one, all 6 turning to `retyped_clock`; 2 previously-uncoded rows and the 2 rows still carrying `unmatched_soma_location` become `unmatched_excluded`, and that token leaves the live file entirely (0 rows). Male-CNS's table is byte-identical across the pair (`ff427466ed6c…`). Record: `records/2026-10-05_banc-revalidation-final-pass/`. All 213 are native and **no neuron is mapped in that BANC does not itself call clock** — the six `not_mapped` are all `SMP217` (`Sub Class 'DN3'`, `Class` empty), the set the direct FAFB→BANC route never reaches, and the six that now carry a hand assignment to `s-CPDN3A` |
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
| `user_data/tmvev_banc_unmatched_annotations.csv` (77 rows) | the curator's hand codes, extracted from `validation/pool_categories_annotation.csv` inside the BANC curated cell of `full-map TM VEV/` | which of the 77 `pool_categories.csv → category == 'unmatched'` targets a person looked at, and what they called them — **with the definitions in the file itself** (`annotation_definition`): `f` fragments only (10), `x` wrong typing (12), and the blank that carries the other 55 meaning **fits the morphology of the branch** — **22 coded of 77** on the curator's *final* 2026-10-05 pass, which retired the letter `s` (its three rows are `x` now) and added a seventh `x`. `annotation_definition` was re-derived from the letter on that pass (7 stale cells rewritten, so one code means one thing in one file) and `verified_on` filled with 2026-10-05 on every row that carries a `human_verified_type`. **That column is what splits `x` in two**: 6 rows name a type of §0 (`DN2`, `DN1pC`, `DN1pD` ×2, `s-CPDN3A`, `s-CPDN3D`) and become `16`'s `retyped_clock`; 4 name a cell outside the clock with the tag `(non-clock)` (`SMP202`, `SMP531`, `CB0386`, `SMP344a`) and 2 name nothing, so all 6 are `unmatched_excluded`. `16.token_for()` is the one place that decides, and an *untagged* name outside §0 aborts the run rather than being guessed at. Keyed to `(branch, neuron)`, because `unmatched` is a verdict about a pair; a bodyId on two branches aborts the render. Carries BANC's own `Cable length (nm)` beside the export's `size`, which is how the `size <= 0` defect became visible. **A re-code edits both copies**: the annotation was *made* in the run folder's
`validation/pool_categories_annotation.csv` (22 columns, all 198 pool rows, no definition column — only
the letter lives there), and this file is its versioned extract plus the curator's words, so a letter
goes to both and the wording to this one only. Measured through `22`'s `(bodyId, branch, code)` gate at
77 = 77 with no difference either way, after both the `s`→`f` move and the 18th code, and again on the
final pass — 7 letters moved there (3 `s`→`x`, 4 blank→`x`), the run copy rewritten line-wise so only
that column differs, and the raw
`pool_categories.csv` stays `a061de544b56…` (§3) |
| `data/raw/skeleton_profiles/<producer>-unmatched-annot-<stamp>/BANC/plot-3d_*/` + `data/processed/<producer>-unmatched-annot-<stamp>/{portraits-<framing>/,bytype/,layers.csv}` + `figures/<producer>-validation-expansion[-<scope>].pptx` with `figures/<deck stem>/<n>.png` (the deck was **renamed on 2026-10-08** from `type_mapper-tmvev_unmatched-annotated.pptx` when `45` appended the male-CNS and SMP540 pages to it — the name is owned by `22.deck_path()`, and §2.30 is the appended half) | `analysis/22_tmvev_unmatched_annotation_scene.py` → `visualize_skeleton.VisualizeSkeleton` / `export_individuals_from_html`; the deck composes through `05.build_deck(prs=…, save=False)` + `05.preview_file` | the unmatched targets drawn as the run draws them, front view only (a side view of a fragment is still a fragment). `--modes` picks groupings: `per-neuron` (one layer per neuron, colour = annotation class), `per-type` (one aggregate layer per mapped FAFB type, colour = that type's plate hue from `user_data/clock_neuron_palette.csv`), `per-class` (one aggregate panel per **disposition token** — `16.token_for()`'s answer, so three panels on this population: `fragments only` 10, `wrong typing, retyped by eye` 6, `wrong typing, excluded` 6, coloured by `GROUP_HUE` and gated to partition the shown rows exactly), `class-by-type` (page 1's panels opened up: **one column per disposition**, one row per mapped FAFB type inside it, the row in the type's plate hue and the column heading in the group hue, each column gated to sum to the token counted from the rows rather than from its own labels), `grouped` (`{FAFB type} :: {disposition}`, the validator's own layer convention). `--framing full` keeps the exporter's whole-brain mesh frame, `content` crops to the arbor. One deck per scope, its pages in **`--modes` order** — since annot10 the order is a reading question, not a fixed "aggregate first": `per-class,per-neuron,class-by-type` puts each page under the one it opens up. Each aggregate page's title, note and manifest key travel with whichever grouping drew it. `22` reads BOTH copies of the annotation and refuses on any `(bodyId, branch, code)` disagreement, blank included. Current generation **`annot12`** — the axis moved from the curator's LETTER to the disposition TOKEN, because `16.token_for()` has split `x` since the final pass into 6 `retyped_clock` (kept, on a type verified by eye) and 6 `unmatched_excluded` (removed): one panel holding both drew kept and removed as one class, which is the figure arguing against the curation it reviews. The letter maps (`DEFINITION`/`CLASS_SHORT`/`CLASS_ORDER`/`CLASS_HUE`) are **deleted**, not shadowed — §9's own rule that a letter-keyed vocabulary in a consumer is a bug — and `group_of()` reads `16.token_for` through a lazily loaded `16`, refusing on any token this figure has no words or hues for. Deck `0943e51232cc…`, 3 pages / **39** pictures [3, 22, 14], **compacted so neither page stretches to fill A4**: three panels (10 `#d62728` / 6 `#17becf` / 6 `#7f7f7f`) at 150 × 49.53 mm with rows at 27.0 / 81.5 / 136.1 mm and content ending at **185.6** of the 287 mm band, three portrait grids on the full band (headings at 26.0 / 155.5 / 223.2 mm, captions leading `fragment` / `retyped` / `excluded`), and three breakdown columns **on the portrait page's own grid** (x = 12 / 75.67 / 139.33 mm, every cell 58.67 × 19.37 mm — the same placed box page 2 uses — caption under the panel, row pitch 31.37 mm, the 6 mm a caption needs, content ending at **176.85**). Page 1 had been handed `row_h = usable_h / len(rows)`, a formula from the 8-to-12-row days: with three panels each row got 85 mm for a 49.5 mm picture and every count passed while the page read as an empty figure with three pictures in it. The `(disposition, type)` rows went 12 → **14** because `s-CPDN3A` and `s-CPDN3D` now sit in both `x` columns — the letter space could not show one type kept in one half and removed in the other. The shared cell size is THREADED, not typed: `build_portrait_deck` returns the box it fitted into, `portrait_cell_box()` measures it out of the live deck when a run builds no portrait page, and `check_cell_equality()` reads both pages' placed boxes back out of the SAVED bytes and refuses past 0.02 mm (largest box, not modal, because a cell is aspect-fitted and a stub draws smaller on either page). A column heading is a non-clipping box like the header, so the builder gained a heading-size solver with a 7.5 pt floor plus refusals for a caption that would wrap onto its count and for a page that cannot fit its rows at the inherited cell size — "fewer rows per column, not a smaller cell"; the three headings sit at that floor, and the lever to raise them is shorter words in `GROUP_OF`, not a looser gate. `header_fits` refused twice (21.2 mm of 21.0; 24.7 mm of 22.0) and both captions were shortened rather than the gate loosened — the second took two tries because the string the gate scores is not the string the caller wrote (`build_portrait_deck` appends `| grid 3 x 4 per panel`, and the width it scores is the grid's `block_w`). **Grade: `e005a35` clean for both acts** — scenes `214049`/`214122`/`214220` all post-date that 21:30:11 commit, which is the only reason this generation exists: `annot11` rendered the same figure at `213004`, seven seconds BEFORE it, so its three scenes straddled a tree change and the recomposition overwrote its record's provenance; its pixels are **byte-identical** (22 portraits + 17 aggregate cells), which says nothing visible moved and still is not a certified tree. annot11's folder is at `archive/2026-10-05_superseded-annot11-render-grade/records/`, its deck at `archive/2026-10-05_superseded/214303/figures/`. What the split SHOWS: the cyan and grey panels look alike (long, branched, neuropil-spanning arbors) while red does not (specks and stubs) — the two `x` halves are the same evidence adjudicated in opposite directions, and only 6 of the 12 reach `35`'s validated table. Before annot12, **`annot10`** — the same **22** neurons and the same three scenes, now **three pages**, every one organised by the curator's two classes: `--modes per-class,per-neuron,class-by-type` draws the two class panels, then the 22 portraits as **two grids on one page** (`--portrait-order class`: `3 x 4` per panel, band 1 at 32.0–154.5 mm and band 2 at 164.5–287.0 mm, row 27.62 mm, one shared column count so a cell in either panel is the other's size, each heading painted in its class hue), then the 12 `(class, type)` rows as **two columns, one per class** (x = 12 and 111 mm, 34 mm label + a 50 × 16.5 mm panel, row 29.25 mm, last image bottom 280.6 inside the 287 mm band; 4 rows against 8, equal row height chosen over filling the page so a panel in either column stays comparable). Its deck `959110ed8933…`, 3 pages / **36** pictures [2, 22, 12]; `050fd7d94a90` (breakdown still one column), `e2548bad9992` (two portrait grids), `64a813cbea45` (two columns, old grade line) `8256c961b7c3` (slice fixed) and `959110ed8933`'s predecessor are this round's own passes, archived at `archive/2026-10-05_superseded/{203915,205145,205635,205703,210327}/figures/`; the last of those differs from the live deck in ONE text node (measured entry-by-entry: only `ppt/slides/slide2.xml`, and within it only the grade clause, which re-measured when DROCAT moved to `351d91c`), so no picture moved. Two things the round had to fix in itself: the `header_fits` gate it added referenced `top_band_mm` and `Pt` in a function importing neither — `py_compile` passes that, the build crashed on it — and `python -m pyflakes` then found a third (`ImageDraw`) in the new column builder before that page ever drew, which is the lesson (**a gate is code, and a syntax check cannot see an undefined name**); and the same gate refused a real overflow the next edit later (`the portrait page's header needs 24.7 mm of the 22.0 mm band`), so the caption was shortened rather than the gate loosened. The grade line is now two facts, because a `--skip-render` compose is graded on the tree that composes while these pixels belong to annot9's clean render: `pixels from the 20261005_203028..203156 renders, composed on DROCAT 351d91c clean` — the render's grade and the compose's are separate facts on the page, and the pixels are annot9's clean `2154785e` render either way (§5). Before annot10, **`annot9`** — the same **22** neurons, but the aggregate page is grouped by **what the curator found** rather than where the failure landed: two panels, `fragments only` (10, `#d62728`) above `wrong typing` (12, `#7f7f7f`), each drawn in its class hue at 150 × 49.5 mm, with the 22 portraits unchanged on `3 x 8` (`cc4ea849b464…`, 2 pages / **24** pictures). The new `--modes per-class` grouping is what argues the curation's own claim: the fragments are specks in the dorsal-lateral region while the wrong typings are whole arbors across the brain — the visual half of the 68–294 nm against 627–1,815 nm separation, and the reason `x` is a *different kind* of failure from `f` rather than a bigger one. It is also this deck's first **quotable** generation: DROCAT `2154785e` with `drocat_dirty: false`, a real render and not a recomposition (§5). The per-mapped-type page is not on this deck — `--modes per-neuron,per-type` draws it again, and `annot8`'s 8 type PNGs are still under its own run folder. Before annot9, **`annot8`** (`7e63906f4f8c…`) put the same 22 neurons whole-brain on a `3 x 8` grid, composed with `--skip-render` from its own fresh pixels. The population moved (18 → 22), so `annot7`'s stated `3 x 6` could no longer hold it, and `22` **refuses a stated grid it cannot fit on one page** — measured: `--grid 3x6 holds 18 cells, not 22 — widen the grid rather than spill onto a second page` — which is what forces the layout to be *chosen* rather than silently inherited. `3 x 8` and `4 x 6` both hold 22 in 24 slots; `3 x 8` keeps the three-column rhythm of every earlier generation, and measured out of the saved deck each portrait is 41.1 × 23.1 mm with **3.25 mm** clearance between a caption block and the next row on all eight rows (the last row holds 1 of 3). Page 1 is now **8** per-type rows: `LPN 1, DN1pA 1, DN1pC 1, DN1pE 1, s-CPDN3A 6, s-CPDN3C 3, s-CPDN3D 6, s-CPDN3E 3`; deck read-back 2 pages / **30** pictures / codes 10 fragment + 12 wrong typing / **10 captions carrying `[is …]`** — 6 a type of §0 (`DN2`, `DN1pC`, `DN1pD` ×2, `s-CPDN3A`, `s-CPDN3D`) and 4 the curator's `(non-clock)` answers printed verbatim (`[is SMP202 (non-clock)]`, `SMP531`, `CB0386`, `SMP344a`), which is the honest reading and a caption shape new to this deck. The scene's own layer labels carry the same words, and the render had to be real for that reason: `--skip-render` selects a scene by layer count, so once the captions began carrying corrections the labels changed too and an older scene could not be reused. `annot7` was the 18-neuron generation before the final pass (2 pages / 24 pictures / tally 10 fragment, 3 wrong soma, 5 wrong typing / 3 `[is …]` captions, DROCAT `6020293` dirty on a sibling's 6 files, none on `visualize_skeleton`'s 16-module import path). annot8's own grade is derived from `be.provenance()`: DROCAT `007b862c` with **`drocat_dirty: true`** again (2 files open, `src/comparison/mapping_validation_report.py` + its test; measured: only `scripts/RunMappingValidation.py` imports that module, so neither is on the renderer's path) — §5 does not grade *which* files, so these are working pixels, not a quotable figure. Supersedes `annot6` (same 18 neurons, no corrections in the caption; its deck at
`archive/2026-10-05_superseded/171305/figures/`) and `annot5` (17 coded); `annot4` (all 77, content crops) and `annot1`–`annot3` are in `archive/2026-10-03_superseded-unmatched-annot-{1,2,3}/`, their decks and the retired contact sheets in `archive/2026-10-03_superseded-unmatched-{decks,sheets}/`. **`annot5`'s deck was re-composed 2026-10-05 on the re-coded table** with `--skip-render`, so the pixels are still the 10-03 render and only the caption moved: `…682471` reads `fragment` in the fragment red where it read `wrong soma` in the soma blue, and takes the `f` slot of its plate row; `place_deck` reported `replaced a changed deck` because the page text and colour changed while no picture did. A `--skip-render` rebuild now **inherits the grid the live deck states in its own note line** (`3 x 6`) instead of re-solving it — measured on this revision, where the `--grid auto` default put the 17 portraits back over three pages and the deck's own text was the only record of the decision. Records: `records/2026-10-03_type_mapper-tmvev-unmatched-annotation-scene-annot{4,5}/`, `records/2026-10-05_type_mapper-tmvev-unmatched-annotation-scene-annot5/` (the recomposition) and `records/2026-10-05_…-annot6/` and `records/2026-10-05_type_mapper-tmvev-unmatched-annotation-scene-annot7/` and `…-annot8/` and `…-annot9/` and **`…-annot10/`** (the current figure; its record names the four layout asks and the two self-caught bugs). Decks: the 10-03 annot5 at `archive/2026-10-05_superseded/151631/figures/`, the three-page intermediate the grid guard replaced at `…/151645/figures/`, the 17-neuron annot5 deck that `annot6` superseded at `…/155050/figures/`, `annot6`'s 18-neuron deck that `annot7` superseded at `…/171305/figures/`, and `annot7`'s deck that annot8's render superseded at `…/192447/figures/` (digests measured: `523810f9214a…`, `e1b3d7899025…`, `eb13714dada9…`), and `annot8`'s deck that annot9 superseded at `…/201656/figures/` — filed there as `…-annotated 2.pptx`, and its bytes verify as `7e63906f4f8c…`, exactly the deck as it stood, so the " 2" is a name and not a second figure. The suffix is not explained by `22`: `place_deck` archives `path.name`, and the same " 2" pattern sits on two files in `analysis/` and on this deck's `~$…pptx` lock, so the likely cause is the app that had the deck open writing a conflict copy — **not measured, flagged rather than asserted**. What IS measured: PowerPoint held this deck open through annot8–annot10's early passes
(`~$type_mapper-tmvev_unmatched-annotated.pptx`, 19:42 → 20:22), and a save from that window writes over
whatever the script just placed at the live path; the lock cleared at 21:03 for this deck, and as of annot12 (21:42) the only `~$…` lock under
`figures/` belongs to `type_mapper-clock_profile_plate.pptx` — another session's deliverable, which this
run does not open. **The grid the deck now states is `3 x 4` per panel** (the portrait page's note line carries `grid 3 x 4
per panel`, and `stated_grid()` reads only the two numbers), so a future `--grid auto` rebuild inherits a
per-BAND grid — right for the two-grid page, and for a single-grid page it holds 12 of 22 cells, which is
exactly the case the builder's own refusal catches rather than spilling. The `4 x 6` grid annot8's first pass drew (`d46e1ef0c1ab…`) is archived at `…/192707/figures/` rather than left beside the live file (§3), and the choice between the two is recorded here because the note line only carries the winner |

**A hand annotation goes in as an added file, never as an edit.** `pool_categories_annotation.csv` sits
beside the export with all 21 original columns unchanged, and the raw export re-hashes clean against
`records/2026-10-03_tmvev-grid2x2-staged/staging_manifest.json` (28/28 files, 0 mismatches) — which is
also why `scripts/verify_tmvev_run_exports.py` still reports 0 FAIL on that cell: its schema registry
checks the files it knows.

### 2.12 The s-CPDN3 allocation of the 26 route-added neurons (`24`)

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `data/processed/type_mapper-cpdn3-allocation-<stamp>/{allocation.csv, calibration_pooled.csv, letter_precision.csv, connectivity_calls.csv, connectivity_calibration.csv, morphology_by_type.csv, morphology_calibration.csv, morphology_likelihood.csv, coherence_<TYPE>.csv, tmvev_evidence.csv, tmvev_evidence_previous_generation.csv, tmvev_cb_top1.csv, morph_pairs_long.csv, morph_nulls.json}` | `analysis/24_route_added_cpdn3_allocation.py` — imports `17`/`18` and rebinds their `SERIES`, so the instruments are `17`'s and `18`'s rather than a second implementation: `comparison.profile_comparator.ConnectivityProfileComparer` (`src/comparison/profile_comparator.py:10146`, `17.PARAMS` verbatim), `morphology_comparison.MorphologyProfileComparer` (`:187`) and `comparison.morph_cross_dataset.{fetch_source_skeletons:387, transform_queries:450, score_pairs:505, null_baselines:727}`, plus the `family` cells' own bodyId-level columns read directly | **Per the user's evidence rule** — the `Homolog · backward` union window (top-3 by `rank_union` ∪ top-3 by `jaccard`, from `expansion/target_matches.csv → backward_topN_union`, whose glossary also says `primary_source_type` is jaccard-first): **`SMP217` (6) → `s-CPDN3A`** unanimous across every instrument in every frame (pooled-likelihood margin 109–144, TM VEV `high` fill on all six, `primary_in_branch=True`, jaccard 0.255–0.431, internal coherence **0.377** vs any reference group's own 0.128–0.171), and it matches the curator's separate BANC-side decision. **`CB4091` (20) → `s-CPDN3D` 15 / `s-CPDN3B` 5, zero C.** The finding is a **frame split**: everything measured against FAFB's own annotated s-CPDN3 neurons answers **C** (TM VEV 13/20, cross-dataset morphology 12/20), everything measured inside male-CNS against the claimed blocks answers **D** (14/26) and **never once C**. Precision settles the direction — the internal frame's D answers are 0.80–0.94 right, its C answers only 0.66–0.69, because a known s-CPDN3D control is answered C **~44 %** of the time. Reuses `17`'s multinomial-likelihood scoring over pooled views; `MCNS morph_nblast` was **excluded** (0.24 against a 0.20 floor, 64 % of reads landing on C). **No claim set moved** — an allocation table, not an adoption; adopting writes `user_data/` and cascades `03 → 15 → 16 → 23` |
| `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/scene_CB_homolog_candidates/plot-3d_FAFB_CB1537_CB1789_etc5_20260928_223502-CB4091_homolog_candidates/` (sidecar read by `24`; `25` moved it here from `…/FAFB-to-MCNS/TM VEV/` on 2026-10-03, 14 files re-hashed, and `24` now resolves it by name under `data/`) | `25.collect_scene()` | its 7 FAFB types are `CB1379, CB1508, CB1537, CB1749, CB1789, CB1798, CB2021`, so the user's visual inspection **did** cover the two neurons whose TM VEV backward top-1 was a `CB*` (`68760→CB1798`, `71417→CB2021`). Neither is a clock neuron: `CB1798` is 2 neurons and `CB2021` 7, both with empty `cell_type` and 0 of the 242, and both top-1s are `in_branch=False` at fill level `advice` — §9's positional-window ranking shape, not a homology |

### 2.13 The packed deliverable (`25`)

| Pattern | Script → producer | Answers |
| --- | --- | --- |
| `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/{CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv, README.md, mapping_evidence/…, runs/, scene_CB_homolog_candidates/, pack_manifest.json}` (**85 files / 15.5 MB**: 71 / 3.59 MB of assembled content plus the adopted 14-file / 11.9 MB CB* scene — and now the single home of `24`'s outputs, since `runs/` holds the two published readings and the morphology pair cache while the three superseded passes went to `archive/2026-10-03_superseded-cpdn3-scratch/` mirroring their path) | `analysis/25_pack_cpdn3_allocation.py` — **computes nothing**: it assembles `24`'s two run folders into one deliverable folder and refuses if the assembled allocation disagrees with the run it read (row-by-row equality against `…-cpdn3_AtoE/allocation.csv`, plus both source hashes in the manifest) | **26 rows × 35 columns, one mapping CSV with its evidence per neuron**: allocation, grade, pooled log-likelihood margin, the five independent instruments' votes, the FAFB-facing and male-CNS-facing evidence, morphology scores per letter with null shares, rival letters, non-clock top match, a counter-evidence sentence, and `adopt`/`adopt_reason` per row (`ready` ×12, `hold` ×14) — and `fafb_type_by_window_rule` beside `fafb_type_by_internal_frame` with `frames_agree`, because the two frames disagree on 14 of 26. Its own refusals: a `CB*` may never reach `fafb_allocated`, and no allocation may leave §0's 21 clock types. It is idempotent because it resolves its inputs in order — `data/processed/`, then the pack's own `runs/`, then the scratch archive — so a second run reads the pack it made and reproduces the same 26 rows |

### 2.14 The 245-neuron population published with the allocation (`26`)

| Pattern | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock_validated_expanded/MCNS_validated_245.csv` (245 × **10**, `9084fe22cd9b…`) | `analysis/26_mcns_validated_245.py` — assembles `23`'s population, `16`'s values and `24`'s letters; queries nothing | **The route population as one row per neuron, with `custom_annotation` carrying the s-CPDN3 allocation and `settled_type` carrying the one FAFB clock type each neuron resolves to** — `SMP217 → s-CPDN3A` ×6 (32796, 39416, 55787, 79077, 99524, 103556), `CB4091 → s-CPDN3C` ×14 and `→ s-CPDN3D` ×6, i.e. the union-window frame, on the male-CNS-internal D/B split. Shape: `16`'s eight columns in `16`'s order — the original "no more columns than `MCNS_native_and_mapper.csv`" requirement, widened by exactly one on the user's 2026-10-04 instruction — plus the derived `settled_type`. `25`'s `ready` ×12 / `hold` ×14 grade is still **not** in the CSV but in `records/…/run_manifest.json → graded_rows`, and a letter quoted without that manifest is quoted without its strength. `fafb_mapped_type` non-empty on 219 rows and **0** of the 26 ⇒ **claims stay 204** (§9's bases are not merged: no `route_added` id appears in `15`'s `claimed_body_ids`); `settled_type` is likewise not a claim — on the 26 rows it repeats `24`'s working allocation. The 219 rows are `16`'s **positionally verbatim** in its own eight columns (the derived ninth is excluded from that comparison deliberately, or the gate would compare the table with itself) — and every letter is traced to `24`'s own `runs/<reading>/allocation.csv` (`fafb_window_call`, sha `7d72d218ee64…` / `a95f3a7ccfa5…`, both readings identical) rather than to `25`'s derived CSV, which was found to change bytes between its own runs (`588eca2f… → 18feda82…`) while its letters stayed put. `custom_annotation` holds 34 values, **two provenances in one column** by design: 8 from `user_data/` through `16`, 26 from `24`; the manifest says which row came from where. `settled_type` is filled on **245/245** (basis: 34 curated + 211 sole-named, 0 blank, because every multi-valued cell here already has a pick) and its rule lives in `16.settled_type()` so `26`/`27` cannot drift — **5 of the 8 multi-valued cells settle away from their own first token** (`11901`/`14633` → `LNd_CRY+_ITP+`, `42274`/`94735`/`124307` → `s-CPDN3D`), which is §9's warning made measurable |

### 2.15 BANC's clock population with the curator's revalidation failures removed (`27`) — re-pinned 2026-10-05 evening to **197 / 182** on the user's authorisation; `35` then extends it to the live **198-verified** table (§2.21)

| Pattern | Script → inputs | Answers |
| --- | --- | --- |
| `data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv` (197 × 11, `cf36f12f3e8a…`) — a WORKSPACE intermediate since 2026-10-05 evening (the user aligned the folders: one published validated file per volume; the copy that sat in `data/clock_validated_expanded/` is archived at `archive/2026-10-05_superseded-validated-197/`), superseding `BANC_validated_198.csv` (`48b9cd949100…`, now at `archive/2026-10-05_superseded-validated-198/data/clock_validated_expanded/`; the script moved with it — `git mv` to `analysis/27_banc_validated_197.py`; that 198 had itself superseded `BANC_validated_196.csv` (`88150edbdc1f…`, at `archive/2026-10-05_superseded-validated-196/data/clock_validated_expanded/`)) | `analysis/27_banc_validated_197.py` → `16`'s `BANC_native_and_mapper.csv` (213 rows) + `user_data/tmvev_banc_unmatched_annotations.csv` (77 dispositions) + the `family`/`curated` cell's own `expansion/target_matches.csv` as an independent witness | **213 − 16 = 197**: the 16 are the rejections nobody corrected — `f` fragments-only (10) and `x` wrong typing (6) of the **22 coded** in the curator's final 2026-10-05 pass (10 `f` / 12 `x`, the letter `s` retired; the census ran 9/4/4 through 10-04 and 10/3/5 on the morning re-cut) — because **6 `x` rows carry a human-verified type** (`DN2`, `DN1pD` ×2, `DN1pC`, `s-CPDN3A`, `s-CPDN3D`), and a correction keeps its neuron, settled on the human type; the other six `x` are exclusions (four answered by a `(non-clock)` name — `SMP202`, `SMP531`, `CB0386`, `SMP344a` — two unnamed), and the removal rule goes through `16.token_for()`, so a `(non-clock)` verification is a removal, which the old "is `human_verified_type` filled?" test would have kept by mistake. **All 16 were `claimed`**, so this table carries **182 claims where `16` carries 198**. The 55 rows with an empty code are **kept**, because their own `annotation_definition` says the miss is the ranking, not the trace — reading an empty cell as "unverified" and dropping all 77 is the wrong reading this gate refuses. Losses by FAFB row: `s-CPDN3A` −5, `s-CPDN3D` −5, `s-CPDN3E` −2, `DN1pC` −1, `DN1pE` −1, `LPN` −1, `s-CPDN3C` −1, **`s-CPDN3B` 0 of its 16**; 43 BANC types both sides, none emptied. Codes corroborated by BANC's own index columns, not just by eye: fragments are 68–295 nm cable (median 104 vs the kept set's 647) and all 10 carry **no** ranking columns, and one has a negative published size. An 10-04 re-run after `16` began carrying the disposition tokens left the then-196 file byte-identical (`88150edbdc1f…`) because the tokens sat exactly on the rows that table dropped. Joins on `(target_bodyId, target_type)` — the annotation's `branch_source_type` is the branch under consideration, not the run's `primary_source_type` (they agree on only 22/77). `settled_type` (same rule as `26`) is filled on **197/197**: 185 from a sole named type, 6 from the curator's `s-CPDN3A` on the `not_mapped` `SMP217` rows, **6 from a human-verified correction** (basis `human_retyped`, plated on the corrected type; those 6 are also the 6 rows that settle away from their cell's first token) — and BANC has **no** multi-valued cell, so the double-claim branch never fires on this table; a settled letter on those 6+6 rows is a hand assignment or an eye verification, not a claim. **Re-pinned 2026-10-05 evening on the user's authorisation** (the frozen 18-coded/3-corrected 198 held on the morning instruction): the final pass's delta and the four `(non-clock)` names are in `records/2026-10-05_banc-revalidation-final-pass/`, this run's manifest in `records/2026-10-05_type_mapper-banc-validated-197/run_manifest.json`; deck pages 3–4 and `28`'s BANC basis moved with `35`'s 198: rendered 2026-10-05 evening on stamp `validated2` (working figure — DROCAT dirty; quotable after a committed-DROCAT re-render) |

### 2.16 How deeply each volume annotates its own clock population (`29`)

| Pattern | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock_native_and_mapper/BANC_annotation_breakdown.csv` (50 count rows × 11, `96186d1313ee…`; `8fc0c6972fe0…` before the 2026-10-05 column split, `b02b7aaa8e19…` after it | `analysis/29_annotation_breakdown.py` → `16`'s `BANC_native_and_mapper.csv` (213) + `user_data/banc_clock_type_set.csv` through `08.curated_ids()` + `banc_v888`'s index for the two questions the roster cannot answer | **One row per COUNT, with the column test that made it in the row itself** (`block, label, rule, neurons, pct_of_population, n_type_names, type_names, group_labels, mapper_named, curator_coded, note`). Five blocks: `category` (the overlapping asks: Class 162, six Sub Class labels 133/27/12/12/7/4 + the 18 blank, fine typed 52, fine annotated 64, and `mapper_status` 198/2/7/6 kept beside them, never inside them), `combination` (the 8 exclusive cells **48 / 16 / 0 / 0 / 96 / 2 / 51 / 0**, summing to 213 with the "none of the three" cell 0), `tier` (the `type → Class → Sub Class` ladder **64 / 98 / 51**, 0 unresolvable), `residue` (the 8 ordered differences), `coverage` (what the roster cannot see). **The finding is a nesting**: `fine annotated − Class = 0`, so the name tier is a strict subset of the Class tier and the ladder has **two** steps, not three — all 64 named neurons also read `circadian_neuron`, and the only neurons with a name and no Sub Class are the 16 LNv ones. Fine annotated is the article's own formula (fine typed + `Sub Class ∈ {LPN, APDN3}`) implemented structurally — *a name not merely inherited from its Sub Class label* — and XOR-gated against the curated 14 so neither side can drift alone. Coverage: **143** of the 149 accession-named neurons are named by the **mapping** (s-CPDN3A–E 125, DN1pC–E 14, l-CPDN3 2, DN2 2) and **6** (`SMP217`) have no fine name from either source; no other BANC naming layer adds a *curated* clock name (the only two hits are hemibrain's `auto:DN1pA` on `SLP463` and `auto:LNd` on `aMe13`, both contradicting the mapper's own name for that neuron, and a curated one now refuses the run); BANC's own `status` flags 61 of the 213 (**`NOT_AN_DN` 6**, `UNROOTED` 6, `TRACING_ISSUE*` 21, `DUPLICATED` 1) and `proofread` is FALSE on 25 — trace quality, not annotation; and `DN1-l` (2) + `LN-DN1` (1) + `LN-DN2` (5) are clock-named in BANC but sit outside the population entirely, so this table cannot see them. Gates reproduce `08`'s published partition (162 / 133 / 82 / 80 / 51) and `14`'s basis (Class ∪ Sub Class{DN3,APDN3,LPN} == these 213 ids, set equality) before writing. Re-run twice more on 2026-10-05: the column split (`b02b7aaa8e19…`) and the curator's final pass (`96186d1313ee…`, **30 cells over 20 rows**, every one of them a `curator_coded` count, a coverage row or a note — no population count moved). The per-code census is counted out of `16`'s **token vocabulary** (`disposition_tokens()`, four values) and the roster column rather than restated, so it reads **10 fragments / 0 soma location / 6 excluded / 6 retyped clock**, the coverage rows move to **22 rejections** and **12 typed rows** (6 `SMP217` assignments + 6 corrections), and the rejection note carries the split inside `unmatched_excluded` — 4 of its rows name a type outside §0 (`CB0386`, `SMP202`, `SMP344a`, `SMP531`) and 2 name nothing — because `16`'s roster cannot hold those names and a reader of `29` would otherwise see one undifferentiated 6 |
| `data/clock_native_and_mapper/MCNS_annotation_breakdown.csv` (24 count rows × 11, `a01e28dc6258…`, byte-identical across both 2026-10-05 re-runs — the split-columns run changed it, the final curation did not) | same script, male-CNS side: `16`'s roster (219) + `user_data/mcns_native_clock_types.csv` through `08.curated_ids()` | **One inclusion chain, no residue**: 52 fine typed ⊂ 204 claimed ⊂ 219, and the exclusive cells read 52 / 0 / 0 / 152 / 15. `fine typed − claimed = 0` is gated, which is the article's claim made checkable, and `fafb_clock_type` is filled on exactly the 52 — the same neurons read from the FAFB side, **not** a second annotation. `census` gives the per-name counts of the 10 curated names (l-LNv 8, s-LNv 8, DN1pA 8, LNd_c 6, 5thsLNv_LNd6 4, LNd_b 4, DN1a 4, DN1pB 4, LPN_a 4, LPN_b 2) each beside the FAFB parents that claimed them; `coverage` carries the **8** multi-valued `fafb_mapped_type` cells and the curator's pick on all 8 (§9's first-token trap). No `tier`/`residue` block: the roster has no `Class`/`Sub Class` column, so with two sets the tier **is** the category. `13`'s 152 = the `claimed, no native clock name` cell here, reached from the other direction |

### 2.17 Every tier-ladder row as a panel (`30`)

| Pattern | Script → inputs | Answers |
| --- | --- | --- |
| deck **pages 7 and 8** of `figures/<producer>-clock_profile_plate.pptx` + previews `figures/<producer>-clock_profile_plate/{7,8}.png` | `analysis/30_annotation_tiers_plate.py` → `31`'s two tier CSVs and `data/processed/<producer>-annotation_tier_sets.json` + `08`'s/`13`'s membership CSVs and their raw panel profiles + the deck's own grid-page geometry | **One panel per tier row, one page per volume**, in the grid page's image grammar — and it **replaces** the two pages this script first built from `29`'s breakdown tables (2026-10-04, at the user's request: the tiers are the reading the article carries). The panel *aspect*, gutter, caption height and first-row top are **measured out of the deck** (grid panels MCNS 35.21 × 20.49, FAFB 41.17 × 20.49, BANC 49.41 × 15.67 mm; gutter 3.2; caption 6.0; first row at 24 mm) and the grid is solved for the **largest uniform panel that holds every row on one page**: **BANC 2 × 6 at 91.4 × 28.99 mm = 1.85×** the template, bottom 246.4 mm; **male-CNS 2 × 2 at 91.4 × 53.19 mm = 2.596×**, bottom 144.9 mm — the sheet's lower half empty by design, because the one larger alternative (a single column) needs 467 mm. Kinds, decided by the repo rather than by taste: **reused** where the row's bodyId set is *exactly* a set the deck already draws, matched against `08`'s and `13`'s own membership CSVs (**6 BANC + 2 male-CNS** — the ladder's `t0`/`t1` rows ARE `08`'s A, C, A∩C, A−C, C−A, A∪C and `13`'s M and B−M, so a tier page reuses far better than a category page did); **scene** for every remaining row — one DROCAT scene per DISTINCT set through `08.render_panel` (**5 BANC scenes = 240 neuron-draws, 2 male-CNS = 16**, alphas 0.2/0.45/0.7 graded by group size, each scene's `render_params.json` naming the alpha its pixels were drawn at so `--skip-render` cannot reuse a stale one); **diagram** for exactly one row — BANC's `neither` = 0, crossed and labelled 0 because the zero *is* the finding. That single diagram is the reason for the move: `29`'s page had **39 of 73** rows with no disjoint set to draw. Every caption's second line names the row's **partition** (`admission` / `granularity` / `tiers`) or reads **not a partition row**, so an overlapping `t0` count cannot be taken for a slice of 213, and the page refuses if a grouped set stops summing to the population. All image panels on a page crop through **one shared box** (BANC `[721, 610, 2538, 1187]`, male-CNS `[966, 517, 2236, 1257]`, 3200 × 1800 viewport, neither touching the frame). **Replacing, not stacking**: the two breakdown pages are dropped by their exact titles through `28`'s own `drop_pages` — imported from its module, because the page-drop rule lives in one file — and *after* the append, so `add_slide` is never handed a partname a dropped page still owns (`08.own_slide`'s measured failure). Before/after pictures are compared **per page keyed by title**: a drop-and-append moves indices exactly the way a reorder moved slide part names, and duplicate titles refuse the run. After the save the deck is gated to `before − dropped + appended` pages with no superseded title surviving — measured 8 pages, unique parts, pages 1-6 at 63/63/63/9/12/3 pictures unchanged — and the whole operation is idempotent (`reused: replaced true`, drop reports `already_absent`, 6 s, previews byte-equal). `28`'s `DECK_ORDER` lists both titles through `p30.TITLES`, and `30` re-reads that map on every run. **Not quotable** (`d235e6c9` dirty) for the 7 new scenes; the 8 reused panels inherit `sets5`/`mcns2`'s dirty grade |
| `data/processed/<producer>-annotation_breakdown_sets.json` (73 sets, 79 KB, ignored) | `analysis/29_annotation_breakdown.py` | the bodyIds behind every published count, so a consumer takes **the set** instead of re-deriving `29`'s rules from prose — the 06/11 contract lesson applied to a new seam, with `null` for the rows that have no set (aggregates and index-side counts) rather than an empty list. `30` read it until the plate moved to `31`'s tiers; it stays because it is the evidence behind §2.16's every number |

### 2.18 The TM VEV pipeline visualization series (`data/TMVEV_pipeline_viz_series/`)

Hand-rendered flowcharts of DROCAT's TM VEV pipeline — **not a DROCAT run and
not a data product**: no connectome data is read, and no count on these pages
is a data count. The only DROCAT code touched is the renderer
(`comparison.mapping_visualization._vispath_html` → vispath's
`VisualizePath._plot_cytoscape_network`, dagre left-to-right, round-square
nodes). Each generation is an edgelist CSV (`source,target,kind` — **no weight
column**: the 09-28 flow-network precedent), a self-contained render script
that carries the full stage names and the gating/advisory basis in the
node/edge **hover titles**, and the interactive HTML. Generation 03 carries a
fourth file, the viewer-exported **layout state** the render bakes back in
(`-layout.json`, §2.18's last row). The render scripts live
beside their deliverables at the user's instruction (2026-10-04), not in
`analysis/`, so they take no §7 row; the naming and re-render authority is the
folder's own `README.md`.

| Pattern | Script → DROCAT-side call | Answers |
| --- | --- | --- |
| `data/TMVEV_pipeline_viz_series/01_full_pipeline.{csv,py,html}` (10 nodes, 13 edges) | `01_full_pipeline_render.py` → `_vispath_html(layout="dagre", node_shape="round-square")` | the **full TM VEV pipeline** as audited 2026-10-04 against `src/comparison/mapping_validation.py`'s docstring: Type map, Conn scan, Morph, Tiers, Exp. bins, Gap fill, Out-map, Backward, Target matches, Pooling. Supersedes the user's `~/Downloads/TMVEV_pipeline_edgelist.csv` sketch, four of whose node names appear nowhere in the code and three of whose edges misstate dependencies (morphology scores the scan's rows; backward and out-map are parallel branches off the scan). The top-`rank_top_k` window, the AUC ≥ 0.65 self-calibration and the proposals-only fills live in the hovers |
| `data/TMVEV_pipeline_viz_series/02_production_series.{csv,py,html}` (8 nodes, 8 edges) | same renderer | the **BANC/MCNS clock production chain** on four user interventions: tiers merged into `Conn scan`, out-map into `Exp. bins`, `Pooling` removed (the production cells are `family`), and `Backward` → `Gap fill` → `Target matches` serialized **in run order** (stage 5d → 3b → 5e) into the finale `Validated pops` = `data/clock_validated_expanded/{BANC_validated_196, MCNS_validated_245}.csv`. One deliberate bypass edge `Conn scan → Validated pops` (roster): the finale is a JOIN — TM VEV evidence plus the mapper's 198/204 claim bases (15/16) plus each volume's own annotation — never a TM VEV product alone. Target matches' hover names the load-bearing fact: the union window (top-3 rank_union ∪ top-3 jaccard) over `expansion/target_matches.csv` is what `24` read to allocate the 26 `route_added` letters. Kept as the single-finale reading after the user's 2026-10-04 review split the finale (generation 03) |
| `data/TMVEV_pipeline_viz_series/03_production_series_reviewed.{csv,py,html}` + `03_production_series_reviewed-layout.json` (9 nodes, 8 edges + the baked view state) | same renderer, plus the `apply_on_load` bake imported from §2.20's library | **generation 03 — the user-refined chain, overwritten in place seven times; the current production-series figure, every node Title Case.** Final topology: ONE chain `Type Mapping → Connectivity Comparison → Forward Expansion → Backward Matches → Connectivity Candidates → Morphology Validation → Validated Homologs`, plus the roster branch `Connectivity Comparison → Morphology Qualification → Validated Mapping`. The review round split the finale into `Validated Mapping` (BANC_validated_198, 213 − 15 uncorrected rejections / 183 claims, plus MCNS's 219 mapper rows) and `Validated Homologs` (MCNS's 26 `route_added` rows, the candidates/gap-fill side; the CSVs straddle the split at row level and both hovers name which rows of which file they mean). r5's interpretation — the Validated Homologs are FINALLY validated by the user's morphology estimation after the TM VEV's own LOW morph gate (the Connectivity Candidates levels encode it, high = candidates passing the bars); the program end focuses on the connectivity candidates. r7's swap put the two morphology names where the pipeline's own vocabulary sits: **Morphology Qualification** on the program's stage-5 node (where `morph_qualified` v3 is computed; the roster branch reaches Validated Mapping through it, user-end), **Morphology Validation** on the user-end node of the homologs chain (the low gate + the user's final estimation). The hovers keep the published basis beside the estimation: the letters are the window rule's connectivity reading over `expansion/target_matches.csv` (top-3 rank_union ∪ top-3 jaccard: C 14 / D 6 + A 6 — what `24` read), the internal frame answers D 15 / B 5 agreeing 12/26, both frames kept never averaged, graded ready 12 / hold 14. **r8/r9/r10 (2026-10-05)** re-rendered it three more times as the curator revised the codes: r8 was a letter alone (10/3/4 over the same 17, `27`'s table byte-identical), r9 the 18th code plus **three human-verified types**, which is a different basis — the hover then read `BANC_validated_198.csv … 10 fragments / 3 wrong soma / 5 wrong typing coded, 3 of them re-typed by eye and so kept … 183 claims`, and `16`'s roster split the token into its own `match_annotation` column so a figure can tell a rejection from a correction. **r10 is the curator's final pass: 22 coded (10 `f` / 12 `x`, `s` retired) with `x` split into 6 `retyped_clock` + 6 `unmatched_excluded`, 4 of them answered by a `(non-clock)` name**, so the node states the frozen 183-claim file *and* the 197 rows / 182 claims `27 --dry-run` measures. The cable-length separation (`f` 68-294 nm / no ranking columns against `x` 627-1,815 nm / all of theirs) was **moved out of the edge hover into the `Morphology Qualification` node title**, because edge `title=` does not reach the rendered HTML (measured again on this generation: the node's string `627-1,815 nm` returns **1** occurrence in the rendered HTML, the edge hover's `627–1,815 nm` **0**) — a basis that lives only in `_render.py` is not on the figure. **r11 (2026-10-06) regenerated it on the current vispath network backend and carried the user's browser arrangement into the file.** The regeneration is otherwise a no-op — measured: 24,430 lines, exactly **one** difference, the viewer's `LAYOUT_STORAGE_KEY`, which the renderer mints from the render timestamp, so **a re-render silently strands whatever layout was saved in the browser** (the new key has nothing stored under it) while every picture still renders. `03_production_series_reviewed-layout.json` (`11f5b20f520d…`, the viewer's v2 network-state export) is now both the backup of that arrangement and a render input: the script gates it (`state.positions` ids equal the node set both ways, the legacy `layout` map agrees coordinate for coordinate, `edgeStyles` number the edges because they are keyed `edge_0..N` by element order — all four refusals executed, not just written) and bakes it through `apply_on_load`, **imported** from §2.20's `tier_ladders_render.py` rather than copied. Verified in the browser: `captureNetworkState()` round-trips to the backup on **29 of 29** keys (9 positions exact, 0.2-opacity colors, the `connectivity`/`morph` re-grouping, 90 × 40 nodes, black edges, flow routing, zoom 1.905), and a reader's own saved state still wins — measured by storing a +500 px / zoom-1 probe under the live key, reloading, seeing the probe, then removing it and seeing the baked arrangement return. `NODES`/`GROUPS` were NOT restated from the state: the table stays the topology-and-basis authority, the baked state decides only how the figure sits. HTML: stamp-normalized `ab1ed2951e24…` — the digest a re-render reproduces, since the raw bytes also carry the render's `LAYOUT_STORAGE_KEY` timestamp (as delivered it measured `0f64db0f1e97…`; the r10 file was `0eedc5981955…`) |
| `data/TMVEV_pipeline_viz_series/README.md` | — | the series rules: naming, re-render commands, and that every chart is a **working figure by construction** |
| `data/TMVEV_pipeline_viz_split/04_validation_expansion_split.{csv,py,html}` + `04_validation_expansion_split-layout.json` (11 nodes, 10 edges + baked seed) | same renderer, plus the `apply_on_load` bake imported from §2.20's library | **generation 04 — validation and expansion SEPARATED, expansion a standalone finding; a separate dir at the user's instruction (2026-11-10), the series keeps 01–03.** Validation lane `Type mapping → Connectivity verification → Morphology qualification → Validated homologs` (black-bordered, solid black edges); expansion `Source neurons → {Connectivity, Morphology} homolog finding → Candidates → Reciprocal comparison → Mutual best → Expanded homologs` (red-bordered, solid red edges), the two finales distinct (verified mapper claims vs de novo findings). Edge list = the user's `~/Downloads/edge_list_20261110_144922.csv` copied verbatim (keeps its uniform `weight=1`, a disclosed deviation from the series' `kind` column). Layout is the **user's saved arrangement imported 2026-11-10** from their browser-saved portable HTML (`~/Downloads/04_validation_expansion_split_20261110_160842.html`, `#vispath-portable-state`): two vertical columns (validation left, expansion right with a horizontal fork), 90° rotation, 80×40 nodes, expansion edges red solid; positions/styles preserved exactly, zoom/pan re-fit; supersedes the earlier constructed horizontal seed that extended `reference-layout-4-lanes.json` (kept beside as historical style source). Gate passes (11 positions both ways, 10 `edgeStyles` in element order). Framing verified headless (Chrome CDP) at 1600×900, baked `zoom 0.8335 / pan (330.9, 79.3)` (tall figure under the tall default ribbon), 0 page errors; capture `verify_gen04_validation_expansion_split.png`. Rendered on **dirty** DROCAT `14b0800e`, regenerated same day on `c8374433` (backend update; vispath.py on the render path still modified) ⇒ working figure, not quotable. Record `records/2026-11-10_tmvev-pipeline-viz-split/` |

Basis discipline: the charts *cite* published numbers (198/204, 213→198 as published and
197 as the final curation measures, 219→245, the 77→55+22 revalidation) in their hovers; the citable sources stay
`15`/`16`/`26`/`27` and the records — never the figure. Record:
`records/2026-10-04_tmvev-pipeline-viz-series/` (with both in-browser
verification screenshots and the two-head render-provenance check).

**Only the NODE hovers reach the HTML, measured 2026-10-05.** Three literal
phrases from the render script's `EDGE_TITLES` return **0** occurrences in
`03_production_series_reviewed.html` (`assembles the fill levels after the
labels`, `own rows, binned`, `ONLY path into the validated mapping`), while node
titles do (`Validated MAPPING results` is present, and its count revision
travels). So `_vispath_html`'s edge `title=` attribute is not wired to a tooltip
by the vendored template, and each page's own note — `hover any node or edge for
the full basis` — is true of nodes only; the edge basis currently lives in the
render script, which is why the scripts are committed beside their figures.
Not fixed here: the route runs through DROCAT's renderer or a different
`edge_labels` shape (§1), and the series' own record verified node hovers in a
browser, never edge ones.


### 2.19 The tier ladders themselves (`31`)

| Pattern | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock_native_and_mapper/BANC_annotation_tiers.csv` (12 count rows × 11, `cc6d5e84355b…`; `d170b6d6eaad…` before the 2026-10-05 column split, `fbec26a86422…` after it) | `analysis/31_annotation_tiers.py` → `16`'s `BANC_native_and_mapper.csv` (213) + `user_data/banc_clock_type_set.csv` through `08.curated_ids()` + `15`'s pair table read **only as a witness** | **Two partitions of the same 213 on two different axes**, and the file says which axis a row belongs to: a `group` name (`admission`, `granularity`) is carried in the sidecar, and only grouped rows may be summed. `t1` **admission**: **82** `Class ∩ Sub Class 'DN3'` / **80** `Class, not 'DN3'` / **51** `'DN3', no Class` / **0** neither — reproducing `08`'s A∩C / A−C / C−A and closing to 213, which is what "the two columns cover the population between them" means as a check. `t2` **granularity**: **66** annotated / **14** coarse DN1p / **127** coarse DN3 / **6** unmapped `SMP217`, disjoint, pairwise-emptiness gated, covering. Beside them four **ungrouped** `t0` admission counts (Class 162, `DN3` 133, `DN1p` 27, the two-column union 213) — an overlapping count and a disjoint one in one file, separated by whether the row may enter a total. Two of the requested numbers needed a correction the `rule` column now carries: **66 is not `29`'s 64** (it is the curated 64 ∪ the 2 `SLP463` rows whose `fafb_mapped_type == 'DN2'`, so the tier deliberately mixes an annotation with a mapping result, gated as `annotated == named + 2`), and **127 is not the column's 133** (it is `DN3` minus the 6 unmapped, which get their own tier so the four rows partition 213; gate `127 + 6 == 133`). "Coarse" describes **how the identity arrives** — a FAFB letter where BANC's own names stop at DN1pA/B or never ran — not the quality of the evidence: its `curator_coded` column counts the rows carrying a revalidation **token** in `match_annotation` — on the curator's final pass **18** of the 127 coarse DN3, **2** of the 66 annotated and **2** of the 14 coarse DN1p, while the 6 it prints for the unmapped `SMP217` tier are the curator's **types**, not tokens, which is exactly why that column may not be summed down the ladder. `27` is the table that acts on those, and **no tier count moved across the whole curation**: an `x` answered by a §0 type changes which column says so, not which tier the neuron sits in (measured across `d170b6d6eaad…` → `fbec26a86422…` → `cc6d5e84355b…`, the 12 `neurons` cells are identical) |
| `data/clock_native_and_mapper/MCNS_annotation_tiers.csv` (4 count rows × 11, `cb1f7e73f131…`) | same script, male-CNS side: `16`'s roster (219) + `user_data/mcns_native_clock_types.csv` through `08.curated_ids()` | **Three tiers partition 219**: **52** typed (`is_native == 'true'`, gated bodyId-for-bodyId equal to the curated name set, so rule and curation cannot drift) / **152** map-claimed (adopted by a FAFB clock flow, no native name — `13`'s B − M seen as a tier) / **15** map-reached (in an involved type's pool, not adopted). `29`'s nesting is what makes this a ladder rather than a Venn diagram: `typed − claimed = 0` and `typed ∩ pooled = 0`, both gated, so no "both" cell is needed and the three rows sum. The fourth row is a **nested count, not a tier** (ungrouped, never summed): **1** of the 15 pooled neurons — `105297` (`SMP227`) — has a `fafb_mapped_type` naming three letters at once (`s-CPDN3B;s-CPDN3C;s-CPDN3D`), settled by the curator's `s-CPDN3B` |
| `data/processed/<producer>-annotation_tier_sets.json` (16 sets, ignored) | `analysis/31_annotation_tiers.py` | the bodyIds behind each tier — which is what `30` draws its two pages from (§2.17), so the plate consumes **the set** rather than re-deriving a rule, exactly as it did with `29`'s sidecar. It also settles where the 5 declined `APDN3` neurons sit: in **`annotated`**, not `coarse DN3` — their `LMTe01`/`LTe71` names are in the curated set, so the decline is on the claim axis only |

**The 5 declined `Sub Class == 'APDN3'` neurons at bodyId level** (`31`'s manifest key
`declined_apdn3_witness`): `LMTe01` ×4 + `LTe71` ×1, all `mapper_status == evidence_reached` with
`fafb_mapped_type == APDN3`. **Yes, the FAFB → BANC mapping resolves them per bodyId — on the
expansion side.** Each has exactly one row in the `family`/`curated` cell's
`expansion/target_matches.csv` naming its own `target_type`, `primary_source_type` APDN3,
`primary_in_branch True`, a per-neuron `primary_jaccard` (0.238–0.343), `primary_rank_union`
positive on 2 of 5, a `backward_topN_union` naming up to four rival FAFB `APDN3` sources with their
ranks, `n_scanned` 137,871, and morphology similarity on 4 of 5 (`LTe71` has none). **What is
missing is an adjudication, not a resolution**: 0 rows in `validation/validation_results.csv` (223
adjudicated) and 0 in `validation/pool_categories.csv` (198 pool targets), not among the curator's
77 `unmatched` targets, and 23 appearances in `validation/examinees.csv` as
`ahead_target_bodyId` — rival ahead of other candidates, never a candidate with a verdict. `15`'s
pair rows state the same split in the published basis: `APDN3→LMTe01` valid **4** / claimed **0**,
`APDN3→LTe71` valid **1** / claimed **0**, `APDN3→APDN3` valid **7** / claimed **7**. A parse trap
found while measuring this: `15`'s id cells are `;`-joined while `01`'s own export writes Python set
literals, so a comma split on `15` returns 1 id where there are 4 — `ids_of()` accepts both.

### 2.20 The tier-ladder flowcharts (`data/clock_native_and_mapper/*_tiers.html`, since 2026-10-04; node names colon-less with the count trailing — `mapped 207` — since the same day's v4 label revision, the merged figure rendering `name`⏎`N`; v6 renamed the reach nodes to `BANC mapped`/`MCNS mapped`, v8 renamed the status nodes to `bodyId routed`/`type pooled` — all three HTMLs re-rendered current on 2026-10-05 after the DROCAT agent's SVG text-box fix (commit `6020293`: per-line label texts merge into one `<text>` with `<tspan>`s on export; acceptance check 15 texts / 35 tspans), on a committed, clean head — the renders' first)

| Pattern | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock_native_and_mapper/BANC_213_tiers.html` (10 nodes / 13 edges) + `BANC_213_tiers_edgelist.csv` | `tier_ladders_render.py` → the edgelist — the merged file's BANC chain verbatim since the v3 unification — + `31`'s `BANC_annotation_tiers.csv` and `16`'s `BANC_native_and_mapper.csv` (the count authorities) | The 213 roster as ONE bottom-up flow from the FAFB source (§0's 242, re-read from the parquet): `BANC mapped` **207** → claimed **205** + pooled **2** (+ `unmapped: 6` an orphan source **by meaning**) → finely annotated **66** / coarse DN1p **14** / coarse DN3 **133** → `"circadian_neuron"` **162** + non-`"circadian_neuron"` **51**. The v1 top-down reading (admission columns as sources, the 80/82/51 Venn cells, 31's t2 coarse-DN3 **127** tier) was superseded by the user's merged preference — its story lives in the hovers, in `31`'s table and in the archived edgelist, and the cross-tab gates still pin every 82/51/127 relationship |
| `data/clock_native_and_mapper/MCNS_219_tiers.html` (6 nodes / 6 edges) + `MCNS_219_tiers_edgelist.csv` | same script, male-CNS side | The 219 roster bottom-up: FAFB 242 → `MCNS mapped` **219** (the whole roster — no residue, unlike BANC's 6 unmapped) → claimed **204** + pooled **15** → finely annotated **52** + not annotated **167** (= 152 map-claimed + 15 map-reached; `31` keeps those apart, this node merges them, the hover says so). The same node name `bodyId-level claimed` carries a DIFFERENT basis here (the claim set itself) than on BANC (198 + 7 evidence_reached) — each hover states which, so the shared name cannot silently equate the two |
| `data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers.html` (15 nodes / 19 edges) + `MCNS<-FAFB->BANC_map_tiers.csv` | `tier_ladders_merged_render.py` → the user's merged sketch (structure authority) + `16`'s two tables, `user_data/banc_clock_type_set.csv` and the FAFB neuron-index parquet (the count authorities); optionally an ad-hoc `--layout <path>` — a TEMPORARY, user-side viewer-state export, never a repo artifact and never indexed, whose arrangement is baked into the HTML at render time (ids translated to current names, any non-translating id refusing the run) | BOTH rosters' ladders as ONE flow: the two per-volume chains joined at the shared FAFB source (whose two out-edges are why it is not flow-conserving), opening in the user's hand-arranged view (reach nodes renamed `BANC mapped`/`MCNS mapped` in v6; BANC band left→right, MCNS band right→left, zoom 1.437, wide node boxes, orange borders on both `finely annotated` nodes — auto-applied via the template's own `applyNetworkState`, which replaces the fit-on-load loop for this figure; the arrangement lives inside the self-contained HTML). Every node NAME embeds its count and is checked against re-measured truth, every weight against its measured cross-tab (the one correction the sketch needed: `claimed 205 → annotated 66` is **65**, because annotated = 65 claimed + 1 pooled — the pooled `l-LNv` row carries a curated name and the 2 DN2-typed `SLP463` rows are claimed), plus nine cross-tab identities. Two deliberate name collisions live in the hovers: `coarse DN3 133` is the t0 COLUMN, not 31's t2 tier (127 = this minus the 6 unmapped), and `bodyId-level claimed` is 198+7 on BANC but the claim set itself on MCNS |
| `data/clock_native_and_mapper/tier_ladders_render.py` (the family's LIBRARY + the two per-volume renders) + `tier_ladders_merged_render.py` (imports the library; adds the merged title/legend and the exhaustive-vocabulary gate) | shared vocabulary so the three figures cannot drift: `measure()` re-measures every count from `16`/the curated set/the FAFB parquet, `tier_cross_checks()` gates it against 11 published rows of `31`, `identity_checks()` pins nine cross-tab identities, and `NODES`/`BASIS`/`GROUPS` are the shared tables every CSV is matched against row-for-row; also owns the **fit-on-load injection v5** (v1 plain refit opened below the fold; v2's unconditional cap cornered an unsettled wide layout; v3's finite fires lost to the template's deferred re-fits, which keep firing ≥15 s — measured; v5 is a 30 s correcting loop with a shrink-only zoom cap panning the graph into the VISIBLE canvas: below the ribbon vertically, up to the Edit palette's left edge horizontally, which overlays the canvas' right ~270 px) | The gates keep the figures honest: every count re-measured at render time, the render REFUSES on any drift, and the edgelist CSVs are the structure authorities. NOT data products: working figures by construction, every number an annotated citation of §2.19/`16`/§0 |

### 2.21 The SMP540 verified addition (`32`–`35`) — the BANC mirror of the route-added chain

| File | Script → inputs | Basis |
| --- | --- | --- |
| `data/type_mapping/FAFB-to-BANC/BANC_clock_verified_population_214.csv` (214 × `16`'s ten columns) | `analysis/32_banc_verified_population.py` → the curation `user_data/banc_verified_additions.csv`, `16`'s BANC build (drift-checked equal to the committed 213), `15`'s pairs (44 scanned over claimed/pool/valid — 0 mention), the 77 dispositions (not among them), `27`'s table + manifest (not a removal, not a retyped survivor), `14` (`is_native=false`), the banc_v888 index (one row, `SMP540`, `Class`/`Sub Class` empty), the curated `family` cell as witness | **213 verbatim + 1 `verified_added`** (`SMP540` `720575941461367507` → FAFB `DN1pD`, appended last). The witness gate is the structural why: the cell's `target_matches` row exists with an EMPTY `pool_category` — seen, never pooled — and its backward top-1 is `DN1pD:720575940612153842` on BOTH branches (`DN1pD`/SMP537 `high`, `s-CPDN3C`/CB2568 `medium`). Claims untouched (198 in `15`/`16`, 182 in the 197 basis). The homonym rival reading (`fafb_nblast_match` → FAFB `SMP540`, a NON-clock type; `fafb_match` → `auto:SMP537`) is recorded in the curation, not dropped |
| `data/processed/type_mapper-smp540-map-back-20261005_194943/` (9 tables + `summary.json`) | `analysis/33_smp540_map_back_evidence.py` → all six BANC TM VEV cells (two globs — the full-map root has no `TM VEV` segment; direction decided by `parameters.json`, never the folder name), `24`'s window machinery with SERIES rebound to the 21 clock types, a filtered pass over `banc_v888_synapse_table.parquet` (per-neuron lookups, sound per §9), the runs' own morph scores + the CB4091 homolog run, BANC's index columns | Backward top-1 **unanimous** `DN1pD` (every branch of every cell); window call `DN1pD` 6/6 but **never strong** (best rank_union −0.3393 — the letter wins among the clock types, the rank never clears chance); connectivity `DN1pD` **rank 1 of 21** at cosine 0.9996 (probe: 2,557 partners / 4,001 synapses vs each type's pooled claims; LOO over the claimed five answers its own type at mean rank 1.6 — 2 of 5 controls answered `s-CPDN3C` first, which is what keeps rank 1 honest); morphology EXTRACTED not recomputed (§1). **`adopt: ready`** by `25`'s rule on these instruments, with 4 counter-evidence entries carried (window weakness, the homonym, the examinee branches, the weak CB4091 scores) |
| `data/processed/BANC_candidate_SMP540_map_back_FAFB/` (25 files) | `analysis/34_pack_smp540_map_back.py` → the evidence run + `user_data/banc_verified_additions.csv` + `32`'s population + the curated run's `plot-3d_FAFB_branches_DN1pD_20261003_012203` scene | The self-contained deliverable, assembling only: `SMP540_to_FAFB_DN1pD_mapping.csv` (1 × 40, every number selected and source-sha256'd), the nine evidence tables verbatim, the 13-file scene copy (20.5 MB, per-file sha256, original left in place — `viz_layer=4` is the probe beside `viz_layer=0` = its top-1 source), a README bounding the call, `pack_manifest.json`. Untracked per §3, like the CB4091/SMP217 pack it mirrors |
| `data/clock_validated_expanded/BANC_validated_198.csv` (198 × `27`'s eleven columns, `b54416237de9…`) | `analysis/35_banc_validated_plus_verified.py` → `16`'s committed roster (drift-checked) MINUS the removal set certified in `27`'s run manifest (input-sha gated) + the pack (letter traced to `33`'s run bytes by `evidence_run_sha256`) + the curation + `16`'s `settled_type()` re-derived over every row — the MCNS alignment: `26` composes the 245 from the roster, `35` composes the 198 from the roster, and the recomposed base must reproduce the archived 197 cell for cell (continuity witness) | **197 verbatim + 1 `verified_added` settled `DN1pD`** (basis `curated`, appended last): 182 claims + 2 pooled + 7 evidence_reached + 6 not_mapped + 1 verified_added = 198; settled census 185 `mapper_unique` + 7 `curated` + 6 `human_retyped`, zero blank. **The name is the frozen morning cut's name** (that table is archived at `archive/2026-10-05_superseded-validated-198/`); the two run manifests disambiguate. The grade lives in the manifest only (`adopt ready`). `28`'s `VALIDATED["BANC"]` re-pinned to these tiers; deck pages 3–4 drawn on this table — rendered 2026-10-05 evening on stamp `validated2` (working figure — DROCAT dirty; quotable after a committed-DROCAT re-render) |
| `data/clock_validated_expanded/BANC_validated_198_somaSide.csv` (198 × **12**, `a15ec89c0d14…`) | `analysis/75_banc_validated_soma_side.py` → the validated table verbatim + the `banc_v888` index's `Soma side` + `37`'s `BANC_unclassified_side_assignment.csv` + `36`'s page-3 symmetry rows | The validated 198 with one appended `soma_side` (`left`/`right`): **192** volume-annotated + **6** `37` skeleton-density assignments (`CB1770`/`CB1791` left; `CB3252`/`CB3192`/`CB2901`/`CB3508` right) → **101L/97R**, the deck's page-3 total. No `U` bucket. The per-type table equals `BANC_symmetry_per_type.csv` page 3 on all 21 types, and the original eleven columns are value-identical to `BANC_validated_198.csv` (`b54416237de9…`). The six inferred rows (node count, density, confidence; `CB3508` 0.0059) are in the run manifest; the index sha is pinned. The deck pages 1–3 fold five/six/all six unannotated neurons into their L\|R captions — see the run record |

### 2.22 Per-type left/right symmetry of the page 1–3 populations (`36`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `data/symmetry_per-type/{FAFB,MCNS,BANC}_symmetry_per_type.csv` (63 rows each: 3 pages × 21 types) | `analysis/36_symmetry_per_type.py` → `03`'s profile groups (page 1 claims), `21`'s plated-membership CSVs committed with the banc213 run (page 2 rosters), the published validated tables by `settled_type` (page 3); sides from each volume's own index — MCNS instance `_L`/`_R` (corroborated vs `somaSide`, 0 disagreements), BANC `Soma side` (the 6 empty-sided `SMP217` reported `unclassified`, outside every denominator), FAFB position x against the gap-found midline 531,828 nm (gap 143,608 nm; split 120/122; the `5th-LNv` anchor reported, not gated — v783 annotates 2) | `symmetry = |left − right| / (left + right)` per (page, type), `unclassified` excluded from every denominator; every (page, dataset) total gated to the published count (FAFB 242×3, MCNS 204/219/245, BANC 198/213/198). Page-3 standouts: BANC `s-CPDN3E` 10L/3R+1 (0.538 — partly today's removals), BANC `s-CPDN3C` 7L/12R (0.263), FAFB `DN2` 1L/2R. A symmetry figure, not a claim. Since `37`, the BANC file's 6 former `unclassified` neurons carry skeleton-density sides (`BANC_unclassified_side_assignment.csv`; 207/207 labeled agreement, CV mean 0.9906, the x-vs-label orientation fitted not assumed — it is INVERTED), so BANC reads 0 unclassified on every page; FAFB's side naming stays axis-relative (no labels exist to validate against — its symmetry VALUES are orientation-invariant). The statistics live in §2.24 |

### 2.23 The left/right counts on the plates and the symmetry swarm page (`38`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| the deck's pages 1-3 (189 `lr_count` caption boxes, 63 per page) + **page 5**, the symmetry swarm | `analysis/38_symmetry_counts_and_swarm.py` → `36`/`37`'s three symmetry files, the deck, the user's SWARM_BAR_PLOT_SPEC (style), `04.BRAIN_MESH_HEX` (swarm colours) | pages 1-3: every cell captioned `left\|right` from the page's own basis rows of §2.22's files (pictures digest-verified unchanged across the annotation). Page 5 (inserted after page 4's grid): nine groups = the nine dataset-x-basis populations of page 4; one point per type, bar = mean symmetry, errorbar = ±1 sd, swarms in the brain-mesh hues; SVG text editable, PNG 300 dpi. `28`'s `DECK_ORDER` carries the title as its one optional page, so the order module and `38` cannot drift; an owner rebuild wipes the boxes and `38` re-runs last |

### 2.24 The symmetry statistics (`39`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `data/symmetry_per-type/symmetry_statistics.csv` | `analysis/39_symmetry_statistics.py` → §2.22's three files | Per page basis: Friedman omnibus over the 21 matched types (page 1 p = 7.4e-05, page 2 p = 6.2e-04, page 3 p = 0.0191), Wilcoxon signed-rank post-hoc with Holm within basis — **MCNS vs BANC p = 0.0065 (page 1) / 0.0151 (page 2)**, **FAFB vs BANC p = 0.0315 (page 1)**, all other pairs ns — plus a global Holm over all 9 and Kendall's W in the manifest; Shapiro-Wilk (all p < 2e-3) is the recorded ANOVA refusal. `38` marks the within-basis p values on the swarm page. A statistic of the published populations, not a biological claim |

### 2.25 Page 4's nine panels as tree-legend scene HTMLs (`40`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `figures/type_mapper-page4-population-scenes/{page1,page2,page3}_{MCNS,FAFB,BANC}.html` (9 self-contained scenes, ~20–44 MB each, UNTRACKED) | `analysis/40_page4_population_scene_htmls.py` → `03`'s profile groups (page 1 claims), `21`'s plated-membership CSVs (page 2 rosters), the published validated tables by `settled_type` (page 3); `VisualizeSkeleton` with `21.render_overlay`'s kwargs and exactly one difference: `legend_mode='tree'` (verified in each scene manifest), `skip_synapse=True` | The inspectable counterpart of page 4: same nine neuron sets (204/242/198, 219/242/213, 245/242/198 — gated totals), same per-type palette colours, tube mode, native brain mesh at the overlays' alpha 0.2. FAFB is §0's 242 on every page, so the three FAFB scenes are one neuron set thrice. sha256s in the record's manifest |

### 2.26 The validated splits as interactive networks (`41`, `42`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `data/clock_validated_expanded/MCNS_validated_SMP227_network-<stamp>.html` (1.94 MB, **offline**: 0 external `<script src>`/`<link href=http>`) beside `SMP227_validated_edgelist.csv` (moved out of `~/Downloads`, sha-verified). `41` has filed this view under a versioned name since the user's naming rule of 2026-10-07: `versioned_name()` folds every `YYYYMMDD_HHMMSS` out of the stem and appends one stamp, and `archive_prior_generations()` moves the generation it replaces into `archive/<date>_superseded/<HHMMSS>/` mirroring the path, so exactly one stamp per name and one live view per family | `analysis/41_smp227_validated_network.py` → DROCAT's Net-Viz producer `vispath_pkg/vispath.py :: VisualizePath` headless via `visualize_network()` (the tab's own class, `ui/runner.py` `plot_path`; no Sankey/heatmap/workbook asked for), then the view state baked through §2.20's `tier_ladders_render.apply_on_load` (imported, never copied). `drocat_backend.VISPATH` is new — the path DROCAT itself prepends at `ui/runner.py:24` | 9 nodes / 12 edges: `SMP227 → its six male-CNS bodyIds → the two FAFB clock types`. **A restatement of `26`'s published table, not evidence** — gate 2 refuses if any neuron→letter edge disagrees with that row's `settled_type` (3 `s-CPDN3B`, 3 `s-CPDN3D`), and the letters are re-checked against §0's axiom read from `flywire_FAFB_v783`. Every weight is 1, so link width is schematic (`09`'s caveat) and no flow quantity may be read off. Colour is **dataset side** — `MCNS #1f77b4` / `FAFB #ff7f0e` @ 0.6, the hues of the style file below, which are also the deck's brain hues (`04.BRAIN_MESH_HEX`); the type name and its six neurons share the blue and are told apart by label and band. Grade: **quotable** on the same clean-`f1ebc7e` generation as `42` (full grade note on its row below). Since 2026-10-08 the gated read is `41.read_rows(edgelist)`, which `main()` and `45`'s `smp227` deck block both call — the same six neurons are deck pages 9-10 (§2.30), where the captions add the rival letters this view does not draw. Related: §2.4 (the other graph views), §2.9 (the SMP227 probe) |
| style source: `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json` (read, never written by `41`) | the viewer's own `network-state` v2 export of the arranged mapping graph (103 nodes, exported 2026-10-06T14:36:46Z). `41` imports its `groupDefaults` hues + node alpha, its **modal** `nodeGeometry` (45 × 20 px on 88/103), its `edgeStyles` base (**uniform** `rgb(100,116,139)` @ 0.6, checked before use) and its `globalStyles` (`round-square`, nodeSize 30, edgeWidth 3, fontSize 8, arrowSize 4, `log_e`); it does **not** import the 26 hand-set orange borders or the spacing/rotation of a 103-node arrangement | the user's instruction of 2026-10-06, superseding an earlier cut of this run that keyed three hues off the flow-network figure. `figures/type_mapper-flow_network-…-pptsafe.html` (the 09-28 generation `41` was styled against is now at `archive/2026-10-07_superseded/224622/figures/`; the live view of that family is the `43` generation named in §2.27) remains the reference for the figure FAMILY (same Net-Viz template role, the offline property) — and the measurement that made a baked state necessary: that 09-28 generation's init ends `cy.fit(null, 50)` while the current template replaced it with *"no auto-fit on load"* plus `config.fit = false` on every layout, so a fresh export opens **empty** (nodes placed by the async layout after the premature fit, view parked at zoom 5 on the model origin). Hence authored positions and an authored zoom (truncated, never rounded up — rounding to 4 dp overshot the fit by 0.05 px and the gate refused a correct figure), plus a baked **fit-on-load** step: the init centres the *model origin*, not the authored box, so `42`'s 31-node view opened **clipped at the left edge** (measured `pan.x` 50.5 against a box spanning model x −707.5..707.5) while every size-based check passed; the bake now waits for the state's positions and runs `cy.resize(); cy.fit(elements, 60)` — the viewer's own Fit action — and the gate asserts the **rendered** box lies inside the canvas, not merely that the model box would fit |
| `data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network-<stamp>.html` (1.98 MB, offline — same versioned naming as `41`'s view) beside `CB4091_SMP217_validated_edgelist.csv` — **31 nodes / 52 edges**: the table's 26 `route_added` rows, `CB4091` 14 → `s-CPDN3C` + 6 → `s-CPDN3D`, `SMP217` 6 → `s-CPDN3A` | `analysis/42_expanded_cpdn3_network.py` → derives the list from `MCNS_validated_245.csv`'s `settled_type` (no rival frame, per the user) and calls `41`'s `render_network` / `gate_payload` / `bake_view_state` / `gate_view` — the render path is shared by import, never copied | **A restatement of an allocation, not of a claim:** these 26 are reached by no FAFB clock flow, `fafb_mapped_type` and `match_annotation` are empty on all of them and the gate re-measures the table's claims at **204** after deriving, so the figure may not be captioned as mapping reach. Each letter is gated three ways (`settled_type` == `custom_annotation` == `25`'s `fafb_type_by_window_rule`); the ids are set-equal across `23`/`25`/`26`; and `26`'s grades are carried in the hover (`edge info` → vispath `custom_labels`, `source/target info` → `dataset_info`), where **hold 14 / ready 12** is measured to be exactly the `frames_agree == DISAGREE` set — an identity the gate re-checks rather than assumes. Layout authored: one row per (type, letter), gap 70 px (at `41`'s 90 the fit solves to zoom 0.72, an 8 px label at 5.8 px; at 70 it is 0.848 / 6.8 px), rows 300 px apart, type left and letter right at 230 px, with a 0.6 zoom floor that refuses rather than shipping unreadable labels. Grade: **quotable** — the live generation `20261007_173315` re-ran `41` → `42` → `43` on a **clean** DROCAT (`f1ebc7e`, `drocat_dirty: false`) after `vispath.py` was committed; the earlier runs sat on a dirty tree and were working figures until then (`42`'s derived CSV came out byte-identical on every re-run) |

### 2.27 The four network views re-drawn on the current vispath backend (`43`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `data/clock_validated_expanded/{MCNS_validated_SMP227_network, MCNS_validated_CB4091_SMP217_network}-<stamp>.html` and `figures/{type_mapper-flow_network-pptsafe, type_mapper-mapping_graph}-<stamp>.html` — one generation per run, live stamp `20261007_173315` on a clean DROCAT (`f1ebc7e`), and per the user's retention rule of 2026-10-07 **only the newest stamp is live**: the four older views (the two plain-named `41`/`42` outputs and the two 09-28/10-03 sources `43` inherited from) were `git mv`'d to `archive/2026-10-07_superseded/224622/`, while the `-layout-bak.json` files those records cite stayed beside their views. **The name carries exactly one timestamp**: `43.versioned_name()` folds every `YYYYMMDD_HHMMSS` out of the source stem and appends this run's, idempotently, so a re-run replaces the stamp instead of stacking a second one (the user's rule of 2026-10-07; the first generation's double-stamped names were removed) | `analysis/43_rerender_network_views.py` → reads each cited view's embedded `elements` payload and its view state (the file's own baked `__SAVED_LAYOUT__`, else the viewer-exported `-layout-bak.json` beside it), rebuilds the graph through `41`'s imported `render_network` (`vispath_pkg.VisualizePath` headless), writes the source's element data back verbatim, bakes the state through §2.20's `apply_on_load` | **An inheritance run, not a re-derivation**: no number here comes out of the tables — `41`/`42` remain the gates on the data, and re-running them is how the claims (204) and the letter agreements are re-checked. What is gated is that the current backend drew the SAME graph (node id set, edge `(source,target,weight)` multiset) and that the filed payload equals the source's element for element, plus a headless-Chrome measurement of positions (≤0.5 px), fills/alpha, and the rendered box inside the canvas, and 0 external references. Two deliberate non-inheritances, recorded per view: **`zoom`/`pan`** (they frame the exporter's own window — the mapping graph's 1.466 / (870.7, −189.0) frames nothing in 1320×822 — so a baked fit supplies the framing instead) and **node order** where the panel export and vispath disagree (dataset-sorted vs first-appearance; `order_matches_source` in the manifest). Two readings to carry into a caption: the flow-network copy opens as the 09-28 file looks only after its layout-bak is imported (rotation 180°, merged reciprocal pairs — the ribbon says **22 connections** while the payload holds 44), and the mapping-graph copy changes producer, panel-composed → **Net-Viz**, so its chrome and `<title>` are Net-Viz's. Why now: `b4ea351` gave the template a one-time open fit with a 0.35 zoom floor and “a saved layout always wins” — the framing `41`/`42` had to bake around. Quotable: the live generation re-ran the whole chain on DROCAT `f1ebc7e` with a **clean** tree (`drocat_dirty: false`), as did the `9382ed8` one before it — the earlier generations sat on a dirty `vispath.py` and were working figures until it was committed. Each run files its four copies through `41`'s `versioned_name()`/`archive_prior_generations()`, so a re-run replaces the live generation instead of stacking; the source it retires is hashed **before** the move |
### 2.28 Layout backups of the live network views (`44`)

| File | Script → producer | Basis |
| --- | --- | --- |
| `<view stem>-layout-bak.json` beside **every live view** (7 files, 5.8–84 kB as of the 2026-10-09 header-route pass — five export passes that day, still seven views and seven backups, because `46`'s header route added NODES to one family rather than creating one: `49`'s merged view, `42`'s `20261007_173315` view, `46`'s BANC view at its `20261009_111337` generation (60 nodes / 62 edges, backup 45,817 B), `48`'s **two** type-level views and the two `figures/` views — the table has been edited at every step of this family's life: `46`/`47` joined 2026-10-08, `48`'s pair replaced its single base on 2026-10-09 when it split, and `49` **replaced two entries with one** when it merged them, because `newest_view()` refuses a family with no live view and the `--dry-run` over the whole set is the check that table and folder agree). `exportGraph()`'s `<view stem>-graph.json` is **opt-in** (`44 --with-graph`) and the four the first run wrote were removed on 2026-10-07 when the user asked to keep only the layout backup — the graph payload is already the view's own, so nothing was lost that a re-run cannot reproduce. When a family is re-drawn its backup retires WITH it (`41.archive_prior_generations()` → `be.archive_superseded_all()`), so one family holds one live view and one live backup | `analysis/44_export_network_backups.py` → the **viewer's own button handlers**, run in headless Chrome over a temp harness copy: `exportLayout()` (→ `network-state` v2: `layout` legacy map + `captureNetworkState()` + metadata), and with `--with-graph` `exportGraph()` (→ `nodes[]`/`edges[]` with `data + position + classes + style`, plus the live `settings`). The download is intercepted (`URL.createObjectURL` captured, anchor `click` stubbed), not imitated, and the harness waits until the baked state has landed before calling either | **Regenerable backups, not new evidence** — the numbers behind the two validated views stay with `41`/`42`. Gates: layout `version 2.0`/`type network-state` with `state.positions` ids set-equal to the view (9/31/14/103) and `metadata.nodeCount` equal; the legacy `layout` map matching `state.positions` to 1e-9 for every node (`09`'s measured invariant, now gated); exported per-node `background-color` equal to the state's colour; **restore proof** — `applyNetworkState()` of the exported state back onto the view itself, with its baked `__SAVED_LAYOUT__` scripts cut out, puts every node back within 0.5 px with the same colours/shapes/sizes (the flow network's mixed `ellipse` 120×40 + round-square 100×40 included) — the target is the live view rather than the archived source, so the proof survives the retention move; **and for a view whose ink IS its data (`48`'s two type-level figures) the authored `edgeGeometry` widths are re-measured coming back, ≤0.05 px per edge** (4 edges at 0.7/0.7/1.05/1.05 px, 3 at 4.9/2.1/2.1 px), because a restore that put the arrangement back and flattened the counts would hand back a figure contradicting its own CSV; and with `--with-graph`, graph node ids and edge `(source,target,weight)` multisets equal to the view and `probability` absent from every export because `exportGraph()` deletes it (2026-10-06 suspension), asserted per view. Files written verbatim from the captured bytes and re-hashed; the six older ones changed digest in `timestamp`/`state.timestamp` ONLY, measured per file against `git show HEAD:`. DROCAT `287c630` was **clean** at the eight-view pass and **dirty** at the seven-view one (three `src/comparison/` files a sibling session has uncommitted), so the folder's record states both grades rather than letting the newest run speak for both. A fourth pass the same day re-exported the set after `46`'s reversed arrows and `49`'s rename + settlement-only re-render: still seven views, seven backups, the six unchanged families differing only in `timestamp`/`state.timestamp` (re-verified per file), and the merged entry now `MCNS_validated_5thsLNv_LNd6_SMP227_network-20261009_023500-layout-bak.json` (`77029230998a…`, 14,110 B; that backup was re-exported timestamps-only by `51`'s 10-10 pass — `754a1f5f48e6…` — and retired WITH its view the same day when `49`'s header-route re-render moved both to `archive/2026-10-10_superseded/175501/`; the family's live backup is the `20261010_180000` one, 16.1 kB, restore 19/19 ≤0.5 px, written by the 10-10 targeted `44` run that now calls `be.preserve_prior_manifest` so a same-day second pass cannot replace the first's manifest). What a layout backup does NOT carry is worth naming here: `exportLayout()` writes no edge endpoints, so it cannot lose a direction or a width it does not hold — `edgeGeometry` is empty for every figure except `48`'s two |
### 2.29 The 22 curated BANC `unmatched` neurons as an edge list and one network (`46`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `data/clock_validated_expanded/BANC_validated_unmatched22_edgelist.csv` (**renamed 2026-10-10**, the user's "unify their names, too", so the list and its view share the stem `BANC_validated_unmatched22`; a pure `git mv` of `BANC_unmatched22_validated_edgelist.csv`, bytes `18d707609727…` unchanged and the quotable view untouched; `46`'s `CSV_NAME` and `52`'s `LIST_46` follow) (16,703 B, `sha256 18d707609727…`, 62 edges / 60 nodes, **arrows reversed then header route added 2026-10-09**) beside `BANC_validated_unmatched22_network-<stamp>.html` (2.05 MB, **offline**, live generation `20261009_111337`, `sha256 62e543374155…`) and its `-layout-bak.json` (45,817 B, `sha256 c3c0c01a6351…`, exported by `44`, 60 nodes back ≤0.5 px). The header-route generation's predecessor — the same 59 edges without the route (`3c36218bf5c2` / `22c13acb3285` / `5a60755a6184`, list, view and backup moved as one group) — is at `archive/2026-10-09_superseded/111023/data/clock_validated_expanded/`, the reversed generation before that (`7729f64dad6d` / `4e959f61978d` / `bf24aefcd3ff`) at `archive/2026-10-09_superseded/020952/data/clock_validated_expanded/`, and the three-column first pass (44 edges / 48 nodes, `f82dc13c6c8e` / `f6cc28ff3d25` / `0dddcf22fd8f`) at `archive/2026-10-08_superseded/214353/data/clock_validated_expanded/` | `analysis/46_banc_unmatched22_network.py` → the 22 roster rows carrying a `match_annotation` token, read through `16`'s published table, the curator's own file, `27`'s certified split and `15`'s pair table (the upstream layer's claim basis); drawn by `41`'s imported Net-Viz render/bake/gate path (`vispath_pkg.VisualizePath` headless, state baked through §2.20's `apply_on_load`, measured in headless Chrome) | **`mapped FAFB type ← native type ← bodyId → outcome`** — the directions the user set on 2026-10-09, which make the NEURON the subject: its arrows run outward, left to its own BANC name and on to the FAFB letter whose flow claimed that name, right to whatever the revalidation left. The four columns did not move for this (a hub in the middle band is the one arrangement that reads outward without an edge crossing back), and gate 10 now counts the arrows in the rendered payload — 15 `native → mapped FAFB`, 22 `neuron → native`, 22 `neuron → outcome` and the header's three — because every other gate in the family is direction-blind and `47` measured that vispath may flip a pair; gate 10 ALSO compares the payload's `(source, target)` multiset against the filed list's endpoint for endpoint (a kind census cannot see a header arrow swapped with its own reverse), and that equality was measured over all 59 data edges of the then-live view before it was written as a check. **Gate 12 is the header's own**: the list must open with the three arrows in the order written, no role node may appear in a data row, all four sit in one `HEADER` group whose ink is the style file's `edgeStyles` base `rgb(100,116,139)` → `#64748b` (the one colour there no node group uses, so the legend is not a fifth dataset), and every arrow must stand for a class the figure actually draws. The right-hand node is the OUTCOME, not the mapper's claim: the §0 letter the curator verified by eye for the 6 `retyped_clock` (`DN2`, `DN1pC`, `DN1pD` ×2, `s-CPDN3A`, `s-CPDN3D` — 5 nodes, since `DN1pD` takes two), the named non-clock cell with its suffix for 4 (`SMP202`, `SMP531`, `CB0386`, `SMP344a`), `unknown (non-clock)` for the 2 that named nothing, and one shared `DN3 fragments` node for the 10 — the word is BANC's OWN `Sub Class` for every one of those ten (`CB1791`×3, `CB2438`, `CB3508`, `CB3764`×2, `CB3765`, `CB2901`, `CB2989`; 7 also carry `Class == circadian_neuron`, 3 name only an accession), re-read from the volume's index and compared against `16`'s roster for all 22 rows in both directions, because the user renamed the node on 2026-10-09 and a name that says something about neurons has to be witnessed rather than typed. The DISPOSITION is unchanged — `unmatched_fragments` remains the token, `22.GROUP_HUE`'s key and `16`'s census word. The letter the mapper claimed and was rejected is now a NODE of its own one column to the left — suffixed `(mapped)`, because a node's id is the label this renderer paints and the raw letters collide with BANC's own native `DN1pA` and with three settled letters — so a rejected claim and a verified settlement are visibly two different letters without a hover. 8 mapped FAFB types + 15 native types + 22 neurons + 11 outcome nodes, **plus the header route's 4 role nodes on 3 arrows as the list's first rows**: `mapped FAFB type <- BANC type <- BANC bodyId -> validated FAFB type`, the user's words verbatim as node ids (they asked for it "as 4 edges in the csv and visualized in the network", and the sentence contains four names and three arrows, so the count is stated rather than padded — a fourth edge would be an invented hop). Each hop's hover publishes the class it stands for (15 pair edges / 22 name edges / 22 outcome edges, of which 6 are a §0 letter, 6 a named non-clock cell and 10 DN3 fragments — the label is the user's wording for the ROLE, and the `target_group` column, not the label, says which class each outcome is). The 15 upstream edges are (FAFB type, native type) **pairs** with their witness bodyIds in `edge info`, which loses nothing because each native type here is claimed by exactly one letter (measured 15 → 15) and the run refuses if that ever stops holding. **A restatement of `16`'s tenth column and `27`'s split, not evidence**: gate 4 refuses if `35`'s published table no longer keeps a retype on the letter drawn, gate 5 if it still holds an exclusion, and the token is re-derived through `16.token_for` rather than read (§9). Colour = dataset side as `42` does it (`BANC #2ca02c`, `FAFB #ff7f0e`, both imported from the style state's own `groupDefaults`) with the two failure classes in their own ink (`fragments #d62728`, non-clock `#7f7f7f`, imported from `22.GROUP_HUE`) and the header in the state file's line ink — five painted fills, measured — so the legend must travel with any crop, because colour is the only thing on the page separating kept from removed. Every weight is 1 → width is schematic. **The node gap is measured**: `measure_label_px()` asks headless Chrome's canvas how wide the widest label is at the state's `fontSize` (an 18-digit bodyId = 80.1 px at 8 px) and refuses unless `GAP_X` 104 / `SIDE_DX` 250 clear it — `42`'s 70 px copied in stacked the labels, which the browser gate cannot see because it measures node BOXES (45×20), not text; the header row is spaced by its OWN measurement (its four labels differ by 32 px, so the pitch is the widest adjacent pair plus air = 74.05 px) rather than inheriting `GAP_X`. Working figure at the three-column, four-column and reversed-arrows passes (DROCAT `55d6a62`, `36ad234`, `287c630`, all **dirty**); **quotable from `2fa5f7d` clean** at the header-route cut, whose style source is a sibling's dirty file on keys this figure does not read (the eight `globalStyles` keys, `groupDefaults`, `edgeStyles`, the node (w,h) multiset and all 103 positions equal HEAD). Related: §2.26 (`42`, the male-CNS mirror), §2.19 (`22`, the same 22 as skeletons), §2.28 (its backup) |

### 2.30 The validation-expansion deck: `22`'s pages plus the male-CNS, SMP540, double-claim and SMP227 pages (`45`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `figures/type_mapper-validation-expansion.pptx` (**19 pages, 384 pictures** — `52`'s crop-scheme pages on its 10, so pages 11-12 are the two GROUP pages and 13-19 the per-neuron rows. **Two alphas, and the deck says so per page**: pages 1-3 carry `22`'s 0.5 pixels by the user's decision, pages 4-10 carry `45`'s re-render at neuron alpha 0.8 in the plate's 21-type palette (2026-10-10, §2.35), pages 11-19 carry `52`'s at the same 0.8) + `figures/type_mapper-validation-expansion/<n>.png` for n = 1…19 — **renamed 2026-10-08** from `type_mapper-tmvev_unmatched-annotated.pptx` by one `git mv` (deck and preview folder together; the pre-append bytes of each pass are at `archive/2026-10-08_superseded/{203027,210613,215506}/figures/`) | `analysis/45_validation_expansion_pages.py` → `22`'s scene kwargs (`VisualizeSkeleton` tube, native mesh at `04.MESH_ALPHA` in `04.BRAIN_MESH_HEX[column]`, then `export_individuals_from_html`) and `22`'s page builders (`build_bytype_deck`, `build_portrait_deck`, `header_fits`, `stated_grid`, `deck_path`) composing through `05.build_deck` / `05.fit`; sources are `MCNS_validated_245.csv`, `42`'s filed edge list, `25`'s pack table, `26`'s manifest `graded_rows`, `BANC_validated_198.csv`, `user_data/banc_verified_additions.csv` and `33`/`34`'s evidence bytes | Pages 1-3 are `22`/annot12's (see §2.19) and their embedded-picture digests are re-verified unchanged on every append. **Page 4** merges male-CNS's 26 `route_added` neurons into one panel per settled FAFB letter (`s-CPDN3A` 6, `s-CPDN3C` 14, `s-CPDN3D` 6) drawn in that letter's plate hue over the male-CNS mesh — the same 26 `42` draws as a network, and the ids are set-equal across `26`, `42` and `25` before anything renders. **Page 5** breaks that set down to one portrait per neuron, three letter bands at grid 4 × 4 (35.2 × 20.88 mm cells), each caption carrying the source name (`CB4091` / `SMP217`) and `26`'s `ready`/`hold` grade — the grade lives only in `26`'s manifest, so the page cites the manifest rather than inventing a column. **Page 6** frames BANC's one verified addition `SMP540` (`720575941461367507`) twice, whole-brain above content crop at 150 mm, because the two questions a reader asks of a single neuron are where it sits and what it looks like; its note line carries `adopt ready` beside *the window is never strong (best rank_union −0.34)* and *in no pool and no claim*, so the page cannot be read as a mapping claim (§9). **A two-grade deck**: pages 4-6 are rendered and composed on DROCAT `55d6a62` **dirty** → working figures, while pages 1-3 keep annot12's clean-`e005a35` pixels — which is why the grade is stated per page rather than once for the file. The append is additive by measurement, not by intent: pre-existing pages' digest lists and preview bytes are compared before and after, and `find_titles()` refuses a second copy of its own pages. **Pages 7-8, added on a second run of the same script** (`--blocks double`, stamp `20261008_210400`): page 7 draws the `5thsLNv_LNd6` double claim as one panel per FAFB letter holding the two neurons that letter CLAIMS (`5th-LNv` 12254+13531, `LNd_CRY+_ITP+` 11901+14633) at the band's natural 88.96 mm, and page 8 is those four neurons as portraits in two bands of 2 (90.5 × 53.67 mm cells), each caption naming the instance, the bodyId, the claiming letter AND the other letter the mapper validly claims (`[also validly: LNd_CRY+_ITP+]`) — the deck shows the claim, the caption refuses to let it read as the only name. Its population comes from `47.read_rows()` by import, so the two deliverables are one derivation. `--blocks` is why this was an append rather than a re-render: pages 4-6 were already in the deck, and a block whose titles are present refuses the run. **Pages 9-10, added on a third run** (`--blocks smp227`, stamp `20261008_215500`): page 9 draws `SMP227`'s six neurons as one panel per settled letter (`s-CPDN3B` 3, `s-CPDN3D` 3) at 88.96 mm, page 10 is those six as portraits in two bands of 3 (58.67 × 34.79 mm cells) with the caption carrying what a settled letter hides — **4 of the 6 are named by more than one FAFB type** (`42274`/`94735`/`124307` by `s-CPDN3C` AND `s-CPDN3D`, `105297` by three) and each settles on a curated assignment (`curated` ×4, `mapper_unique` ×2), and `105297` is `pooled`, not `claimed`, so the panel census is 5 claims + 1 pool member (§9). Its population comes from `41.read_rows()`, extracted from `41`'s `main()` for exactly that reason and proved by `--dry-run` so the quotable `20261007_173315` view was not re-drawn; `41`'s figure draws the settled split only, so the deck's brackets say in words what that network does not show. The deck is now **three-grade by render and two-grade by alpha** (pages 1-3 clean `e005a35` pixels at α 0.5; pages 4-10 `45`'s `20261010_010801` render at α 0.8 composed on `d02369e` dirty; pages 11-19 `52`'s `20261010_134433` render at α 0.8 on the same tree), and each page's own note line names the act that drew it; the append is additive by measurement — pages 1-10's ordered embedded-picture digest lists are identical before and after (84 pictures), and their previews byte-identical, which is the check that lets a multi-grade deck still cite `22`'s clean pixels. **The rebuild that put pages 4-10 at 0.8 ran the other way round**: the deck was reset to `22`'s three pages, `45 --skip-render` re-appended its seven, `52` re-appended its nine, and the proof was read out of the saved package — pages 1-3 byte-identical to HEAD, all 45 pictures on 4-10 hashing to `45`'s 0.8 crop set and to no 0.5 set, and every one of them within 7.8 deg of its letter's palette hue (median 4.9). §2.35 carries the pass. Related: §2.19 (the deck's first three pages), §2.26 (`41`/`42`, the same populations as networks), §2.29 (the BANC 22 as a network), §2.31 (the double claim as a network) |

### 2.31 The `5thsLNv_LNd6` double claim as an edge list and one network (`47`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `data/clock_validated_expanded/5thsLNv_LNd6_double_claim_edgelist.csv` (12 edges / 7 nodes, `sha256 8a45b79877f3…`) beside `MCNS_validated_5thsLNv_LNd6_network-<stamp>.html` (live generation `20261008_205900`, 1.98 MB, `sha256 25c7ee6c91f7…`, **offline**) and its `-layout-bak.json` (8,337 B, `sha256 5faf73617d79…`) | `analysis/47_5thslnv_lnd6_double_claim_network.py` → `15`'s pair table (`claimed_body_ids` beside `valid_target_body_ids`), `16`'s male-CNS roster, `26`'s published table and `03`'s curated `user_data/mcns_double_claimed_assignments.csv`; drawn by `41`'s imported Net-Viz render/bake/gate path | **The case §9 exists for.** All four neurons of `5thsLNv_LNd6` are validly named by BOTH `5th-LNv` and `LNd_CRY+_ITP+`; the curation claims exactly two for each (12254+13531 → `5th-LNv`, 11901+14633 → `LNd_CRY+_ITP+`). So the graph has 4 `type → neuron` edges, 4 solid `neuron → claimed letter` edges and 4 **faint** `neuron → other valid letter` edges — 12 edges over 7 nodes, and the two edge classes share the style file's single base colour, differing only in opacity (0.6 / 0.22) because no file gives a third edge a claim to stand on. Gates: the four ids are the same four in all four files; every cell names both letters; the claims are disjoint and cover the four; the settlement agrees four ways (`26.settled_type` == `16.custom_annotation` == the curation == membership in that pair's claimed set) with the other letter valid-but-unclaimed; **`26`'s claim count re-measured at 204**, because eight edges are not eight claims; both letters re-derived from §0. The browser measures exactly two painted line styles in a 4 faint / 8 solid split. `edgeStyles` are keyed by the **rendered endpoints**, not the CSV row order — vispath reorders its payload (measured: `42`'s `edge_0` is `103556 → s-CPDN3A` while row 0 is `CB4091 → 18681`), which is invisible while every style is uniform and fatal the moment one figure varies them. Read as: *the mapping claims 2 of the 4 for each letter; it named both for all 4* — never one number for both. Its deck pages are §2.30's 7-8, drawn from `47.read_rows()`. Working figure: DROCAT `5711d0d` dirty. **Its view retired on 2026-10-09 into §2.33's merged figure** (with its backup, into `archive/2026-10-09_superseded/015110/`, four bytes re-hashed against `git show HEAD:`), while this CSV and `read_rows()`/`build_edges()` stay live and are exactly what `49` imports to rebuild these twelve rows — and what `49` SUBTRACTS its four `claim:valid only` rows from, since the merged figure draws the settlement only. **This remains the family's only figure that draws the union** |

### 2.32 The type-level male-CNS mapping, weighted by neuron count — TWO figures, one per basis (`48`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| **① validation session** `MCNS_validated_5thsLNv_LNd6_SMP227_type_level_edgelist.csv` (1,455 B, `sha256 000385d956c3…`, 4 edges / 6 nodes / **10 neurons**) beside `MCNS_validated_5thsLNv_LNd6_SMP227_type_level_network-<stamp>.html` (1,978,895 B, `sha256 1df8826d34ee…`, **offline**, live `20261009_001500`) and its `44` backup (6,613 B, `6e2231c02f08…`). **② expansion** `MCNS_expansion_CB4091_SMP217_type_level_edgelist.csv` (1,066 B, `sha256 7a67c685e570…`, 3 edges / 5 nodes / **26 neurons**) beside `MCNS_expansion_CB4091_SMP217_type_level_network-<stamp>.html` (1,977,418 B, `8fa9c1109049…`, **offline**, same stamp) and its backup (5,794 B, `3e4c9f472293…`). **The single mixed list this replaced** — `MCNS_type_level_validated_edgelist.csv` (`383d5e390331…`) + `MCNS_validated_type_level_network-20261008_235900.html` (`c639f741e6f0…`) + its backup (`26ef1686e8a0…`) — is at `archive/2026-10-09_superseded/010240/data/clock_validated_expanded/`, each byte re-hashed against `git show HEAD:` | `analysis/48_mcns_type_level_network.py [--only validation,expansion]` → `26`'s `MCNS_validated_245.csv` for the four populations and every `settled_type`, cross-checked against `41.read_rows()` (`SMP227`'s 3/3 and its six ids), `47.read_rows()` (`5thsLNv_LNd6`'s 2/2 claim census) and `42`'s filed list (the 26 allocated neurons, wire for wire); `16.settled_type()` re-derives each settlement; `user_data/clock_plate_row_order.csv` orders the letter column; §0 re-derived from `flywire_FAFB_v783`; drawn by `41`'s render/payload/bake/view path | **The simple version: `MCNS type → FAFB type`, no intermediate bodyIds, the NEURON COUNT as the weight — and now ONE BASIS PER FILE**, which is what the split bought: ① `5thsLNv_LNd6 → 5th-LNv` 2, `→ LNd_CRY+_ITP+` 2, `SMP227 → s-CPDN3B` 3, `→ s-CPDN3D` 3 = 10 neurons, census **9 `claimed` + 1 `pooled`** (`105297`); ② `CB4091 → s-CPDN3C` 14, `→ s-CPDN3D` 6, `SMP217 → s-CPDN3A` 6 = 26 neurons, census **26 `route_added`** — neurons no FAFB clock flow reaches at all. Neither figure may be read as the mapping's reach, and neither may be summed with the other for it: `26`'s claim count is re-measured at 204 in each run (§9). The gate that enforces the boundary is `one_basis_per_figure`: a `route_added` row in ① or a `claimed` row in ② stops the run, so the distinction is a file name rather than only a hover. **The width is authored, not inherited, and the law is SHARED:** the viewer's own `linear` scale maps the data's min and max onto `[0.2 × edgeWidth, edgeWidth]` (`updateEdgeWidths`, vispath.py:11088-11097), so it paints *rank* — re-measured on these two populations, `linear` gives ① 2 → 0.6 / 3 → 3.0 px and ② 6 → 0.6 / 14 → 3.0 px, and the file's `log_e` compresses ②'s 14:2-equivalent into 1.31:0.88 — so each figure writes `0.35 px × weight` as a per-edge style bypass in the baked state's `edgeGeometry` (the field that already carries the mapping graph's hand-set node widths), keyed by **rendered endpoints**, and gates the painted ink plus a proportionality ratio (① 1.50 ink for 1.50 count, ② 2.333 for 2.333). Absolute rather than the single figure's `5 px × w/max(w)` because a max-relative scale anchored inside one page becomes a false statement when the page is split: ①'s max weight is 3, so its 3-neuron edge would paint the same 5 px as ②'s 14-neuron edge. Measured as authored: 0.7 / 1.05 px in ①, 2.1 / 4.9 px in ②. The layout staggers the type column 40 px because two crossing edges' midpoint labels once sat at **exactly** the same point (y = 180 for both), and `label_clearance_hits()` refuses any two within 20 px on both axes. Type level still hides the double claims `47` exists to draw: all four `5thsLNv_LNd6` neurons are named by both letters and three of `SMP227`'s by `s-CPDN3C` and `s-CPDN3D`. **Quotable: DROCAT `287c630`, `drocat_dirty: false`** — a new derivation rendered on a clean tree, not a lifted grade (the previous lift was reverted at the user's request before the split). Related: §2.26 (`41`/`42`, the same neurons at bodyId level), §2.31 (the double claim as a network), §2.30 (the same four populations as deck pages), §2.28 (both backups) |

### 2.33 `41`'s and `47`'s networks merged into one list and one view, drawn from `settled_type` only (`49`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_edgelist.csv` (**renamed 2026-10-10**, the user's "unify the file naming", so the list and its view share the stem `MCNS_validated_5thsLNv_LNd6_SMP227` the way `48`'s type-level pair already files; the predecessor name `5thsLNv_LNd6_SMP227_validated_edgelist.csv` retired to `archive/2026-10-10_superseded/174812/data/clock_validated_expanded/`, `48c7cee2a3de…` re-hashed against `git show HEAD:`) — 5,432 B, `sha256 35f8848bc65d…`, **22 edges / 19 nodes** = the header route's 3 role nodes on 2 arrows as the FIRST two rows, then 2 male-CNS types + 10 neurons + 4 FAFB letters, in `47`'s eight-column shape) beside `MCNS_validated_5thsLNv_LNd6_SMP227_network-<stamp>.html` (1,994,759 B, `sha256 d8d2fcc73016…`, **offline**, live generation `20261010_180000`; 19 nodes ≤0.5 px, zoom 1.40, rendered box 61…1259 × 96…726 in 1320×822, 3 fills, **one painted edge style over 22 edges**) and its fresh `44` backup (16.1 kB, restore 19/19 ≤0.5 px). The `023500` generation (list `48c7cee2a3de…` / view `8103fb444838…` / backup `754a1f5f48e6…`, the latter re-exported timestamps-only by `51`'s pass after §2.28 recorded `77029230998a…`) is at `archive/2026-10-10_superseded/175501/data/clock_validated_expanded/`, retired BY the header-route run through its own-base `archive_prior_generations`. **The names run `5thsLNv_LNd6` first**, like `48`'s type-level sibling §2.32 — the first pass named them SMP227-first while the page draws 5thsLNv first, so the two figures of one population pair disagreed about which leads. Two earlier superseded generations are archived with every byte re-hashed against `git show HEAD:`: `49`'s own first pass (list + view + backup `58efde597634` / `27631cc75c40` / `34d69259a7a2`) at `archive/2026-10-09_superseded/023225/data/clock_validated_expanded/`, and the `41`/`47` views it replaced at `archive/2026-10-09_superseded/015110/` | `analysis/49_smp227_5thslnv_merged_network.py` → `41.read_rows(SMP227_validated_edgelist.csv)` and `47.read_rows()` + `47.build_edges()`, so both halves arrive through the gates their own figures use; `26`'s `MCNS_validated_245.csv` re-derived through `16.settled_type()`; letters sequenced by `user_data/clock_plate_row_order.csv`; §0 re-derived from `flywire_FAFB_v783`; drawn by `41`'s render/payload/bake/view path | **One row of ten neurons, two types above it, four letters below it, and EXACTLY ONE letter edge per neuron.** `41`'s three-band arrangement kept as a RULE over the merged population (measured out of both filed views first: `GAP_X` 90, `BAND_Y` 150, neurons on one row ordered by their letter, each letter at the mean x of the neurons it claims), so SMP227's six keep their order and pitch and only shift (x −225…+225 → −45…+405) and `s-CPDN3B` stays left of `s-CPDN3D`. **The merge is the union minus exactly the non-settlements**: each population's pairs are set-equal to its OWN filed list, and the subtraction is measured rather than typed — the dropped set must be `47`'s own `claim:valid only` rows read out of its list (4: `11901→5th-LNv`, `12254`/`13531`→`LNd_CRY+_ITP+`, `14633→5th-LNv`), so no *claim* can be quietly dropped to tidy the picture; because the scoping is by node set, the two node sets are gated disjoint first. `exclusively` is enforced twice: the list gives every neuron one letter edge equal to `26`'s `settled_type`, and `edge_styles_for` refuses a RENDERED `neuron → letter` edge to any other letter (`47`'s endpoint keying turned into the gate, because vispath may flip a pair). The census is re-measured as **2 / 2 / 3 / 3** over `5th-LNv` / `LNd_CRY+_ITP+` / `s-CPDN3B` / `s-CPDN3D` — the user's expectation checked against the table, not agreed with. The ten are **9 `claimed` + 1 `pooled`** (`105297`), settled `mapper_unique` ×2 / `curated` ×8, and `26`'s claim count is re-measured at **204** (§9). **What that leaves off the page**: `union_not_drawn` replaces the first pass's `asymmetry_measured` — the two halves now agree with each other, but **eight of the ten neurons are validly named by more letters than they are wired to** (9 relations: `124307`/`42274`/`94735` also `s-CPDN3C`, `105297` by `B;C;D`, each `5thsLNv_LNd6` neuron by the letter it was not claimed for) and `s-CPDN3C` is not even a node here, so the figure must not be read as the mapper's whole answer. The union rides in every hover with the words "further valid letter(s) NOT drawn here", and **`47`'s own list and view stay filed** as the figure that draws it (§2.31). Colour is dataset side (`MCNS #1f77b4` / `FAFB #ff7f0e`, imported); with the faint class gone every edge is the style file's single base colour at its own opacity and the browser gate measures **exactly ONE painted style over 20 edges**, over 16 nodes at the authored positions ≤0.5 px (rendered box 61…1259 × 187…635 inside 1320×822). Same-band labels gated per label through `41.measure_label_px(all_widths=True)`, because letters at group means are not on a uniform pitch (`46`'s lesson). Weights all 1 → width is schematic; `48` is the family's weighted figure. **Third pass, 2026-10-10 — the pair renamed (above) and the HEADER ROUTE added** (the user: "add a header route like" `46`'s): `MCNS type -> MCNS bodyId -> settled FAFB type` — the route names THIS figure's spine, so the last role reads `settled` (every outcome here IS `26`'s settled letter) where `46`'s reads `validated` (its outcomes include non-clock names and fragments); each figure states its own basis. 3 role nodes / 2 arrows / the list's first 2 rows, the sentence's order, each hover carrying the class its hop stands for (10 + 10, re-measured against the rendered payload — a legend may not point at ink the figure does not paint). Placed by `46`'s rule: `HEADER_DY` 130 px above the type band (imported — same node geometry), centred on the data span (centre_x 0.0), pitch **70.45 px solved from its own measured labels** (40.9 / 49.8 / 63.1 px at fontSize 8), not from `GAP_X`. Ink `#64748b` = the style file's `edgeStyles` base, no node group's hue (gate refuses if that ever stops holding); the header ARROWS share the data edges' one line ink, so the page carries exactly ONE painted style over 22 edges and the route's identity rides on its grey role nodes. **Gates grew to twelve**: gate 11 = `46`'s direction census ported (kind-pair counts 10 + 10 + 2 on the rendered payload, refused if drawn both ways, compared against the list's census, then ENDPOINT for ENDPOINT) and gate 12 = the header's own sentence gate (opens the list, no role node in a data row, HEADER both ends, no label or hue collision, each hop stands for drawn ink); and the run gained `46`'s retire-own-prior-generation rule, which is what moved the `023500` generation to `archive/2026-10-10_superseded/175501/`. **Grades: the 20261010_180000 header-route generation is a working figure on DROCAT `d02369e` dirty** (the same tree as today's `51`/`52`/`53` passes, none of it on this figure's read path); **the retired `023500` settlement cut stays quotable on `2fa5f7d` clean** for the data claim — the header route changes ink and rows, not the ten settlements. A capture lesson the record keeps: the browser gate measures in CANVAS coordinates while the Net-Viz page offsets that canvas 323 px down, so a naive headless screenshot cuts the letter band while every gate passes — two visual-judge rounds caught it; size the window to the canvas's page rect first. **Quotable: DROCAT `2fa5f7d`, `drocat_dirty: false`** — the sibling's `src/comparison/` edits landed between the two passes, so this is a clean re-render and not a lifted grade; the superseded `20261009_015500` pass stays a working figure on `287c630` dirty. Related: §2.26 (`41`), §2.31 (`47`, the union), §2.28 (its backup), §2.30 (the same ten neurons as deck pages 7-10), §2.32 (the same pairs at type level, weighted) |

### 2.34 BANC's two no-flow settlements as an edge list and one network (`51`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| `data/clock_validated_expanded/SMP540_SMP217_validated_edgelist.csv` (1,865 B, `sha256 df46449d9b5b…`, **3 edges / 5 nodes**, `42`'s eight columns) beside `BANC_validated_SMP540_SMP217_network-<stamp>.html` (1,978,281 B, `sha256 285d4a91ad94…`, **offline**, live generation `20261010_132550`) and its `44` backup (5,852 B, `c3ba0a64c1e6…`); working render `data/raw/network_scenes/plot-network_smp540-smp217-verified_20261010_132550/` (ignored). **The SMP540-named predecessor retired whole** — list (1,037 B, `6e9b091932aa…`), view (1,975,977 B, `b4d40f872826…`) and backup (4,496 B, `993faec978e8…`) — into `archive/2026-10-10_superseded/132457/data/clock_validated_expanded/`, each byte hashed against `git show HEAD:` before the move, because §3 forbids editing a filed export in place and `41.archive_prior_generations()` keys on the view's own base, so it cannot retire a rename: the run REFUSES while any predecessor file is still live | `analysis/51_smp540_smp217_verified_network.py` (`git mv` from `51_smp540_verified_network.py`, because the file's name is a claim about its population) → `35`'s `BANC_validated_198.csv` (the one `verified_added` row and the six `not_mapped` `SMP217` rows), `16`'s `BANC_native_and_mapper.csv` (the roster that publishes the `custom_annotation`, compared column for column) and `31`'s `BANC_annotation_tiers.csv` (whose `t2` rule is re-derived rather than quoted), `user_data/banc_verified_additions.csv` (the curation and its note), `32`'s `BANC_clock_verified_population_214.csv` + manifest (`witness_cell.pool_category_required`, `backward_top1`, `census.pairs_scanned`), `33`'s `evidence_manifest.json` (`summary.adopt`, `summary.instruments.*`) and its `tmvev_cells.csv`, `34`'s pack CSV, BANC's own `neuron_indexes/banc_v888/neuron_index.parquet`, §0 re-derived from `flywire_FAFB_v783`; drawn by `41`'s render/payload/bake/view path, coloured by `read_style_state(..., groups=("BANC", "FAFB"))` | **The BANC mirror of §2.26's `42`, and the other half of §2.29's curation**: `46` draws the 22 neurons the curator rejected, this draws the seven the curator accepted past the mapper, as two routes on two rows — `SMP540 → 720575941461367507 → DN1pD` (one neuron, bodyId nodes, `33`'s grade) and `SMP217 → s-CPDN3A` (six neurons, **no bodyId nodes**, the shape the user asked for on 2026-10-10), colour = dataset side. **The weight is the neuron count (1, 1, 6) and the ink carries it**: widths authored as a per-edge style bypass at `48.PX_PER_NEURON` = 0.35 px per neuron — imported, never retyped, so one ink law covers three figures of this dataset — painted 0.35 / 0.35 / 2.1 px with the ratio re-measured (6.00 ink for 6.00 count, 2 % tolerance). That REPLACES the predecessor's "every weight is 1, so link width is schematic", which is a sentence that had to be deleted rather than annotated. **SMP217 has no instrument and no grade**, and the figure says so in `edge info` and in `manifest.grade.smp217`: `33` exists for SMP540 because a map-back run was made for it, while these six rest on `16`'s `custom_annotation` alone — two arrows of one layout otherwise read as two equally evidenced hops. Male-CNS has an `SMP217 → s-CPDN3A` group of six too (§2.26, §2.30) whose neurons arrived through `24`'s window rule: same name, same letter, same count, different volume and different evidence, which is why the six ids are published in the edge cell and the manifest rather than the count alone. Gates on the new route: the six are EXACTLY the table's `not_mapped` class, checked both ways; `16`'s roster agrees over the eight shared columns; `31`'s tier rule (`Sub Class == 'DN3' AND fafb_mapped_type == ''`) is RE-DERIVED on that roster and must return these same six ids; the BANC index agrees on `type` and `Sub Class` for all seven neurons, with a missing value read as the empty string — the first version refused a correct figure because `str(None)` is `'None'`, and §7's rule is to fix the checker. **There is no `mapped FAFB type` node, and that absence is the claim**: the row's `fafb_mapped_type` is empty because `32` measured all 42 FAFB→BANC clock pairs and all 77 dispositions and found the neuron in none of them, and the witness cell saw it with an EMPTY `pool_category` (§9's near-miss class) — so a left-hand hop would point at ink the figure does not draw, which is what `46`'s gate 12 exists to refuse. The hover says it in words (`NOT a claim: fafb_mapped_type empty and BANC claims stay 182`) and `35`'s claim count is re-measured at **182** by gate, so an addition cannot move a claim (§9: 182 on `35`'s basis, 198 on `16`'s roster basis — never mixed). **Every hover number is read by key path, not from prose**: grade `ready` from `summary.adopt`; the per-cell census re-counted from `tmvev_cells.csv` (backward top-1 `DN1pD` **6/6**, evidence high **4/6**, morph native **4/6**, `fill_level high` 6/6, `dedup_category candidates` 6/6); window best rank_union **−0.3393** with `strong = no` in all six, so the window is *never strong*; connectivity rank 1, cosine 0.9996, LOO mean own-rank 1.6 **at n=5**, which is the only calibration possible at n=1 and `33`'s own limits say so. `Class`/`Sub Class` are empty **in BANC's own index too**, so `35`'s empty cells are the volume's state rather than a dropped value, and `Soma side` is `right` from the index because the curated disposition file has no row for this neuron (`46`'s hover rule would print `unclassified` here). **`record_discrepancies` publishes three places where the chain's prose over-states its bytes**, with both readings: the curation note and `34`'s README say `fafb_match = auto:SMP537` where the index, `34`'s pack CSV and `mapping_evidence/index_column_evidence.csv` all say `fafb_match = 720575940616330011` (the same id as `fafb_nblast_match`) and `auto:SMP537` is `hemibrain_cell_type`; "morph … in every cell" is 4/6; "evidence high" is 4/6 — and the third distinction matters, because *unanimous top-1* survives on the LETTER while *every cell high* does not survive at all. The prose fix is its own act; the figure reads bytes. **Layout measured, and kept as the user asked**: `measure_label_px` gives `SMP540` 30.7 / the 18-digit id **80.1** / `DN1pD` 26.2 / `SMP217` 30.7 / `s-CPDN3A` 39.1 px at the state's `fontSize` 8, so the node pitch is the widest adjacent pair plus 22 px = **102.1 px**; the new pair sits at `±102.1, y 130` in the SAME two columns — left is BANC's own name, right the FAFB letter — with the middle left EMPTY because this route draws no neurons, and the three SMP540 positions were read back out of the RETIRED predecessor's baked state and are equal (`-102.1, 0`, `0, 0`, `102.1, 0`). The run refuses if adding a second subject widens the first row's pitch (measured: it does not, the 18-digit id still dominates), and a second row makes two new defects possible, so `46.overlap_report` and `49.label_clearance` are imported and both must be empty. Authored zoom 1.0 and the viewer's own Fit **4.62** are both recorded, because one silently standing for the other is how a framing claim drifts. Gates also: the letter five ways (`35`'s `settled_type` and `custom_annotation`, the curation, `34`'s pack, the figure's own) and §0-derived; endpoints compared **for order** against the filed list (`46`'s lesson — every other gate here is direction-blind); `44`'s restore gate puts all **5** nodes back ≤0.5 px and re-measures the **3 authored edge widths** coming back within 0.05 px — a backup that restored positions but flattened the widths would certify a figure whose ink contradicts its data. **Grade: DROCAT `d02369e` with `drocat_dirty: true`** (the predecessor generation was graded on `2fa5f7d`, also dirty) — a sibling session has the toolkit modified; none of it is on this path (two published CSVs, one tier table, one index, one style JSON and `visualize_network()`), but §5 grades the tree, so this is a working figure until DROCAT commits and the run repeats. Related: §2.26 (`42`, the male-CNS mirror), §2.29 (`46`, the rejected 22), §2.13/§2.14 (`32`–`35`, the chain that admitted it), §2.28 (the backup family) |

### 2.35 The crop schemes drawn on named neurons: two group pages and 53 rows, in the validation deck (`52`)

| File | Script → inputs | Basis |
| --- | --- | --- |
| **Pages 11-19 of `figures/type_mapper-validation-expansion.pptx`** (19 pages, 384 pictures; the 9 pages this figure owns carry 300 embedded pictures, deck `sha256` in the run manifest) + previews `figures/type_mapper-validation-expansion/{11..19}.png`; the 236 per-neuron crops, the 16 rendered group aggregates with their four crops each, the 18 scenes behind them, and the per-row table in `data/processed/type_mapper-crop-scheme-gallery-<stamp>/` (ignored, 162 MB with its scenes). **The standalone A4-landscape gallery this figure first shipped — `figures/type_mapper-crop_scheme_gallery.pptx`, 11 pages, 212 pictures, `b1eab65a15c1` — is retired whole to `archive/2026-10-09_superseded/223100/figures/`** (deck + 11 previews, each re-hashed byte-identical to `git show HEAD:`), because the user asked for A4 like the validation deck and for these pages to live in it | `analysis/52_crop_scheme_gallery.py` → **18 scenes rendered through DROCAT's `VisualizeSkeleton` → `export_individuals_from_html(granularity="legend")` at `neuron_alpha 0.8`**: 2 portrait scenes (36 male-CNS + 23 BANC layers, one per neuron) and 16 group scenes, each coloured from `user_data/clock_neuron_palette.csv` through `04.load_palette()` with `04.BRAIN_MESH_HEX`/`04.MESH_ALPHA` and the plate's viewport 1600×900 at scale 2; → `records/2026-10-09_type_mapper-cropping-midline-test/midline_measurement.json` (`50`'s frames as fractions — `crop_schemes.population.as_fraction_of_template` and `block_groups.<block>.as_fraction_of_template`), `MCNS_validated_245.csv`, `BANC_validated_198.csv`, `46`'s filed list; every crop and gate through `50`'s imported `ink_masks` / `bbox` / `pad_box` / `from_fraction` / `block_of` / `arbor_measure` / `mirror_axis`, composed through `05.fit` / `05.preview_file` / `05.check_geometry` / `05.page_pictures` / `05.first_lines` / `05.drop_pages` and `22.header_fits`, into the deck `22.deck_path()` names | **Two page kinds, because the user's GROUPS are the unit**: pages 11-12 are ONE ROW PER GROUP — male-CNS's 8 groups then BANC's 8 — and pages 13-19 the 59 rows one per neuron, both under the same four framings: `mesh`, `population`, `skeleton`, and the neuron's own `block-wide`/`block-dorsal`. **An aggregate is RENDERED, not composited** (2026-10-10, after the user asked for the plate's 21-type palette and neuron alpha 0.8 — both render-time properties, since `05` refuses a render whose recorded palette sha differs from `clock_neuron_palette.csv`: the pixels carry the palette they were drawn with, which is why recolouring the existing PNGs was not an option). Each group is one scene whose members are layers **sharing one legend name**, so the exporter collapses them into a single profile while each keeps its own colour (`07`'s trick): crossing arbors blend the way DROCAT draws them, a mixed-letter group honestly shows two hues, and the max-deviation merge with its `overlap_px` caveat is gone. A single-neuron group is one layer, which is what lets 8 + 8 groups sit on two pages in one row shape. **BANC's `SMP217` joined on the user's request of 2026-10-10** ("add the SMP217 of BANC to … `type_mapper-validation-expansion.pptx` as a new group of BANC"), which is the sixth BANC row and six more detail rows: the group is derived as `type == SMP217` in `35` and gated to be EXACTLY the table's `not_mapped` class both ways, all six settling `s-CPDN3A` on a curator's `custom_annotation` with `fafb_mapped_type` and `match_annotation` empty. **Its key names its basis — `BANC · SMP217 (curated, no flow) → s-CPDN3A` — because male-CNS carries a row called `SMP217 → s-CPDN3A` whose six neurons arrived through `24`'s window rule**: same name, same letter, same count, different volume and different evidence, and a page that let them read alike would be reporting an allocation where there is only an eye. **The 59 ids AND the 16 groups are derived from the tables**, and the gate runs both ways; only the double claim's three groups cannot be read off a column ({13531,14633} then 11901 then 12254 — by settled letter it would pair 13531+12254), so `DOUBLE_CLAIM_GROUPS` is declared and gated to partition `26`'s rows for that type AND to be the `_L`/`_R` instances its `instance` column names: a declaration a roster change can break loudly is a rule, one that cannot is a transcription. **A composite is named for its GROUP, never for its size**: the pass before this one merged portraits into files named `<vol>__<n members>__<block>`, and the two 3-neuron male-CNS groups are both `MCNS__3__block-dorsal`, so the second overwrote the first and two deck pages drew one picture while every in-memory gate passed — the gates read the members, the page read the path. The user found it by looking. `group_slug()` names by group (and is now the legend name the aggregate exports under), and the run still gates that no two groups' crops are byte-identical in any column unless their member sets are. **What each image was drawn with is certified, not assumed**: every one of the 59 profiles and 16 aggregates is checked against its own scene's `render_params.json` for `neuron_alpha == 0.8`, the column, the dataset and the layer count, and an absent or mismatched field refuses (`21`'s marker rule applied to an opacity). `04` plates at 0.6 and `22` draws at 0.5 while this figure and `45` both render at 0.8, so the deck is multi-alpha and each page names its own; the ten fragments keep `22.GROUP_HUE["unmatched_fragments"]` = `#d62728` by instruction, which is also the palette's `LNd_CRY-` — recorded because it makes a red panel ambiguous against the plate wherever both appear. **The precondition the merge used to measure survives as a gate on the render**: the aggregate's mesh box must equal the box its members' profiles share (male-CNS 1332×790 at (28,29,1304,761); BANC 1899×627 at (26,29,1871,598)), or a row and the aggregate containing it would be cropped by different frames. One block per group is enforced (two would need two frames on one panel). Gates: the aggregate's skeleton box contains every member's core box, every member's core AND mesh-subtracted arbor box sits inside the group's `population` and `block` crops after clamping (59/59 rows, 16/16 aggregates), and the projected midline matches each image's own mirror fit — worst **1 px** on the 2026-10-10 re-render (the fourth pass measured 3 px on the fourteen-neuron `CB4091 → s-CPDN3C` scene) against the 6 px floor; **46 crops clamp on at least one edge, every one the top by 4 px on a male-CNS portrait**, printed per crop. **The append is additive by measurement and a re-run REPLACES rather than stacks**: the new pages are appended and this script's old ones dropped after them (drop-first hands python-pptx a partname a live slide still owns), pages 1-10's ordered embedded-picture digests identical before and after (84 pictures), their previews byte-identical, the new pages embedding exactly the 300 pictures this run wrote, no title appearing twice, previews beyond the last page pruned, `05.check_geometry` clean — all keyed on TITLE, because a drop shifts every index. `05.page_pictures`/`05.first_lines` moved OUT of `45` and `05.drop_pages` OUT of `28` on 2026-10-09 (two definitions of one contract across scripts appending to one deck is how they drift; both proved identical over the live decks first, and `28 --dry-run` still passes). **The first replace deleted the NEW row pages and kept the OLD ones**, because a title→element dict resolves a repeated title to its LAST match and a rebuilt page repeats its own title: `05.drop_pages` now takes the FIRST slide in document order and reports an ambiguous title rather than resolving it silently. **Layout is measurement**: 18 mm rows because 20 mm stranded a 2-row page (10/7/7/6/10/**2**/11) while 18 mm packs 10/7/7/12/6/11 with the crop still 39.6 mm wide; the page size is read back out of the target deck, never hardcoded; and `22.header_fits` refused an 85-character title and later a 4-line note against what the band holds at 186 mm, so the text was shortened rather than the band grown. **Twelve defects**: five from EXECUTING what a `--dry-run` skips and from looking (two pages drawing one picture; a replace that deleted its own new pages; an aggregate measured through a second narrower instrument than a row, `KeyError: 'aspects'` then `'core_px'`, until both paths called `measure_one`; a scratch `--out-deck` outside the project crashing on `relative_to(PROJECT)`; and a probe run overwriting the deliverable's `run_manifest.json`, since a date-keyed folder holds ONE manifest — restored from git, and probes now write their own `…-probe-run` topic), and four from the render pass (`GROUP_HUE` keyed by the TOKEN `unmatched_fragments`, not a short name; a function deleted by slicing between two `def` anchors taking `group_slug` with it — pyflakes caught it, and the lesson is that a removal must be checked for what it SPANS, not only what it names; the hue set inside the render function, so `--skip-render` died on `KeyError: 'hue'` and `certify()` received a scene directory where it expected a column, because a property of the neuron belongs on the population path; and **the page's own note had gone stale in the page itself** — the first rendered compose still printed "composited into one image", which the previous pass made true and this one made false), and three from the fifth pass: **the run replaced its own folder's manifest**, because `be.new_record` keys on date + topic and the fifth pass of this topic landed in the fourth's folder — the fourth's paper came back from `git show HEAD:` as `run_manifest-20261010_003845-palette-alpha-pass.json`, and `be.preserve_prior_manifest()` now does that automatically for `52` and `45`, publishing `same_folder_previous_run` (digest, bytes, mtime, stamp) in the new manifest; **`population.groups_of_more_than_one` read `len(aggs)`**, which is EVERY group because a singleton gets an aggregate too, so the manifest said 16 while the same run's log line printed 9 for one fact — now one computation (`multi`) read by both, and the recompose that republished the manifest left all 384 picture digests identical, which is what lets a paper fix be stated as a paper fix; and **`find_portrait()` was still in the file** with its `PORTRAIT_DIRS` and `NAMED_FALLBACK`, dead since the render pass made every image its own — pyflakes cannot see an uncalled function, and a lookup that can only find pre-0.5 pixels is a surface describing its own absence. **This figure renders**: 18 scenes, ~7 minutes; nothing above these pages is re-drawn. **Grade: DROCAT `d02369e`, `drocat_dirty: true`** (a sibling session, and the head moved twice during the pass), so these are a working figure until DROCAT commits and the run repeats — one command, and `--skip-render` reuses the scenes only within the stamp that rendered them. Related: `docs/crop_guide.md` §10-§12 (the recipes these pages prove out), §2.30 (the deck they live in), §2.19 (the plate whose palette this adopts), §2.26/§2.29/§2.31/§2.34 (the same neurons as networks) |

### 2.36 The label-mapper deliverable pair, exported and re-validated against its sources (`53`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.{json,csv}` (38,497 B `f075745f2ab8…` / 10,101 B `8503d25c0a79…`, the delivered 14:45:27 generation — the first pass's CSV was CRLF at 10,123 B `24b61e1267dd…`, superseded by the line-ending fix, see the record) — the settled-type label map of the 685-neuron clock population in BOTH grammars DROCAT's `LabelMapper` loads: JSON `drocat_custom_groups/v1` (raw dataset keys, bodyIds as STRINGS, source+target identical) and the legacy `std_label` CSV (21 rows in §0 order, semicolon-joined members, sanitized columns `flywire_FAFB_v783, male_cns_v1_0, banc_v888` that the loader's `_unsanitize_dataset_name` restores exactly) | `analysis/53_labelmapper_clock_export.py` → pivots the three published tables in ONE pass and writes both files from that pivot, then reloads each through the real `LabelMapper`: **`data/clock_native/fafb_circadian_clock.csv`** (§0 axiom, 242, `type`, `8bd9fe55c58a…`), **`data/clock_validated_expanded/MCNS_validated_245.csv`** (`26`, 245, `settled_type`, `9084fe22cd9b…` — the digest its own row above carries), **`data/clock_validated_expanded/BANC_validated_198.csv`** (`35`, 198, `settled_type`, `b54416237de9…` — ditto); equivalence witness `clock_settled_type_label_map.json` (the 10-08 driver generation) | **The same mapping as the drivers consume, under a deliverable name, re-validated end to end**: source gates 242/245/198 exact, 685 bodyIds unique ACROSS sources, 0 blank labels, labels within §0's 21 and all 21 present per source; `verify_json_format`/`verify_csv_format` valid; 685/685 `get_label(dataset, bodyId)` == the source row's label on BOTH loaded mappers; member sets pivot==JSON==CSV on all 63 (label × dataset) cells; reverse maps prove dataset disjointness; the driver generation's labels and member sets reproduced exactly (so `drive_clock_*` may cite the pair without a number moving); 3 spot lookups (FAFB `…74049` → `5th-LNv`, MCNS `109477` → `s-CPDN3A`, BANC `…478145` → `DN1pD`). Record: `records/2026-10-10_type_mapper-labelmapper-clock-fafb-mcns-banc/` (`export_manifest.json` pins the three source digests). **Working record — DROCAT `d02369e` dirty**; the content claim is pinned by the source digests and the equivalence, repeat on a committed DROCAT before quoting |

### 2.37 The clock populations' connectivity compared on the settled labels, intra- and inter-dataset (`54`) — since the second pass, with the per-neuron (bodyId) level

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261013_133143/` — one headless multi-dataset `ConnectivityProfileComparer.run()` with `skip_bodyId_level=False`, re-run **2026-10-13 on a clean DROCAT head (`78ffc8e`, `drocat_dirty: false`) — this folder's first generation whose numbers tie to a commit** — after the 2026-10-12 pass on DROCAT's committed report split (`674aa53`), carrying the 10-11 label-axis fixations forward so the per-neuron `bodyid_similarity_{metric}_{direction}.csv` (245/242/197², METRIC first in the filename) axes read **`{bodyId}_{label}({native type})`** (the parenthetical exactly when the settled label differs from the native type — MCNS 213/245, BANC 168/197 axes, FAFB 0 by design), plus the 21 × 21 `type_avg_bodyid_similarity_*`; `cross_dataset/all_types/results/` (21 labels × 3 dataset pairs — the backend's multi-dataset inter view is anchor-level by design), `profiles/`, heatmaps, `report.html` hub + `report_<dataset>.html` × 3 + shared `plotly.min.js` (the split: 189 KB + 6.8 / 6.7 / 4.6 MB + 4.6 MB, replacing the 184 MB single file the 10-11 pass carried) — 673 MB on disk, **git-ignored per the folder's §3 rule**; the results core (153 files, 39.2 MB) is force-added and sha-pinned in the run manifest, and `data/profiling_and_comparison/README.md` (force-added) states the layout. The label-level-only first pass (`…_20261010_225142`) and the second pass's pre-fixation folder (`…_000409`) are archived under `archive/2026-10-11_superseded/`, and the fixation pass (`…_20261011_135428`, 805 MB) under `archive/2026-10-12_superseded/020239/` — measured across the 153 manifest-pinned core files, **151 are byte-identical between the two generations** and the only two diffs are `parameters.json` (timestamp, and the `_clock_production` → `clock-production` path) and the backend's own `README.txt` report-shape paragraph: the report split moved no number. **`54`'s 2026-10-13 pass ran the same census across all four generations** (the two 10-12 and the two 10-13 folders, 153 shared core keys each): **121 files are identical everywhere** — every label-level matrix, all FAFB and all BANC per-neuron files — and the only 30 that differ are **male-CNS's 15 `bodyid_similarity_*` plus their 15 `type_avg_*`**, which moved **once**: the 10-12 01:16 pass on the dirty `22fac37` tree is the outlier, and on one commit the custom and tier-0 lanes are byte-identical at the per-neuron level too (the gap is 38,202 of 60,025 cells, max Δ 0.1611 — top-`k` churn at the `min_synapse_threshold = 3.0` tie, neuron `100133` admitting `SMP346` + `CB3361` where that pass admitted `ATL003`). So the 10-12 rule "a male-CNS per-neuron figure must name the **lane**" is replaced by **name the generation**, and a consumer must pick a `profiling_*` folder by its own `parameters.json` (which `analysis/58` does, printing every skip) — never by name order, because the tier-0 lane writes the same prefix. All 45 label matrices remain byte-identical across every generation. A 2026-10-11 21:06 generation written by DROCAT's `local_data/rerun_profiling_report_split.py` — outside `54`, so with no record and no manifest, 645 MB, 0 tracked files, cited nowhere — was deleted on the user's instruction and regenerated by this pass | `analysis/54_connectivity_clock_comparison.py` → `custom_mapping_file` = **`LabelMapper_clock_FAFB-MCNS-BANC.json`** (§2.36), `group_partners_by_mapping=True`, `skip_bodyId_level=False` (the manifest pins the run flag `bodyid_level_skipped: false`), `datasets = [male-cns:v1.0, flywire_FAFB_v783, banc_v888]`; the label map re-pivoted against its three sources by `54.gate_label_map()` (shared with `55`) before anything runs | **The Comparison panel's own numbers, on the settled vocabulary**: intra label-to-label per volume; inter every label × every dataset pair with ALL 21 anchors formed. Headline (Jaccard, overall): male-CNS ↔ FAFB the most similar pair for all 21 labels (median 0.365; FAFB↔BANC 0.250, MCNS↔BANC 0.237), strongest cell `LNd_CRY+` MCNS↔FAFB 0.512, weakest `DN2` MCNS↔BANC 0.100. Partner folding measured: MCNS 227 / BANC 103 / **FAFB 0** (its clock partner types ARE the label names). The first, tier-0 pass (`label_mapping_file`) dropped the two `+` labels from the INTER anchors — `_looks_like_pattern` routes any token containing `+` down the regex branch, and the licensed BANC names (`LNd_b`/`LNd_a`) are not rows — so the cross overview came out 19 × 3; that folder is archived at `archive/2026-10-10_superseded/225400/data/profiling_and_comparison/` and the custom-group lane (anchors = group names, no licensing) is the published drive. One BANC member has no profile: `720575941487532610` (settled `s-CPDN3C`) carries zero connection rows in the whole banc_v888 cache — gated (the run refuses a missing profile whose neuron has rows). Record: `records/2026-10-13_type_mapper-connectivity-clock-comparison-settled685/` (the clean-head pass, the four-generation hash census and the lane-vs-tree finding), beside `records/2026-10-12_type_mapper-connectivity-clock-comparison-settled685/` (the split-report re-run, the removed driver generation, the 151/153 byte-identity witness), `records/2026-10-11_type_mapper-connectivity-clock-comparison-settled685/` (second and third passes) and `records/2026-10-10_type_mapper-connectivity-clock-comparison-settled685/` (the tier-0 → custom-lane measurement and a supersession note). The tier-0 lane's own witness beside it: `records/2026-10-13_type_mapper-connectivity-clock-comparison-tier0-21anchors/` → `profiling_…_20261013_135537/`, 151/153 core files identical to its 10-12 predecessor, `inter_anchors` 21/21 with `dropped_inter_anchors` empty, and its 30 male-CNS per-neuron files byte-identical to the custom folder. **Quotable — both 2026-10-13 connectivity passes ran on `78ffc8e` with `drocat_dirty: false`, the first generation of this folder to tie to a commit; the two 2026-10-12 generations (dirty `22fac37` and dirty `8b96cfed`, six `src/comparison/` modules ON the read path) are archived at `archive/2026-10-13_superseded/141553/`** |
| `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261013_135537/` — the SAME population and parameters driven through `54 --lane tier0` (the map handed in as `label_mapping_file`, aggregation `type`) after DROCAT 5e80190 made a tier-0 label a literal before the pattern test; re-run 2026-10-13 on the clean head, 151 of its 153 core files byte-identical to the `…_20261012_164517/` pass it replaces (diffs: `parameters.json`, `README.txt`) | `54 --lane tier0 --stamp tier0-21anchors` → the same `LabelMapper_clock_FAFB-MCNS-BANC.json` (`f075745f2ab8…`) and the three source tables | **The tier-0 lane now forms 21/21 inter-dataset anchors with `dropped_inter_anchors` empty** (the 2026-10-10 pass published 19 x 3 and disclosed nothing). Its two recovered rows reproduce the custom lane's headline: `LNd_CRY+` male-CNS↔FAFB 0.512 = the matrix maximum, `LNd_CRY+_ITP+` 0.365, medians 0.365 / 0.237 / 0.250, weakest `DN2` 0.100. **Cross-lane answer**: all 60 label-level matrices equal at 4 decimals and all 63 group profiles byte-identical — one reading at the label level; male-CNS's 30 per-neuron files (15 bodyId + 15 type-avg) are NOT, from top-25 partner ties at weight 3.0 in 193/245 male-CNS profiles. A figure citing male-CNS per-neuron scores must name the lane. **Re-measured 2026-10-13: that last clause was wrong, and the tree was the variable, not the lane** — this folder's per-neuron files are now byte-identical to the custom lane's, and the four-generation census shows the 30 files moved exactly once, at the 10-12 01:16 pass on the dirty `22fac37` tree. Results core 153 files / 39.2 MB force-added; renders on disk. **Quotable (`78ffc8e`, clean)** |

### 2.38 The same population's morphology compared, intra- and inter-dataset (`55`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/profiling_and_comparison/morphology_comparison_{MCNS,FAFB,BANC}_…_20261013_1356{17,19,20}/` (three `MorphologyProfileComparer` runs (re-run 2026-10-13 on the clean head `78ffc8e`, where every intra **data** file is byte-identical to the 10-11 pass and only the prose files differ, by the `_clock_production` → `clock-production` path string inside them), `group_level/group_similarity_vector_v2.csv` 21 × 21 + label-axed `bodyid_level/` + `members.csv` with a `label` column) and `morph_cross_MCNS_FAFB_BANCv888_…_20261013_135622/` (ONE `CrossDatasetMorphComparer` run over all three volumes; the six `…_20261013_{144959,150531,151021}/` folders beside the intra three are the **NBLAST** pass of the same panel — a second method, its own folder, its own column in `58`'s census and in `59`'s maps): `overview.csv` with a `label` column, `members_summary.csv`, per ordered pair `<SRC>_to_<TGT>/results/{morph_type_matrix.csv, morph_labeltype_matrix.csv — the backend's own 21-label folding, gated equal to the derived label means, morph_bodyid_matrix.csv (label-axed), morph_bodyid_scores.csv, null_baseline.json}` — all SIX pairs — `report.html`; ignored like §2.37) — plus the script's own `derived_label_level/<pair>_label_mean_vector_v2.csv` (each pair's bodyId scores averaged over the label map's member pairs, 21 × 21, **441/441** cells covered on every pair; DERIVED, never citable as the backend's output) | `analysis/55_morphology_clock_comparison.py` → intra with the label map as `custom_mapping_file` (method `vector_v2` only, `max_members_per_type 50` / `max_total_neurons 300`, BANC's provisional-scores warning gated present); cross with the **685 bodyIds as the query** (bodyId tokens resolve dataset-locally, bypassing native-name resolution — BANC's `DN1pC` is `SMP530`), `null_k 200`, `visualize=False` | **The shape half of §2.37**: intra label cohesion medians MCNS 0.633 / BANC 0.679 / FAFB 0.522 (weakest labels `DN1pB` / `s-CPDN3D` / `5th-LNv` 0.151 — v783's two `5th-LNv` are not shape-neighbours); cross matched-label medians per ordered pair with `l-CPDN3` the most shape-conserved label in all six (0.479–0.739), BANC→MCNS sitting AT its null p95 (0.291 vs 0.350) and the pairs into FAFB clearing theirs widest; A→B ≠ B→A measured, not just disclosed (each direction scores in its own render frame). Gates: intra `members.csv` refuses any non-`compared` member; `members_summary.csv` re-measures 245/242/198. Record: `records/2026-10-13_type_mapper-morphology-clock-comparison-settled685/` (the clean-head pass and its witness), `records/2026-10-10_type_mapper-morphology-clock-comparison-settled685/` (passes 1–2) and `records/2026-10-11_type_mapper-morphology-clock-comparison-settled685/` (the fixation re-run). **Quotable — `78ffc8e`, `drocat_dirty: false`; the 10-11 generation is archived at `archive/2026-10-13_superseded/141553/`. One reading rule this pass made load-bearing: a cross-dataset null BAR is not reproducible across time.** Every `morph_v2` score is byte-identical (max Δ 0) and all six bodyId / type / labeltype matrices and all six derived label means are identical, but `null_p95` moved on **all** rows of the two pairs *into FAFB* (`above_baseline` flipping 12,155 and 8,036 rows; per-query p95 up by a mean +0.155 / +0.133), and 0 of 245/198 queries moved for the pairs into male-CNS or BANC. Cause read out of `comparison/morph_cross_dataset.py:350-393`: the null seed is per dataset, but it indexes a universe narrowed to **locally cached skeletons**, and FAFB's cache grew on 10-11 (15 skeleton + 4 `find_similar` files). The run publishes `null_k`, never the sampled ids, so **cite the scores and the matrices, never a bar** — and BANC vector quality is still provisional toolkit-side |

### 2.39 Top+front pair pages of the banc03 plate copy (`56`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `figures/type_mapper-clock_profile_plate_banc03.pptx` — **11 pages** (was 9): one front\|top pair page inserted after each of pages 2 and 3, each cell = the source page's own front cell (bytes duplicated) beside the TOP view of the same scene; previews `{1..11}.png` re-emitted | `analysis/56_top_front_plate_pages.py` → tops re-rendered from the five scene folders the fronts came from (`full5/FAFB`, `banc213-banc03/{MCNS,BANC}`, `validated2-banc03/{MCNS,BANC}`) via `export_individuals_from_html(views=["top"])`, cropped by `05.crop_column` at `04.content_threshold`; row-label populations gated to the roster/claims/validated tables | The front and top view of every plate cell on one page, at a solved 8.03 mm pair height; the main deck and the expansion copy untouched. Record: `records/2026-10-11_type_mapper-topfront-plate-pages-banc03/`. **Working record** (the banc03 chain's grade) |

### 2.40 Per-type cohesion: is a settled clock type closer to its own members than to other types (`58`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/profiling_and_comparison/similarity_statistics/tables/{similarity_per_cell_per_type.csv (1,197 rows: pair counts, the three means, delta, AUC, the permutation p against BOTH comparators, MW nominal p, q, verdict, source matrix), not_cohesive_types.csv (the answer, worst margin first), summary_by_type.csv (63 rows = type × volume: primary verdicts, cohesive-cell counts per lane, the failing cells named), summary_cross_by_label.csv (21 labels × the six ordered pairs), metric_audit.csv (the realized distribution of every metric tested — the evidence behind the two-statistic design), comparator_swap_by_cell.csv (57 cells: what survives changing the contrast)}` (**tracked** — the prefix is not git-ignored, the same rule as `data/symmetry_per-type/`) | `analysis/58_intra_vs_inter_type_similarity.py` → reads **only** the per-neuron matrices of the live generation, over **three lanes**: `54`'s 15 metric × direction connectivity cells per volume (`profiling_…_20261013_133143/intra_dataset/<ds>/results/bodyid_similarity_*.csv`, with `type_avg_*` as its cross-check gate and `profiles/<ds>/individual/` for the disclosed profile-less members), `55`'s intra morphology **per method per volume** (vector_v2 and NBLAST — discovered folder by folder, because the two methods share one name prefix), and `55`'s cross run (the six ordered pairs' `morph_bodyid_matrix.csv`, a rectangular source × target matrix whose null re-deals the TARGET labels). Label map re-gated through `54.gate_label_map()` (imported, not copied) | **The cohesion question the rankings never asked**: per type, `within_t` (both endpoints labelled *t*) against `between_t` (exactly one), tested by **label permutation with the 21 block sizes held fixed** (20,000 draws, one seeded stream per cell keyed by `sha256(seed : lane : dataset : metric : direction)` so a p never depends on iteration order), one-sided p with its floor `1/(P+1)` published, **BH inside the declared family = the 21 types of one cell** (57 families). Mann-Whitney is *not* the test — a type's two pair sets share neurons — its U is kept as `AUC` and its nominal p in a column labelled nominal. **Answer: 1,093 of 1,197 tests cohesive; 85 not-significant and 19 intra-not-above-inter, spread over 25 of the 57 cells.** Each type is tested TWICE on the same permutations — `delta` (the direct intra-vs-inter contrast, on the metric's own scale) and `auc_vs_whole_matrix` (the probability a within-type pair outranks a pair drawn from the whole matrix, scale-free) — and needs **both** at q ≤ 0.05, because the measured metric distributions are incommensurable: the overlap family is 17–68 % exact zeros with a +0.38 within-vs-between prevalence contrast, while `rank_corr` sits at median −0.86 on [−1, 1] with heavy ties (`tables/metric_audit.csv`). Of the 104 failures, 51 turn on the rank test alone, 49 on both, 4 on delta alone. By lane: connectivity **921/945**, and the 24 failures are structured rather than scattered — **20 of 24 are `downstream` cells** (BANC 14, FAFB 5, male-CNS 1, plus 4 BANC upstream), so same-type synaptic cohesion in these labels is mostly an upstream phenomenon, with BANC `DN2` the clearest single case; morphology `vector_v2` **53/63** (male-CNS 20/21, BANC 21/21, FAFB 12/21 — `5th-LNv` **below** inter at Δ −0.0179: v783's two `5th-LNv` score 0.1506 while two random FAFB clock neurons average 0.1686 — and the same pair is below inter in **all three volumes' NBLAST cells** and 3 of its 6 cross-dataset pairs, while passing **all 45** of its connectivity cells — plus `DN1pC` / `DN1pE` / `l-CPDN3` unresolved at 6/6/1 within-pairs); morphology **NBLAST 16/63** (male-CNS 5/21, FAFB 5/21, BANC 6/21) — a result about the **method**, since the same neurons and labels pass under `vector_v2`; cross-dataset morphology **103/126** (`BANC→male-CNS` perfect, `BANC→FAFB` weakest at 12/21). **Only `DN1pA` is cohesive in all 57 cells**; the least are `DN2` 43/57, `s-CPDN3B` 47/57, `s-CPDN3E` 48/57, then `5th-LNv` and `DN1pB` at 50/57. Robustness is IN the table, not in a probe: every test runs again against `outside_t` (neither endpoint, the population baseline) and `comparator_swap_by_cell.csv` counts what survives: **79 of the 104 failing tests still fail against the population baseline, while only 4 of the 1,093 passing ones lose significance under the swap** — which is how a small-block verdict can be required to name its comparator. Two DROCAT-side findings its gates caught: `type_avg_bodyid_similarity_rank_corr_*` is **not** a fold of DROCAT's own matrix (≤ 0.1388 disagreement, `profile_comparator.py:12707` re-scores pairs in `type_bodyids` list order; the other four metrics fold to 7.8e-16 across 36 cells), and a `profiling_*` folder chosen by name order is the **tier-0 lane** (§2.37). Record: `records/2026-10-13_type_mapper-intra-vs-inter-similarity-settled685/`; its `--perm 1000` pre-flight is a process record at `archive/2026-10-13_superseded/141553/records/`. **Quotable — every input folder is the clean-`78ffc8e` generation.** Drawn by `59` (§2.41) into the same standalone folder. |

### 2.41 The cohesion census drawn per dataset (`59`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/profiling_and_comparison/similarity_statistics/figures/{MCNS,FAFB,BANC,cross-dataset}.{png,svg}` (300-dpi PNG beside the editable SVG) + `figure_manifest.json` | `analysis/59_cohesion_by_dataset_figure.py` → reads `…/tables/similarity_per_cell_per_type.csv` (`58`'s census, 1,197 rows) and, for every pair value it plots, the `source_matrix` file each row names; the curated palette through `04.load_palette()`, the plot contract and the swarm packer from `analysis/_symmetry_swarm.py` | **Where each type fails, per volume, and at what value.** Three panels: a map whose **lightness is the AUC** (chance 0.5, saturating at 0.85 — the connectivity census sits at AUC ≈ 0.995, so a linear scale would be one colour) and whose **hue is the similarity definition** (three CIELAB ramps on one L* ladder, so `VEC·I` and `NB·I` separate by colour while staying comparable); distribution panels drawing every within-type pair and the between pool's exact quartiles with a seeded subsample, the two means joined so the gap is the delta; and a key generated by the code that draws the glyphs. Significance rides on marks only (`///` rank, `...` delta, `x` both, red frame delta ≤ 0) with each marked cell printing its delta. The cross figure asks the different question — does a label's own neuron in the OTHER volume beat a different-label neuron there — on one shared value axis, and is mostly cohesive (FAFB→BANC weakest). Gates recompute each pool against the row's own published means, medians and pair counts, refuse an undocumented glyph, and measure that no point reaches past its column. Record: `records/2026-10-13_type_mapper-cohesion-figures-all685/`. **Quotable — its input table is the clean-`78ffc8e` generation** |
| `archive/2026-10-16_clock-similar-candidates-typepass/data/profiling_and_comparison/clock_similar_candidates/{manifests/{availability,workload_estimate,pilot_measured_costs,checkpoint_*_{preflight,pilot}}.json, tables/{parent_roster,background_ids_*,pilot_*}.parquet, tables/csv/{background_ids_*,pilot_*}.csv, snapshots/FAFB__*, backend_runs/<run_id>/<dataset>/pilot_*, backend_runs/_superseded/}` — 21 Parquets, 14 CSV views and the pilot's own exports, moved whole on 2026-10-16; `tables/csv/queries.csv` and `manifests/{input_manifest,signatures}.json` stayed in the live study folder because the type-level chain reads them | `analysis/60_clock_similar_candidates.py` → DROCAT `comparison.profile_comparator.HomologFinder.get_profiles_batch` + `ProfileComparator.combined_score_intra_dataset` (the within-dataset partner-**bodyId** scorer) and `comparison.morph_cross_dataset.{dataset_bodyids, null_sample, qualify_visualized_pairs}` (production vector_v2, null mode) | Preflight and the engineering pilot of the clock-candidate protocol (plan §15). `queries` / `parent_roster` / `background_ids_*` are the frozen membership and the seeded background; `pilot_connectivity_{pairs,gate,reference_bars}` carry the C evidence — per-query floors, margin, and the **three-way pass/fail/unassessable census** a two-way "0 passing" line would hide; `pilot_{vector_pairs,morphology_bars,null_ids,null_parity,qualification_batches}` carry the qualification, the driver-side null ledger and its parity against the helper; `pilot_nominations` carries the fast-search lane with the rank-monotonicity proof of which metric actually sorted it; `manifests/{input_manifest,signatures,availability,workload_estimate,pilot_measured_costs}.json` carry the live backend identity and the per-unit costs the cohort budget is derived from. **No candidate result, no cross-volume evidence, and no locked C floor** — the floor this pass measured is ≈0 (plan §15.2) and raising it is the cohort stage's first decision. Record: `archive/2026-10-16_clock-similar-candidates-typepass/records/2026-10-15_clock-similar-candidates-preflight-pilot/` — moved whole on 2026-10-16 when revision 5 replaced the cohort shape these costs priced, and its numbers stay cited by plan §15. **Working, not quotable: DROCAT `2b892f9d` is dirty** (AGENTS.md §5). Parquet stays on disk (`*.parquet` is ignored and no tracked file here is one); the CSV views are the versioned core |
| `data/profiling_and_comparison/clock_similar_candidates/tables/csv/{homolog_groups,group_type_ranking,rendered_types,rendered_neurons,rendered_candidate_pairs,outsider_type_rollup,summary_by_group,morph_values}.csv` + `tables/{homolog_pairs,morph_values,rendered_candidate_pairs}.parquet` + `README.md` | `analysis/60_clock_similar_candidates.py` → `HomologFinder.find_homologs_multi` (fast mode at the UI's built-in defaults) and the run's own `visualization/` scenes, then `morph_cross_dataset.{fetch_source_skeletons, transform_queries, score_pairs}` | **Revision 5's completed type-level pass (plan §16.5)**: 42 group searches, 36,387 rows (21 settled groups per volume, no duplicate `(dataset, source, target)` pair), the backend's own `visualized`/`visualization_rank` markers selecting 2,019 candidate cells — 1,544 of them within `morph_per_type=10`, published as `within_per_type_cap` rather than filtered out — **80,088 pairs with a vector_v2 value (100%, both volumes, after 212 male-CNS skeletons were fetched through NeuPrint)**. `morph_values` is per pair with `state` and a named `reason`; `summary_by_group` carries each group's outsider leader; `outsider_type_rollup` is the 292-row breadth/strength table — the cross-volume agreement there is `CB0386`. **Nothing is qualified** (no null, bar, verdict, NBLAST) and the §9.2 cohort stages stay unrun. Pair-level tables are committed in both forms (Parquet plus its CSV mirror, force-added), and `writes.format` in `homologs_manifest_*.json` is what proves one frame wrote both. Record: `records/2026-10-16_clock-similar-candidates-typepass/`. **Working, not quotable: DROCAT `2b892f9d` dirty.** |
| `data/profiling_and_comparison/clock_similar_candidates/tables/{group_top3_analogues,rank_union_positive_pairs,group_top3_shared}.{parquet,csv}` + `visualization/group_top3_shared/` + `visualization/group_top3/{rank_union,jaccard}/{flywire_FAFB_v783,male-cns_v1_0}_top3_all_types.html` + `manifests/{group_top3_manifest,group_top3_render_manifest}.json` | `analysis/62_clock_group_top3_scenes.py` → reads `60`'s `homolog_pairs` + `queries`, then DROCAT's visualization→skeleton backend `visualize_skeleton.VisualizeSkeleton` (`legend_mode='tree'`, `skip_synapse=True`, tube meshes, the volume's native brain outline, colour from `04.load_palette`) | **Which three outsiders each clock type reaches, one metric at a time, and what they look like.** 252 rows = 42 (volume, type) × 2 metrics × rank 1–3 over 177 distinct outsider cells; one best pair per cell, value descending then bodyId ascending, so the cut is deterministic and a short group publishes its shortfall instead of padding. The two rankings **disagree at the head**: no shared cell in 14 of 42 groups, rank-1 agreement in 5, one identical list (FAFB `DN1pD`); FAFB's `rank_union` leader is negative in 19 of 21 types (the positive scale belongs to clock↔clock pairs — only 9 of 21,932 outsider rows exceed 0), and 8 of those 9 are untyped male-CNS `rare`/`unidirectional` cells the search never rendered, so they carry no vector_v2 value. Four pages, each a 21-root tree — root = the clock type, branches `clock` and `similars`, the rank and similarity tagged on the bodyId leaf (`43565_MeVP14_L (#2 RU -0.205)`) — 25–29 MB, untracked as renders with sha256 in the render manifest. Verified by the run's own `viz_layer_info.csv` (42 layers, 305/308 neurons present), its `parameters.txt` (`Legend Mode: tree`), a parse of the emitted `trace.meta.drocatLegend` rows (21 roots, both branches under each, 63/63 tagged similar leaves), and a real-browser DOM + screenshot check served over `127.0.0.1`. `rank_union_positive_pairs` is the same driver's `--stage positives`: every pair row whose `rank_union` exceeds zero (517 of 36,387 — **508 of them clock-to-clock**, 9 outsider rows over 5 male-CNS cells in 6 groups, none with a vector_v2 value), with a `scope` column and a per-(group, scope) rank; its page `visualization/rank_union_positive/<volume>_outsider_positives.html` draws the outsider side only, and FAFB is recorded as `no_outsider_row_exceeds_zero` rather than rendered empty. `group_top3_shared` is `--stage shared`: the cells BOTH metrics put in the same type's top-3 — 42 agreements over 40 cells in 28 of 42 (volume, type) groups, only 11 of them at the same rank in both — with both ranks, both values and `rank_agrees`, drawn per volume as `group_top3_shared/<volume>_agreed_analogues.html` (root = the type, `clock` + `shared` branches, leaves tagged `(J #1 +0.264 · RU #3 -0.194)`), the 14 groups with no agreement published by name. Record: `records/2026-10-16_clock-similar-candidates-group-top3/`. **No qualification claim** (no null, bar, verdict, NBLAST); working, not quotable: DROCAT `2b892f9d` dirty. |

### 2.42 Per-dataset intra-clock direct network at the unified 3-synapse baseline (`63`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/tables/01_baseline_network_<ds>_type_edges.csv` (`dataset,type_pre,type_post,weight,connection_ratio,nt_type,connection_ratio_adj`) + `01_baseline_network_summary.csv` | `analysis/63_intra_clock_network_baseline.py` → Connection > Network backend `coana.FindNeuronConnection(...).InitializeNeuronInfo().FindNetwork()`, `custom_mapping_file` = `53`'s LabelMapper (§2.36), query = the 21 label chips, `skip_bodyId=True` (FindNetwork forces `max_interlayer=0` → direct only); shared library `analysis/_clock_network_support.py` (label-map re-gate, `filter_kwargs`) | **Which of the 21 clock types connect directly within each volume, measured whole.** All volumes at **synapse ≥3**: FAFB **208**, male-CNS **207**, BANC **144** type-edges (autapses excluded), each 21/21 labels; `64`'s density-alignment lane remains its own comparison. Bulk run folders stay under the ignored `data/processed/clock_network/`. **Ratio denominators:** `connection_ratio` divides by the label roster's threshold-free F9 incoming mass (all edges at ≥1) — DROCAT `020c32eb` made every mapper label resolve through its roster, correcting BANC's `APDN3` (3711, not the 7-member native type's 2571) and `DN1pA` (609, not 700), i.e. **14** BANC ratios; FAFB/male-CNS and all weights are unchanged. The export also carries `connection_ratio_adj` (DROCAT `af32b2e2`), which at the unified ≥3 floor **differs from `connection_ratio` on all 208 FAFB and 207 male-CNS rows** (max 0.107 / 0.062), while BANC's 144 stay equal because its release is itself 3-floored. Record: `records/2026-10-18_type_mapper-intra-clock-baseline-network-v5/`. **Quotable — clean `8a51551a` (`drocat_dirty: false`); all weights ≥3, FAFB 356→208 and male-CNS 344→207 type-edges, BANC 144 after the autapse rule (v4 archived to `archive/2026-10-18_superseded-clock-network-unified-floor/records/`; older generations as above)** |

### 2.43 Cross-dataset clock conservation — FAFB∧MCNS conserved + BANC agreement, non-clock one-interlayer (`64`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/tables/{02_conserved_fafb_mcns.csv, 02b_conserved_fafb_mcns_aligned.csv, 03_fafb_mcns_only_conserved.csv, 04_nonclock_1hop_paths.csv, 05_density_alignment.csv, 06_cross_dataset_run_census.csv}` | `analysis/64_clock_conserved_cross_dataset.py` → Cross-dataset > Paths backend `comparison.ComparisonParameters + ComparisonAnalyzer.run_comparison()/export_results()`, `overall_mapping_json` = `53`'s map, query = 685 settled bodyIds, `comparison_mode='path'`; six configs {all-3, FAFB+MCNS} × {standard [3], auto density-alignment [1,3,5,10,20]} × {max_interlayer 0,1} | **Which clock↔clock connections are conserved between FAFB and male-CNS, and does BANC agree.** At ≥3 direct: union **256**, conserved FAFB∧MCNS **174** (the dedicated 2-dataset run reproduces 174 of 241), BANC present on **117**. Auto mode's `threshold=3` rung equals the standard census — its aligned tiers are sparser subsets; it writes a **different schema** than standard (query-tagged `weight_<ds>`/`threshold_<ds>`, per-query `path_presence_matrix_query_*`), so the reader is schema-adaptive and counts DISTINCT edges, and `--reuse-existing` re-extracts from a folder without re-bootstrapping. The one-interlayer rule keeps only paths whose intermediates are all NON-clock (the backend has no exclusion pool, `intermediate_labels=[]`): all-3 keep **4,351** / drop **2,659** clock-routed paths. Record: `records/2026-10-18_type_mapper-clock-conserved-cross-dataset-v3/`. **Quotable — clean `3119e8d5`; the whole 11-rung per-query census is field-for-field identical through `comparison_analyzer.py`'s 102-line cell-style change, which is what makes that change safe to have landed between generations** |

### 2.44 BodyId-level transmitter conservation under a 100% within-type rule (`65`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/tables/{07_nt_per_type_edge_<ds>.csv, 08_nt_within_type_inconsistencies.csv, 09_nt_conservation_fafb_mcns.csv, 10_nt_conservation_summary.csv}` | `analysis/65_clock_edge_transmitter.py` → re-runs the Network backend at `skip_bodyId=False` (synapse ≥3) so `connection_info_bodyId.csv` carries a per-edge presynaptic `nt_type_pre`; labels keyed from `53`'s mapper, canonicalised by the **live** `comparison.comparison_analyzer.ComparisonAnalyzer._NT_NORMALIZATION_MAP` (imported, not copied); scored against `64`'s `02_conserved_fafb_mcns.csv` | **Is a conserved clock connection's transmitter consistent at bodyId level, and do FAFB and male-CNS agree.** The type-edge `nt_type` is DROCAT's `aggregate_function='first'` over its member bodyIds (`coana.py:3173`) — it hides disagreement — so a type-edge counts as consistent only if EVERY bodyId pair shares one canonical NT. Within-type inconsistencies at ≥3: FAFB **40**, male-CNS **0**, BANC **21** (61 total; FAFB's dominated by `unknown` presynaptic transmitters, e.g. `DN1pA→s-CPDN3C` = unknown:98 / glutamate:19). Over the 174 conserved FAFB∧MCNS direct edges: **114 agreeing, 22 disagreeing, 38 heterogeneous** — against **134** if each side's majority transmitter is compared ignoring within-type consistency; the 20-edge drop to 114 is the heterogeneity, reported rather than averaged. Record: `records/2026-10-18_type_mapper-clock-edge-transmitter-v3/`. **Quotable — clean `3119e8d5`; tables byte-identical to the v2 pass** |

### 2.45 The conservation and transmitter tiers drawn as connection heatmaps (`66`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/figures/{clock_conservation_heatmap_heatmap.html, clock_conservation_colormixer_heatmap.html, clock_network_{FAFB,MCNS,BANC}_heatmap.html, clock_network_{FAFB,MCNS,BANC}_transmitter_heatmap.html, clock_transmitter_heatmap.html}` (5.2 MB each) + `data/clock-network/tables/11_conservation_classes.csv` | `analysis/66_clock_conservation_heatmap.py` → classifies `64`'s all-three run (`06_cross_dataset_run_census.csv` → the `a3_std_t3_d0` run root → `unified_edge_comparison.csv`) into `11_conservation_classes.csv`; draws with DROCAT vispath `VisualizePath(...).build_network().create_heatmap(cell_fill, cell_outline, fill_scale, fill_label, fill_value, fill_range, node_universe, init_clustered)` — the per-cell style API requested in `DROCAT_issue_heatmap_per_cell_style.md` (shipped `798c025d`; grid `3119e8d5`; cell values `d7193a6c`+`f18536a9`; legend `2a041d70`; ramps `ff7674ee`; pinned range + parallel bars + titles `be672008`; editable ramps and scale-following domain `470978d6`; controls in the Color card `decb800c`; per-bar ranges `94bc83c8`+`4cb9d738`; plate order unclustered `44170268`; tick bars off, names kept `a90885a0`; no grid, square cells keep the pinned range `7050bde9`; export at the rendered size with vector cells `e8e4951c`; every raster vectorised `fb771f8c`; metric-aware bars `f664cbc7`; panel ranges + per-colormap contrast `8f8ecb47`; ratio denominator `020c32eb`; adjusted-ratio export `af32b2e2`; adjusted ratio as a heatmap metric `f49a07fa`; flat classes painted `08f691f`; flat edits apply and ramps beat stale flat saves `4a32c1a`; a saved metric initializes its own matrix `5df2aa0`). Per-volume pages use `63`'s `01_baseline_network_<ds>_type_edges.csv` and import `04.BRAIN_MESH_HEX` | **Nine pages on ONE 0–800 synapse domain, every ramp starting at white, plate order, no clustering, names without tick bars.** Conservation: the **256-edge union**, **Greys unique (70) / Greens shared by 2 (69) / Oranges conserved in 3 (117)**, white none (185 of 441), shaded by the mean synapse count, three parallel bars. Spectrum mixer: seven membership classes as light-mixed theme hues (`#BD7B84`, `#BE9120`, `#268D87`, `#9F8970`), white→mix ramps, seven bars. Per-volume: that volume's own matrix at the unified ≥3 floor (FAFB 208 / male-CNS 207 / BANC 144) as white→theme ramps, one bar. Their transmitter versions: the **dominant known transmitter** (bodyId majority after dropping unknown/unclear) with a **dotted outline** on every pair not 100% consistent within the type pair (40 FAFB, 0 MCNS, 26 BANC). All three carry the custom BANC preset — four white-based ramps (Glut `#ffffff→#32d262`, ACh `#ffffff→#ffbb00`, unknown `#ffffff→#000000`, mixed `#ffffff→#00eeff`), **Adj. Ratio/sqrt**, and every category ceiling at **0.30 (30%)**; transmitter labels are ACh/Glut/Ser/DA/GABA and all six per-volume pages draw their row/column names in the volume theme colour. Adjacent dotted frames draw a shared edge once (upper/left owner, DROCAT `fb6feabe`), so overlapping dots no longer read as a solid line. Transmitter: the **117 conserved-in-3** edges filled by the transmitter named by **at least two of FAFB / male-CNS / BANC** on the user's saved two-point ramps — glutamate `#8accff`→`#32d262` 75, acetylcholine `#ffe229`→`#ff5005` 41 — with **45 cells outlined because exactly two datasets agree**; the no-agreement class (1: three different calls, or unknown) has its own **standalone grey bar** (both endpoints `#4c4848`, editable). The page keeps the saved UI storage key so its scale/ranges reload; flat classes paint from their field colour and a class-colour edit repaints them, while a ramp wins over a stale flat save (DROCAT `08f691f`, `4a32c1a`). **Every page carries three metrics** — Synapse Count, Connection Ratio and **Adj. Ratio (threshold-conditioned)** (mean over the datasets carrying the edge on shared pages, the volume's own on per-volume pages); the bars follow the metric (0–800 synapses, **0–1 for both ratios** with quarter ticks and separate override keys), the Cell style panel's ranges are keyed per metric, and the value-label contrast is computed from each cell's own colormap. At the unified ≥3 floor the adjusted ratio differs from the plain ratio on every FAFB/male-CNS row and stays equal on BANC (its release is 3-floored), so the third metric is the comparable share for the re-run pages. The Scale buttons transform the ACTIVE metric (log₁₀/sqrt of the ratio is the ratio's transform, not a precomputed synapse one — DROCAT `cc777b6e`). The Scale control is Linear / **Log₁₀** / √ — Log₂ retired (`5e5099ec`). Record: `records/2026-10-20_type_mapper-clock-conservation-heatmap-v50/`. **Quotable — clean `f22c5055` (`drocat_dirty: false`)**; per-volume matrices at the unified ≥3 floor (208/207/144), the three metrics offered on every page, and the value display in the metric's unit — **synapse counts whole; ratio cells a one-decimal percentage NUMBER (no % mark), the bars carrying the %** (0.0%–100.0%). Superseded generations archived (the theme→NT per-volume v44 at `archive/2026-10-19_superseded-dataset-transmitter-outline/records/`, the pre-preset v45 at `archive/2026-10-19_superseded-banc-transmitter-preset/records/`, the preset v47 at `archive/2026-10-19_superseded-shared-dashed-edges/records/`, the shared-edge v48 at `archive/2026-10-19_superseded-transmitter-abbrev-axis-colors/records/`; v33 at `archive/2026-10-18_superseded-clock-heatmap-two-metrics/records/`; v32 at `archive/2026-10-18_superseded-clock-ratio-denominators/records/`) |

### 2.46 The 21 clock types as one padded, per-dataset table (`67`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock_validated_expanded/combined_clock_21types_per-dataset.csv` (17,116 B, LF, sha256 `b0837910dc79…`) — 7 columns `validated_type, FAFB bodyId, FAFB type, MCNS bodyId, MCNS type, BANC bodyId, BANC type`, 249 data rows in 21 contiguous blocks in the article's PLATE order (`docs/type_order.md`) | `analysis/67_combined_clock_21types_per_dataset.py` → reads **`LabelMapper_clock_FAFB-MCNS-BANC.csv`** (§2.36) as the AUTHORITATIVE MEMBERSHIP (which types, which members, and the member order inside each block) and takes the SECTION ORDER from **`docs/type_order.md`** — that doc's own table is parsed, not retyped, and gated to be exactly §0's 21 types (`66.TYPE_ORDER` hardcodes the same list for the heatmaps); then resolves every member back to its own table for the **native `type`**: `data/clock_native/fafb_circadian_clock.csv` (242), `MCNS_validated_245.csv` (245), `BANC_validated_198.csv` (198). BodyIds read as STRINGS (§9). No DROCAT call on the read path: this is a re-shaping of an already-published mapping, and it re-derives the mapping's counts independently by pivoting the three sources | **The 685-neuron settled map, readable across the three volumes line by line.** Each type block is `max(FAFB, MCNS, BANC)` rows tall and the shorter columns are blank; the blocks run `l-LNv · s-LNv · 5th-LNv · LNd_CRY+_ITP+ · LNd_CRY+ · LNd_CRY- · LPN · DN1a · DN1pA–E · DN2 · APDN3 · l-CPDN3 · s-CPDN3A–E` with heights 8·8·2·2·4·6·6·4·8·4·4·8·4·4·12·2·38·25·36·39·25 = **249**, filled cells **242 + 245 + 198 = 685**, 62 padding cells, and the padding is not spread evenly — **FAFB 7 · male-CNS 4 · BANC 51**, and the padding sits where the volumes disagree: BANC in 7 sections (51 cells, 17 of them in `s-CPDN3C` alone), FAFB in 3 (7), male-CNS in 3 (4). Widest blocks `s-CPDN3D` 39 and `s-CPDN3A` 38; the 7 blocks where the volumes disagree on size (FAFB/MCNS/BANC) are `l-LNv` 8/8/6, `DN2` 3/4/3, `s-CPDN3A` 38/37/31, `s-CPDN3B` 25/23/16, `s-CPDN3C` 32/36/19, `s-CPDN3D` 37/39/35, `s-CPDN3E` 25/24/14 — the other 14 are equal on all three. Gates: `docs/type_order.md` parses to 21 unique rows equal to §0's 21 types, the mapper has 21 rows in §0 order, 685/685 members resolve in their own source, each source's **grouping** label (FAFB `type`, MCNS/BANC `settled_type`) equals that row's `std_label`, per-type counts equal a direct pivot of the sources, every written block re-reads **byte-equal to the mapper cell** it came from, and the `validated_type` column equals the plate order repeated per block. **The order doc's own numbers are NOT used**: it states its `MCNS / FAFB / BANC` column is the deck's labels and not a re-count, and those labels differ from these settled tallies on **12 of 21** types (e.g. `LPN` 7→6 BANC, `DN1pA` 9→8, `DN2` 2→3, `s-CPDN3C` 16/32/20→36/32/19); the differences are listed in the manifest rather than reconciled. **Basis asymmetry, stated not smoothed** (§3 below): FAFB's native `type` == `validated_type` on all 242 because `53` pivots FAFB on `type` and settles the other two on `settled_type` — so the FAFB type column is a restatement of column 1, while MCNS differs on **213/245** and BANC on **169/198**, and those are the informative columns. **Row position aligns SECTIONS only — it pairs no neurons across volumes**: no cross-dataset bodyId pairing exists in these three files, and member order is copied verbatim from each mapper cell so a column read down a block reproduces it. Record: `records/2026-10-18_type_mapper-combined-clock-21types-per-dataset/` — the date+topic folder holds several passes of `67` (§5 lets a folder be UPDATED): the first (15:41) wrote the same 249 rows in AGENTS.md §0 order (`99ddbbaa5243…`), the second (15:49) re-ordered the sections to the plate order, and every pass since has been a **byte-identical re-run** of `b0837910dc79…` — that equality is the idempotence witness, published per pass as `re_run_digest_witness`, and it is what let the later passes (a re-pin of `docs/type_order.md` after that doc's own edit, then record-text wording) move no number. Each earlier pass keeps its `record.md` + `combine_manifest.json` beside the current ones under `…-<stamp>` suffixes. `combine_manifest.json` pins the five input digests (mapper + order doc + three sources), the section order and its source, the per-type and per-section padding counts, the native-vs-validated tallies and the plate-label differences above. **Quotable — clean `7050bde9`, `drocat_dirty: false`; all gates green** |

### 2.47 Hemisphere-aware intra-clock direct network — ipsi vs contra, conserved (`69`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/tables/12_hemisphere_ipsi_<ds>.csv`, `12_hemisphere_contra_<ds>.csv`, `12_hemisphere_summary.csv`, `12_hemisphere_conserved_edges.csv`, `13_hemisphere_conserved_all_datasets.csv` + `data/clock-network/figures/clock_hemisphere_{ipsi,contra}_conserved_{all,FAFB,MCNS,BANC}_heatmap.html`, `clock_hemisphere_conserved_all_42node_network.html`, `clock_hemisphere_{ipsi,contra}_conserved_all_network.html`, `clock_hemisphere_inter_conserved_all_42node_network.html` | `analysis/69_clock_hemisphere_network.py` → the same Connection > Network backend and 21-label query as `63` (§2.42), with `separate_hemispheres=True` (type labels suffixed `_L`/`_R`/`_U`) and `symmetry_analysis=True`; DROCAT writes `hemisphere_symmetry/` (`symmetry_ipsi.csv`, `symmetry_contra.csv`, `symmetry_summary.json`, `conserved_edges.csv`, `unconserved_edges.csv`, `pairwise_strength.csv`, `type_counts_by_role.csv`) into the ignored run folder; the script gates the four suffix classes against the summary, intersects the per-volume conserved sets, and draws the all-three sets and each volume's own conserved set with vispath (`create_heatmap` / `create_network`, the network with a declared `network_node_universe` from DROCAT `8c44a5d`, bracket side suffixes and mirrored property edits from `9e35972`) in plate order | **Which clock type-edges are ipsilateral (L→L and R→R) and which contralateral (L→R and R→L), and which are conserved across the two directions of their class — ALL volumes at synapse ≥3 (user, 2026-10-18).** The floor inspection: BANC's release is itself 3-floored (8,691,309 rows, min 3, 0% below); FAFB (19,773,733 rows, min 1, **66.7% below 3**) and male-CNS (25,862,574 rows, min 1, **58.9% below 3**) are not, so only their run thresholds reach the floor. Conserved pairs: **FAFB ipsi 134 of 192** (L 161 · R 165, J 0.698) and **contra 42 of 81** (LR 58 · RL 65, J 0.519); **male-CNS ipsi 136 of 190** (158 · 168, J 0.716) and **contra 56 of 103** (85 · 74, J 0.544); **BANC ipsi 59 of 127** (99 · 87, J 0.465) and **contra 27 of 55** (40 · 42, J 0.491). All 21 types on both sides in every volume. Restricting to pairs conserved in **all three** leaves **50 ipsi + 23 contra**; `13_…csv` carries each volume's `min(weight_a, weight_b)` and the mean used by the figures (EIGHT heatmaps — per class the all-three consensus page plus one page per volume — on ONE domain pinned per class across its four pages, ipsi 0–425 and contra 0–200 synapses, so a shade means the same mass everywhere in the class; a volume cell is that volume's own `min(weight_a, weight_b)`, the consensus cell the mean of the three; every page carries weight + ratio + ratio_adj, and a volume's row/column names are dyed its theme hue (FAFB `#FF7F0E`, male-CNS `#1F77B4`, BANC `#2CA02C`, imported from `04`) because the class shares one ramp; ONE combined network, 42 nodes (`<type>[L]`/`<type>[R]`) and 146 edges (two per conserved pair per class), nodes filled with the **plate-page-1 per-type hue at 0.80× the mean saturation and 1.21× the mean lightness** (S 0.581016 → 0.464813, L 0.590570 → 0.714590; raw palette S 0.00–1.00 / L 0.35–0.84; the 12 types whose page-1 hues lay within 4° of a neighbour are re-spaced to a ≥7° rendered separation, so all 21 fills are distinct; labels `<type>[L]` on the left, bare `<type>` on the right; IDs keep `[R]`), edges **grouped L-L / R-R / R-L / L-R** with four hues, a footer legend and an **Edge Groups** entry in the Groups selector for recolour/selection (each edge also records its direction), carrying weight + ratio + ratio_adj so the page offers Synapse Count / Connection Ratio / Adj. Ratio; l-LNv's two nodes are isolated but shown, and Mirror Hemispheres applies node edits to the partner). The combined page also opens on the user's saved 42-node arrangement (`user_data/clock_hemisphere_42node_layout.json`, 42 positions, saved 2026-10-18T15:07:26Z), baked in after the initial layout — positions only, so the saved state's colors and filter do not override the fills. The ipsilateral class page likewise opens on `user_data/clock_hemisphere_ipsi_layout.json` (21 positions, saved 2026-10-18T17:27:37Z; positions only). Soma sides: BANC's six blank-side s-CPDN3 neurons take `75`'s curated sides through DROCAT's `soma_side_overrides` (`ce2f8cc`), gated to agree with the release on the other 192, so BANC reads L/R/U **101/97/0** and its 26 formerly U-touching edges (155 synapses) rejoin the four direction classes; FAFB/male-CNS 0. Record: `records/2026-10-20_type_mapper-clock-hemisphere-network-v30/`. **Quotable — clean `f22c5055` (`drocat_dirty: false`)** — the eight pages' cell values are gated against the two tracked conserved tables and spot-checked in Chrome against the mirror tables; the combined page keeps the four direction groups (146 edges); the ipsilateral and contralateral pages collapse the mirror halves to 21 type-level nodes (50 and 23 edges, binned by the among-dataset mean weight into 1–20 / 21–50 / 51–100 / >100 and painted in the same class hex at 20/40/75/100% real line opacity (the arrowhead carries the same hex as the body); each band is a selectable Groups entry, with a four-chip legend), and the inter-hemisphere page keeps the 42 nodes with only the right-sourced directions (56 R-R edges, each the mean of L-L/R-R, + 23 R-L edges, each the mean of R-L/L-R; 78 edges, same fills/metrics/saved arrangement); heatmap values are whole-number synapses, the Mirror Hemispheres toggle only arms the partner edits (no layout refresh), the Hide-Edges filter + edge labels follow the active metric including the adjusted ratio, the network carries the type palette + four direction groups, and edge alpha 0 hides the arrowheads too (`a0b7816`, guard `7c7b69b`); the underscore/bracket-less v5 generation is archived at `archive/2026-10-18_superseded-clock-hemisphere-network-bracket-metrics/records/`, the pre-format v6 at `archive/2026-10-18_superseded-value-display-format/records/`, the cell-% v7 at `archive/2026-10-18_superseded-cell-percent-mark/records/`, the adj-filter v8 at `archive/2026-10-18_superseded-network-adj-filter/records/`, the pre-palette v9 at `archive/2026-10-18_superseded-network-palette-groups/records/`, the pre-selector v11 at `archive/2026-10-18_superseded-network-edge-groups-label/records/`, the single-network v14 at `archive/2026-10-18_superseded-hemisphere-network-single/records/`, the 42-node class v15 at `archive/2026-10-18_superseded-class-network-hemi-nodes/records/`, the raw-palette v16 at `archive/2026-10-18_superseded-palette-normalization/records/`, the mean-level v17 at `archive/2026-10-19_superseded-palette-mean/records/`, the mean-level v18 at `archive/2026-10-19_superseded-palette-mean-level/records/`, the close-hue v19 at `archive/2026-10-19_superseded-42node-layout/records/`, the saved-layout v20 at `archive/2026-10-19_superseded-inter-hemisphere-view/records/`, the inter-hemisphere v21 at `archive/2026-10-19_superseded-class-weight-bins/records/`, the weight-band v22 at `archive/2026-10-19_superseded-selectable-weight-bands/records/`, the selectable-band v23 at `archive/2026-10-19_superseded-ipsi-layout/records/`, the hex-blend v24 at `archive/2026-10-19_superseded-alpha-bands/records/`, the alpha v25 at `archive/2026-10-19_superseded-arrow-restore/records/`, the pre-blended-arrow v26 at `archive/2026-10-19_superseded-arrow-body/records/`, the two-heatmap v27 at `archive/2026-10-19_superseded-per-volume-hemisphere-heatmaps/records/`, the uncorrected-side v28 at `archive/2026-10-20_superseded-uncorrected-banc-sides/records/`, the per-class v3 at `archive/2026-10-18_superseded-clock-hemisphere-network-per-class/records/`, the mixed-floor v2 at `archive/2026-10-18_superseded-clock-hemisphere-network-mixed-floors/records/` |

### 2.48 The bodyId layer under the type matrix — coverage at both floors and pair strength (`74`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/tables/14_bodyid_coverage_per_type.csv`, `14_bodyid_coverage_summary.csv`, `15_bodyid_pair_edges_{fafb_v783,mcns_v1_0,banc_v888}.csv` + `data/clock-network/figures/clock_bodyid_coverage_by_type.{png,svg}`, `clock_bodyid_pair_strength.{png,svg}` | `analysis/74_clock_bodyid_coverage.py` → the same Connection > Network query as `63`/`65`/`69` (source = target = the 21 settled labels through `53`'s LabelMapper, direct only) at `skip_bodyId=False`, run **twice per volume**: `min_synapse_num` 1 (pre-floor) and 3 (the article floor); reads `data_details/connection_info_bodyId.csv` (`bodyId_pre/post`, `weight`, `connection_ratio`, `connection_ratio_adj`) | **Which neurons of each clock type actually carry an intra-clock connection, and how strong a connected pair is.** Coverage: **FAFB 242/242 (100%) → 239/242 (98.8%)** at the floor, **male-CNS 245/245 → 240/245 (98.0%)**, **BANC 172/198 (86.9%) at both floors** (its release is itself 3-floored; autapses are excluded upstream). Pairs: FAFB **6,823 → 2,004** (20,198 → 14,188 synapses), male-CNS **6,359 → 2,446** (24,982 → 19,766), BANC **664 → 664** (4,162). Mean synapses per pair (95% t interval): FAFB 2.96 ± 0.11 → **7.08 ± 0.32**, male-CNS 3.93 ± 0.15 → **8.08 ± 0.34**, BANC **6.27 ± 0.41**; mean floor-conditioned share of the post's input **3.34% / 2.11% / 4.57%**. Three findings the type matrix hides: the floor costs male-CNS **half its `l-LNv` neurons** (8/8 covered pre-floor, 4/8 at ≥3 over 4 pairs worth 14 synapses); **BANC's 174 autapses** (2,360 synapses; FAFB/male-CNS 0 among the clock neurons) are dropped by DROCAT's default, so its coverage reads **86.9%** over 664 pairs; and **BANC's six unconnected neurons are NOT its six side-less `_U` neurons** from `69` — the sets do not overlap. Grouping the floor table by type pair returns **208 / 207 / 144** type-edges, reproducing `01`/`11` from the neuron level. Both figures follow the lab's `SWARM_BAR_PLOT_SPEC.md` (Arial, editable SVG text, axes-area sizing, no grid, top/right spines hidden, theme hues at face alpha 0.6 over a solid edge); `--figure-only` redraws them from the tracked tables. **Needs DROCAT `c868dd3`**: `FindNetwork` attached `connection_ratio_adj` to the type table only, so the bodyId export had just the threshold-free F9 share — the script gates on the column. Record: `records/2026-10-20_type_mapper-clock-bodyid-coverage-v3/`. **Quotable — clean `f22c5055` (`drocat_dirty: false`)** |

### 2.49 BodyId coverage as vispath heatmap pages (`76`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/figures/coverage/clock_{presynaptic,postsynaptic,connection}_coverage_{FAFB,MCNS,BANC,average}_heatmap.html`, `clock_bodyid_pair_strength_{FAFB,MCNS,BANC,average}_heatmap.html` + `coverage_manifest.json` | `analysis/76_clock_coverage_heatmaps.py` → reads `74`'s tracked bodyId pair tables and the LabelMapper rosters (no backend call), pivots coverage per type pair, and draws eight pages with vispath `create_heatmap` in plate order, clustering off | **How much of each clock type takes part in a type-edge, and how completely.** Presynaptic coverage of A→B = distinct `bodyId_pre` / |A| × 100 per volume; postsynaptic = distinct `bodyId_post` / |B| × 100. Six volume pages ramp white → the volume's brain-mesh hue (`04`) on a pinned 0–100 % domain; the two averages follow `clock_conservation_heatmap_heatmap.html` — class = volumes carrying the pair (**Greys 1 / Greens 2 / Oranges 3**, white none) on the same 6-stop ramps, shade = average coverage — and the average is the elementwise three-volume mean, a volume without the pair contributing 0. Also **connection coverage** = `sqrt(presynaptic × postsynaptic coverage)` per type-edge (both sides engaged; average = elementwise mean of the per-dataset sqrt values, NOT sqrt(mean pre × mean post) — the orders differ on 147 of 256 cells, up to 1.77 points) and **mean bodyId-pair strength** = summed synapses / connected pairs on a shared **0–75** domain (average = mean over the volumes carrying the pair, never zero-diluted). Filled cells 208 / 207 / 144 per volume and 256 per average; ranges 2.6–100, 2.6–100, 2.9–100, 1.4 / 0.9–100. Show Values prints one decimal, exactly 100 prints `100`, and zero is seeded into the ignore list so absent cells stay unlabelled (DROCAT `4e1107d`); the pair-strength pages additionally print whole values bare — 3, not 3.0 (`cell_value_integers_bare`, DROCAT `e71f6bb`). Coverage is Network-basis (`74`), the conservation page's values Paths-basis (`64`). Record: `records/2026-10-20_type_mapper-clock-coverage-heatmaps-v2/`; v1's static PNG/SVG generation is at `archive/2026-10-20_superseded-coverage-static-figures/records/` |

### 2.50 Clock connections through one non-clock neuron, no direct synapse (`77`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/tables/16_one_interlayer_paths_<ds>.csv`, `16_one_interlayer_pairs_<ds>.csv`, `16_one_interlayer_summary.csv`, `16_one_interlayer_shared.csv` | `analysis/77_clock_one_interlayer.py` → one Complete-Paths run of the Paths backend (`comparison_mode='path'`, `path_mode='all'`, `pathfinding='StrongestFirst'`, `max_interlayer=1`, standard ≥3, source = target = the 685 clock bodyIds of `53`'s mapper; `skip_bodyId=True`) plus a raw-cache scan of each dataset's clock→clock connections at weight ≥ 1 | **Which clock type pairs talk to each other only through a single NON-clock relay neuron, and how strong that relayed connection is.** Paths with one non-clock intermediate are kept; a type pair is dropped when the dataset has ANY direct clock→clock synapse between the two types at ≥ 1 (the literal 'no direct synapses' rule), while the run floor ≥ 3 still applies to both hops. Strength = `min_weight` (the weaker hop). Measured at `f22c5055` (v1): FAFB **55 pairs / 155 paths / 78 relays** (strongest `APDN3→DN1pE` via SMP202, 124+154 → 124), male-CNS **62 / 253 / 115** (`l-CPDN3→l-LNv` via MeVC20, 335+1184 → 335), BANC **171 / 517 / 145** (`DN1a→l-LNv` via cM08c, 119+110 → 110); **51 pairs qualify in ≥2 volumes** (`s-LNv→DN1pA` 118/256/61; `l-CPDN3→l-LNv` 88/335/104). Floor disclosure: 133 FAFB / 129 male-CNS pairs would qualify under 'none at ≥3' but have sub-3 direct synapses; BANC 0. Record: `records/2026-10-21_type_mapper-clock-one-interlayer-v1/` |

### 2.51 The relay network — one non-clock neuron, no direct synapse, all three volumes (`79`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/figures/clock_one_interlayer_conserved_network.html` | `analysis/79_clock_relay_network.py` → reads `77`'s tracked `16_one_interlayer_pairs_<ds>.csv` + `16_one_interlayer_shared.csv` and the `77` run's per-dataset `connections_edge.csv` (hop ratios); no backend call | **How strong is a clock pair's relayed connection when it holds in every volume?** A pair enters when `77` qualifies it in FAFB, male-CNS AND BANC — **13 of 77's 51 ≥2-volume pairs**. Per volume: **Σ synapses = the sum over ALL parallel relay routes of each route's `min_weight`** (parallel ways add, not average); ratio and adj. ratio are the capacity-weighted mean of the routes' weaker-hop shares scaled by `w_path / w_edge`; the edge carries the mean of each over the three volumes. Drawn as a 21-node vispath network: node fills from the normalized plate-page-1 palette, edges `#008048` with the contra page's synapse-level opacity bands (1–20 20 % / 21–50 40 % / 51–100 75 % / >100 100 %; 2/9/0/2 edges) and **DASHED** strokes (every edge is indirect; per-edge `line_style`, DROCAT `5f3305de`), the metric dropdown offering **Relayed Synapses (Σ routes) / Connection Ratio / Adj. Ratio**, hover listing each volume's routes (relay, bottleneck, both hops). Strongest pair `l-CPDN3→l-LNv` (**187.3** syn over 5/5/1 routes; strongest relays cM08c / MeVC20 / cM08c; ratio 0.0177, adj 0.0197), then `s-LNv→DN1pA` (161.0 over 4/3/3) and `DN1pE→APDN3` (48.3 over 6/11/3). The strongest routes use 20 distinct relays; over all routes the volumes carry 50 / 64 / 20. Only `LNd_CRY-→l-CPDN3` keeps the same strongest relay (SMP346) in all three volumes. Three male-CNS routes through untyped bodyId-labelled relays (58112, 62312; 15 synapses) count in the sums but are not drawn and do not enter the ratio means. Record: `records/2026-10-22_type_mapper-clock-relay-network-v1/` |
| `data/clock-network/figures/clock_one_interlayer_relay_{FAFB,MCNS,BANC}_network.html` | same script and inputs; one page per volume | **Which interneurons carry those relayed pairs, and how strong is each hop?** Each page: **13 clock types + the strongest route's relay per pair** (10 per volume, 23 nodes) on the two-hop paths `clock → relay → clock` — 23 hop edges on FAFB and male-CNS, 24 on BANC. A hop edge carries the hop's **own type-level ≥3 edge** (weight, plain ratio, ≥3-conditioned ratio; the same metric dropdown), so a hop shared by two pairs is one biological connection with one value; the hover names the conserved pair(s) using it and each path's hop weight (FAFB `SMP346→l-CPDN3` = 45 syn, serving both `LNd_CRY-`/`LNd_CRY+` → `l-CPDN3` at 45 each). Relay nodes are light gray (`#E6E6E6`) in a "Relay neurons" group chip, clock nodes keep the palette; **edge colour = the presynaptic neurotransmitter** (ACh orange / Glut green / GABA blue / Ser yellow / DA red / octopamine purple / unclear grey) and **opacity = the synapse band** (20/40/75/100 %); NT counts FAFB 12 Glu / 10 ACh / 1 Ser, male-CNS 11 Glu / 8 ACh / 1 GABA / 3 unclear, BANC 12 Glu / 9 DA / 2 GABA / 1 ACh; klay's layered layout frames the whole graph on open. Busiest relays: FAFB `CB1984` 3 pairs, male-CNS `CB1057` 3, BANC `CB2443` and `SLP270` 2 each. 20 distinct relay types across the three pages |
| `data/clock-network/figures/clock_one_interlayer_resolved_relay_network.html` | same script; DROCAT `comparison.type_resolver` (`get_mapper_snapshot` + `resolve_valid_targets`) | **Which relays are the same type across volumes?** Every strongest-route relay is resolved to the other two datasets; unique `mapped`/`bridged` and `valid_split_evidence` targets join one class (transitively). 30 (volume, type) nodes collapse to **18 classes** — 31 nodes / 47 hop edges — labelled with their members in FAFB → MCNS → BANC order; all relay nodes are light gray and the class hover states the number of volumes using it (3 / 6 / 9 classes). Only **3 classes** occur in all three volumes (SMP346, CB2443/SLP316, cM08c/MeVC20), and only **3 pairs** use one class in all three volumes (`s-LNv→DN1pA`, `LNd_CRY-→l-CPDN3`, `l-CPDN3→l-LNv`); the other conserved pairs switch relay across volumes. The class hover lists the per-dataset names and the volume count; the edge hover lists each volume's relay and hop values. Mapper statuses over 60 directed lookups: 55 mapped / 3 unmapped / 1 conflict / 1 valid split; `cM08c / MeVC20` resolves through the split (MeVC20/MeVC24) and a BANC↔MCNS conflict, disclosed not hidden |
| `data/clock-network/figures/clock_one_interlayer_all_conserved_paths_network.html` | same script; DROCAT's type resolver | **The conserved-intermediate network, in the pair page's solid style.** Only routes whose resolved relay class is used by the SAME pair in all three volumes: **8 pair-class routes over 6 classes** (CB1984, CB2443/SLP316, SLP304a/SLP304, SMP346, SMP582, cM08c/MeVC20), **14 nodes** (8 clock + 6 classes) / **14 solid hop edges** coloured by the presynaptic NT when at least two datasets agree (8 glutamate / 5 acetylcholine / 1 `mixed`) with the pair-page bands (6 / 2 / 2 / 4 edges; band chips). `mixed` = no two datasets agree, drawn grey (the SLP304a/SLP304 → DN1pA hop: BANC dopamine, FAFB acetylcholine, male-CNS unclear). Relay nodes are light gray (`#E6E6E6`) and read `MCNS(FAFB/BANC)` (e.g. `SLP316(CB2443)`, `MeVC20(cM08c)`; clock types stay verbatim); `--relabel-only` re-applies the labels in place and keeps the page's `LAYOUT_STORAGE_KEY`. Six pairs carry such a route; the other seven conserved pairs switch relay between volumes. Hover: volumes, per-volume relay/hop values, pairs |

**Legends.** Every page in §2.51 carries the caller-supplied `network_edge_legend` (DROCAT `464a6d5d`): arrow samples (line + polygon) in a top-left card, the same legend appended to the network SVG export at bottom-left, and a standalone Legend SVG. PPT-safe (Arial on every text, no images). The pair page keys the dashed indirect edge + strength; the relay pages NT + strength; the resolved page one hop; the conserved page NT consensus + strength.

### 2.52 R7/R8 photoreceptors to the clock — complete paths, budgeted + corridor (`80`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/R7_R8-to-clock/tables/18_r7r8_census.csv` | `analysis/80_r7r8_to_clock_paths.py` → the three `neuron_indexes/<ds>/neuron_index.parquet` files + DROCAT `cache/<ds>/connections.parquet` | **What R7/R8 labels does each volume use, and how many neurons/synapses?** Native labels only; FAFB `R7` 1,333 / `R8` 1,339; male-CNS `R7p/y/d/_unclear` 1,300 / `R8p/y/d/_unclear` 1,329 plus 85 `R7R8_unclear` held out; BANC `R7` 928 / `R8` 915 (incl. its four single-cell subtypes). |
| `data/clock-paths/R7_R8-to-clock/tables/18_r7r8_clock_pairs_<ds>.csv` | same script → `clock_net_r7r8_to_clock_v1/dataset_data/<ds>/minsyn_3/*_allpaths_type.csv` + `route_scope_paths/route_paths_type.csv` | **Which R7/R8→clock type pairs are reached, how strongly, and by how many routes?** Per pair: path count, best/median bottleneck, hop range, distinct chains, clock-relay paths, top first relay/chain, modes present. |
| `data/clock-paths/R7_R8-to-clock/tables/18_r7r8_clock_targets_<ds>.csv` | same script/inputs | **Per clock type**, both source groups: paths, best bottleneck, groups, hop range. |
| `data/clock-paths/R7_R8-to-clock/tables/18_r7r8_clock_summary.csv` | same script | Per volume: source counts, budgeted/corridor/union paths, pairs reached, max hops, best bottleneck, budget bitten, tau, `paths_complete`, edge budget, corridor status, typed-relay fraction. |
| `data/clock-paths/R7_R8-to-clock/tables/18_r7r8_clock_shared.csv` | same script | The 42 `(R7/R8 group, clock type)` pairs with each volume's best bottleneck and path count; all 42 are present in all three volumes. |
| `data/clock-paths/R7_R8-to-clock/tables/18_r7r8_budgeted_vs_corridor.csv` | same script | Unique type-path set difference per volume: FAFB 11,616 / 2,423 / 932 corridor-only / 12,548 union; male-CNS 14,768 / 9,366 / 5,742 / 20,510; BANC 36,262 / 1,478 / 8 / 36,270. |
| `data/clock-paths/R7_R8-to-clock/tables/18_r7r8_clock_typed_only.csv` | same script | **Typed-relay sensitivity**: per pair, typed path count, typed share and best typed bottleneck. FAFB/male-CNS 0 untyped-relay paths; BANC 8,852 of 37,740 kept paths (23.5 %) use `Unknown`, but all 42 pairs keep a typed route (BANC `R8→s-LNv` typed bottleneck 132 via MTe07). |
| `data/clock-paths/R7_R8-to-clock/tables/18_r7r8_clock_top_paths.csv` | same script | Top 100 paths per volume/mode by bottleneck, with hop weights, relays and coverage. |
| `data/processed/clock_network/clock_net_r7r8_to_clock_v1/` | `80` bulk run (ignored) | The per-volume `minsyn_3` tables, source/target enrollment, `all_attributes.json` (budget/tau), `type_level_refill/` and `route_scope_paths/`; full kept paths under its `tables/`. |

**Basis and caveat.** Source = every R7/R8-family bodyId (7,144 unique; each volume resolves its own), target = the 685 clock bodyIds of `53`'s mapper. `max_interlayer=3`, asked threshold ≥3, `path_mode='all'`, `corridor_mode='both'`; the budgeted Complete lane is tau-bounded where the 1M path budget bit (FAFB tau **8**, male-CNS tau **9**, BANC complete at **3**), while the corridor lane is a sampled witness table at the asked threshold (2,423 / 9,366 / 1,478 routes; 398 / 2,290 / 8 at 3–7, the budgeted gap). All 42 group-pairs and all 21 clock types are reached in every volume; these counts are reach, not specificity. Record: `records/2026-10-21_type_mapper-r7r8-to-clock-v1/`.

### 2.53 R7/R8 clock report + three-metric networks, and the global module references (`81`, `83`; report and figures archived 2026-10-24)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/data/clock-paths/reports/clock_r7r8_to_clock/report.html` | `analysis/81_r7r8_clock_report.py` → `80`'s bulk path tables + each delegate's `data_details/connection_type.csv`; calls DROCAT's `paths_pair_report.generate_paths_pair_report(run, root_report=False)` | **What is the per-pair report with synapse, plain ratio and adjusted ratio embedded?** Three per-volume 42-row tables + a three-volume mean table + the source census + links to the four network pages and the three DROCAT Pair Explorers. |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/figures/clock_r7r8_to_clock_{FAFB,MCNS,BANC,conserved}_network.html` | same script; `vispath_pkg.VisualizePath` | **The 2×21 network, 23 nodes / 42 edges**, with a metric selector offering **Synapses / Connection Ratio / Adj. Ratio (threshold-conditioned)** and hover listing the best typed route, its hop weights and both ratio lists. The conserved page is the mean over the three volumes. |
| `data/clock-paths/R7_R8-to-clock/tables/19_r7r8_clock_best_paths.csv` | same script | The best typed route per pair/volume: path, source type, hop weights/ratios/adjs, n paths/typed paths, rank/basis and the all-paths best. |
| `data/clock-paths/R7_R8-to-clock/tables/19_r7r8_clock_network_edges.csv` | same script | The 126 network edges (3 volumes × 42 pairs) with `weight`/`ratio`/`ratio_adj` and metric basis. |
| `data/clock-paths/R7_R8-to-clock/tables/19_r7r8_clock_report_summary.csv` | same script | Per-volume pair/typed counts and metric ranges. |
| `_plan/global_module_neuron_references.md` | `analysis/83_global_module_references.py` → the three `neuron_indexes/<ds>/neuron_index.parquet` + validated clock tables | **Which native types/bodyIds implement the plan's sensory, secretory, modulatory, sleep, feeding and motor populations?** 102 rows / 34 submodules / 6 families, with rule, count, untyped count, top native types and bodyId examples. |
| `data/clock-network/tables/19_global_module_neuron_references.csv` | same script | The long-format table behind the md. |
| `_plan/plan-global-clock-input-output-paths.md` | design document (2026-10-21) | The global/long-distance path plan; its taxonomy now points at the reference file and the corrected sleep/feeding crosswalks. |

**Basis and caveats.** `81` is read-only over `80`; the DROCAT Pair Explorer applies `drop_untyped=True`, so its path counts (11,616 / 13,808 / 24,617) are below `80`'s all-path counts (BANC 36,262). The network edges are the best **typed** route per pair; adjusted ratios are path-level (`hop_weight / (type_weight / connection_ratio_adj)`), and BANC's adj equals plain because its graph is built at the ≥3 floor. `83` is index-only: `SNpp` is not serotonin, R2/R5 map to `ER2`/`ER5` candidates, dFB maps to `FB2*` (absent in FAFB), and `TPMN` is taste-peg tactile, not a feeding MN. Records: `records/2026-10-21_type_mapper-r7r8-clock-report-v1/`, `records/2026-10-21_type_mapper-global-module-references-v1/`.

### 2.54 R7/R8 → clock through the Cross-dataset > Paths backend (`84`; report archived 2026-10-24)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/data/clock-paths/reports/clock_r7r8_to_clock_cross/comparison_report.html` | `analysis/84_r7r8_clock_cross_backend.py` → `ComparisonAnalyzer` over the saved backend run; the tracked copy is from the report-only re-emit | **What does the Cross-dataset > Paths tab's own report show?** The tabbed report: Summary & Key Findings, **Network Visualizations**, Edge/Path Presence Matrices, Conservation Analysis, Similarity Matrices, Threshold Alignment and Density curves. 9.5 MB, self-contained. |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/data/clock-paths/reports/clock_r7r8_to_clock_cross/comparison_visualizations/*.png` | same script | The built PNG panels: path counts, edge heatmap (`edge_heatmap_3.png`), path heatmap (`path_heatmap_3.png`), edge-density and density-alignment curves, threshold-alignment matrix. |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/data/clock-paths/reports/clock_r7r8_to_clock_cross/conserved_paths/*` | same script; DROCAT's `visualize_conserved_paths_all_thresholds()` | The built conserved-path network and heatmap for threshold 3. |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/data/clock-paths/reports/clock_r7r8_to_clock_cross/delegates/<ds>/Network_minsyn_3.html` | same script; FNC Phase 4 | The per-volume path network (the tracked subset). The full per-volume **Network/Sankey/Heatmap** pages and `path_report.html` remain in the ignored run folder `data/processed/clock_network/clock_net_r7r8_to_clock_cross_v1/dataset_data/<ds>/{minsyn_3,minsyn_8_applied_floor,minsyn_9_applied_floor}/`. |
| `data/processed/clock_network/clock_net_r7r8_to_clock_cross_v1/` | the backend run | The three FNC path tables (11,616 FAFB / 14,768 male-CNS / 36,262 BANC rows), per-delegate visualisation pages, pair reports, `effective_thresholds.json` and `comparison_results/`. |

**Basis and caveats.** The FNC path pass ran on clean `5f3305de`; the report-only re-emit ran on clean `17483281`, which changes only `src/morphology.py` (coana/comparison/vispath unchanged). Tau is **8/9/3** (FAFB/male-CNS budget-bitten, BANC complete); the report's Applied row is 8/9/3 (tau 8/9/3), matching the provenance. FNC Phase 4 is capped at `pathN_to_show=500`; the report's path-presence reads are capped at the top **2,000** rows per delegate; the path tables are full; the per-dataset Network/Sankey/Heatmap pages are the backend's Phase-4 capped renders (500 paths / 200 edges). The report's cross-dataset **path** conservation is 0 common paths because native R7/R7y/R8 subtypes are not merged (`auto_type_mapping=False`); its **edge** conservation is 3.0 % (262/8,854). The first-clock-layer cross-volume view is `85`'s first-clock report (24 common paths / 234 common edges) and `81`'s `18_r7r8_clock_shared.csv` (42/42). Record: `records/2026-10-21_type_mapper-r7r8-to-clock-cross-v1/`.

### 2.55 First clock layer, grouped R7/R8 and an adj-bearing network (`85`; report archived 2026-10-24)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/data/clock-paths/reports/clock_r7r8_to_clock_cross_firstclock/comparison_report.html` | `analysis/85_r7r8_group_relabel.py` → first-clock/grouped copy of `84`'s saved tables, then `84`'s report-only re-emit | **What does the Cross-dataset report say when inputs/outputs ignore clock→clock connections and male-CNS R7\*/R8\* use the R7/R8 labels?** First-clock report: Total Edges **8,289 / 234 common (2.8 %)**; Total Paths **4,829 / 24 common (0.5 %)**; applied tau **8/9/3**. |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/data/clock-paths/reports/clock_r7r8_to_clock_cross_firstclock/comparison_visualizations/*.png`, `conserved_paths/*`, `delegates/<ds>/Network_minsyn_3.html` | same script | The first-clock report's PNG panels and conserved views. Each tracked delegate Network page is rendered from the **adj-bearing type-edge table** (`source,target,weight,ratio,ratio_adj`) and offers **Synapses / Connection Ratio / Adj. Ratio**; the pages hold 501 nodes / 2,280 edges (FAFB), 459 / 2,081 (MCNS), 966 / 5,357 (BANC). The run folder also holds adj-bearing Sankey and Heatmap pages. |
| `data/processed/clock_network/clock_net_r7r8_to_clock_cross_firstclock_v1/` | same script | First-clock, grouped `*_allpaths_type.csv` / `connection_type.csv` / enrollment tables + `grouping_manifest.json`: FAFB paths **11,616 → 8,955**, MCNS **14,768 → 7,278**, BANC **36,262 → 30,111**; type edges 2,646 → 2,430 / 2,497 → 2,184 / 7,837 → 5,590 (clock→clock 88/90/143, off-first-layer 216/156/346, untyped 0/74/1,928 dropped). Native `84` tables are untouched. |

**Rule and caveat.** R7 family `R7/R7p/R7y/R7d/R7_unclear` → **R7**; R8 family `R8/R8p/R8y/R8d/R8_unclear` → **R8**; `R7R8_unclear` unchanged. A kept input path has exactly one clock token, at the final node; a kept output path has exactly one clock token, at the source; clock→clock paths and edges are dropped. Paths collapse to the strongest realization (`max min_weight`) per grouped path; edges sum weights and re-derive ratios from summed implied denominators. FNC path pass `5f3305de` clean; report re-emit `17483281` clean (morphology-only diff). Native intermediate labels still limit path conservation; the comparison report's own embedded network remains DROCAT's weight-only view, while the delegate Network pages carry the adj metric. The pre-fix all-connection grouped generation is archived at `archive/2026-10-21_superseded-r7r8-all-connections/`. Record: `records/2026-10-21_type_mapper-r7r8-firstclock-v1/`. The path-level merged data figure built from this run is `86` (§2.56).

### 2.56 Path-level conserved/shared merged network (`86`; page archived 2026-10-24)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/figures/clock_r7r8_to_clock_merged_conserved_network.html` | `analysis/86_merged_conserved_network.py` → the three `85` first-clock `*_allpaths_type.csv`, `visualization/edge_table.csv` and `data_details/connection_type.csv`; no pathfinding | **What is the conserved network of complete paths, with the three volumes' ratios and a transmitter consensus?** The data figure: all **97** conserved paths → **63 edges / 28 nodes**, all solid under the `Conserved (3 datasets)` group. The shared-2 data are too dense for the main figure and are not drawn here. NT selector groups + footer legend; `Synapses (mean) / Connection Ratio / Adj. Ratio (≥3)`; clock nodes use the 21 assigned colours from `clock_hemisphere_conserved_all_42node_network.html`. The conserved figure reaches **11/21** clock types. |
| shared/full network pages | — | **Disabled 2026-10-22.** The old 86 shared/full pages are archived at `archive/2026-10-22_superseded-shared-network/`; shared-2 data remain in the `20_merged_conserved_*` tables (1,384 paths / 593 shared-only edges) but no shared or full network is exported. |
| `data/clock-paths/R7_R8-to-clock/tables/20_merged_conserved_paths.csv` | same script | **1,481** selected paths (97 conserved + 1,384 shared) with class, the two volumes for a shared path, per-volume bottlenecks and the `figure`, `figure_conserved` (97) and `figure_shared` (81) flags. |
| `data/clock-paths/R7_R8-to-clock/tables/20_merged_conserved_edges.csv` | same script | **656** type edges: mean weight/ratio/adj over the holding volumes, per-volume values and NT votes, the ≥2-volume NT consensus (534 labelled / 122 no consensus), class, conservation group, line style and the `figure` flags (`figure_conserved` 63, `figure_shared` 88, union 151). |
| `data/clock-paths/R7_R8-to-clock/tables/20_merged_conserved_nodes.csv` | same script | **184** nodes with role (2 source / 164 relay / 18 clock target), the assigned fill colour and the `figure` flags (`figure_conserved` 28, `figure_shared` 66, union 73). |
| `data/clock-paths/R7_R8-to-clock/tables/20_merged_conserved_summary.csv` | same script | Counts, pair splits, NT census, metric ranges, reached/missing clock types, self-loops and the parsed 21-colour palette. |

**Rule and caveat.** Conserved = the exact type path appears in all three first-clock tables; shared = exactly two. The topology is the union of **complete selected paths**, not an edge intersection, so no path is cut into a dead end. Weight, `connection_ratio` and `connection_ratio_adj` are means over the volumes holding the edge (3 for conserved, 2 for shared); the NT label is the canonical transmitter on which ≥2 holding volumes agree (each volume's vote is its dominant NT by summed layer weight), with no consensus shown as grey `No NT consensus`. The conserved figure is the data figure; the shared/full network pages are disabled and archived, while the shared-2 data remain in the tables. Source neurons use one shared colour; clock targets use their assigned palette. Exact type-path matching leaves **18/21** clock types: conserved figure 11/21, shared view 15/21, full 18/21 (`DN2`, `LNd_CRY-`, `s-CPDN3C` only on single-volume paths); 14 self-loops are same-type hops on selected paths. DROCAT `8275f0c7` clean (the arrowhead fix); FNC path tables come from `5f3305de`. Record: `records/2026-10-22_type_mapper-r7r8-merged-conserved-v1/`.

### 2.57 Type-pruned complete strong-path lane at 1 % with mapped nodes (`89`; pages and record archived 2026-10-24)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_paths.csv` | `analysis/89_type_pruned_paths.py` → DROCAT `495a6ac5` `route_paths_type.csv` from `data/processed/clock_network/clock_net_r7r8_typepruned_1pct_final/<ds>/` | **Which mapped R7/R8→clock type paths clear the exact realized 1 % adjusted-ratio gate?** **13 conserved / 1,582 shared**; full **588 edges / 174 nodes**; native paths 3,434 / 3,108 / 318 collapse to 3,433 / 3,108 / 307. Every path retains `min_weight`, the native path, mapping fallbacks, realized witnesses and figure flags. |
| `data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_edges.csv` | same | **588** mapped type edges (26 conserved / 562 shared): mean `weight`/`connection_ratio`/`connection_ratio_adj` over holders, per-dataset values, NT consensus (588 labelled / 0 no consensus), conservation class and figure flags. |
| `data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_nodes.csv` | same | **174** nodes (2 source / 152 relay / 20 clock target); assigned fill colours, R7/R8 one source colour, and figure flags. |
| `data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_{paths,edges}_<ds>.csv` | same | Per-volume mapped path/type-edge tables: FAFB **3,433 / 962**, male-CNS **3,108 / 917**, BANC **307 / 195**; 3,046 / 3,108 / 193 paths have every relay confidently mapped. Every source path clears `min_ratio_adj > 1 %`. |
| `data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_summary.csv` | same | Lane counts, complete flags, native→mapped path counts, conserved/shared path/edge counts, target coverage, metric ranges and NT census. |
| `data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_comparison.csv` | same | Per-volume old Complete paths, old pair-adj strong paths (at 1 %), mapped paths, mapped-only paths, overlap and old-strong-not-mapped; lane candidate/phantom/filter statistics. The old side is native-labelled, so the overlap is indicative. |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/figures/clock_r7r8_to_clock_typepruned_conserved_network.html` | `89` + the `86` vispath renderer | The 1 % mapped conserved figure: **13 conserved paths / 26 edges / 23 nodes**, 7/21 clock types, solid; NT groups/legend and `Synapses / Connection Ratio / Adj. Ratio` embedded; R7/R8 one source colour. |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/figures/clock_r7r8_to_clock_typepruned_{FAFB,MCNS,BANC}_network.html` | same | Each volume's **full mapped accepted path set**: FAFB 3,433 paths / **962 edges / 241 nodes** (26 conserved solid; 559 shared-2 and 377 unique dashed; 20/21 types); MCNS 3,108 / **917 / 239** (26; 561 + 330; 21/21); BANC 307 / **195 / 64** (26; 14 + 155; 17/21). Each page labels its own `Synapses (<volume>)` metric and NT calls; edge values are type-pair aggregates and are not the path-level `min_ratio_adj` gate. |

**Basis and caveat.** DROCAT `495a6ac5` type-pruned COMPLETE lane, run through the fixed CLI (`CorridorDeepDive.py <80 run> --type-pruned --type-min-ratio-adj 0.01 --out ...`) on a clean worktree; the typed lane writes its own `route_scope_paths_type_pruned/` and leaves Fast untouched. Universe = the lossless full-floor discovery cone (FAFB 391,259 rows; male-CNS 453,638; BANC 16,288), not the materialized path store and not the refill's emitted chains. Pair `connection_ratio_adj` is pruned at **1 %**, every type walk is enumerated (first-target rule, bounded revisits, bound 4), every walk is bodyId-validated, and only paths with exact realized `min_ratio_adj > 1 %` are kept. FAFB 3,434 / male-CNS 3,108 / BANC 318 accepted native paths; all complete with 0 unverified, 0 ratio-unresolved, 0 realization-missing; phantoms 959 / 52 / 355. Clock targets keep the custom LabelMapper labels; every other node is canonicalized through `canonical_merge_key` to male-CNS v1.0; R7/R8-family tokens fold into the grouped sources. Mapping collapses 1 FAFB / 0 male-CNS / 11 BANC paths; 387 / 0 / 114 mapped paths carry a fallback label. **No shared or full reference page is exported**; the 0.5 % generation and old shared/full pages are archived under `archive/2026-10-22_superseded-typepruned-05pct/`, `archive/2026-10-22_superseded-typepruned-1pct/` and `archive/2026-10-22_superseded-shared-network/`. Record: `archive/2026-10-24_superseded-r7r8-pre-relay-generation/records/2026-10-23_type_mapper-r7r8-typepruned-v1/` (archived 2026-10-24; the `21_*` tables stay current as historical evidence).

### 2.58 Native-vs-mapped relay-naming audit (`90`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/R7_R8-to-clock/tables/22_relay_type_mapping.csv` | `analysis/90_r7r8_relay_naming_audit.py` → `21_type_pruned_paths_<ds>.csv` (`native_path`); DROCAT `comparison.type_resolver.canonical_merge_key` / male-CNS crosswalk | **Which relay names are native, and which have a cross-dataset canonical key?** One row per (dataset, relay type) with canonical key, mapping status, renamed flag and path incidences. FAFB 219 relay types (202 mapped / 8 evidence-only / 9 unmapped); MCNS 197 native; BANC 63 (40 mapped / 15 unmapped / 8 conflict). Only **30** relay types are spelled identically in all three volumes (union 338). |
| `data/clock-paths/R7_R8-to-clock/tables/22_path_conservation_by_naming.csv` | same | **How different are the native-string and mapped bases?** Native strings: **20 conserved / 401 shared** (323 / 68 / 10), 4.75 % of 421 ≥2-volume paths. Mapped: **13 / 1,582** (1,572 / 4 / 6), 0.82 % of 1,595. Confident-only: **11 / 1,501**, 0.73 % of 1,512. |
| `data/clock-paths/R7_R8-to-clock/tables/22_raw_conserved_consistency.csv` | same | **Are the 20 native conserved paths homolog-clean?** No: only **1/20** map to the same canonical path in all three volumes. Example: `R7->aMe12->5th-LNv` is native-conserved, but BANC `aMe12` maps to MCNS `aMe9` while FAFB/MCNS `aMe12` stay `aMe12`. |

**Rule and caveat.** `89` now maps every non-clock node with `canonical_merge_key`; the audit compares its `native_path` baseline with the mapped `path` and verifies the mapped set is reproduced. The low mapped conserved share is limited by BANC's relay repertoire and coverage (63 types; 256/408 paths all-confident; 15 unmapped + 8 conflict), not by clock target naming. Record: `records/2026-10-23_type_mapper-r7r8-relay-naming-audit/`.

### 2.59 FAFB+MCNS shared topology with BANC edge support (`91`; page and record archived 2026-10-24)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/R7_R8-to-clock/tables/23_fafb_mcns_shared_{paths,edges,nodes,summary}.csv` | `analysis/91_fafb_mcns_shared_banc_support.py` → `89`'s 1 % mapped path/edge tables | **Which mapped connections are shared by FAFB and male-CNS, and which edges does BANC support?** FAFB∩MCNS **edge intersection of 614 edges / 185 nodes**; 1,585 complete paths are also shared (1,503 fully confident); 20/21 clock types. BANC supports **75** edges (solid) and is absent from **539** (dashed). |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/figures/clock_r7r8_to_clock_typepruned_fafb_mcns_shared_banc_support_network.html` | same + the `86` vispath renderer | The FAFB+MCNS shared mapped network: solid = BANC has the mapped edge; dashed = BANC absent. Edge values are the FAFB+MCNS mean; hover lists FAFB/MCNS values and BANC where supported. Clock targets keep custom labels; other nodes are canonical. |

**Rule and caveat.** Topology = the FAFB∩MCNS **mapped edge intersection** at the 1 % gate. BANC support is evaluated **per edge**, not as full-path conservation: a solid edge means BANC carries that mapped edge somewhere in its accepted set, not that BANC carries the whole FAFB+MCNS path. No BANC-only edges are added. The current shared view is `99`'s shared-**path** topology (§2.62). Record: `archive/2026-10-24_superseded-r7r8-pre-relay-generation/records/2026-10-23_type_mapper-r7r8-fafb-mcns-shared-banc-support/`.

### 2.60 Path-length / top-3 selection exploration (`92`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/R7_R8-to-clock/tables/24_pair_length_profile.csv`, `24_selection_schemes.csv`, `24_threshold_reachability.csv`, `24_fafb_mcns_sparse_summary.csv`, `24_global_selected_paths.csv`, `24_conserved_depth_scope.csv`, `24_scope_variants.csv` | `analysis/92_path_selection_schemes.py` → `89`'s 1 % mapped per-volume paths and BANC edge table | **How much of the density is depth redundancy, and what selection rule keeps coverage?** Global Lt per source-target pair from the three-volume union; shortest+1 **1,343 paths / 813 edges / 224 nodes** (9/16 conserved); top-3 **124 / 173 / 97** (4/16); top-3 within shortest+1 + all conserved **134 / 174 / 96**, all 21 targets / 42 pairs and 16/16 conserved. FAFB+MCNS shared sparse **115 / 137 / 77**, 19 targets / 38 pairs, 45 BANC-supported / 92 absent. Filtering the 1 % set at 5 % leaves 11/13/4 targets; BANC loses s-LNv at 2 % (max 1.94 %). Only **9/16** conserved paths are inside global Lt+1; the 7 outside are at Lt+2; `R7->DN1a`, `R8->APDN3` and `R8->l-CPDN3` lose every conserved path. |

**Rule and caveat.** Use 1 % as the coverage floor; use a global per-pair Lt/Lt+1 cap and top-3 by mean adj → mean weight → support, then add back all 3-dataset conserved paths. Per-volume Lt or a pure top-3 loses conserved paths; a global 5 % filter cannot be made coverage-complete downstream. This is an exploration; the current `89`/`91` networks are not replaced. Record: `records/2026-10-22_type_mapper-r7r8-path-selection-schemes/`.

### 2.61 APDN3's four MCNS subtypes — within-subtype similarity and a standalone crop deck (`82`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `figures/type_mapper-apdn3-subtype-crops.pptx` | `analysis/82_apdn3_subtype_deck.py` → the APDN3 standalone connectivity run (`profiling_..._APDN3_20261018_215259`), the corrected vector_v2 morphology suite (`..._20261021_161936`), `midline_measurement.json`, `user_data/clock_neuron_palette.csv`, and the FAFB index's `additional_type(s)` column | **What does each MCNS-defined APDN3 subtype look like in all three volumes, and how similar are its members?** Seven A4-portrait pages: a summary table + two-panel bar chart, one page per volume (4 subtype rows × 4 columns: mesh, population, skeleton, block-wide), a compact 3 volumes × 4 subtypes block-wide contact sheet whose cells list `bodyId (native type)`, a per-bodyId averages page, and an assignment-evidence page. 48 volume-row crop pictures + 12 repeated block-matrix pictures + 1 chart. |
| `figures/apdn3_subtype_crops/apdn3_subtype_similarity.csv` / `_wide.csv` | same script → intra bodyId Jaccard (`bodyid_similarity_jaccard_overall.csv`) and vector_v2 (`bodyid_similarity_vector_v2.csv`) | **Per dataset × subtype:** n, pairs, mean/SD/median/min/max for J and V2, plus the whole-APDN3 row (66 pairs) that equals the type-average diagonal. |
| `figures/apdn3_subtype_crops/apdn3_subtype_per_bodyid.csv` | same matrices | **Per neuron:** mean J/V2 to its subtype peers, to all other APDN3 bodies, and to the other subtypes. The `all` column averages to the whole-type row; the `peers` column averages to the subtype row. |
| `figures/apdn3_subtype_crops/apdn3_subtype_pairs.csv` | same matrices | Every within-subtype and whole-type bodyId pair, for audit (480 rows). |
| `figures/apdn3_subtype_crops/apdn3_subtype_assignment.csv` | same script → the 12 APDN3 profiles per volume, the FAFB index's `additional_type(s)`, and the MCNS→FAFB/MCNS→BANC `morph_bodyid_matrix.csv` | **How each FAFB/BANC body was assigned:** native label (FAFB from `additional_type(s)`), assigned subtype, mean cross-dataset expanded-type Jaccard to each subtype, margin/runner-up, vector_v2 mean and its own argmax, agreement. |
| `figures/apdn3_subtype_crops/apdn3_subtype_similarity.png` | same script → the wide table | The summary page's two-panel chart (bars = subtype means ± SD; dashed rule = the volume's whole-APDN3 mean). |

**Basis and caveats.** MCNS's native `neuron_type` defines CL125 (4), PLP080 (2), SLP249 (4) and SLP250 (2); the mapper is type-level, so FAFB/BANC membership is an inference. Each target body takes the subtype with the highest mean **cross-dataset expanded-type Jaccard** to that subtype's MCNS members; no ties, and leave-one-out over the MCNS members changes none of the 24 assignments. Morphology is corroboration (argmax agreement 20/24), not the choice. FAFB's native labels are the index's `additional_type(s)` (SLP249, PLP080, `LMTe01, CL125` or `LTe71, SLP250`), which name the assigned subtype for 12/12 bodies; BANC's independent labels cover five (four LMTe01 → CL125, one LTe71 → SLP250). The within-subtype values are conditional on that assignment: a morphology-primary partition lowers FAFB CL125 to 0.308 and PLP080 to 0.259 and leaves BANC SLP250 a singleton. `J` comes from the 2026-10-18 APDN3 standalone run; `V2` from the 2026-10-21 clock-midline suite, whose FAFB cache uses the clock-population gap midline **531,828 nm** (DROCAT `17483281`), not the previous 523,665 nm. All four columns are crops of that one rendered scene; `skeleton` keeps the brain mesh and adds 2% of the source image around the image's own skeleton ink, per the crop guide. FAFB's population and block-wide frames are nearly coextensive (left edge ~1 px apart). FAFB V2 is now **0.804 / 0.618 / 0.723 / 0.756** (whole 0.591); the widest subtype V2 spread is BANC CL125 (0.285–0.857, mean 0.604), and FAFB SLP249 spans 0.553–0.978 (mean 0.723) while its Jaccard stays 0.565–0.744. Record: `records/2026-10-22_type_mapper-apdn3-subtype-crops/`.


### 2.61 Per-pair validated shortest scope and grouped coverage — DROCAT verification (`93`/`94`/`95`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/R7_R8-to-clock/tables/25_pair_scope_{summary,maxlt,status}.csv` | `analysis/93_per_pair_scope_verification.py` → the `495a6ac5` production at `data/processed/clock_network/clock_net_r7r8_grouped_scope_v1/scoped_simple_v1/` | **Is the layered typed lane complete, and is the type-simple per-pair scope tractable?** 205 targeted tests pass; full effective-label NT metadata (votes/agreement) is present. Production with per-volume local Lt: FAFB **62,799 paths / 21 targets / 322.2 s**, MCNS **68,815 / 21 / 294.0 s**, BANC **9,268 / 21 / 432.1 s**; all `type_pruned_complete=true`, `filter_complete=true`, `scope_complete=true`, 42/42 exhausted, no bodyId rows, no realization envelope. BANC type-simple set is stable against the old bodyId lane (4,839 common; 4,429 new-only from the two Lt=6 pairs now at bound 8). The common max table is display reference; per-volume local bounds are production. |
| `data/processed/clock_network/clock_net_r7r8_grouped_scope_v1/scoped_simple_v1/{external,external_local}/scope_{max,local}_<ds>.csv` | `analysis/95_build_simple_scope_tables.py` ← the three `efad4b43` simple-policy discovery `scope_table.csv` | **The common max-of-local reference and the per-volume production bounds.** 42 pairs each; FAFB local Lt {2:20,3:15,4:5,5:2} bounds 4–7, MCNS {2:11,3:24,4:6,5:1} 4–7, BANC {2:3,3:11,4:16,5:10,6:2} 4–8; all exhausted. Common: Lt 2–6, bounds 4–8. Revisit policy simple (no type revisits). |
| `data/clock-paths/R7_R8-to-clock/tables/26_grouped_scope_{paths,pairs,edges,nodes,summary}.csv` (the page is archived 2026-10-24) | `analysis/94_grouped_scoped_analysis.py` → the same three production runs | The sparse grouped coverage network: **131,458 mapped union paths / 23 mapped conserved**; display = **top-3 per source-target pair + all 23 conserved** → **229 edges / 139 nodes**, 21/21 clock types, 13 pairs with conserved. A top-10-per-pair conserved pool keeps only **2/23**, top-10-per-type **1/23**, top-100-per-pair **17/23**, top-100-per-type **7/23**, top-500-per-pair **23/23**, and top-1000-per-pair **23/23** (16,966 / 21,740 / 8,441 candidates per volume); full conserved is required. Scope Lt common reference; production bounds per volume local; all paths type-simple. |
| `data/clock-paths/R7_R8-to-clock/tables/27_pair_path_counts.csv` | `analysis/96_pair_path_counts.py` → the three `scoped_simple_v1/production/<ds>/route_paths_type.csv` | **Where do the 140,882 scoped paths sit by source-target pair?** 42 rows; per-volume counts, max length and mapped conserved count. Top pair `R8->s-CPDN3C` **52,339** (16,334 / 35,116 / 889), then `R7->s-CPDN3C` 22,308; the two hold **53 %**. |
| `data/clock-paths/R7_R8-to-clock/tables/27_pair_path_lengths.csv` | same | **Depth curve.** FAFB L2–L7 **30/267/2,895/7,747/17,328/34,532**; MCNS **11/227/2,609/14,768/17,510/33,690**; BANC L2–L8 **4/29/199/759/1,976/4,845/1,456**. Most paths are L6–L7; local scope is an empirical clamp, not a scalability bound. |
| `data/clock-paths/R7_R8-to-clock/tables/27_target_path_counts.csv` | same | **Per clock target, R7+R8.** `s-CPDN3C` 74,647 (53 %), `DN1pE` 12,752, `s-CPDN3B` 11,679, `DN2` 4,255; all 21 targets. |
| `data/clock-paths/R7_R8-to-clock/tables/28_relay_no_intra_{paths,edges,nodes,summary}.csv` and `28_relay_with_intra_*` (pages archived 2026-10-24) | `analysis/97_relay_views_network.py` → `scoped_simple_v1/relay_topk_v1/<ds>/route_paths_type.csv` | **The clock-relay comparison.** Same top-1000 `--allow-clock-relays` runs: no-intra **152 paths / 229 edges / 129 nodes / 28 conserved**; with-intra **219 / 259 / 130 / 44**, including **21 clock→clock edges**. With-intra includes every no-intra selected path; no edge cutting. |
| `archive/2026-10-24_superseded-r7r8-pre-relay-generation/figures/clock_r7r8_to_clock_relay_{no_intra,with_intra}_network.html` | same | The two relay networks: no-intra shows only non-clock input routes; with-intra retains clock→clock edges in the `Intra-clock relay` group. Conserved solid, two-volume dashed; source R7/R8 one colour; top-k certified per pair, not an exhaustive scope claim. |

**Rule and caveat.** Current verification is on DROCAT `495a6ac5` (205 targeted tests): grouped sources, type-simple revisits, layered validation, per-volume local Lt, and effective-label NT metadata (votes/agreement; MCNS/BANC histamine, FAFB R7 ambiguous). Production is complete on all three volumes; the old common-max scope hit the 2M walk cap. `89`/`90`/`91` were rerun on the current typed lane. The `94` and `97` pages/records are archived (2026-10-24); the current network generation is `99` (§2.62). Records: `records/2026-10-23_type_mapper-{r7r8-relay-naming-audit,per-pair-scope-verification,r7r8-pair-path-counts}/`, plus archived `2026-10-23_type_mapper-{r7r8-typepruned-v1,r7r8-fafb-mcns-shared-banc-support,r7r8-grouped-scope-analysis,r7r8-relay-topk-views}/`.

### 2.62 Relay-inclusive R7/R8→clock networks — scope, ten pages and coverage (`98`/`99`)

**Current generation.** `98` assembled the relay-inclusive common `Lt/Lt+1` scope; `99` rendered the ten `CRITERIA.md` pages. The `89`/`91`/`94`/`97` pages and records are archived at `archive/2026-10-24_superseded-r7r8-pre-relay-generation/`; their small `21_*`/`23_*`/`26_*`/`28_*` tables stay in `data/clock-paths/R7_R8-to-clock/tables/` as historical evidence and as inputs of `90`/`92`/`96`. All R7/R8→clock deliverables live in the `R7_R8-to-clock/` lane; `data/clock-paths/` itself is a source→target index.

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/processed/clock_network/clock_net_r7r8_relay_lt1_v1/external/scope_max_<ds>.csv` | `analysis/98_build_relay_scope_tables.py` → the three `discover/<ds>/scope_table.csv` runs (`--allow-clock-relays`, type-simple, 1 % exact gate, discovery cap 7) | **What common scope do the relay-inclusive runs use?** 42 pairs; common `Lt` {2:3, 3:15, 4:19, 5:5}; bounds {3:3, 4:15, 5:19, 6:5}; all exhausted. `Lt = max_i Lt_i` including intra-clock hops; bound `Lt+1`, no hard cap. |
| `data/clock-paths/R7_R8-to-clock/tables/29_{view}_{version}_{paths,edges,nodes,summary}.csv` | `analysis/99_relay_network_families.py` → `clock_net_r7r8_relay_lt1_v1/production/<ds>/route_paths_type.csv` | **The current five views × two versions.** `view` = `native_FAFB` / `native_MCNS` / `native_BANC` / `shared_FAFB_MCNS_BANC` / `conserved`; `version` = `top3` / `all`. Paths carry support, per-volume gate values, `clock_sequence`, first clock and intra count. Edges carry mean-over-holders metrics, per-volume values, NT votes/agreement, conservation/support, `clock_targets`, intra hops, path support and the hideable group. |
| `data/clock-paths/R7_R8-to-clock/tables/29_network_coverage.csv` | same | **How much of each native all-accepted network does the shared/conserved path set use?** 30 rows (5 views × 2 versions × 3 volumes): paths used/%, edges used/% and BANC edge/path support with shares. Shared all: FAFB 6,704/20,717 (32.4 %), MCNS 6,704/17,887 (37.5 %), BANC 51/1,049 (4.9 %); BANC supports 51/6,704 shared paths (0.8 %) at path level; 70/1,585 edges lie on a supported path (4.4 %), with 191/1,585 edge-level presence as a diagnostic only. |
| `data/clock-paths/R7_R8-to-clock/tables/29_mapping_drops.csv` | same | **How many production paths the mapped/source-role view loses.** FAFB 22,468 → 20,717 (1,751), MCNS 19,412 → 17,887 (1,525), BANC 1,092 → 1,049 (43): paths whose mapped form re-enters R7/R8 after position 0 plus equal-mapped-path collapses. |
| `data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_{view}_{version}_network.html` | same + the `86` vispath renderer | **The ten current pages.** Per-dataset (3), shared paths with BANC path support (solid = at least one selected BANC-supported path uses the edge; dashed otherwise) and conserved; each top-3 and all-accepted. Clock targets use the fixed 21-type palette, R7/R8 one source colour, relays grey; the `Intra-clock relay` group is standalone and hideable. Edge dropdown = Synapses / Connection Ratio / Adj. Ratio, each a mean over path-holding volumes. Shared/conserved pages label an auto-resolved relay `MCNS(FAFB/BANC alternatives)` (differing spellings only; an alias that is itself another node is not listed); clock targets and source groups stay verbatim, and hover lists `Names by dataset`. Node tables carry `label`/`dataset_info`. |

**Basis and caveat.** Production is per-pair top-1000 **certified**, not exhaustive: FAFB **22,468** / MCNS **19,412** / BANC **1,092** accepted native paths at type-simple, common `Lt/Lt+1`, 1 % exact realized gate. Top-3 = mean realized `min_ratio_adj`, then mean `min_weight`, then support, per `(source type, target type)` pair only; no all-conserved padding; conserved top-3 ranks within conserved. Unified rerun: per-dataset top-3 **126 / 126 / 126**, shared top-3 **126** (**4** BANC-supported paths, **12** path-supported edges), conserved top-3 **46** / all **51**. **Conserved 51 paths / 70 edges / 44 nodes / 20 clock types**; DN1pC is the only missing type (FAFB 1,594, MCNS 1,355, BANC 61 accepted paths; FAFB+MCNS share 500, none in BANC). **Shared FAFB+MCNS 6,704 paths / 1,585 edges / 427 nodes / 21 types.** Coverage denominators are the mapped, source-role-clean native all-accepted sets, not the raw production rows. Records: `records/2026-10-24_type_mapper-r7r8-relay-scope-tables/`, `records/2026-10-24_type_mapper-r7r8-relay-networks/`.

### 2.63 R1-6/HBeyelet → clock with a BANC layer-2 bootstrap (`100`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/R1_R6_HBeyelet-to-clock/tables/30_visual_source_map.csv` | `analysis/100_visual_combined_network.py` → FAFB/MCNS/BANC production and the BANC index | **Which second-layer type does BANC use for each FAFB/MCNS layer-2 label?** Raw label, BANC counterpart, parent source, strongest first edge, BANC path/neuron count, exact/mapped/excluded status. |
| `30_visual_scope.csv`, `30_visual_coverage.csv` | same | FAFB/MCNS/BANC Lt and bounds, including the recomputed BANC downstream scope; paths/edges used against each native set. |
| `30_{view}_{paths,edges,nodes,summary}.csv` | same | Five views: FAFB/MCNS/BANC native top-3, shared top-3, conserved all. BANC starts at its native downstream layer-2 sources; the shared/conserved first hop is FAFB/MCNS-only. |
| `data/clock-paths/R1_R6_HBeyelet-to-clock/figures/clock_r1r6_hbeyelet_to_clock_*_network.html` | same + the `86` renderer | Five pages with the `Visual input (FAFB/MCNS only)` and `Intra-clock relay` groups. Shared BANC support is path-level and downstream-only. Shared/conserved pages label an auto-resolved relay `MCNS(FAFB/BANC alternatives)`; clock targets, photo sources and BANC bootstrap groups stay verbatim, and hover lists `Names by dataset`. |

**Basis and caveat.** FAFB/MCNS use their native R1-6/R1-R6 and HBeyelet. BANC does not annotate either, so its page is the native downstream network from `L1/L2/L3/L4/T1/aMe1/aMe3/aMe6a/aMe10/cM09/MTe40`; on the shared/conserved pages the FAFB/MCNS first hop is a separate input group. Counts: FAFB **5,943** / MCNS **4,378** / BANC **5,475**; shared **1,535**; conserved **117** (20/21; DN1a missing). T1 has no accepted BANC path; Lai/aMe6b/c/aMe_unclear/optic/optic_lobes are excluded. BANC sources are type-level enrollments, not exact layer-2 bodyIds; BANC's canonical mapping collapses L1/L2/L3 to L5, so the exact-name match is the weaker homology claim. Record: `records/2026-10-24_type_mapper-r1r6-hbeyelet-visual-network/`.

### 2.64 Merged photo-to-clock networks — R7/R8 + R1-6/HBeyelet (`101`)

**Verification.** The combined production's raw path set equals the union of the separate R7/R8 and visual productions exactly: FAFB **28,431**, MCNS **23,793**, BANC **6,583**; 0 only-combined and 0 only-union (`31_path_equality.csv`). Canonical merged counts are the exact sums: FAFB **26,660**, MCNS **22,265**, BANC **6,524**; shared **8,239**; conserved **168** (51 R7/R8 + 117 visual, 21/21 clock types).

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/photo-to-clock/tables/31_{view}_{version}_{paths,edges,nodes,summary}.csv` | `analysis/101_photo_to_clock.py` → `clock_net_photo_to_clock_v1/production/<ds>` | **The merged ten-page set.** Five views × top-3/all: FAFB/MCNS/BANC, shared, conserved. Top-3 per source-target pair only; all pages complete. Visual first-layer edges are dashed. |
| `31_path_equality.csv`, `31_photo_source_map.csv`, `31_network_coverage.csv` | same | Raw combined-vs-union verification; source-group counts; native/shared/conserved coverage. |
| `data/clock-paths/photo-to-clock/figures/photo_to_clock_{view}_{version}_network.html` | same + the `86` renderer | Ten merged pages with the `Visual input (FAFB/MCNS only)` and `Intra-clock relay` groups. Shared BANC support is path-level. Shared/conserved pages label an auto-resolved relay `MCNS(FAFB/BANC alternatives)` (differing spellings only; an alias that is itself another node is not listed); clock targets, the four photo sources and BANC bootstrap groups stay verbatim, and hover lists `Names by dataset`. Node tables carry `label`/`dataset_info`. |

**Basis and caveat.** R7/R8 use full-path BANC support; R1-6/HBeyelet use downstream-suffix support because BANC has no first layer. The first visual hop is borrowed from FAFB/MCNS and is never BANC-supported. T1 has no accepted BANC path; `Lai/aMe6b/c/aMe_unclear/optic/optic_lobes` are excluded. Record: `records/2026-10-24_type_mapper-photo-to-clock/`.

### 2.64a Direct 2 % photo→clock and BANC support (`112`/`113`) — pre-change

> **Pre-change under the 3 % contract (2026-10-25).** The current pathfinding
gate is 3 %, with a 5 % summary, direct-only networks, new page names and
MCNS+(FAFB) node labels. The 2 % rows/pages below are historical.

**Rule.** A separate run, not a post-filter of `101`: the exact 2 % type-level
adjusted-ratio gate is applied during pruning and validation (>=3 synapses,
top-1000 per pair, simple revisits, clock relays). FAFB/MCNS use a common
max-of-local `Lt`; BANC uses its local `Lt`. Raw/mapped accepted paths: FAFB
**5,491/5,124**, MCNS **6,336/6,119**, BANC **8,769/8,508**; 84/84/273 pairs
top-k certified, none hit 1,000; each volume reaches 21/21 clock types.
FAFB+MCNS shared = exact mapped path in both: **1,476 paths / 611 edges / 215
nodes**. BANC support is **direct connection finding** at >=3 synapses:
**37,062 bodyId edges -> 247 canonical / 261 visual-source type pairs ->
266/611 supported edges (266/315 = 84.4 % of representable edges)**.
The BANC path-edge list **136/611** and complete BANC path **56/611**
(**64/1,476** paths: R1-6 36, HBeyelet 26, R8 2, R7 0) are diagnostics.

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/photo-to-clock/2pct-direct/tables/113_shared_{paths,edges,nodes}.csv` | `analysis/113_photo_2pct_three_banc_support_networks.py` → `112` production + the three volumes' mapper mapping | **The shared topology, support flags and threshold-ready storage.** Paths carry per-volume minima, `mean_min_ratio_adj`, `min_ratio_adj` (minimum), `shared_min_ratio_adj`, conserved minimum, `pair_rank`/`pair_accepted`; edges carry NT consensus and BANC direct support. |
| `113_banc_direct_shared_edges.csv`, `113_pair_budget.csv`, `113_support_by_view.csv`, `113_summary.csv`, `113_mapping_drops.csv` | same | Direct BANC table (canonical/visual-source mappings); per-pair top-1000/budget rows; per-view coverage; run summary; mapper drops. |
| `data/clock-paths/photo-to-clock/2pct-direct/figures/photo_to_clock_2pct_shared_banc_{direct_edge,path,path_edge}_support_network.html` | same + the `86` renderer | Three pages, same topology; solid = supported, dashed = absent. |
| `data/clock-paths/photo-to-clock/2pct-direct/tables/thresholds/{3pct,5pct}/114_*` | `analysis/114_threshold_direct_edge_networks.py` -> the stored 2 % shared paths + `113` support table | **3 % and 5 % direct-edge-supported views.** 3 %: **537 paths / 314 edges / 133 nodes / 148 supported**; 5 %: **103 / 110 / 72 / 55**. No pathfinding. |
| `data/clock-paths/photo-to-clock/2pct-direct/figures/thresholds/{3pct,5pct}/photo_to_clock_2pct_shared_banc_direct_edge_support_{3pct,5pct}_network.html` | same + the `86` renderer | Two threshold pages; NT hue, strength alpha, solid BANC-supported / dashed shared. |

**Basis and caveat.** Direct support uses DROCAT's direct connection fetch
(`_fetch_path_connections`, the query behind `FindDirectConnections`) at
`min_synapse_num=3`, independent of BANC pathfinding; the public wrapper's
full bodyId matrices/plots are skipped. Path support uses the complete mapped
path (visual source: downstream suffix, borrowed first hop) and is diagnostic.
The conservative mapper pins 75/215 shared nodes and 296/611 edges as
unrepresentable in BANC, so the headline 266/611 (43.5 %) includes edges that
cannot be matched; of the 315 representable edges, 266 (84.4 %) are directly
supported. Visual first-layer edges are never supported. Record:
`records/2026-10-25_type_mapper-photo-to-clock-2pct-unified/`.

### 2.64b Photo-to-clock 3 % preliminary production (`112 --threshold 0.03`/`115`)

**Rule.** Exact realized 3 % adjusted-ratio gate, >=3 synapses, top-1000 per
pair. FAFB/MCNS/BANC raw/mapped: **5,061/4,713**, **3,872/3,741**,
**2,514/2,335**; 84/84/273 top-k certified, no 1,000 hit. FAFB+MCNS shared
**1,166 paths / 454 edges / 184 nodes**; BANC direct support **190/454
(41.9 %)** from 35,015 bodyId edges. The 5 % summary is **157 / 130 / 83**
with **63/130** supported.

| File | Script -> inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/photo-to-clock/3pct/source_data/<ds>_{paths,edges,nodes}.csv` | `analysis/115_photo_3pct_production.py` -> `112 --threshold 0.03` | **Per-dataset source stores.** Paths keep native + mapped spelling and min ratio/weight; edges keep per-hop mean weight/ratio/adj/NT; nodes keep canonical + per-dataset names, role and degree. |
| `data/clock-paths/photo-to-clock/3pct/tables/115_shared_{paths,edges,nodes}.csv`, `115_pair_budget.csv`, `115_direct_edges.csv`, `115_summary.csv` | same + DROCAT direct connection fetch | Shared topology, direct BANC support, per-dataset edge data, per-pair budget (0 cutoffs), and run summary. |
| `data/clock-paths/photo-to-clock/3pct/figures/photo-to-clock_3pct_shared.html`, `photo-to-clock_5pct_shared.html` | same + `86` renderer | One direct-only 3 % main page and one 5 % summary page; NT hue, strength alpha, dashed shared / solid BANC-supported, MCNS+(FAFB) labels. |

**Basis and caveat.** BANC support uses the direct `_fetch_path_connections`
query behind `FindDirectConnections`; only direct support is rendered. The
5 % summary filters the stored 3 % paths. Intermediate labels are MCNS name +
(FAFB name) when different; all three per-dataset names are in the node table.
Record: `records/2026-10-25_type_mapper-photo-to-clock-3pct-preliminary/`.

### 2.64c Module 1 %/group-level production (removed 2026-10-26)

The old 1 % module pages/tables/archives were **removed** on 2026-10-26 to
keep only the current generation and the run records. The `116`/`117`
group-level run and the 1 % group/type pages are documented in
`records/2026-10-25_type_mapper-module-3pct-production/`,
`records/2026-10-24_type_mapper-module-path-runs/` and the lane-run records;
their files are not kept. See 2.64d for the current type-level generation.

### 2.64d Module type-level 3 % generation (`102`/`103 --threshold 0.03`/`105`/`119`)

**Current (2026-10-26).** Directional scope with **25 group labels**:
original input modules minus sleep **plus EB/FB** (input-only); original output
modules minus sleep. Sleep is removed (ER5/ER2 → EB, AstA1 →
`other_peptidergic`); EB/FB are precedence 0. The pages use native type nodes,
**3 % = top-3 per `(source type, target)` pair**, **5 % = all accepted shared
paths above 5 %**. Group paths: input **66,862 / 72,802 / 6,093**, output
**11,621 / 7,081 / 980**. Type paths: input **272,831 / 321,809 / 10,658**;
output nondesc **23,553 / 14,149 / 2,703**, desc **1,648 / 744 / 192**.
Exact type-level shared: input **1,964** paths across 8 modules (EB, FB,
dopamine, OA/TA, other peptidergic, serotonin, thermo, visceral); output
**58**, all `secretory_CAPA` only. **14 shared pages** (7 input 3 %, 1 visceral 2 %, 5 five-percent, 1 output
3 %) and **157 split per-dataset top-3 diagnostic pages**; BANC direct support
**512 input / 47 output** type edges. The sparse output is reported, not
padded; modules without a shared type-level path keep their per-dataset
source data/tables and, where they have paths, a single-volume diagnostic
page. The 2026-10-25 group-level generation was removed on 2026-10-26; its
records remain. Record:
`records/2026-10-26_type_mapper-module-type-3pct-views/`.

| File | Script -> inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/modules/census/module_scope_all.csv` | `analysis/102_module_scope_census.py` | 25-group exclusive census with EB/FB at precedence 0, no sleep, AstA1 in other peptidergic, `type_key` and the moved-bodyId/overlap audit. |
| `data/clock-paths/modules/3pct/source_data/<direction>/<ds>_{paths,edges,nodes}.csv` | `analysis/119_module_type_3pct_views.py` | Type-level per-dataset accepted paths, per-hop edge means and type nodes. |
| `data/clock-paths/modules/3pct/tables/<direction>/<module>/{full,3pct_top3,5pct_all}_{paths,edges,nodes}.csv`, `tables/pair_budget.csv`, `tables/module_network_summary.csv` | `119` + DROCAT direct fetch | Full/top-3/all-5 views, direct BANC metrics, `five_pct_complete`, per-module page/support census. |
| `data/clock-paths/modules/3pct/figures/{input,output}/*.html` | `119` + `86` renderer | 14 type-level pages; NT hue, strength alpha, solid/dashed direct support; EB `ER*` / FB type nodes; AstA1 under other peptidergic. |
| `data/clock-paths/modules/3pct/figures/<direction>/*_3pct_top3_diagnostic.html`, `tables/<direction>/<module>/<ds>_3pct_top3_diagnostic_*`, `tables/diagnostic_summary.csv` | `analysis/120_module_type_diagnostics.py` | 157 single-volume top-3 diagnostic pages (split by clock endpoint) for modules without a shared page (`sensory_ascending` input; `descending_DNc` + secretory output); not shared pages. |

### 2.64e Module 1 % sparse retry (`122`)

**Current (2026-10-26).** The sparse modules rerun at **1 %** (productions DROCAT `495a6ac5`; gate/views/direct `323572bf`, both clean) with the same
native-type endpoints and inherited scope (dense modules stay 3 %, visceral
stays MCNS-only 2 %). Productions: input **49,045 / 34,308 / 38,274**; output
nondesc **1,497,031 / 1,263,597 / 964,831**; output desc **3,925,294 /
4,453,559 / 3,915,047** (FAFB/MCNS/BANC). Exact FAFB+MCNS shared: input
**38** paths, all `sensory_ascending::SAxx02`; output **71,875** paths across
**12 modules** (all seven descending families + dopamine, OA/TA, other
peptidergic, serotonin, `secretory_Hugin`). **13 shared pages + 4
five-percent pages + 22 diagnostics**; a diagnostic above 500 top-3 paths or
500 edges is split by its clock endpoint (max 6 endpoint pages + `other`).
14,233 capped pairs, 14,230 with an applied cutoff, none 5 %-incomplete.
The full per-dataset path tables stay in the three production roots; the
deliverable keeps per-module shared paths, selected top-3/all-5 tables and
selected-path `source_data/` edges/nodes. Record:
`records/2026-10-26_type_mapper-module-1pct-sparse/`.

| File | Script -> inputs | Answers |
| --- | --- | --- |
| `data/clock-paths/modules/1pct_sparse/tables/module_thresholds.csv` | `analysis/122_module_1pct_sparse.py` + `3pct/tables/module_thresholds.csv` | The 29 retry modules with threshold, per-dataset path counts, shared paths, BANC-shared paths, page counts and outcome (`shared page` 13 / `diagnostic only` 12 / `no 1 % paths` 4). |
| `tables/production_gate.csv`, `tables/pair_budget.csv` | `122` -> the three `1pct_sparse_*` roots | Gate (no path <=1 %, endpoints in scope) and the per-pair applied cutoff when top-1000 or a budget binds, with `shared_pair` / `shared_applied_adj_threshold` / `five_pct_complete`. |
| `tables/module_coverage.csv`, `tables/module_network_summary.csv` | `122` | Per-module per-dataset paths/type pairs/shared counts and the page census with per-page top-3/all-5/support counts. |
| `tables/<direction>/<module>/full_paths.csv`, `1pct_top3/{paths,edges,nodes}.csv`, `5pct_all/{paths,edges,nodes}.csv` | `119`/`117` renderers via `122` | Full shared path table, top-3-per-pair and all->5 % views with BANC direct metrics. |
| `figures/{input,output}/*_1pct_shared.html`, `*_5pct_shared.html`, `*_1pct_top3_diagnostic*.html` | `86` renderer via `122` | 13 shared pages, 4 five-percent pages, 22 single-volume diagnostics; NT hue, strength alpha, solid/dashed BANC direct support, MCNS+(FAFB) relay labels. |
| `source_data/<direction>/<ds>/<module>_{edges,nodes}.csv` | `122` | Selected-path (shared + diagnostic top-3) per-dataset type edges and nodes. |

### 2.64f Clock-paths 32-type mirror (`153`–`160`)

**BANC mapping correction (2026-10-31).** The first R1-6/photo 32-type pass used one mapping with BANC-only layer-2 labels in the FAFB/MCNS maps, producing `L2*`/`L3*` residuals. Corrected to per-volume mappings in `153`: F/M maps exclude BANC-only labels; BANC support is support-only and an unmapped BANC type only loses its support edge. R1-6 conserved **0 → 165**; photo shared **1,837 → 1,854** and BANC support **180 → 216**. Superseded deliverable copies: `archive/2026-10-31_superseded-32types-banc-mapping-residuals/`.

**Style pass (2026-10-31).** All current clock-path pages (21- and 32-type) use `#5096e6` at 0.8 for queried input sources, `#b43030` at 0.8 for queried output targets, recorded clock palettes, grey relays, and page-gate alpha ladders (pct1 1–5/5–10/>10; pct3 3–5/5–10/>10; pct5 5–10/10–20/>20 at 0.3/0.6/1.0). Data tables are unchanged. **Follow-up:** the endpoint-alpha snippet tested `window.cy` (undefined; the template declares a top-level `const cy`), so it never applied; `86` now reads lexical `cy`, and all 522 generated pages under both lanes were patched in place. The photo 5 % page's saved layout was remapped off its six residual ids and re-saved as `data/clock-paths-32types/photo-to-clock/3pct/figures/photo-to-clock_5pct_shared-layout-bak.json`. **Collided labels:** when the FAFB lookup carries several alternatives, the `MCNS(FAFB1, FAFB2)` parenthetical stays on one row; `86` leaves the label at the global font size and widens that node's `text-max-width` to its widest row, so the label's own `name` newline breaks the rows and the font follows the Font Size control. The earlier fitter pinned `text-wrap:none` and collapsed Dm8a/Dm8b to one row; `180` repaired all 116 pages that carried it, `181` removed the per-node font-size cap on all 124 pages that carried it, and `182` clears any saved `nodeGeometry.fontSize` bypass before measuring so a restored layout cannot re-impose the cap (elements and saved layouts unchanged apart from the dropped bypass on re-save). See `docs/color_guide.md` and `records/2026-11-02_type_mapper-node-labels-follow-global-font/`.

**Current (2026-10-31).** `data/clock-paths-32types/` mirrors the current
clock-paths lane folders and filenames with the canonical 32-type clock map
(14 non-DN3 + APDN3a–d + 13 s-CPDN3 subtypes + l-CPDN3; 242 FAFB / 245 MCNS /
197 BANC). This is a faithful typed-pathfinding rerun; the 21-type path tables
are type-level and cannot be split after the fact. Raw roots:
`data/processed/clock_network_32types_paths/` (ignored).

| lane | result | files |
| --- | --- | --- |
| R7/R8 1 % | **30,245 / 26,334 / 1,728** paths; conserved 68 paths / 85 edges / 51 nodes / 26 types; shared 9,335 | 42 `29_*` tables + 10 pages |
| R1-6/HBeyelet 1 % | **10,565 / 7,848 / 8,242** paths; shared 2,836; downstream-conserved **165 paths / 119 edges / 60 nodes** | 24 `30_*` tables + 5 pages |
| photo 3 % | **7,703 / 6,393 / 3,501** paths; shared 1,854 paths / 475 edges; BANC direct 216; 5 % 255 paths / 90 supported | `115_*` + 2 pages |
| modules 3 % + visceral 2 % | group in **101,376 / 118,293 / 8,846**, out **12,496 / 12,596 / 1,262**; type in **429,283 / 562,952 / 15,377**, out nondesc **31,890 / 28,403 / 3,873**, desc **1,438 / 1,430 / 194**; visceral **27,031 / 22,918**; shared in 3,757, out 86; 15 pages + 214 diagnostics | `modules/3pct/` |
| modules 1 % sparse | group in **114,696 / 138,392 / 57,903**, out **187,771 / 190,117 / 101,829**; type in **75,090 / 50,245 / 53,118**, out nondesc **2,469,155 / 2,100,125 / 1,487,723**, desc **4,408,725 / 4,938,624 / 4,126,274**; shared in 61, out 94,330; 14 shared + 3 five-percent + 22 diagnostics | `modules/1pct_sparse/` |

**Omitted.** Legacy photo 1 % `31_*` (BANC cap-8 discovery did not terminate
in one hour), R7/R8 historical `18_*`–`28_*`, photo `2pct-direct/`,
`2pct-pilot/`, `5pct-pilot/`. Record:
`records/2026-10-31_type_mapper-clock-paths-32types/`. Scripts: `153` (path
productions), `154`/`155`/`156`/`157` (lane views), `158`/`159`/`160` (module
views), `_clock_paths_32types_support.py`, `_run_32types.py`.

**Photo + OCG integration (2026-11-02).** The photo 3 % row above is the
pre-integration photo-only generation. The current lane combines it with OCG
(see §2.64k): raw **66,746 / 19,189 / 4,364**, shared **2,747 / 662 / 269**,
BANC direct **310**, 5 % **283 / 93 supported**. The photo-only 24-file
generation is archived at `archive/2026-11-02_superseded/190551/`.

### 2.64g OCG-to-clock 32-type 3 % lane (`153 --lane ocg3pct`, `161`)

**Question.** The photo 3 % contract with the ocellar-ganglion projection
neurons as queried sources instead of the photoreceptors. Sources: FAFB/MCNS
`OCG01a–f OCG02a–c` (MCNS native `OCG03` folds into `OCG02a`); BANC adds its
single `OCG08`. Typed COMPLETE, ≥3 synapses, type-simple, 3 % realized adj,
top-1000/pair, clock relays, F/M common `Lt`, BANC local scope; shared exact
F/M path + BANC direct-edge support.

**Results (2026-10-31, DROCAT `5727693e` clean).** FAFB **59,043** / MCNS
**12,796** / BANC **863** paths; all 32 clock targets. FAFB+MCNS shared
**893 paths / 373 edges / 189 nodes**; **208** edges BANC-supported, 165
dashed. 5 % summary **28 paths / 28 edges / 25 nodes**, 23 supported. FAFB
hit top-1000 on **14 pairs**, applied cutoffs **3.0127–3.2923 %**
(`115_pair_budget.csv`); every other pair exhausted below 1,000. Shared
sources: OCG01b 270, OCG02c 194, OCG01f 161, OCG01e 120, OCG02a 84,
OCG01d 47, OCG01a 17. **OCG01c/OCG02b are absent**: FAFB has only 2/0 paths
at 3 % (MCNS 1,480/734), so no exact F/M shared path exists. BANC's own
production is sparse (4 source types); its support comes from the independent
direct finder (7,274 bodyId connections; 198 canonical / 205 visual type
edges).

**Files.** `data/clock-paths-32types/ocg-to-clock/3pct/` (`source_data/`,
`tables/115_*`, `tables/5pct/`, two pages); raw
`data/processed/clock_network_32types_paths/ocg3pct/` (ignored). The page
passes declared endpoint roles through the edge-list group columns so every
OCG node stays a source. Record:
`records/2026-10-31_type_mapper-ocg-to-clock-32types-3pct/`. Scripts: `153`
lane, `161` renderer; `115`/`113` gained the OCG slug/role and BANC
support-label hooks. **Integrated 2026-11-02:** the same paths are now
included in the photo lane as an exact union (§2.64k); this folder remains
the OCG-only diagnostic.

### 2.64h Merged secretory family at 1 % (`162`)

**Question.** The module design has one `secretory` family, while the
execution emits nine `secretory_*` groups. Merge the stored 1 % group
productions into one family view per direction, keeping each substance group
as an independent node (never one merged secretory node). 32-type lane only.

**Results (2026-10-31).** Output `clock-to-secretory_1pct_shared.html`: exact
canonical FAFB+MCNS shared set at 1 %, **7,393 paths / 1,440 edges / 428
nodes**, **762** BANC-supported edges / 678 absent; six independent target
nodes (`CAPA`, `DH44`, `NSC_unknown`, `DILP`, `DMS`, `Hugin`); 30 clock
source types. No 5 % page: strongest shared path **2.985 %**. Input
`secretory-to-clock_1pct_network.html`: FAFB top-3 **447 paths / 587 edges /
272 nodes**, **275** BANC-supported; five FAFB source groups; **MCNS has zero
secretory→clock paths at 1 %**, so this is a diagnostic, not an FAFB+MCNS
shared page.

**Files.** `data/clock-paths-32types/modules/1pct_secretory/` (two pages,
`tables/{input,output}/secretory_*`, `module_network_summary.csv`,
`pair_budget.csv`, `module_thresholds.csv`, `source_data/`, README). The
per-substance pages under `../1pct_sparse/` and `../3pct/` remain drill-downs.
Record: `records/2026-10-31_type_mapper-module-secretory-merged-1pct/`.
Script: `analysis/162_module_secretory_merged.py` (re-selects and renders the
stored 1 % group productions; no new pathfinding). Re-selection/render and the
BANC direct fetch ran on DROCAT `5727693e` with `drocat_dirty: true`
(uncommitted vispath label-fit files).

### 2.64i All-module exact-type FM shared networks at 1/3/5 % (`163`/`164`)

**Question.** Give every current module-direction pair an FAFB+MCNS shared
network at 1 %, 3 % and 5 %, with exact native-type nodes and BANC direct
support, keeping explicit empty states where no shared path exists.

**Results (2026-11-01).** **114 pages / 38 shared / 76 empty** (38 pairs ×
3 thresholds). Input shared: 8 / 7 / 5 at 1/3/5 %; output shared: 14 / 1 / 3.
Exact `<module>::<canonical type>` nodes; 1 %/3 % pages top-3 per type pair,
5 % all paths above 5 %; BANC direct edge support solid/dashed. Threshold
sets are per-production; the gate reports **3,843** 3 % shared paths, **602**
in the 1 % shared set and **3,241** missing, so no nesting is claimed. Hard
empty cases include input secretory (MCNS zero), sensory/serotonin/thermo
(no FAFB 1 % path), visceral (MCNS-only), output DNg/DNge/DNpe (MCNS zero),
CRZ/DH31 (MCNS absent) and ITP (no F/M path).

**Sensory relay layers (`233`).** Decomposing the thermo_hygro /
sensory_ascending shared paths into the two neurons nearest the clock shows
the window is **central relays**, not sensory: thermo_hygro L1 central 3,489
paths / clock 2,363 / visual 115; L2 central 4,675 / clock 1,165 / sensory
only 70. Top relays **SLP270, LHPV6h1, DN1pB/DN1a, VP5+Z_adPN, VP2+_adPN**.
The true sensory sources (HRN/TRN/SAxx) sit 2–4 hops upstream, so the
clock-upstream `sensory_other` E→E label captures only sensory neurons that
happen to lie at L2. `sensory-relay-layers/tables/relay_layers_by_type.csv` +
`relay_layer_summary.csv`; record
`records/2026-11-07_type_mapper-sensory-relay-layers/`.

**Files.** `data/clock-paths-32types/modules/fm_shared_all/` (114 pages,
`tables/{1pct,3pct,5pct}/{input,output}/<module>/`, summary, gate,
pair budget, direct tables, README). 1 % dense/CAPA roots:
`data/processed/clock_network_32types_paths/clock_net_module_type_paths_1pct_dense_in_1pctscope_v1/`
and `..._1pct_capa_out_v1/`; stored sparse/3 % roots supply the rest.
Record: `records/2026-11-01_type_mapper-module-fm-shared-all/`. Scripts:
`analysis/163_module_fm_shared_all.py` (scope/production helper) and
`analysis/164_module_fm_shared_views.py` (direct support + pages).

### 2.64j Photo-to-descending clock-including summary (`165`–`170`)

**Question.** Do the photo sources that reach the 32 clock types also reach
the descending neurons, and which photo→DN paths pass through a clock
neuron?

**Results (2026-11-01, DROCAT `5727693e` dirty — working figures).** The
direct lane uses the photo lane's sources, the seven descending families from
the census, and the 32 clock labels as **auxiliary custom-mapping groups**
(so interior clock nodes stay canonical); `--allow-clock-relays` is not used.
The **3 % continuous** lane reaches only `descending_DNc` (plus DNp in MCNS),
because the photo and clock legs need not share a clock bodyId (a type-level
bridge can be phantom). The base is therefore **1 %**:
FAFB **23,486 paths / 1,423 clock-including (6.1 %)**, all seven families;
**3 % 48 / 5 % 8** (DNc only). MCNS 1 % direct **13,302 paths / 904
clock-including** (16 pairs, 4 targets); BANC 1 % direct was stopped after
~50 min (3 % diagnostic **3,603** DNc).

The cross-volume unit is a **bridge triple** composed from the stored
photo→clock 3 % and clock→DN 1 % legs: **1,122 triples**, **316** present in
FAFB+MCNS, **158** in all three (per-volume triples 316 / 352 / 946). Exact
FAFB+MCNS full-path matches are empty; the composed count is an upper bound,
not a continuous path. The FAFB 1 % direct table is the continuous check.
The FAFB exact-type scope is prepared (**1,880** source→type pairs, bounds
5–9), not run.

**Files.** `data/clock-paths-32types/photo-to-descending/`:
`README.md`, `1pct/tables/` (FAFB clock-including paths, per-clock/per-family
summaries, pair budget/scope, 3 %/5 % subsets; no `165_shared_*` because exact
F/M full paths are empty), `clock_including_summary/{tables,figures}/` (bridge census,
FAFB path tables, three bridge pages: full, F/M-shared, conserved), and
`1pct/figures/photo-to-descending_1pct_clock-including_full-paths.html`
(the **1,423-path full topology, 309 nodes / 771 edges**, every relay
included; the 6,519-edge all-path page was skipped as too dense), and the
**F/M shared bridge with BANC support**
(`..._bridge-summary_shared_banc.html`: 316 triples → **131 edges / 24
nodes**, **15 BANC-supported** segments, FAFB/MCNS/BANC hover on every edge
and node), and the path-level **shared clock-backbone union**
(`photo-to-descending_1pct_clock-including_shared-backbone_full-paths.html`:
exact F/M full-path shared **0**; **58 backbones / 1,661 paths / 857 edges /
349 nodes / 369 BANC-supported**, all relays and three-dataset hover).
Ignored roots: `data/processed/clock_network_32types_paths/photo_to_descending_v1/`
(3 % diagnostic) and `..._1pct_v1/` (1 % base). Record:
`records/2026-11-01_type_mapper-photo-to-descending/`. Scripts: `165`
(production), `166` (views/summary), `167` (bridge census).

**Preliminary composed network (`178`, 2026-11-02).** While the direct type
run continued, the two stored shared legs were composed at the **13 junction
clocks** (photo→clock 3 %: 1,854 shared paths, 719 usable; clock→DN 1 %:
56,621 shared paths). A type-simple filter (no type revisited across the
junction, matching the direct lane's `simple` policy) keeps **2,657,446**
type-level composed paths. Non-clock relays are collapsed; every clock hop
and every exact DN type is kept. The overview is **486 edges / 41 nodes / 55
BANC-supported**; the seven exact-type family pages are 37–1,270 edges.
BANC support is a stored direct type edge at ≥3 (no BANC path run); every
edge/node hover carries FAFB/MCNS/BANC. This is **not** a continuous bodyId
path topology. Files:
`data/clock-paths-32types/photo-to-descending/preliminary_composed/`
(8 pages, summary/edge/node/backbone/leg-path tables, README). Record:
`records/2026-11-02_photo-to-descending-preliminary-composed/`; script:
`analysis/178_photo_to_descending_preliminary_composed.py`.

**Full path-level hybrid (`179`, 2026-11-02).** The intermediate-node version
keeps every relay. Selection: photo→clock top-3 per pair (3 %) × clock→DN
top-3 per exact pair with **1 % for DNc/DNd** and **3 % for the other five**
(deterministic within pair; type-simple composition). Counts (edges/nodes):
DNc 72/53, DNd 619/345, DNg 190/123, DNge 67/57, DNp 199/121, DNpe 171/102,
DN_other 168/103; all-family union **795 / 457 / 483 BANC-supported**, 54 exact
DN types. Pages:
`preliminary_composed/figures/photo-to-descending_preliminary_full-paths_{hybrid_all,<family>}.html`;
tables `full_hybrid_{summary,edges_*,nodes_*}.csv`. FAFB/MCNS values are
leg-path minima because the shared paths are exact at the mapped canonical
level while native relay spellings differ; BANC support is the stored canonical
table. Script `analysis/179_photo_to_descending_preliminary_full_paths.py`.

### 2.64k Photo + OCG integration into the photo lane (`198`)

**Rule.** Exact union, not a pathfinding rerun: the photo and OCG 3 %
productions use disjoint source labels, the same 32 targets, the same 3 %
gate and the same per-pair top-1000 budget, so the combined accepted set is
the union of the two stored path sets. The old photo-only generation was
archived first (24 files, including its 100-node 5 % layout backup) at
`archive/2026-11-02_superseded/190551/`.

**Current lane.** `data/clock-paths-32types/photo-to-clock/3pct/` now holds
photo + OCG sources: R7/R8/R1-6/HBeyelet plus OCG01a–f/OCG02a–c (MCNS native
OCG03 folds into OCG02a; BANC OCG08). Raw **66,746 / 19,189 / 4,364** paths
(photo 7,703/6,393/3,501 + OCG 59,043/12,796/863); source stores
**65,707 / 19,063 / 4,084**. Exact FAFB+MCNS shared **2,747 paths / 662
edges / 269 nodes** (1,854 photo + 893 OCG; 0 photo-only / 0 OCG-only);
**310** edges BANC-supported, 352 dashed. 5 % **283 paths / 167 edges / 101
nodes** (255 + 28), **93** supported. 11 sources, 32 targets, 226 relays.
NT hue follows the documented rule: FAFB+MCNS+BANC when BANC supports the
edge, FAFB+MCNS otherwise, >=2 agreeing volumes. Current 662 edges: ACh
**318**, Glut **198**, GABA **89**, histamine **8**, serotonin **3**,
octopamine **1**, unknown **45**; all **310** BANC-supported edges have a
consensus (198 at 3/3, 112 at 2/3), and the 45 grey edges are BANC-absent
F/M conflicts. The OCG-only page uses the same rule: 179/119/57/3/1/14.
The combined budget has **15** cutoff pairs: the 14 OCG FAFB pairs plus photo
FAFB `R1-6 → s-CPDN3bd1` at **4.0276 %**; all other pairs exhausted below
1,000. OCG01c/OCG02b remain absent from the shared set (FAFB 2/0 paths).

**Files.** `source_data/`, `tables/115_*`, `tables/5pct/`, two pages with
all 11 sources forced to source role. The 101-node 5 % layout is baked into
`photo-to-clock_5pct_shared.html` as `BAKED_LAYOUT` (positions + zoom +
pan only; current NT/alpha/support styling kept; 101/101 at saved
coordinates, no localStorage needed) and also saved beside it as
`figures/photo-to-clock_5pct_shared-layout-bak.json`. The OCG-only lane remains at
`data/clock-paths-32types/ocg-to-clock/3pct/` as a diagnostic subset.
Script `198`; support hooks in `115`/`113`; record
`records/2026-11-02_type_mapper-photo-ocg-to-clock-32types-3pct/`.

### 2.64l Module all-ACh summary networks (`203`)

**Rule.** All-ACh = every non-clock-presynaptic edge has FAFB+MCNS consensus
ACh; clock-presynaptic edges are ignored. Clock–clock hops are removed:
input paths stop at the **first clock** that receives the input, output paths
start at the **last clock** that emits the output, and truncated paths are
deduplicated. The 8,165 all-ACh shared 1 % paths first lose **74 ilPN module-side paths** (ALPN/ACh with no verified neuropeptide;
ilPNs remain allowed as relays); the remaining **5,880** paths with >1 clock
token carry **11,488** clock–clock hops. Truncation leaves **3,679 unique
boundary paths** (525 input / 3,154 output). Output paths additionally keep only **excitatory ACh clock sources**
(`s-LNv`, `5th-LNv`, `LNd_CRY+`, `LNd_CRY+_ITP+`, `LNd_CRY-`, `LPN`,
`l-CPDN3`), excluding **2,468** non-ACh outputs and leaving **1,211 paths**
(525 input / 686 output). No current path has a clock–clock hop. Each
page has **one module node at the centre and the 32 clock-type nodes on a
ring**; relays are not drawn. Edge label = full-path hops (`4 hops`, or range
when mixed); edge width = number of boundary all-ACh paths; edge style =
**solid only when the edge has a 1-hop path, dashed when every path is
> 1 hop**; hover gives the hop distribution. Per-module pages bake a radial
`BAKED_LAYOUT` at 0.72 zoom and show labels at 12 px; the combined page uses
the user's saved arrangement (`module-summary-layout-bak.json`, positions-only)
and fits on open.

**Results.** **14 pages**: 2 input / 12 output; **31 input + 45 output**
summary edges over **1,211 boundary paths** (525 input / 686 output); **1 solid / 75 dashed** edges (0 input / 1 output solid under the 1-hop rule). Input pages: `thermo_hygro` 508/22, `FB` 17/9;
the input `other_peptidergic` page is gone because all its types were ilPN. Output pages: `FB` 106/5, `DN_other` 91/5,
`dopamine` 90/5, `DNg` 88/4, `DNge` 69/4, `octopamine_tyramine` 66/4,
`DNp` 61/5, `DNpe` 59/5, `DNd` 32/2, `serotonin` 21/4,
`other_peptidergic` 2/1, `secretory_Hugin` 1/1. The combined page
`figures/allACh_all_modules_summary.html` has **4 input modules left** (FB,
thermo_hygro, AN, DN) **/ 32 clock types centre / 6 output modules right**.
The seven `descending_*` families are merged into **one `DN` module shown as
two nodes**: the input **DNs** node (`IN::DN`) carries the **27 DN→clock edges
/ 165 boundary paths** (from the `209`/`210` lane's 374 all-excitatory full
paths, truncated at the first clock and deduplicated), and the output **DNs**
node (`OUT::DN`) carries the **5 clock→DN edges / 400 boundary paths**. The
ascending module **AN** is another left node and adds its all-excitatory
subset: **27 AN→clock edges / 112 boundary paths** from 213 all-exc shared
paths (first-clock truncated); clock→AN has no exact shared path and is not
drawn. Totals: **43 nodes, 110 edges, 1,488 paths**, 23 solid / 87 dashed;
edge labels are
compact hops (`4h`, `4–7h`), width = all-ACh paths, and style follows the hop
rule. Module display labels drop the `(in)`/`(out)` suffix and read
**HRNs/TRNs**, **FB**, **peptidergic**, **OANs**, **Hugin**, **DNs**, **ANs**,
**5-HT** and **DANs**; internal ids and layout
keys are unchanged, and the saved 40-position layout is extended with two
generated positions (`IN::AN`, `IN::DN`; 42).

**Files.** `data/clock-paths-32types/module-summary/` (figures, tables,
README, `module-summary-layout-bak.json`); `tables/allACh_paths.csv`,
`allACh_edges.csv`, `allACh_summary.csv`, per-module edges/nodes.
Pre-truncation generation: `archive/2026-11-02_superseded/213037/`;
pre-excitatory generation: `archive/2026-11-02_superseded/214442/`;
pre-ilPN generation: `archive/2026-11-03_superseded/133053/`; dense
pre-DN overviews: `archive/2026-11-02_superseded/211330/`; unmerged combined:
`archive/2026-11-02_superseded/212327/`. Record:
`records/2026-11-02_type_mapper-module-allACh-summary/`. Scripts `203`/`206`.

### 2.64m All-ACh module type × clock type path heatmaps (`207`)

**Rule.** Read `module-summary/tables/allACh_paths.csv` — the 1,211 boundary
all-ACh paths after the ilPN exclusion, clock-boundary truncation and
excitatory ACh output filtering — plus
`module-summary/an-dn-type-paths/tables/type_pair_metrics.csv` (`256`), the
in-path native AN/DN all-ACh cells. Input: rows = native module types (first
path token) plus the in-path native AN/DN types, columns = the clock types with at least one
path (27 of 32); all-zero axes are dropped.
Output: rows = the **five excitatory clock types with output paths** (`s-LNv`
and `LNd_CRY-` have no output connection and are not drawn), columns = module
types (last path token). There are three additive pages per direction: **path
count** (unique boundary paths), **path-averaged minimum adjusted ratio**
(full-path-count-weighted), and **cell bottleneck** (the minimum over full
paths of each path's minimum synapse count; paths are not summed). The
additive metrics use all **4,504 full paths** behind the module-census 1,211 +
269 AN/DN boundary paths. Module types are split at `::` and labelled by bare
type name (unique within a direction); rows/columns are grouped by module
family. Axis entries with no path stay zero.

**Variants.** `207` writes two live folders: `type-heatmap/` is the native
type version above; `type-heatmap/merged/` keeps one pooled `ANs` row and groups DN by
name stem (input 17 × 27, 220 cells, 794 unique / 1,980 full paths, ratio
0.017228, bottleneck 3–112; output 5 × 68, 184 cells, 686 / 2,524 — the 90 native `descending_*`
types pooled by name with digits stripped into 12 stems (`DNa`, `DNae`,
`DNb`, `DNbe`, `DNd`, `DNde`, `DNg`, `DNg_a`, `DNg_b`, `DNge`, `DNp`,
`DNpe`), same row filter as the native variant). `--variant types|merged|both`.

**Results.** Input: 10 native module types plus the in-path native AN/DN
types — **32 AN + 20 DN labels**, **62 rows × 27 clock columns**, 293 filled cells,
**794 unique (525 + 83 AN + 186 DN) / 1,980 full paths (1,430 + 129 + 421)**,
path-avg min ratio **0.017228**, cell bottleneck **3–112 synapses**, 27 clocks
with paths, max 27/cell. The AN/DN rows come from `256`: every AN /
descending-group neuron is labelled `<group>::<mapper canonical key>` (target
`male-cns:v1.0`), only keys present in both FAFB and MCNS are run, the
group's 1 % scope bounds are inherited (`validation_cap`, no discovery), and
labels with no all-ACh path are omitted (in-path types only). The production
has 783 labels; 6,003 exact shared paths, 550 all-ACh, 52 in-path labels.
Output: **5 excitatory clocks × 146 module types**, 290 filled cells, **686
unique / 2,524 full paths**, path-avg min ratio **0.018107**, cell bottleneck
**8–188 synapses**, max 22/cell. Each page opens with labels visible; counts and synapses are
integer, ratios show four decimals, zero labels are ignored, empty rows/columns are dropped, and zero cells use RGB 250 250 250 (`#fafafa`) → `#5096e6`
(input) or `#b43030` (output). The colour domain auto-ranges on every
linear / sqrt / log₁₀ switch and cell labels plus colourbar tick labels keep
the untransformed value — only tick positions and the colour interval follow
the transform — as native vispath behaviour since DROCAT `eb683f96`, hardened
in `4be59fc5` (per-metric custom ranges in metric units, re-placed on each
scale switch; blank/reversed panel values refused); `207` injects no
page-level patch and gates on the backend's own colourbar helpers. ilPNs are removed (ALPN/ACh, no verified
neuropeptide); EB is absent (all 3,485 EB shared input paths fail all-ACh).

**Files.** `data/clock-paths-32types/module-summary/type-heatmap/` (native
types) and `.../type-heatmap/merged/` (pooled `ANs`/`DNs`)
(`figures/{input_module_type_clock,output_clock_type_module_type}_{paths,avg_min_adj_ratio,bottleneck_min_synapses}_heatmap.html`;
`tables/input_module_type_clock_{matrix,avg_min_adj_ratio_matrix,bottleneck_min_synapses_matrix}.csv`;
`tables/output_clock_type_module_type_{matrix,avg_min_adj_ratio_matrix,bottleneck_min_synapses_matrix}.csv`;
long tables `{input,output}_module_type_clock_paths.csv`, summary and README).
Record: `records/2026-11-03_type_mapper-module-type-heatmap/`. Script `207`.
AN/DN native-type source: `data/clock-paths-32types/module-summary/an-dn-type-paths/`
(`tables/shared_type_paths.csv`, `tables/type_pair_metrics.csv`,
`tables/type_summary.csv`; record
`records/2026-11-13_type_mapper-an-dn-type-paths/`; script `256`;
production `data/processed/clock_network_32types_paths/
clock_net_module_type_paths_1pct_andn_input_v1/`).
Superseded full-shared generation:
`archive/2026-11-03_superseded/130829/data/clock-paths-32types/module-summary/type-heatmap/`;
superseded module-row output orientation:
`archive/2026-11-03_superseded/132904/data/clock-paths-32types/module-summary/type-heatmap/`;
superseded summed-bottleneck generation:
`archive/2026-11-03_superseded/140515/data/clock-paths-32types/module-summary/type-heatmap/`;
superseded pre-DN generation:
`archive/2026-11-13_module-type-heatmap-before-DN-input/data/clock-paths-32types/module-summary/type-heatmap/`;
merged `ANs`/`DNs` variant live at `.../type-heatmap/merged/` (pre-split snapshot:
`archive/2026-11-13_module-type-heatmap-before-native-types/data/clock-paths-32types/module-summary/type-heatmap/`).

### 2.64n Per-module all-excitatory I/O share (`208`)

**Rule.** For each module and direction, divide its all-excitatory full paths
by its exact FAFB+MCNS shared 1 % paths. All-excitatory = every non-clock
presynaptic hop **after the module source** has FAFB+MCNS consensus ACh;
clock-presynaptic hops are ignored, and on the input side the module's own
source hop is excluded (a DA/OA/5-HT module can never have an ACh first edge). Counts are **before** clock-boundary truncation and the
excitatory-clock output filter. The denominator excludes module-side ilPN
paths; ilPNs remain allowed as relays in other modules' paths. The seven
descending families are **pooled into one `DN` module per direction**; the DN
input side comes from the `209`/`210` lane (below), not from the module
discovery that produced the other rows. The `AN` rows come from the ascending
lane (`211`/`212`): input = 719 exact shared paths / 213 all-excitatory;
output has no exact shared path and stays `empty` with its per-volume counts.
AN overlaps the census `sensory_ascending` module, so the `all` row sums
module rows and is not a disjoint partition.

**IPC and DH44 are in the roster.** `secretory_DILP` (the IPCs, 50 bodyIds)
and `secretory_DH44` (18) both remain census modules. DILP output has **239**
shared paths and **0** all-excitatory; DILP input is empty because male-CNS
maps no DILP type. DH44 is empty both directions — output has 25,686 FAFB and
22,713 male-CNS paths but no exact shared type path, input is FAFB-only.

**Results.** Input **3,789 / 29,170 = 12.99 %**; output **7,761 / 112,641 =
6.89 %**; all **11,550 / 141,811 = 8.14 %**. 37 module-direction rows (20 with
paths / 17 empty). clock→EB/FB output rows (`226`): EB **1,303 → 7 = 0.54 %**,
FB **19,296 → 1,093 = 5.66 %**, both `FAFB; MCNS` and `BANC_paths = 0` (BANC is
hop-support only in that lane). **DN is one module row** per direction, pooled over the
seven `descending_*` families: input **374 / 1,473 = 25.39 %** (the `209`/`210`
DN → clock lane), output **4,472 / 56,621 = 7.90 %** (clock → DN). **AN**:
input **213 / 719 = 29.62 %**, output empty (per-volume 13,399 / 645 / 0).
Shares are pooled path proportions, not means of family shares; the 14 family
rows (7 input / 7 output) stay in
`tables/module_io_all_excitatory_proportions_descending_families.csv`.
**`empty` means no exact FAFB+MCNS shared type path, not "no paths anywhere"**:
the table reports per-dataset FAFB/MCNS/BANC path counts and an empty reason
(no paths / one-volume-only / F+M paths without an exact shared path /
BANC-only). Highest: input `other_peptidergic` 33.02 %, `FB` 31.78 %, `AN` 29.62 %,
`DN` 25.39 %, `thermo_hygro` 23.50 %, `octopamine_tyramine` 7.86 %,
`EB` 7.60 %, `dopamine` 6.94 %, `serotonin` 0.40 %; output `DN` 7.90 %,
`other_peptidergic` 7.50 %, `octopamine_tyramine` 7.18 %, `dopamine` 6.22 %,
`FB` 5.66 %, `serotonin` 3.89 %, `secretory_Hugin` 2.79 %, `EB` 0.54 %. The
only zero shared modules are input `sensory_ascending` 0/61 and output
`secretory_CAPA` 0/423, `secretory_DILP` 0/239. `descending_DNc` has no exact
shared input path but is pooled inside `DN`.

**Views (`225`).** `figures/module_io_all_excitatory_proportions.{png,svg}`
— two-panel input/output bar, PNG + PPT-safe SVG (editable Arial text on
white), bar = all-excitatory / exact shared, counts annotated, zero marked,
empty modules listed; each panel sorted by its own permissive share
descending, while the heatmap rows use the best-direction order. The solid
input bar excludes the non-ACh module-source hop, and the hatched overlay
includes it; no asterisk tag is used because solid and hatch already
separate the two series. Also
`figures/module_io_all_excitatory_proportions_heatmap.html` — `207`-style
module × direction vispath heatmap (11 modules after omitting
`sensory_ascending` and merging all `secretory_*` rows into one `secretory`
row; value %; zero `0.00`, empty blank; labels; scale controls; clustering
falls back to the chosen module order). The merged secretory row carries
output **17 / 1,272 = 1.34 %** (CAPA 0 + DILP 0 + Hugin 17) and an empty
input; the `208` table keeps the individual rows. EB and FB now carry output
rows (EB 0.54 %, FB 5.66 %). The 2026-11-07 re-run adds the **hatched
restrictive overlay** (solid border at slash width): input includes the
module-source hop (**2,017/29,170 = 6.91 %**), output requires an ACh clock
source so non-ACh clock types fail (**1,948/112,641 = 1.73 %**); all
**3,965/141,811 = 2.80 %**. The vacuous all-excitatory rule restores direct
paths: permissive input **12.99 %**, output **7.10 %**, all **8.32 %**
(output +241; input +1). The raw-path audit passes **38/38** rows; AN
213/719, DN 374/1,473 and HRNs/TRNs 1,402/5,967 have permissive = strict. The input panel adds **visual (3%)** from the photo+OCG 3 % lane (**211/2,747 = 7.68 %** permissive, **23/2,747 = 0.84 %** restrictive; input only, separate gate, excluded from totals).
The SVG hatch is materialized as explicit 45° `<line>` elements with a
solid 0.8 border (**0** `<pattern>` fills/url fills; 420/430 lines;
11 border rects), so PowerPoint keeps it on convert-to-editable; a
no-annotation copy is in the same folder.
The heatmap keeps the permissive measure. Record:
`records/2026-11-07_type_mapper-module-io-all-excitatory-views/`.

**Files.** `data/clock-paths-32types/module-summary/all-excitatory-proportions/`
(`tables/module_io_all_excitatory_proportions.csv`,
`tables/module_io_all_excitatory_proportions_descending_families.csv`,
`tables/module_io_all_excitatory_proportions_summary.csv`, README, manifest,
figures bar/heatmap).
Record: `records/2026-11-03_type_mapper-module-io-all-excitatory-proportions/`.
Scripts `208` (with `210` for the DN input side and `212` for the AN rows);
views `225`.

### 2.64o Descending DN family → clock paths (`209`/`210`)

**Rule.** A new forward typed-lane production, **not** a reversal of the
clock → DN output paths: sources = the seven `descending_*` module groups,
targets = the **32 canonical clock types**, under the module-lane gates
(≥3 synapses, type-simple revisit, exact realized `min_ratio_adj` > 1 %,
top-1000 paths per pair, clock relays allowed, one common max-Lt scope).
`210` then intersects FAFB ∧ male-CNS by exact mapped path string, flags
BANC path support diagnostically, and classifies all-excitatory hops with the
consensus-ACh rule. Counts here are **full** paths — clock-boundary truncation
and the excitatory-clock filter belong to the summary lane, not this table.

**Results.** 224 pairs per volume (7 × 32), all reached, discovery `no_path = 0`
in all three volumes, scope max hops 9. FAFB **96,211**, male-CNS **106,657**,
BANC **11,777** paths. Exact FAFB+male-CNS shared paths: **1,473**
(`DNp` 450 / `DNpe` 301 / `DNg` 233 / `DN_other` 212 / `DNge` 220 / `DNd` 57 /
`DNc` 0), of which **374** are all-excitatory; BANC supports **4** shared paths,
all `descending_DN_other`. The BANC production holds only the `DN_other` and
`DNc` source groups. `descending_DNc` shares no exact type path despite 32,000
FAFB and 21,864 male-CNS paths; `DN_other` shares 212 but none is
all-excitatory. `208` pools all seven families into the single `DN` input row
(**1,473 → 374 = 25.39 %**), and `206`'s combined all-module page draws them as
**27 DN→clock edges / 165 boundary paths** (first-clock truncation and
deduplication); this family table remains the drill-down.

**Files.** `data/clock-paths-32types/module-summary/descending-to-clock/`
(`tables/FM_shared_paths.csv`, `tables/family_summary.csv`, README, manifest).
Production under `data/processed/clock_network_32types_paths/clock_net_module_paths_descending_input_1pct_v1/`
(git-ignored bulk). Records:
`records/2026-11-03_type_mapper-descending-clock-paths/`. Scripts `209`
(pathfinding) and `210` (shared table).

### 2.64p Ascending neuron module (`211`–`213`)

**Rule.** New module `AN` = every neuron whose superclass label contains
"ascending": FAFB `super_class == "ascending"` (**2,362**), MCNS
`{ascending_neuron, sensory_ascending, efferent_ascending,
sensory_ascending_tbc}` (**2,393**), BANC `{ascending, sensory_ascending,
ascending_visceral_circulatory}` (**2,371**). Both directions run through the
`103` module lane: ≥3 synapses, type-simple, exact realized `min_ratio_adj` >
1 %, top-1000 per pair, input with clock relays allowed, output without
relay-through-target, one common max-Lt scope per volume. AN is one typed
node; relays keep native type labels; BANC is diagnostic. This is a new lane,
separate from the census `sensory_ascending` module (which it overlaps).

**Results.** AN → clock: FAFB **5,310** / MCNS **5,681** / BANC **2,015**
paths, all 32 pairs reached in every volume; **719 exact F/M shared paths
over all 32 clocks** (hops 1–4), **213 all-excitatory** (29.6 %), **234
BANC-supported**; top clocks `APDN3c` 113, `5th-LNv` 63,
`LNd_CRY+_ITP+` 63. Clock → AN: FAFB **13,399** / MCNS **645** / BANC **0**
paths (31 / 29 / 0 clocks); **no exact F/M shared path** because relay
spellings differ; the shared unit is the **2-hop `clock → relay` prefix:
146 shared prefixes over 28 clocks** (full paths 5–7 hops). BANC's clock → AN
discovery hit the lane's 6-hop cap (29 capped / 3 no_path), so its 1 %
production is empty. Four FAFB/MCNS input pairs and four FAFB output pairs sit
at the 1,000-path cap.

**Files.** `data/clock-paths-32types/ascending/1pct/` (`tables/
AN_scope.csv`, `input_FM_shared_paths.csv`, `output_FM_shared_paths.csv`,
`output_paths_{FAFB,MCNS,BANC}.csv`, `output_clock_backbone_FM.csv`,
`summary.csv`; `figures/AN_to_clock_shared_paths_network.html` and
`figures/clock_to_AN_backbone_network.html`; README, manifest). Production
under `data/processed/clock_network_32types_paths/clock_net_module_paths_AN_1pct_v1/`
(git-ignored bulk). Record:
`records/2026-11-03_type_mapper-ascending-clock-paths/`. Scripts `211`
(production), `212` (shared tables), `213` (figures). **`208` now carries the
AN rows** — input **213 / 719 = 29.62 %**, output `empty` with the per-volume
counts; since AN overlaps `sensory_ascending`, that table's `all` row sums
module rows and is not a disjoint partition.

### 2.64q Secretory membership vs zero-count audit (`227`)

**Question.** `208` shows `MCNS_paths = 0` on every secretory input row and
on CRZ / DH31 / ITP output. Were the right neurons found, or does the naming
differ across datasets?

**Method.** No new pathfinding: `102`'s census kept rows, every
neuropeptide-named native type in each volume's own index (enrolled or not),
DROCAT's type mapper (`canonical_merge_key`, male-CNS v1.0 namespace) for
each name, and the `103` group-level discovery provenance, which records per
module→clock pair whether any path was found (`scope_no_path_pairs`).

**Answer.** The MCNS **input** zeros are real `no_path` results, not missing
neurons: male-CNS enrolls CAPA 8 / DH44 6 / DILP 16 / DMS 6 / Hugin 4 / ITP 7
/ NSC_unknown 24 endocrine cells, the lane asked all **7 × 32 = 224**
module→clock pairs and returned **224 `no_path`**, while the same groups do
have clock→MCNS paths (CAPA 88,462 / NSC_unknown 82,258 / DILP 26,564 /
Hugin 23,000 / DH44 22,713 / DMS 18,747 accepted type paths) — in male-CNS
the endocrine cells are downstream of the clock. FAFB likewise finds no input
path for CAPA, Hugin and ITP. **CRZ is the one naming split**: male-CNS
`CRZ01`/`CRZ02` (2 + 2) and FAFB `CRZ01` (4) are mapper-recognised
(`CRZ01` ↔ `CRZ01`, `evidence_only`/`native`; BANC `CRZ01,CRZ02` → `CRZ02`)
but carry no endocrine annotation, so `102`'s endocrine-based seed routed them
to `other_peptidergic` and `secretory_CRZ` has **0 MCNS members**, while
BANC's name-pattern seed keeps its `CRZ01,CRZ02` inside secretory — the three
volumes' `secretory_CRZ` are not the same neuron set. **DH31** has no
male-CNS neuron at all. `secretory_ITP` output is `no_path` in FAFB and
male-CNS and BANC-only. The VNC-intrinsic `dMS2/dMS5/dMS9/dMS10` (26 MCNS,
20 BANC) stay out by `102`'s documented rule, and FAFB's clock type
`LNd_CRY+_ITP+` (canonical `5thsLNv_LNd6`) is a name-match false positive.

**Row reasons (18).** 4 `no_path_in_FAFB+MCNS`, 4 `no_members_in_MCNS`,
4 `no_path_in_MCNS_other_volume_has_cone_paths`, 3 `no_exact_shared_type_path`,
2 `FM_shared_but_not_all_excitatory`, 1 `has_all_excitatory_paths`.

**Open decision.** Folding `CRZ01`/`CRZ02` into `secretory_CRZ` in all three
volumes would make the substance group one neuron set everywhere, but moves
4 FAFB + 4 MCNS neurons out of `other_peptidergic` and so changes published
membership — the user's call, not taken here.

**Files.** `data/clock-paths-32types/module-summary/secretory-audit/`
(`tables/secretory_membership_per_dataset.csv` 51 native types,
`secretory_unenrolled_names.csv` 12, `secretory_path_evidence.csv` 50,
`secretory_zero_reasons.csv` 18, README). Script `227`; record
`records/2026-11-04_type_mapper-secretory-membership-audit/`.

### 2.64r clock → EB / clock → FB output lane (`226`)

**Question.** EB and FB are **input-only** modules in the lane (`103`'s
`INPUT_MODULES` carries them, `OUTPUT_MODULES` does not), so clock→EB and
clock→FB had never been searched. Does the output direction find anything?

**Rule.** The module lane's own criteria: ≥3 synapses per edge, type-simple
revisit, exact realized `min_ratio_adj` > 1 %, **top-1000 per type pair** (the
convention; a 2000 pilot measured +61/67 % FAFB/male-CNS paths but is not
shipped), no relay-through-target, 6-hop output discovery cap,
`--no-full-scope`. **Pathfinding is FAFB + male-CNS only.** BANC gets no
pathfinding: each hop of every F∩M shared path is looked up in BANC's
≥3-synapse type edges, and the shared table records `banc_complete_path` and
`min_ratio_adj_BANC` (the weakest hop's BANC adjusted ratio). The corridor is
therefore `max(Lt_FAFB, Lt_MCNS)`; measured effect, FAFB group run 20,905
paths at that corridor vs 42,129 with +2 hops (the earlier three-volume-scope
attempt gave 39,965) — the user chose the F/M corridor.

**Results.** Group-level: FAFB **20,905** (EB 7,651 / FB 13,254), male-CNS
**24,577** (8,047 / 16,530). Type-level: 1,459,309 / 3,187,636 accepted
paths. Exact F∩M shared: **EB 1,303** (151 complete BANC hop support, page
349 edges / 208 nodes) and **FB 19,296** (3,952; 1,623 / 657); BANC supports
**2,434 / 3,990** hop pairs and 4,103 paths in full. Direct-edge context:
clock→FB exists in all three volumes (22 / 42 / 11 pairs), clock→**EB is 0**
in every volume — EB paths are relay-only. Folding these into the summary
lane gives `203` 1,211 all-ACh paths / 14 pages (**FB 106 paths; EB none** —
its 7 all-excitatory full paths die at clock-boundary truncation plus the
excitatory-clock filter), `206` 43 nodes / 110 edges / 1,488 paths with the
new `OUT::FB`, `207` output 7 × 146 (290 cells, 686 paths, ratio 0.018107) and
`208` 37 rows.

**Files.** `data/clock-paths-32types/ebfb-output/1pct/` (README,
`tables/ebfb_output_per_volume.csv`); `data/clock-paths-32types/modules/
fm_shared_all/tables/1pct/output/{EB,FB}/` and
`figures/1pct/output/clock-to-{EB,FB}_1pct_shared.html`; production under
`data/processed/clock_network_32types_paths/clock_net_module{,type}_paths_
ebfb_output_1pct_v1/` (git-ignored bulk). Script `226`; record
`records/2026-11-04_type_mapper-ebfb-output-paths/`. DROCAT `e8309710` clean
(that commit fixes `--no-full-scope`, which the CLI had been ignoring).

### 2.65 Conserved direct external clock inputs and outputs (`108`)

**Rule.** BodyId pairs from DROCAT's cache, ROI slices summed, each pair at >=3
synapses. Clock bodyIds keep the custom LabelMapper's 21 settled types; every
non-clock body takes its native type through the **AUTO type mapper**
(`canonical_merge_key`, male-CNS v1.0), a clock-label collision staying
dataset-scoped. `connection_ratio_adj` = typed edge / the post type's full >=3
incoming mass from ALL pres (untyped included); an edge is kept at **>1 %** in
a volume, and conserved when it passes in all three. Outer edges only.

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network/tables/20_direct_io_edges_<ds>.csv` | `analysis/108_clock_direct_io.py` → `cache/<ds>/connections.parquet`, `neuron_indexes/<ds>/neuron_index.parquet`, the clock label map and DROCAT's auto mapper | **Every direct outer edge at >=3 with its adjusted ratio.** Per-volume external edges: FAFB 3,495 (947 >1 %), MCNS 4,378 (923), BANC 2,135 (725). Untyped incoming mass in the denominators: 0 / 1,092,113 / 3,605,138 synapses. |
| `20_direct_io_conserved.csv` | same | **The conserved outer edges.** **265** directed edges: **104** inputs and **161** outputs, over **150** partner types (68 input, 110 output), with per-volume weights, adjusted ratios and bodyId-pair counts. All 21 clock types have an input; 19 have an output (DN1pA and l-LNv none above 1 %; a missing output is a gate result, not absent synapses). |
| `20_direct_io_conserved_no_ratio_gate.csv` | same | **The same conservation without the 1 % gate.** **771** directed edges (**379** inputs / **392** outputs) over **320** partner types; all 21 clock types have both directions. This is the selection universe for the top-10 networks. |
| `20_direct_io_shared_fafb_mcns.csv` | same | **FAFB+MCNS shared outer edges with BANC support.** **2,019** edges (**1,072** inputs / **947** outputs): F/M weights and ratios, BANC weight when present, `supported` flag. **771** BANC-supported, **1,248** absent. |
| `20_clock_type_io.csv`, `20_partner_io.csv`, `20_direct_io_summary.csv` | same | Per-clock-type input/output partner lists and totals; per-partner clock types; counts, denominator masses and auto-mapper statuses. |
| `data/clock-network/figures/clock_io_input_network.html`, `clock_io_output_network.html` | same + vispath | Conserved outer edges drawn in the 21-type palette (clock nodes) and grey (partners), edge width = three-volume mean synapses, edges coloured by the presynaptic type's NT consensus (article palette + opacity bands, in-canvas NT legend), per-volume weights/ratios/NT in hover. Input 122 nodes / 185 edges; output 131 / 180 (top-10 per clock type from the no-gate 771-edge set; all 21 clock nodes shown). |
| `clock_io_input_shared_FAFB_MCNS_BANC_top10_network.html`, `clock_io_output_shared_FAFB_MCNS_BANC_top10_network.html` | same + vispath | FAFB+MCNS shared top-10 networks (no ratio gate): 146 nodes / 208 edges (128 solid, 80 dashed) and 152 / 202 (122 solid, 80 dashed). Solid = BANC carries the same type edge at >=3; dashed = absent. Edge-level support. Edges are NT-coloured (>=2 agreeing volumes, article palette) with the in-canvas NT + opacity legend. |
| `clock_io_input_heatmap.html`, `clock_io_output_heatmap.html` | same + vispath heatmap | **Combined** heatmaps of the **265-edge >1 % set**: partner rows (68 input / 110 output) x the 21 clock types in plate order; fill = three-volume mean synapses on a shared 0-300 ramp (values above clipped; exact values hover/tables). |

**Validation and caveat.** The per-volume clock-clock subset equals
`01_baseline_network_<ds>_type_edges.csv` cell for cell (208 / 207 / 144 rows,
weights exact) and the conserved subset equals `11_conservation_classes.csv`'s
**117** edges. The conserved top-10 networks use the **no-gate 771-edge** set; the
FAFB+MCNS shared networks use the **2,019-edge F/M shared** set with BANC
support marked; the heatmaps and per-type/per-partner tables use the
**>1 % 265-edge** set. The
1 % gate is applied per volume before conservation; the denominator is the
full-brain all-pres inbound mass (autapses count there but are excluded from
the edges), not the clock-only induced subnetwork. No photo source is in the conserved set: FAFB/MCNS have direct
HBeyelet→l-LNv and →s-LNv edges above 1 %, but BANC has no HBeyelet; the
conserved photo input is relayed. Record: `records/2026-10-24_type_mapper-clock-direct-io/`.

### 2.66 Two-line parenthetical labels in the path lanes (`109`)

The shared/conserved pages in `photo-to-clock`, `R1_R6_HBeyelet-to-clock` and
`R7_R8-to-clock` now render an auto-resolved relay as `MCNS` on the first line
and `(FAFB/BANC)` on the second. `analysis/109_wrap_parenthetical_node_labels.py`
rewrote only the embedded `label` values — **533 labels over 10 pages** — and
gate-checked ids, positions, edges, styles and each page's
`LAYOUT_STORAGE_KEY`, so saved layouts still load. The 15 native pages carry no
parenthetical labels. `m89.display_node_names` emits the same two-line form on
future reruns. Record: `records/2026-10-24_type_mapper-wrap-parenthetical-node-labels/`.

### 2.67 The 31-type regrouping's intra-clock direct network (`131`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network-31types/tables/01_baseline_network_<ds>_type_edges.csv`, `01_baseline_network_summary.csv`, `README.md`; `data/clock_validated_31types/LabelMapper_clock_31types_FAFB-MCNS-BANC.{json,csv}` | `analysis/131_clock_31types_network.py` → the regrouping's `data/clock_validated_31types/combined_31types_per-dataset.csv` + DROCAT `coana.FindNeuronConnection` | **Which of the 31 regrouped clock types connect directly in each volume, and how strongly?** The 31-type split is the 14 non-DN3 types + APDN3a–d + the 12 manual s-CPDN3 subtypes + l-CPDN3 (242/245/198 neurons). A 31-label LabelMapper is derived from the combined table and gated (membership re-pivot, every bodyId unique); the run is exactly `63`'s Connection > Network query at synapse ≥3 (`skip_bodyId=True`, `custom_source_name=clock_31types`). Outputs are **file-identical** to the 21-type intra-clock analysis: FAFB **319** / male-CNS **339** / BANC **205** type-edges, **31/31** labels each, min weight 3; edge columns `dataset, type_pre, type_post, weight, connection_ratio, nt_type, connection_ratio_adj`. The other lanes are mirrored at 31 types by `133`–`139` (§2.69); only the similarity lane remains 21-type. Record: `records/2026-10-27_type_mapper-intra-clock-baseline-network-31types-v1/` |

### 2.68 The 31-type per-volume pages (`132`)

| File | Script → inputs | Answers |
| --- | --- | --- |
| `data/clock-network-31types/figures/clock_network_{FAFB,MCNS,BANC}_{heatmap,transmitter_heatmap}.html`, `figures/README.md`; `data/clock-network-31types/tables/07_nt_per_type_edge_<ds>.csv` | `analysis/132_clock_31types_figures.py` → `131`'s `01_baseline_network_*` tables + `65`'s bodyId transmitter runs | **What does each volume's 31-type intra-clock network look like, by synapses and by transmitter?** Six pages mirroring `66`'s 21-type pair: one 31 × 31 network matrix per volume (two-point white → the volume's theme over the shared 0–800 domain; 319/339/205 non-zero cells) and one transmitter page (dominant known presynaptic NT after dropping unknown/unclear — known tie = `mixed`, no known call = `unknown` — with white → NT ramps and the baked Adj. Ratio / sqrt / 0.30 preset). Dotted outlines follow the `65` 100 % rule: FAFB **51**, male-CNS **0**, BANC **18** inconsistent type pairs, verified cell-for-cell against the `07` tables. NT categories per page: FAFB 5, male-CNS 3, BANC 6. The `07` tables re-label the `65` bodyId pass to the 31 types. Record: `records/2026-10-27_type_mapper-clock-network-31types-figures-v1/` |

### 2.69 The 31-type figure mirror (`133`–`139`)

All **54** files of `data/clock-network/figures/` (including `coverage/` and
its manifest) have a same-named counterpart in
`data/clock-network-31types/figures/`; every table behind them is in
`data/clock-network-31types/tables/`.

| File | Script → inputs | Answers |
| --- | --- | --- |
| `tables/11_conservation_classes.csv` | `analysis/133_clock_31types_conservation.py` → the three `01` tables | **Which 31-type pairs does each volume carry at ≥3, and how many volumes carry each?** The 21-type class table is the union of `64`'s all-three run, so the same builder is gated by rebuilding the tracked 21-type `11` exactly (edge set, class, presence, every weight) before writing the 31-type version: **444** union edges — unique **162**, shared **145**, conserved **137**. Record: `records/2026-10-27_type_mapper-clock-network-31types-conservation-v1/` |
| `tables/14_*`, `15_*`, `figures/clock_bodyid_{coverage_by_type,pair_strength}.{png,svg}` | `analysis/134_clock_31types_bodyid_coverage.py` → the existing `coverage_*_v3_f{1,3}` bodyId runs, re-labelled | **Coverage and pair strength at 31 labels.** The runs are bodyId-level, so their rows are label-agnostic; the 21-type rebuild from the same files reproduces the tracked `14`/`15` exactly (gated) before the 31 tables are written. The 31 bodyId cells reduce to `01`'s **319/339/205** edges. Record: `records/2026-10-27_type_mapper-clock-network-31types-bodyid-coverage-v1/` |
| `figures/coverage/` (16 pages + manifest) | `analysis/135_clock_31types_coverage_heatmaps.py` → `76`'s main on the 31 tables | The presynaptic / postsynaptic / connection coverage and mean pair-strength family, per volume and average; classing matches `11` on all **444** cells; **0** autapse-only cells at 31. Record: `records/2026-10-27_type_mapper-clock-network-31types-coverage-heatmaps-v1/` |
| `tables/12_*`, `13_*`; twelve `clock_hemisphere_*` pages | `analysis/136_clock_31types_hemisphere.py` → `69`'s three Network runs + renderer | **Ipsi vs contra conserved at 31 labels.** 47 ipsi / 22 contra conserved in all three; per volume FAFB 178/53, MCNS 191/65, BANC 55/26. The combined page keeps its 21-type filename but embeds **62 nodes**; the 62/31-node layouts are generated deterministically, and BANC's three one-sided labels are disclosed. Record: `records/2026-10-27_type_mapper-clock-network-31types-hemisphere-v1/` |
| `tables/16_*`; six `clock_one_interlayer_*` pages | `analysis/137_clock_31types_relay.py` → one `ComparisonAnalyzer` run + `79`'s renderer | **One non-clock relay, no direct synapse at any weight.** FAFB 168 pairs/384 paths, MCNS 225/713, BANC 357/814; **159** pairs in ≥2 volumes, **38** in all three. The pair page has 31 nodes / 38 edges; the conserved-paths page 24/23; the resolved page 68/134. Hop shares into a non-clock relay fall back to the target hop and are flagged. Record: `records/2026-10-27_type_mapper-clock-network-31types-relay-v1/` |
| `tables/20_*`; six `clock_io_*` pages | `analysis/138_clock_31types_direct_io.py` → `108`'s cache scan + renderer | **Direct external I/O of the 31 labels.** 285 >1 % conserved edges (137 inputs / 148 outputs) over 149 partners; 793 without the ratio gate; the clock-clock conservation check passes at **137**. Heatmaps 79×31 and 99×31. Record: `records/2026-10-27_type_mapper-clock-network-31types-direct-io-v1/` |
| `clock_conservation_heatmap_heatmap.html`, `clock_conservation_colormixer_heatmap.html`, `clock_transmitter_heatmap.html` | `analysis/139_clock_31types_conserved_matrices.py` → `66`'s page functions | The three conserved matrices: classes 162/145/137; transmitter ACh **50** / Glut **86** / no agreement **1**, **56** outlined. Record: `records/2026-10-27_type_mapper-clock-network-31types-conserved-matrices-v1/` |

### 2.70 The canonical 32-type lane (`140`–`148`)

`data/clock-network-32types/` mirrors `data/clock-network-31types/` file for
file: **39 tables** and **55 figure files** (the 54 pages + README), plus the
nine scripts and their records. The lane runs on the **2026-10-29 canonical
assignment** (`data/clock_validated_32types`: 14 non-DN3 + 4 APDN3 + 13
s-CPDN3 + l-CPDN3; **FAFB 242 / MCNS 245 / BANC 197**; `s-CPDN3c2` replaces
`cd2`; 21/14/34 neurons reassigned in FAFB/MCNS/BANC). The map and palette are
read, never rebuilt.

| File | Script → inputs | Answers |
| --- | --- | --- |
| `tables/01_*`, `01_summary`, `README.md` | `analysis/140_clock_32types_network.py` → the canonical 32 map + three Network runs | **Direct intra-clock network at 32 labels.** FAFB **337** / MCNS **356** / BANC **225** edges, 32/32 labels, min weight 3; all 1,024 cells classed. Record: `records/2026-10-29_type_mapper-intra-clock-baseline-network-32types-v2/` |
| six `clock_network_*` pages, `07_nt_*` | `analysis/141_clock_32types_figures.py` → `140` + the `65` bodyId pass | Per-volume 32 × 32 synapse and dominant-transmitter pages; dotted **55 / 0 / 17**; NT categories 5 / 3 / 6. Record: `...-32types-figures-v2/` |
| `tables/11_*` | `analysis/142_clock_32types_conservation.py` → the 32 `01` tables | **467** union edges: unique **171**, shared **141**, conserved **155**; the 21-type derivation is re-gated exactly first. Record: `...-32types-conservation-v2/` |
| `14_*`, `15_*`, two bar figures | `analysis/143_clock_32types_bodyid_coverage.py` → the existing coverage runs re-labelled and filtered to the 197 BANC roster | Floor coverage FAFB **239/242**, MCNS **240/245**, BANC **172/197**; the 21-type rebuild is exact; bodyId cells equal `01` (337/356/225). Record: `...-32types-bodyid-coverage-v2/` |
| `figures/coverage/` 16 pages + manifest | `analysis/144_clock_32types_coverage_heatmaps.py` → `76`'s main | Classing matches `11` on all **467** cells; 0 autapse-only cells. Record: `...-32types-coverage-heatmaps-v2/` |
| `12_*`, `13_*`, 12 hemisphere pages | `analysis/145_clock_32types_hemisphere.py` → three hemisphere Network runs | **52 ipsi / 23 contra** conserved in 3; per volume FAFB 185/56, MCNS 204/73, BANC 58/26; 64-node combined page; the only one-sided BANC label is `s-CPDN3d3`; curated sides filtered to 197. Record: `...-32types-hemisphere-v2/` |
| `16_*`, six relay pages | `analysis/146_clock_32types_relay.py` → one Paths run + `79` | FAFB 174 pairs/394 paths, MCNS 231/729, BANC 380/959; 165 in ≥2 volumes, **35** in all three; pair page 32 nodes/35 edges; resolved 62/114; conserved paths 29/31. Record: `...-32types-relay-v2/` |
| `20_*`, six I/O pages | `analysis/147_clock_32types_direct_io.py` → `108`'s cache scan | **299** >1 % edges (144 in / 155 out) over 150 partners; 823 without the gate; clock-clock set = 155. Heatmaps 80×32 and 99×32. Record: `...-32types-direct-io-v2/` |
| three conserved matrices | `analysis/148_clock_32types_conserved_matrices.py` → `66`'s pages | Classes 171/141/155; transmitter ACh **54** / Glut **100** / no agreement **1**, **59** outlined; shared 0–800 domain, MCNS max 952 (saturates). Record: `...-32types-conserved-matrices-v2/` |
| `intra_clock_rank/` (11 tables, 12 PNG + 12 SVG rank/coverage figures) | `analysis/229_intra_clock_synapse_rank.py` → the three `01_baseline_network_*` tables + `12_hemisphere_ipsi/contra_*` for the bilateral variants + the 32-type membership counts | **Synapse output:** DN1pA **#1 in all three** (FAFB 2,033 / MCNS 3,137 / BANC 891), then s-CPDN3d1 and 5th-LNv. **Synapse input:** DN1pD **#1 in all three** (1,618 / 2,266 / 602), then s-CPDN3d1 and DN1pC. **Output coverage:** 5th-LNv **#1** (28/19/19, mean 22.0), then LNd_CRY+_ITP+ (28/20/13, mean 20.3, union 29) and DN1pB (18/18/15). **Input coverage:** DN1pD **#1** (18/19/14, mean 17.0), then s-CPDN3c2 (15/15/11) and s-CPDN3d1 (13/17/10). **Bilateral output coverage** (both partner sides): 5th-LNv **#1** (20/12/10, mean 14.0), then LNd_CRY+_ITP+ (18/15/7) and DN1pA (11/11/7). **Bilateral input:** DN1pD **#1** (15/13/8, mean 12.0), then s-CPDN3c2 (9/11/5) and s-CPDN3d2 (9/9/5). **FAFB∩MCNS shared coverage** (percent of 31 + cumulative): output #1 5th-LNv and LNd_CRY+_ITP+ (19; 61.3%), then DN1pB (15); input #1 DN1pD (16; 51.6%), then s-CPDN3d1/s-CPDN3b1 (12); top five rows hold 32.4% (output) / 25.7% (input) of all shared links. **Synapse-weighted shared coverage** (mean FAFB+MCNS mass): output #1 DN1pA (2,556; 16.4%), then s-CPDN3d1 (1,970; 12.6%) and 5th-LNv (1,330; 8.5%); input #1 DN1pD (1,906; 12.2%), then s-CPDN3d1 (1,164; 7.5%) and LNd_CRY+_ITP+ (945; 6.1%); top five rows hold 52.4% (output) / 37.3% (input) of shared mass. All **192** heatmap-support and **128** heatmap-mass checks pass. Intra-clock totals 14,188 / 19,766 / 4,162 (same-type 721 / 764 / 237). Record: `records/2026-11-05_type_mapper-clock-network-32types-intra-rank-v1/` |

### 2.70b Driver lines for the 32 clock types (`184`–`189`)

`data/clock_validated_32types/driver_lines/` is a standalone NeuronBridge
screen: EM→LM for all **242 FAFB + 245 male-CNS** clock cells, then LM→EM
specificity on the best target sample of each shortlisted line, then a visual
read of every finalist against the type's own FAFB skeletons. CDS only (PPPM
is empty for FAFB v783); 30k primary / 25k sensitivity; male-CNS v0.9 (v1.0 is
not hosted). BANC v626 resolves only 107/197 of the clock bodyIds and is not in
the precision figures. **31 unique lines across 32 types**: 7 `specific`,
5 `specific_subset`, 1 `pair_specific`, 3 `acceptable`, 2 `clock_pure_broad`,
5 `family`, 9 `none`. Cleanest: `s-LNv SS49963`, `l-LNv SS00702`,
`DN1pA R79A11`, `DN2 R49B08`, `DN1a R23E05`, `APDN3a SS46059`, `DN1pD R46B11`.
The 13 s-CPDN3 subtypes are mostly not genetically separable: only `a1`,
`ab1`, `b1`, `c2`, `e1`, `e2` have usable lines. `187` then downloads the
**original FlyLight fluorescence** (JRC2018 aligned stack + raw signal and
multichannel MIPs) for 34 of the 39 type/line rows and overlays the FAFB target
skeletons: the aligned original confirms the target positions, while the raw
signal MIP is often **noisier** than the processed CDM (`R11B03`), inverting the
"NeuronBridge adds noise" hypothesis. Weak originals: `LPN SS35227`,
`s-CPDN3c1 VT040971`. `188` adds the **multi-line/multi-group candidate list**
(1,735 observed lines, 281 spanning ≥3 groups) validated against all 75 lines
of Yoshii/Sekiguchi 2019 Table 1 (36 matched: 10 confirmed, 23 partial, 1 not
confirmed, 2 paper-only, 39 not in CDS). `189` renders the two PDFs. Record:
`records/2026-11-02_type_mapper-clock-driver-lines/`.

| File | Script → inputs | Answers |
| --- | --- | --- |
| `clock_32types_driver_lines.csv` | `analysis/185_clock_driver_lines_review.py` ← `184`'s shortlist metrics + the review `PICKS` | One row per type: recommended line, class, coverage, target F/M, off-clock at 30k/25k, non-clock, precision, score gap, sample, visual verdict, alternative |
| `clock_32types_driver_line_candidates.csv` | `analysis/184_clock_driver_lines.py --phase specificity` ← EM→LM runs + LM→EM cache | 327 evaluation rows (109 shortlisted type/line/sample × 30k/25k/20k), flagged recommended/alternative |
| `clock_32types_driver_line_cells.csv` | `analysis/185...` ← the LM→EM parquet cache | Exact FAFB/male-CNS bodyIds each recommended line labels at 30k in its best sample, with scores |
| `figures/*.png` (37) | `analysis/185... --phase review` ← LM CDM + matched SWCs | Type reference \| full expression with green target / orange other-clock / blue non-clock skeletons \| zoom |
| `s_cpdn3_broad_lines.csv` | `analysis/186_clock_driver_lines_s_cpdn3_broad.py` ← the group LM→EM cache | 7 broad lines: **R11B03 224/316 (71 %, 13/13)**, VT039429 150 (47 %), R18H03 140 (44 %), R31B01 116 (37 %, cleanest) |
| `s_cpdn3_paper_dn3_lines.csv` | `analysis/186...` ← Sekiguchi et al. 2019 Table 1 + the same cache | 15 paper DN3 lines vs the 32-type group; paper's `R77H08` is only 4/316 (a1) here, not a group line; `R10G01`/`R60C08` label 0 or are absent |
| `flylight_validation.csv` | `analysis/187_clock_driver_lines_flylight.py` ← FlyLight S3 + `184`'s LM→EM cache + `185`'s SWCs | 39 type/line rows: matched sample, target/other-clock/non-clock, the three original filenames, and aligned-stack saturation vs background; 34 rows with an original |
| `figures/flylight_*.png` (39) | `analysis/187... --phase render` ← original FlyLight PNGs + target SWCs | CDM with skeletons \| aligned original with white target skeletons \| raw signal MIP \| multichannel MIP |
| `yoshii2019_table1.csv` | `analysis/188_clock_driver_line_candidates.py --phase paper` ← Yoshii/Sekiguchi 2019 Table 1 PDF | All 75 reported lines × 9 classical groups, raw counts, parsed numbers, group sets, split/previously-reported flags |
| `candidate_lines.csv` | `analysis/188... --phase matrix` ← `184`'s EM→LM tables + the callers' rosters | 1,735 lines with ≥1 clock match: union counts per group, total, n_groups, page sample, paper groups and validation status |
| `line_group_coverage.csv` | `analysis/188...` ← the same EM→LM tables + LM→EM cache | Line × group union counts (any sample), page counts (the line's page sample), denominators and page source |
| `line_cells.csv` | `analysis/188...` ← the EM→LM tables + rosters | The exact FAFB/male-CNS bodyIds behind the union counts |
| `candidate_pages.csv` | `analysis/188... --phase pages` ← `185`/`186` picks + broad lines | The 26 selected candidate lines, sample, original/CDM paths and reason |
| `clock_validated_32types_skeleton_flylight.pdf` (34 pages) | `analysis/189_clock_driver_line_pdfs.py --pdf validated` ← `185` + `187` outputs | Cover, 32-type summary, one A4 page per type: default FlyLight tab MIP (unaligned) + cyan skeleton reference, line/coverage/Yoshii metadata; CDM + white skeletons where no MIP exists |
| `clock_driver_line_candidates.pdf` (32 pages) | `analysis/189... --pdf candidates` ← `188` outputs | Multi-line-per-group table, multi-group table, all-75-line Yoshii cross-check, 26 line pages with union skeletons + default MIP/CDM + page counts |
| `data/NB_clock-lines/clock_type_split_lines_all.csv` + `clock_type_split_lines_top30.csv` (+ `README.md`, `provenance.json`) | `analysis/199_nb_splitgal4_table.py --workers 4` ← 32 per-type NB searches (FAFB, `cds`, no images) + the per-body `library` field | **18,379 split-GAL4 type–line rows; 960 top-30 rows** (30/type); columns include `rank_split`, `rank_all`, `top30`, blank `keep`, metrics and `matched_bodyIds`; split filter = library contains `Split-GAL4`; source run folders deleted after writing |
| `data/NB_clock-lines/<type>.pdf` × **32** (+ `pdf_manifest.csv`, `pdf_provenance.json`, `PROGRESS.md`, `progress.csv`) | `analysis/200_nb_splitgal4_pdfs.py --workers 1` ← `clock_type_split_lines_top30.csv` + `_download_flylight_images_with_category` (`category=['SplitGAL4']`, `image_types=['mip']`, `max_files=12`) + `_generate_image_summaries` (3×2, landscape, black) + Ghostscript `/ebook`; verified by `analysis/214_nb_driverline_pdf_verify.py`, tracked by `analysis/202_track_pdf_progress.py` | **7,982 images, 1,605 pages (45–55/type), 142 MB**; every PDF contains all 30 of its lines (179–298 images/type — FlyLight hosts fewer than 12 MIPs for some lines); working images deleted per type, so the PDF is the only image copy; counts measured from the PDFs themselves |
| `data/NB_clock-lines-gal4/clock_type_gal4_lines_all.csv` + `clock_type_gal4_lines_top30.csv` (+ `library_counts.csv`, `README.md`, `provenance.json`) | `analysis/215_nb_gal4_lines_subset.py --workers 4` ← 7 per-type NB searches (FAFB, `cds`, no images) + the per-body `library` field | **4,595 GAL4 type–line rows; 210 top-30 rows** (30/type) for `s-CPDN3c1/c2/cd1/d1/d2/d3` + `DN1pE`; filter = exclude lines whose libraries are all Split-GAL4, because NB names the classic drivers `FlyLight Gen1 MCFO v1.1` / `FlyLight Annotator Gen1 MCFO v1.1` (a `library contains "GAL4"` filter returns only split lines); `driver` from the line prefix (`R`/`VT` → GAL4); zero overlap with the split-GAL4 top-30 sets |
| `data/NB_clock-lines-gal4/<type>.pdf` × **7** (+ `pdf_manifest.csv`, `pdf_provenance.json`) | `analysis/216_nb_gal4_pdfs.py --workers 1` ← `clock_type_gal4_lines_top30.csv` + `_download_flylight_images_with_category` (`category=['GAL4/LEXA']`, `image_types=['mip']`, `max_files=12`) + `_generate_image_summaries` + Ghostscript `/ebook`; verified by `analysis/214_nb_driverline_pdf_verify.py --folder NB_clock-lines-gal4` | **1,574 images, 323 pages (44–50/type), 59.6 MB**; every PDF contains all 30 of its lines and **no line was dropped** — each line is reduced to one projection-kind tier (`mip` = `*_multichannel_mip.png`/`*_signals_mip.png`, else `vt_total` = `*_total.jpg`/`*_ch2_total.jpg`, else CDM, else aligned stack) because `image_types=['mip']` does not filter the VT CDN lane; per-type tallies (17–20 `mip`, 10–13 `vt_total`) in `pdf_manifest.csv → image_kinds`; working images deleted per type |
| `data/NB_clock-lines/selected/<type>.pdf` × **27** + `all_selected_lines.pdf` (+ `selected_lines.csv`, `image_kinds.csv`, `pdf_manifest.csv`, `pdf_provenance.json`, `README.md`) | `analysis/217_nb_splitgal4_selected_pdfs.py --workers 1` ← `user_data/clock_lines_selected.xlsx` (the user's hand-picked lines) + the same `SplitGAL4` / `mip` download lane and projection-kind ladder as `216`; verified by `analysis/214_nb_driverline_pdf_verify.py --folder NB_clock-lines/selected --top selected_lines.csv` | **96 (type, line) pairs over 27 types (91 unique lines) → 785 images, 159 pages (1–17/type), 13.9 MB**; every selected line resolved on the `mip` tier and none was dropped; `all_selected_lines.pdf` concatenates the 27 sheets in workbook row order (27 parts). Workbook revised 2026-11-14: `APDN3d` → `/` (its sheets moved to `data/processed/clock_driver_lines/nb_selected_superseded_20261114/`) and `l-CPDN3` added with 3 lines. Shorthand normalized (`a1`→`s-CPDN3a1`, the combined `5th-LNv and LNd_CRY+_ITP+` row → both types, `/` → no selection, `IS75400?` → `IS75400` reported). **Additive: the 32 top-30 PDFs in `data/NB_clock-lines/` are untouched** |
| `data/NB_clock-lines/selected/labeled/<type>.pdf` × **27** + `all_selected_lines.pdf` (+ `label_manifest.csv`, `pdf_manifest.csv`, `provenance.json`) | `analysis/218_nb_selected_page_labels.py` ← the 27 sheets above; PyMuPDF reads each page's existing label span and right-aligns the clock type 12 pt left of it in the same 14 pt Helvetica-Bold white | **159 pages stamped, 785 images, 13.9 MB** — headers now read e.g. `DN1pA  SS32041 (1/2)`; page and embedded-image counts verified identical to the sources, every page carries its type plus one selected line; sources read-only, nothing outside `labeled/` written |
| `data/NB_clock-lines/selected/line_type_multiplicity.csv` + `multiplicity_summary.md` | `analysis/219_selected_line_multiplicity.py` ← `selected_lines.csv` + `clock_type_split_lines_all.csv` | One row per unique selected line (91): types matched, `exclusive`, `clean` (matched types == selected types), rank in its own type, best rank elsewhere, top-5 types. **5 lines duplicated inside the workbook** (all from the combined `5th-LNv and LNd_CRY+_ITP+` cell); **84/91 match >1 clock type** in the full search; **7 exclusive lines**: `IS32696` (APDN3a), `IS37510`/`SS00645`/`SS00675`/`SS87651` (l-LNv), `SS00681` (s-LNv), `IS74085` (DN1a); broadest `SS36774` matches all 32 |
| `data/NB_clock-lines/selected/matrix/` (`line_type_matrix.csv`, `line_type_matrix_long.csv`, `.png`, `.svg`, `.html`, `matrix_summary.md`) | `analysis/220_selected_line_type_matrix.py` ← `selected_lines.csv` only (the user's workbook); columns in the canonical order of `clock_32types_dictionary.csv` | **Presence matrix of the manual selection: 91 lines × 32 types, 96 filled cells (3.3 %)** — a tick exists exactly where the user wrote that line under that type. No NB rank/coverage/cell data, and no ranking implied: rows follow workbook appearance order (`appearance_in_cell`), 86 lines appear under one type, **5 under two** (the combined `5th-LNv and LNd_CRY+_ITP+` cell), **5 types have none** (`DN1pE`, `APDN3d`, `s-CPDN3c1/d1/d2`). SVG keeps text editable for PowerPoint; HTML cites each tick's workbook row. The earlier NB-derived coverage/rank/cells variant was retired to `data/processed/clock_driver_lines/nb_selected_superseded_20261114/matrix_nb_derived/` |
| `data/NB_clock-lines/user_selection_table/` (`user_selection_table.png/.svg`, `user_selection_table_vertical.png/.svg`, `user_selection_table.csv`, `README.md`) | `analysis/253_nb_selected_lines_table.py` ← the workbook's rich-text runs + `docs/type_order.md` canonical order, drawn through the shared `_publication_table.py` | Article table, `Neuron type` / `Split-GAL4 line`, 32 rows in canonical order, two A4-portrait layouts (left/right balanced at `APDN3a`, row 16/32; plus a single-column vertical variant). **The 49 lines the user bolded as type-specific lead their cells and are drawn in bold Arial runs** (18 types affected, 47 unique tokens); `openpyxl(data_only=True)` drops formatting, so `xl/sharedStrings.xml` is parsed per character (Excel merges same-format characters, so run boundaries are not token boundaries). CSV columns now `class, type, lines, n, specific, n_bold`. 5 pt Arial, real-text PPT-safe SVG; `253` verifies the SVG's bold runs equal the CSV `specific` set. **The SVG is regrouped into two layers** — `<g id="table-rules">` (6 / 3 booktabs rules) and `<g id="table-text">` (149 / 147 text objects) — ids preserved, regrouping idempotent, and `253` fails the run if it did not happen. **`user_selection_table_vertical.pptx`** (`305`) is the same table as an editable A4-portrait slide, Arial 8 pt, 33x2, booktabs rules and a real bold run per type-specific line |
| `data/NB_clock-lines/user_selection.xlsx` | user, Desktop `clock-lines.xlsx`; **the single authoritative selection workbook**, read by `217`, `220` and `253` (cited by `article-level/figure_index.md`) | Sheet1, `clock type` + `;`-separated `lines`, 31 rows; current state **96 (type, line) pairs over 27 types / 91 unique lines**, with **49 bold-marked (type-specific) line mentions across 18 types**; last synced 2026-11-17. The duplicate `user_data/clock_lines_selected.xlsx` was retired 2026-11-14 to `data/processed/clock_driver_lines/nb_selected_superseded_20261114/` |
| deleted 2026-11-02: `data/processed/clock_driver_lines/nb_findlines_by_type/` and `data/NB_clock-lines/*.pdf` | `analysis/190_nb_findlines_by_type.py` | superseded by `199`; about 6.7 GB of image/PDF data removed at the user's request; `records/2026-11-02_nb-findlines-by-type/` kept for provenance |

| `manifest.json`, `README.md` | — | Counts, class definitions, threshold warning, paper cross-check, FlyLight validation, candidate/PDF summary, reproduce commands |

### 2.71 The FAFB+MCNS shared figure set (`149`, `FMshared_BANCsupported`)

`data/clock-network-32types/FMshared_BANCsupported/` (renamed 2026-11-11 from `FMshared/`) is a standalone 28-page figure set
re-based on the **FAFB∧MCNS shared** connections, with BANC support. Heatmaps:
**Greens = BANC supported**, **Oranges = FAFB+MCNS only**, shade = FAFB+MCNS
mean synapses. Networks: edge colour = support, opacity = strength band; the
relay pair page keeps dashed = indirect. The transmitter page fills with the
FAFB+MCNS consensus and outlines BANC-supported edges except the grey
no-agreement cells. The 2026-10-29
canonical assignment is used throughout (BANC 197).

| File | Basis | Counts |
| --- | --- | --- |
| `clock_FMshared_heatmap_heatmap.html` | FAFB∧MCNS type edges; BANC support class | **264** filled (155 BANC / 109 FM-only), 760 white; two parallel bars |
| `clock_FMshared_colormixer_heatmap.html` | membership sets F+M (rose) / F+M+B (taupe) | two classes |
| `clock_transmitter_heatmap.html` | FAFB+MCNS consensus NT; outline = BANC, except no-agreement | Glut **177** / ACh **43** / no agreement **44**; **128** outlined |
| `clock_hemisphere_{ipsi,contra}_FMshared_all_heatmap.html` | mirror-paired in FAFB and MCNS; BANC class | **140** ipsi (52/88), **43** contra (23/20) |
| `clock_hemisphere_FMshared_all_42node_network.html` | both mirror directions | 64 nodes / **366** edges; saved 64-node layout |
| `clock_hemisphere_inter_FMshared_all_42node_network.html` | right-sourced | 64 / **183** |
| `clock_hemisphere_{ipsi,contra}_FMshared_all_network.html` | collapsed mirror halves | 32 / **140** and 32 / **43** |
| `clock_one_interlayer_FMshared_network.html` | shared-path pairs; NT hue, solid/dashed support | 32 nodes / **65** edges (31 solid / 34 dashed) |
| `clock_one_interlayer_resolved_relay_network.html` | strongest exact shared path per pair | **60** nodes / **91** edges; 30 classes; solid/dashed BANC direct |
| `clock_one_interlayer_resolved_relay_adj1pct_network.html` | **new 1 % route-pruned variant** of that page (255) | **32** nodes (21 clock + 11 relay) / **30** hop edges of **19 of 65** complete one-relay routes; 22 solid / 8 dashed; alpha 1–3 % 14 / 3–5 % 6 / >5 % 10 |
| `clock_one_interlayer_all_FMshared_paths_network.html` | every exact shared path | **81** / **154**; 51 classes; solid/dashed BANC direct |
| `adj1pct/clock_one_interlayer_FMshared_adj1pct_network.html` | **new 1 % path-adj variant** (151) | **28** nodes / **24** edges; 14 shared paths / 14 pairs / 9 classes; 17 solid / 7 dashed; alpha 1–5 % 0.3 / 5–10 % 0.6 / >10 % 1.0 |
| `adj1pct/hemisphere/clock_hemisphere_ipsi_FMshared_adj1pct_network.html` | **new 1 % pair-adj ipsi variant** (152) | 32 nodes drawn / **66** edges (28 types with an edge); 44 BANC / 22 FM-only; alpha 1–5 % 60 / 5–10 % 5 / >10 % 1; saved 32-node layout |
| `adj1pct/hemisphere/clock_hemisphere_contra_FMshared_adj1pct_network.html` | **new 1 % pair-adj contra variant** (152) | 32 nodes drawn / **24** edges (18 types with an edge); 16 BANC / 8 FM-only; alpha 1–5 % 23 / 5–10 % 1; saved 32-node layout |
| `clock_io_{input,output}_heatmap.html` | FAFB+MCNS shared I/O, BANC class | top **100 of 429** (input) / **100 of 477** (output) × 32 |
| `clock_io_{input,output}_shared_FAFB_MCNS_BANC_top10_network.html` | the current shared networks, copied | solid/dashed BANC support |
| `coverage/clock_{presynaptic,postsynaptic,connection}_coverage_{FAFB,MCNS,average}_heatmap.html` | FM-shared coverage (150) | 264 cells/page; 0–100 %; average classed by BANC support |
| `coverage/clock_bodyid_pair_strength_{FAFB,MCNS,average}_heatmap.html` | mean bodyId-pair strength (150) | 264 cells/page; 0–75 synapses; average classed by BANC support |

Derived tables: `11_fm_shared_classes.csv`, `12_fm_hemisphere_{ipsi,contra}.csv`,
`16_fm_relay_pairs.csv`, `20_fm_direct_io_shared.csv` (2,267 shared edges,
823 BANC-supported), `coverage/coverage_manifest.json`; `manifest.json` records
the counts and paths. All nineteen heatmaps (seven matrices + twelve coverage
pages) open on the sqrt scale, Show Values on, 0 in the ignore list and
Square Cells locked (values are toggled from the load handler; enabling them
before the first render blanks the canvas). Caveats: I/O heatmaps are top-100
(full sets in the table); copied I/O networks keep solid/dashed; relay pair
ratio columns are not re-derived; resolved/all-paths edges are support-coloured,
not NT; the FM maximum weight is 803.5, so one cell saturates the 0–800 domain.
Records: `records/2026-10-30_type_mapper-clock-network-32types-fmshared-v2/` and `records/2026-10-30_type_mapper-clock-network-32types-fmshared-coverage-v2/`.

### 2.72 Two-hop upstream population of the 32 clock types (`183`)

`data/clock-upstream-2hop/` holds the 2-hop upstream **types and neurons**
of the canonical 32 clock labels at `connection_ratio_adj > 1 %`, plus the
transmitter comparison against each volume's global annotation. Basis: a
direct cache scan at >=3 synapses (bodyId autapses removed from edges and
kept in the adjusted denominator), gated to reproduce `01_baseline_network_*`
and `20_direct_io_edges_*` exactly. Clock bodyIds keep the 32-type map;
non-clock types go through the AUTO mapper to the male-CNS v1.0 namespace,
with clock-like native types dataset-scoped. **L1** = `U -> T`; **L2** =
`W -> U` attributed to `T` through each layer-1 `via` type. `n_neurons` =
realized bodyId participants; the `*_roster` populations count all members
of the qualifying types.

| File | Basis | Counts |
| --- | --- | --- |
| `tables/01_layer1_by_clock_type_<ds>.csv` | one row per (clock type, upstream type) | **655 / 665 / 495** edges; **276 / 275 / 204** types |
| `tables/02_layer2_by_clock_type_<ds>.csv` | one row per (clock type, via, upstream type) | **13,841 / 13,854 / 8,253** routes; **2,038 / 2,089 / 1,362** types |
| `tables/03_summary_by_clock_type_<ds>.csv` | per-clock counts, top routes, NT coverage | 32 rows each |
| `tables/04_nt_distribution_<ds>.csv` | NT counts/fractions for 13 populations | 104 rows each |
| `tables/05_nt_comparison_<ds>.csv` / `06_nt_tests_<ds>.csv` | fold enrichment / chi-square vs the disjoint rest | 60–80 / 10 rows |
| `tables/07_nt_by_clock_type_<ds>.csv` / `08_nt_metadata_<ds>.csv` | per-clock NT / annotation audit | 546–655 / 1 row |
| `tables/09_fmshared_layer1.csv` / `10_fmshared_layer2.csv` | FAFB+MCNS shared routes; BANC direct support | **445** / **6,081**; **276 / 2,915** BANC-supported |
| `tables/12_banc_verified_sensitivity.csv` | BANC predicted vs verified NT | external L1 **36.3 % DA predicted / 0 % in 86 verified**; L2 **26.9 % / 0 % of 737** |
| `figures/nt_composition_by_dataset.{png,svg}` | stacked NT composition, three volumes | L1/L2/union vs all annotated |
| `figures/nt_enrichment_upstream.{png,svg}` | percentage-point difference vs global | external L1/L2 |
| `figures/upstream_structure_by_clock_type.{png,svg}` | L1 type/neuron counts for all 32 | external vs clock |

**Basis caveat.** FAFB uses FlyWire `nt_type`, MCNS `consensusNt`, BANC
predicted `nt_type`; within-volume comparisons are valid, between-volume
composition is annotation-confounded. BANC's predicted dopamine calls are
contradicted by its verified subset; the primary tables keep the predicted
call and `12` records both views. Record:
`records/2026-11-02_type_mapper-clock-upstream-2hop/`.

### 2.73 Inhibitory-shell hypothesis test (`187`)

`data/clock-upstream-2hop/hypothesis_inhibition_wrap/` tests whether the
two upstream layers form an inhibition→inhibition / excitation→inhibition /
inhibition→excitation shell that stabilizes the clock. **ACh is the only
excitatory transmitter; GABA+Glut are inhibitory; DA/Ser/Oct/Tyr/histamine
are `O` (modulatory/other, purple); unknown is `U`.** The 2×2 E/I motif
matrix is built from `183`'s realized L2 routes; **gating coverage** is the
ACh L1→clock weight-weighted fraction of excitatory L1 types receiving
inhibitory L2 input; **feedback** is the same clock type's 1 %-gated edge
to W (3-cycle) or U (2-cycle).

- **Feedforward shell supported.** L1 input **46.9 / 42.8 / 20.9 % ACh**,
  **43.6 / 50.4 / 47.0 % inhibitory**; L2 ACh→ACh **35.4 / 29.0 /
  53.2 %** of E/I, the three inhibitory motifs **64.6 / 71.0 / 46.8 %**
  (median **70.5 / 80.5 / 70.8 %**); gating **47.6 / 50.3 / 42.6 %**;
  **31 / 31 / 30** clock types >50 %. The “most input” claim is partial;
  the strict three-test feedforward criterion passes in **MCNS only**.
- **Direct shell / Other.** I→E+I→I is **36.3 / 41.4 / 21.0 %** of E/I
  weight (>50 % in **12 / 20 / 13** clock types) and **32.0 / 36.6 /
  14.0 %** of all L2 weight; the purple O/U residual is **11.9 / 11.6 /
  33.3 %**. The all-three E/I majority is carried substantially by E→I;
  direct inhibition alone is not the majority.
- **FAFB+MCNS mean rows (all L2 weight), sorted by I→E+I→I+E→I.**
  Top all-three **s-CPDN3c2 87.4 %**, s-CPDN3d1 77.0 %, s-CPDN3c1 76.4 %,
  LPN 76.1 %, DN1pE 74.5 %; direct **s-CPDN3c2 77.1 %**, s-CPDN3c1
  63.0 %, s-CPDN3d1 61.3 %; bottom APDN3b 3.2 % (direct), 34.1 %
  (all-three). `13` + figure.
- **E→E input (ACh→ACh).** Mean split **visual 46.4 % / central 48.4 % /
  clock 2.4 % / sensory_other 2.8 %** (FAFB visual 50.1 / central 42.5;
  MCNS 42.6 / 54.3). Top types **Mi15, R8, MeTu3c, MeVP14, HRN_VP1l,
  Mi10, Tm3, SMP482, aMe4, DNp104**; `14`/`15` + figure.
- **Non-visual sensory E→E (`232`).** Using the modality cell_class (a
  superset of the published `sensory_other`, which undercounts because MCNS
  maps `cb_sensory`→central), non-visual sensory = **13,714.5 mean weight =
  4.10 %** of E→E: **humidity (HRN) 2.10 %**, **temperature (TRN) 1.43 %**,
  olfaction (ORN) 0.28 %, gustation (LB/PhG) 0.21 %, unknown sensory 0.09 %.
  Top types **HRN_VP1l 5,959, TRN_VP2 2,331, TRN_VP3a 1,780**. `16`/`17`;
  record `records/2026-11-07_type_mapper-ee-sensory-nonvisual/`.
  **Source-based recount (`18`, clock-paths `208`):** attributing whole paths
  to their sensory source gives **37.00 %** of all-excitatory input
  (1,402/3,789) and **20.67 %** of shared input (6,028/29,170) — the two-layer
  4.10 % misses sensory relayed via central ACh neurons (`233`).
- **Counterfactual Glut=E.** Stabilizing **22.1 / 26.9 / 29.6 %**; L1 E
  (ACh+Glut) **83.6 / 85.1 / 59.6 %**; **1 / 1 / 6** clock types >50 %.
- **Closed circle is a minority, but sign-consistent.** Only **5.4 / 4.8 /
  5.3 %** of L2 routes have 1 % clock→W feedback; the loops that exist
  preferentially involve the inhibitory motifs: I→I **6.9 / 6.9 / 5.9 %**,
  I→E **5.6 / 4.7 / 4.0 %**, E→E **5.0 / 3.7 / 1.5 %**.
- **BANC predicted NT is unreliable** and is not used for the verdict.
- The type-edge aggregate reproduces `01` and `20` (input and output)
  cell for cell. Files: `tables/01`–`17`, `PER_CLOCK_TYPE.md`, `EE_INPUT.md`,
  five PNG+SVG figures. Record:
  `records/2026-11-02_type_mapper-clock-upstream-2hop-inhibition-wrap/`.

### 2.74 Bilateral upstream neurons (`193`)

`data/clock-upstream-2hop/bilateral/` answers: for each canonical
32-type clock label, which **individual non-clock presynaptic neurons**
synapse (>=3 synapses) onto at least one L and one R clock neuron of the
**same type**? Clock-to-clock pairs are excluded. Direct bodyId cache
scan, autapses removed; sides from FAFB `hemisphere`, MCNS `somaSide`
and the curated BANC 197 side table (101L/96R/0U). **Strict** = one
bodyId with both sides; **population-only** = the upstream type reaches
both sides through different neurons. **Type-level 1 % gate:** the
upstream type → clock-type edge must clear `connection_ratio_adj > 1 %`
in `183`'s L1 table; a strict body whose upstream type fails is dropped
and counted (pairs still need ≥3 synapses).

- **Strict rows / unique non-clock bodies / clock types after the
  gate:** FAFB **465 / 263 / 31/32** (568 before, 103 dropped); MCNS
  **633 / 329 / 32/32** (868 / 235); BANC **188 / 132 / 29/32**
  (211 / 23).
- **Top clock types:** FAFB l-CPDN3 35, s-CPDN3c1 32, LNd_CRY+ 32;
  MCNS s-CPDN3c1 53, s-CPDN3c2 42, s-CPDN3d2 35; BANC LNd_CRY+ 23,
  s-CPDN3c2 17, DN1pD 16.
- **No strict neuron:** FAFB s-LNv; BANC s-LNv, s-CPDN3d3 (right-side
  only), s-CPDN3e2.
- **FAFB+MCNS shared:** 332 collective non-clock upstream types, 132
  strict in both. Upstream classes (strict rows) central/visual
  **365/100** FAFB, **517/116** MCNS, **142/44** BANC
  (+2 sensory_other).
- **Top individual non-clock upstream neurons** (bilateral clock
  targets, L+R): FAFB SLP270 L **51** (8 types), SLP270 R 47, AVLP594 R
  34; MCNS SLP270 R **64** (10), AN05B101 R 60, SLP270 L 59; BANC
  SMP518 L **29** (5), SMP517 R 19, SLP270 L 17. The same neurons reach
  51 / 47 / 35 (FAFB), 64 / 60 / 59 (MCNS), 37 / 21 / 21 (BANC) clock
  neurons once unilateral targets of 1 %-passing types are added. Full
  ranks: `tables/05_top_upstream_neurons_<ds>.csv`.
- **L/R merge (`tables/06`):** each non-clock type's L-side and R-side
  cells are pooled and compared on their **bilateral** clock-target
  weight vectors (unilateral clock types excluded); **37 / 51 / 19**
  types (FAFB/MCNS/BANC) merge at cosine ≥0.70 and target-set Jaccard
  ≥0.50, with **36 / 39 / 13** kept separate and **24 / 22 / 34**
  one-sided. Top merged groups (L + R cells; L + R targets → union):
  FAFB SLP270 (1+1; 51+47 → **61**), SMP517 (4+5; 42+35 → **45**),
  SMP082 (2+2; 31+31 → **39**); MCNS SLP270 (1+1; 59+64 → **76**),
  AN05B101 (1+1; 58+60 → **72**), SMP509 (3+2; 48+44 → **56**); BANC
  CB0710 (2+2; 16+17 → **20**). BANC's one-sided hubs (SMP518 L, SMP517 R,
  SLP270 L) have no partner to merge. The earlier all-gated variant put
  **aMe8** first (69+75); aMe8's cells are strict for only one clock type
  and its type union is now **2 FAFB / 2 MCNS**, rank 113/140.
- **FAFB+MCNS aligned (`tables/07`, BANC excluded):** outer join of the
  two volumes on the mapper's male-CNS `pre_key`, keeping shared and
  unique types — **69 shared / 28 FAFB-only / 43 MCNS-only** (140). Summed
  per-type bilateral targets **901 + 1,362 = 2,263** instances; unique
  clock coverage is **223/242 FAFB + 239/245 MCNS** (462/487), versus
  **221/242 + 238/245** from the shared types alone — the unique types
  add **2** FAFB and **1** MCNS clock neurons. Merged-in-both subset:
  21 types, 510 instances, **153/242 + 177/245**. Top aligned types:
  SLP270 61+76=137, SMP509 49+56=105, AN05B101 24+72=96, AVLP594 and
  DNpe053 91 each. Cumulative columns in `07` add new distinct clock
  neurons in rank order.
- **Hub-clock upstream (`tables/08`, BANC excluded):** strict bilateral
  non-clock neurons for **5th-LNv / LNd_CRY+_ITP+ / DN1pA** — 3/13/20
  FAFB and 7/11/27 MCNS cells. aMe12 supplies all 5th-LNv upstream and
  dominates LNd_CRY+_ITP+; the two share 3 FAFB / 6 MCNS bodies. DN1pA's
  central upstream set (SMP523, SMP285, SLP270, PRW041, DNpe035, SMP582)
  is disjoint, and its cells contact 4–8 DN1pA clock neurons vs 2 for the
  other two types.
- **Hub upstream merged by type (`tables/09`):** cells of one upstream
  type are pooled across the three hub clock types and targets are
  deduplicated — **12 FAFB / 13 MCNS** upstream types (9 DN1pA + 3
  5th-LNv+LNd in FAFB; 11 + 2 in MCNS); no type feeds both groups. Top
  FAFB **SMP285** (2 cells, 4+4=8 targets, 146 syn), DNpe035 (1, 8, 60),
  SMP523 (5, 7, 89); top MCNS **SMP523** (6, 8, 307), SMP285 (2, 8, 260),
  SMP582 (2, 8, 146). **aMe12** is the shared visual input: 7 FAFB cells
  over 2 clock types → 4 targets / 310 syn; 6 MCNS cells → 4 / 571. The
  `n_targets` union avoids double-counting 5th-LNv + LNd.
  Files: `tables/01`–`09`, two PNG+SVG figures. Record:
  `records/2026-11-02_type_mapper-clock-upstream-bilateral/`.

### 2.75 Upstream-gate sensitivity of the shell distribution (`196`)

`data/clock-upstream-2hop/hypothesis_inhibition_wrap/thresholds/` rebuilds
`187`'s layer-1 composition and layer-2 motif distribution at **3 synapses
(no ratio gate)**, **>1 % adjusted ratio** (the published version) and
**>5 %**. Proportions are **synapse-weighted**: a type edge's weight is the
sum of its ≥3-synapse bodyId-pair weights; each distribution is reported on
the all-L2 denominator and the E/I-only denominator. The 1 % rebuild
reproduces `183`'s L1/L2 keys, weights, neuron counts and NT majorities
cell for cell (`09`, all zero drift).

- **Aggregate is stable in its regime.** FAFB+MCNS mean direct shell
  **32.8 / 34.3 / 30.6 %** and all-three shell **57.6 / 59.8 / 53.9 %**
  at 3-syn / 1 % / 5 %; L1 ACh **45.5 / 44.8 / 40.0 %**. The 1 %→5 % move
  is the largest: direct −3.6 pp, all-three −6.0 pp, E→E visual +9.1 pp,
  E→E other −7.7 pp, Other +4.5 pp.
- **Row-order metric = all-three + modulatory** (I→E + I→I + E→I + Other
  = 1 − E→E): **72.1 / 71.6 / 70.1 %** across the three gates — flatter
  than all-three alone, because the modulatory residual absorbs part of
  the gate's effect. Tables `06`–`08`, the ranks and every per-clock
  figure use this sum.
- **Weight is concentrated.** At 1 % only **29.0 / 21.8 / 35.8 %** of L1
  edges and **8.3 / 4.7 / 12.6 %** of L2 routes survive, while
  **81.2 / 79.0 / 80.9 %** of L1 weight and **18.4 / 15.6 / 40.6 %** of L2
  weight remain; at 5 % the L2 weight mass is **2.6 / 1.9 / 3.6 %** of
  3-syn (FAFB / MCNS / BANC).
- **Per-type ranks are gate-dependent.** Spearman ρ of the order metric
  across the 32 clock types: **0.691** (3-syn vs 1 %), **0.510** (1 % vs
  5 %), **0.123** (3-syn vs 5 %); top-10 overlap 7 / 7 / 4. s-CPDN3d3
  moves 4→21 from 3-syn to 1 %; LPN 9→30 and DN1pB 30→3 from 1 % to 5 %.
- **Visualizations.** The main figure set is at the 1 % gate and shows the
  **FAFB+MCNS mean only** (`figures/`: L2 motif distribution, L1
  composition, per-clock stacked composition and per-clock all-three +
  modulatory heatmap); the mean-only three-gate comparisons are in
  `figures/comparison/`. Per-volume values remain in the tables. Every
  figure is written as PNG **and** editable SVG on a white background with
  the top and right spines removed and a thin edge line around each stacked
  row, and the per-clock composition bars fill the axis (no inter-row gap)
  with each row labelling its five widest blocks.
- Files: `tables/01`–`09`, four 1 % main figures + four comparison figures
  (PNG + SVG each). Record:
  `records/2026-11-04_type_mapper-clock-upstream-2hop-thresholds/`.

### 2.76 FM-shared clock-upstream network (`202`)

`data/clock-upstream-2hop/bilateral/network/` renders **all clock types'**
strict bilateral upstream edges as a **vispath network**, keeping only
edges shared by FAFB and MCNS. An FM-shared edge is a strict bilateral type
edge (`03` `bilateral_mode == single_neuron`) present in both volumes; BANC
support is DROCAT's direct connection fetch (`_fetch_path_connections`,
behind `FindDirectConnections`) at ≥3 synapses, following
`data/clock-paths-32types/CRITERIA.md` §4 and `docs/color_guide.md`.
**Edge hue = presynaptic NT consensus** (ACh/GABA/Glut/5-HT/…; grey = no
consensus), solid = BANC direct, dashed = FAFB+MCNS only; edge width/alpha =
FAFB+MCNS mean synapse strength. Partner nodes are grey, clock nodes use the
normalized 32-type palette. BANC is annotation only and is not folded into
the weight. Edge hover carries the NT, each volume's target count,
**adjusted ratio** and **synapse count**, plus the BANC direct value.

- **132 FM-shared edges / 96 nodes** (65 upstream types + 31 clock types;
  s-LNv has no shared strict bilateral edge). **BANC direct support
  85/132 (64.4 %)**; BANC strict bilateral support is narrower (50/132).
- **Pages:** `clock_upstream_FMshared_all_network.html` (all-clock
  overview) plus seven clock-family pages (5th-LNv/LNv, LNd, DN1, DN2,
  APDN3, CPDN3, LPN) and two hub detail pages (DN1pA, 5th-LNv+LNd; 9
  edges, BANC direct 6/9).
- Tables `10_fmshared_edges.csv` (all edges, support) and
  `11_network_nodes.csv` (96 nodes). Record:
  `records/2026-11-03_type_mapper-clock-upstream-hub-network/`.

### 2.77 Top-10 bilateral upstream neurons (`204`)

`data/clock-upstream-2hop/bilateral/top10/` ranks strict bilateral
non-clock upstream **neurons** per dataset in three scopes: **global**
(summed over all clock types), **DN1pA**, and **5th-LNv +
LNd_CRY+_ITP+**. Ranking is by bilateral clock targets (ties by
synapses); FAFB and MCNS stay separate because bodyIds are dataset-specific.
The table also carries `fmshared_edges` and `banc_direct_edges` for the
row's upstream type as annotation, not target counts.

- **Global top-3:** FAFB SLP270 L **51**, SLP270 R 47, AVLP594 R 34;
  MCNS SLP270 R **64**, AN05B101 R 60, SLP270 L 59.
- **DN1pA top:** FAFB SMP285 R **8**, DNpe035 R 8, SMP285 L 7; MCNS
  SMP285 L/R **8**, SMP523 L 8, DNpe035 L 8.
- **5th-LNv + LNd_CRY+_ITP+:** aMe12 cells lead with **4** targets
  (2 per clock type), then MeVPLo2 and VP1l+VP3_ilPN.
- **FM-shared type coverage top-10** (targets summed over covered clock
  types, F/M mean; BANC supported edges): SLP270 **63.0** (8 types, BANC
  7/8), SMP509 51.5 (7, 5/7), SMP082 45.0 (8, 0/8), AVLP594 39.0 (5, 4/5),
  AN05B101 33.5 (7, 6/7), DNpe053 33.5 (6, 4/6), SMP523 33.5 (5, 5/5),
  SMP517 33.5 (4, 4/4), SMP582 25.5 (5, 3/5), PRW041 21.5 (3, 1/3).
- **Ranking by synapses instead of coverage** (`tables/29_top10_rank_comparison.csv`,
  all 65 FM-shared types, ordinal ranks with `13`'s tie-breakers and the
  coverage top-10 gated to equal `13` exactly): only **6 of 10** types are in
  both. The synapse top-10 is SMP082 1,139.5, SMP517 1,076.5, **aMe4 1,056.0**
  (one clock type — l-LNv), SLP270 997.5, SMP523 823.0, SMP509 691.0,
  **MeVPaMe1 649.0**, **aMe12 581.5**, **MeVPMe12 550.0**, AN05B101 536.0; it
  drops AVLP594, DNpe053, PRW041, SMP582. It holds **8,100/17,744 FM-mean
  synapses (45.6 %) on 47/132 edges (35.6 %)** where the coverage top-10 holds
  39.1 % on 43.9 %. Hub reach changes both ways: aMe12 enters and brings
  5th-LNv + LNd_CRY+_ITP+, but DN1pA's feeders fall from 4 to 2 of 6. Per-volume
  stability: 8/10 with FAFB-only synapses, 9/10 male-CNS-only, 6/10
  BANC-supported.
- **Top-10 share of the 132 FM-shared edges:** **58 edges (43.9%)**;
  **25/31 clock types (80.6%)**; **379.5/735 target instances (51.6%)**;
  **6,943.5/17,744 synapse mass (39.1%)**; 39/85 BANC-supported edges
  (45.9%). The 55 non-top types carry 56.1 % of edges and 60.9 % of the
  synapse mass.
- **To-clock output fraction of the top-10 types** (numerator all clock
  targets; denominator all their outgoing synapses, autapses removed):
  FAFB **8,521/75,102 = 11.35%**, MCNS **11,468/114,399 = 10.02%**,
  pooled **19,989/189,501 = 10.55%**; the ≥3-pair view is 11.20 / 9.84 /
  10.34 %. This is not the 39.1 % clock-input share above — that used
  the clock input as denominator.
- **To-clock output fraction, scope corrected and drawn** (`204` re-run
  2026-11-06). `clock_output_fraction()` had hardcoded `extras = {aMe12,
  MeVPLo2}` and an `all_12` scope from before `205`'s top-3-by-synapses rule;
  the additions are now read from `15`'s `hub_group`, so the set is the
  shipped **14** (additions **aMe12, MeVPLo2, SMP285, SMP538**) and the
  combined scope is `all_14`. Numerator = outgoing synapses onto any clock
  neuron, denominator = all outgoing synapses of those cells, autapses
  removed — the opposite denominator to the 39.1 % clock-input share above.
  Top-10 (unchanged, byte-equal): FAFB **8,521/75,102 = 11.35%**, MCNS
  **11,468/114,399 = 10.02%**, pooled **19,989/189,501 = 10.55%** (≥3 11.20 /
  9.84 / 10.34 %). Hub additions, corrected from the two-type version
  (5.35 / 5.12 / 5.23 %) to four types: FAFB **2,028/32,534 = 6.23%**, MCNS
  **2,198/34,910 = 6.30%**, pooled **4,226/67,444 = 6.27%** (≥3 6.82 / 6.92 /
  6.88 %). Combined **all_14**: FAFB **10,549/107,636 = 9.80%**, MCNS
  **13,666/149,309 = 9.15%**, pooled **24,215/256,945 = 9.42%** — the pooled
  total is exactly the 14-type mass `218`'s table `22` publishes, which is
  the cross-check that the scope now matches the shipped selection.
  `18`/`19` also carry `*_bilateral_cells`: over strict bilateral cells only
  the all-14 share is **9.94%** raw / **10.02%** at ≥3 (top-10 10.91 %, hub
  additions 6.96 %). Two standalone pages,
  `figures/top10_clock_output_share_whole_type.{png,svg}` and
  `..._bilateral_cells.{png,svg}`, draw all 14 types — bar = pooled share,
  markers = each volume, strongest first, `+hub` tags and neuron counts, each
  page naming its types for its own scope and quoting its own pooled number.
  Per-type rows in `tables/18`, scoped summary in `tables/19`.
- **Two cell scopes, side by side** (`204` re-runs 2026-11-05 and 11-06, after
  `230` showed AN05B101 is 4 cells per volume with 2 unilateral): the FM-shared
  edge a type carries is a **whole-type** number — `193` sums every gated cell
  of the type — so `13` also carries `targets_bilateral_cells`,
  `synapses_bilateral_cells`, the two Δ columns, and the **distinct-neuron**
  columns `neurons_all` / `neurons_bilateral` / `neurons_unilateral` with
  `natives_all` / `natives_bilateral` / `pre_display_bilateral_cells`; `29`
  carries `rank_coverage_bilateral_cells`; `41` holds the per-edge reach under
  both scopes and `42` the selection replay. The scope is drawn as **two
  standalone pages sharing one x-axis** —
  `figures/top10_type_coverage_scope_whole_type.{png,svg}` and
  `figures/top10_type_coverage_scope_bilateral_cells.{png,svg}` — each sorted
  on its own scope's values **descending from rank 1**, labelled
  `(N types · K cells)`, the restricted page carrying no per-row commentary
  except `[published #k]` where the order moved. Over the top-10:
  **379.5 → 371.0 targets (−2.2 %)** and **6,943.5 → 6,531.5 synapses
  (−5.9 %)**, from **82 distinct contributing neurons of which 10 are
  unilateral** (the first cut said "80 of 394", which counted a cell once per
  clock type — superseded). Per type the drops are SMP523 −11.9 % targets /
  −23.3 % synapses (18 neurons, 5 unilateral), AN05B101 −3.0 / −15.3 (8, 4),
  SMP082 −6.7 / −5.6 (8, 0), SMP509 −1.0 / −5.5 (9, 0); SLP270, DNpe053,
  SMP517, SMP582 lose nothing, and PRW041 / AVLP594 have 1 unilateral neuron
  whose targets the bilateral ones already reach. **No published number
  moved**: the ranking, `targets`, `synapses` and every `29` column are
  byte-equal to the Nov-4 generation, and the gate re-derives the whole-type
  sums from the same cache and refuses drift beyond 0.01. Rank moves under the
  second scope: 47 of 65 types shift, inside the top-10 AN05B101 5→7, DNpe053
  6→5, SMP517 8→6, SMP523 7→8; the largest overall is SLP322 31→53.
- **Type names are scope-aware, and verified.** `13`'s parenthetical lists the
  native groups behind a mapped type, so the restricted page trims the groups
  whose cells are all unilateral: **AN05B101's FAFB side is exactly
  `AN_multi_92`** (…635527092 L, …620833901 R — both bilateral, the two the
  deck plots) **and `AN_multi_97`** (…631295506 L, …636263543 R — both
  unilateral), so page B reads **`AN05B101(AN_multi_92)`** — the only name that
  changes among the ten, since SMP509/SMP082/PRW041 keep both natives because
  every cell of theirs is bilateral. The gate proves every native `13` names
  appears in the whole-type walk, so a restricted name can only shrink; its
  first version failed because it rebuilt names with `193._display`, which
  returns the bare core when one native equals the canonical name — not how
  `202` names them — so trimming the published string replaced it.
- **Would restricting the criterion change the selection?** (`41`/`42`, same
  re-run). `205`'s two rules replayed on the bilateral-cells sums — the
  replay's published column is gated to reproduce `13` and `15`'s shipped
  node set, so a difference is the scope and not a different rule:
  **global top-10 membership identical, order changes** (SLP270, SMP509,
  SMP082, AVLP594, then DNpe053, SMP517, AN05B101, SMP523, SMP582, PRW041);
  **DN1pA top-3** keeps its three types but SMP285 (203.0, 100 % bilateral)
  overtakes SMP523 (239.5 → 198.0, 83 %, 11 of 18 cells);
  **5th-LNv + LNd_CRY+_ITP+ top-3 unchanged** (aMe12, MeVPLo2 — the group has
  only two FM-shared types); **s-CPDN3d1 top-3 changes membership**:
  SMP517, SMP538, **DNpe053** replace SMP517, SMP523, SMP538, because
  SMP523's s-CPDN3d1 edge is only 46 % bilateral-cell mass (92.0 → 42.5 from
  4 of 14 cells) and falls below DNpe053's 63.0. The **selected upstream node
  set is the same 14 types either way**, so the network, the four groups, the
  scenes and all eight deck pages keep their population; only which hub a
  type is credited through would move.
- Files: two 3-panel PNG+SVG pages (`top10_bilateral_upstream_FAFB/
  MCNS` — rank 1 at the top, each row named by **that cell's** native group,
  so `SMP509(SMP509a) L` rather than the mapped type's two-native name;
  `12` carries `pre_native` and `cell_display`), the **type-coverage** PNG+SVG
  and the **two cell-scope pages**
  (`top10_type_coverage_scope_whole_type` / `..._bilateral_cells`, PNG+SVG),
  and the **two to-clock output-share pages**
  (`top10_clock_output_share_whole_type` keeps the bar form;
  `..._bilateral_cells` since 2026-11-07 uses the symmetry page's grammar —
  type down by name, share across 0-1, **one point per bilateral cell**
  (`48_output_share_by_cell_bilateral.csv`; **orange triangle = FAFB, blue
  circle = male-CNS**, soma sides merged, legend inside the axes), capped
  cell-IQR line with a vertical pooled tick, x range **0-0.6
  with percent-scale ticks** (0–60, the `%` in the xlabel
  `clock-targeted share (%)`; gate: no share above it); the dashed
  pooled-reference line was removed at the user's ask — the pooled 14-type
  share is in the title; PNG+SVG) —
  7 figure pairs in all,
  `tables/12_top10_bilateral_upstream.csv`, `tables/13_top10_type_coverage.csv`,
  `tables/17_top10_output_proportion.csv`,
  `tables/18_*` (per-type incl. hub additions), `tables/19_*`
  (scoped summary), `tables/41_fmshared_edge_cell_scopes.csv` (per-edge reach
  under both scopes) and `tables/42_selection_restricted_scope.csv`
  (the selection replay).
- **The shipped selection on one scope (`43`, `44`, added 2026-11-06 for
  `231`).** `231`'s summary folder must report one population at one cell
  scope, so `204` publishes it rather than letting the index re-derive it.
  `43_top14_coverage_bilateral_cells.csv` = the 14 selected types (the ten
  plus `15`'s hub additions) over their **strict bilateral cells only**:
  `targets`/`synapses` summed from `41`'s per-edge bilateral columns,
  `n_clock_types` counting only the edges with a bilateral cell,
  `neurons_bilateral` + `natives_bilateral` + `pre_display_bilateral_cells`
  from the neuron walk, `selection` (top10 / hub_addition),
  `published_coverage_rank` (0 for the additions) beside the within-14 `rank`,
  and the pool-wide `rank_coverage_bilateral_cells` /
  `rank_synapses_bilateral_cells`. Values 63.0 → 6.5 targets, 109 bilateral
  neurons, 68 edges; the gate requires the ten shared rows to equal `13`'s
  bilateral columns and the 14-type sums to equal `29`'s rows for the same
  types. `44_pool_share_bilateral_cells.csv` is `17`'s question at that scope:
  the 14 types hold **68/132 edges, 27/31 clock types, 411.5/705.5 targets
  (58.3 %), 7,481.5/16,389.0 bilateral synapses (45.6 %), 43/85
  BANC-supported edges and 109/402 bilateral neurons (27.1 %)**. Page
  `top14_type_coverage_bilateral_cells` draws `43` (14 bars, descending,
  `[+hub]`, `[published #k]` where a type of the ten moves inside the 14), and
  `29` gained `rank_synapses_bilateral_cells` +
  `in_top10_synapses_bilateral_cells` so both orders are read on the same
  cells.
- **Cumulative coverage, two populations** (2026-11-07):
  `tables/46_cumulative_coverage_top14.csv` +
  `tables/47_cumulative_coverage_all_gated.csv` and the pages
  `cumulative_coverage_top14_bilateral_cells` /
  `cumulative_coverage_all_gated_bilateral_cells`. Each step adds one type and
  **unions** its clock target bodyIds with the running set — a clock neuron
  contacted by two types counts once, which a sum of per-type targets would
  not. A: the 14 selected types in `43`'s rank order over the FM-shared edges,
  ending **196/242 FAFB (81.0 %), 208/245 male-CNS (84.9 %)**. B: every type
  whose bilateral edge passes the 1 % adjusted-ratio gate in that volume
  (`193`'s `01`, `pass_1pct`; 97 FAFB / 112 male-CNS types), ranked by that
  volume's own coverage, ending **223/242 (92.1 %), 239/245 (97.6 %)**. The
  cache walk lives in `_prepare_volume`, shared with `edge_scope`; gates tie
  each selected type's union to the sum of its `41` per-volume target columns
  and keep both curves monotone and roster-bounded. The first run's gate
  caught population A summing non-FM-shared gated pairs (SMP509 FAFB 49 vs
  46), which is why A restricts to the FM-shared keys and B does not. **Both curves apply the same cell exclusion**
  (the user's follow-up): a cell counts for a clock type only when it reaches
  that type on both sides, so unilateral-projecting bodyIds of a bilateral
  type are dropped from the full curve exactly as from the 14-type one.
  Measured effect: FAFB 208 unilateral cell-clock contacts removed (all-cell
  union 225 -> 223), male-CNS 280 (243 -> 239); a gate refuses a published
  full curve that is not the bilateral-cell union. The curves are drawn as **step curves, one step per
  type** (`steps-post`), on the **same axes box as the symmetry and share
  pages** (4.8 × 4.4 in canvas, `subplots_adjust(0.33, 0.98, 0.10, 0.86)`).
  Neither cumulative
  page carries a footnote (2026-11-07): the scope, the exclusion counts and
  the endpoints live in the README and the run record. Both pages draw **visible y ticks at 0:50:250
  clock neurons** (the shared style hides y tick marks by default).
  **2026-11-08:** the 14-type page's **axes height is halved** (canvas 4.8 × 2.2 in,
  same fractions, so the axes box is half as tall; the all-gated page keeps the
  full 4.4 in), and a **types-count version** joins it —
  `tables/49_cumulative_coverage_top14_types.csv` +
  `figures/cumulative_coverage_top14_types` unions the clock **types** (not
  bodyIds) reached by each added type's bilateral cells, ending **27/31** FM-shared
  clock types in both volumes (the two curves coincide), y ticks 0:5:30, same
  half-height axes. **Style (2026-11-08):** every cumulative line uses the
  symmetry page's **swarm alpha 0.68** and drops the per-step circle markers
  (the step carries the information). A second types-count page covers the
  **all-gated** population — `tables/50_cumulative_coverage_all_gated_types.csv`
  + `figures/cumulative_coverage_all_gated_types` — per volume ranked by its own
  coverage against the full **32**-type clock roster (both end 32/32).
  `45_upstream_types_by_hub_bilateral_cells.csv` then **separates the
  same population by hub** — each group's own feeding types ranked on the
  bilateral synapses into it, with `in_top10` / `in_hub_top3_shipped` /
  `in_both`, `rank_shipped` (whole-type, shipped) beside `rank_in_hub`
  (bilateral), `hub_share` and `deck_group` (gated to equal `219`'s `24`) —
  drawn as `figures/top14_upstream_types_by_hub_bilateral_cells` (four panels:
  DN1pA 5, 5th-LNv + LNd_CRY+_ITP+ 2, s-CPDN3d1 5, `others` 3; solid = shipped
  top-3, hatched = selected by coverage). **Everything published before these
  additions is byte-identical** — the
  seven earlier figure pairs and tables `12`/`13`/`17`–`19`/`41`/`42` hash
  equal, and `29` differs only by its two new columns.
  Record:
  `records/2026-11-08_type_mapper-clock-upstream-top10/` (half-height 14-type
  axes + the types-count curve), `…-11-07/` (the step curves, exclusion and
  y ticks), `…-11-06/` (the two-scope pages, the neuron counts and the per-cell
  naming, then the additive 14-type single-scope tables and page; `…-11-05/`
  introduced the scope columns, `…-11-04/` added table `29`, `…-11-02/` is the
  original ranking).

### 2.78 Top-10 + hub upstream network (`205`)

`data/clock-upstream-2hop/bilateral/top10_hub/` is a focused FM-shared
vispath network: the **top-10 upstream types by clock-target coverage** plus
**each hub's top-3 upstream types by FM-mean synapses** — DN1pA, 5th-LNv +
LNd_CRY+_ITP+ (ranked as one group, they share aMe12) and s-CPDN3d1. Every
FM-shared edge of the selected types is drawn; nothing is clipped to the hub
clocks.

- **14 upstream types → 27 clock types; 68 edges / 46 nodes.**
  **BANC direct support 43/68**, mass 8,122.0 FM-mean synapses. Hub additions
  outside the top-10: aMe12, MeVPLo2, SMP285, SMP538. **2026-11-08:** the 5
  clock types that receive no bilateral upstream from the 14 (APDN3b, DN1a,
  l-CPDN3, l-LNv, s-LNv) are drawn as **orphan (edge-less) nodes**, so the page
  shows what the selection does not reach as well as what it does; `15` marks
  them with an `orphan` column and the page note lists them.
- **Selection rule changed 2026-11-05.** It was *every* type with an edge
  into the then-two hubs, which put DNpe035 in and left s-CPDN3d1 out
  entirely; the top-3-by-synapses rule swapped **DNpe035 out for SMP538** and
  kept the node set at 14 upstream / 27 clock, so the saved 41-node
  arrangement still fits (layout key `…#20261105140535`). Each hub's top-3:
  DN1pA → SMP523 239.5, SMP285 203.0, PRW041 95.5; 5th-LNv+LNd_CRY+_ITP+ →
  aMe12 529.5, MeVPLo2 109.0 (**only two exist**, so that list is complete);
  s-CPDN3d1 → SMP517 270.0, SMP523 92.0, SMP538 81.0.
- **Whole-type scope since 2026-11-04** (63 → 67 edges at the time, adding
  MeVPLo2→s-CPDN3a1 61.5, MeVPLo2→APDN3c 44.5, aMe12→APDN3c 52.0 and, for the
  then-selected types, DNpe035→s-CPDN3d2 33.0); the clipped generation is at
  `archive/2026-11-04_superseded-top10hub-hubscope/` and the two-hub
  generation at `archive/2026-11-05_superseded-top10hub-two-hubs/`.
- Top-10 set: SLP270, SMP509, SMP082, AVLP594, AN05B101, DNpe053,
  SMP523, SMP517, SMP582, PRW041.
- **Edge hue = presynaptic NT consensus** from `docs/color_guide.md`;
  **all edges solid** — the page is FM-only since 2026-11-08 (no BANC anywhere);
  hover carries NT, per-volume targets, **synapse count**, **plain connection
  ratio** (edge mass / the post type's threshold-free incoming mass) and
  **adjusted ratio** (the same mass / its ≥3 incoming mass, so adj ≥ conn by
  construction). **Default metric = adjusted ratio**: edge width, the edge
  filter and the line opacity follow it, binned **1-5 % / 5-10 % / >10 %**;
  synapse strength stays in the metric selector. Partner nodes are grey, clock
  nodes use the 32-type palette.
- Files: `figures/clock_top10_hub_FMshared_network.html`, the matching
  **heatmap** `figures/clock_top10_hub_FMshared_heatmap.html` (14 × 27,
  **multi-colormap per transmitter** from the clock-network-32types
  pattern: saved ACh/Glut ramps, otherwise white→NT hue; shade = F/M mean
  synapses on 0–800; dark outline = BANC direct, `*` = hub addition),
  `tables/14_top10_hub_edges.csv`, `tables/15_top10_hub_nodes.csv` (new
  `hub_group` column naming the hub that pulled each addition in) and
  `tables/16_top10_hub_matrix.csv`.
- **Node labels are ids** (2026-11-07): the network page draws `pre_key` /
  clock-type ids (vispath's default) rather than display names, so an exported
  position file re-applies on import. Display names stay in `14`/`15` and the
  heatmap row labels. The labels are **centred on their dots with
  no background chip**: `202`'s page patch no longer sets the white 90 %
  roundrectangle with 2 px padding (that was the padding), only
  `text-valign/halign=center`, `text-margin-y=0`,
  `text-background-opacity=0` and `text-outline-width=0`.
- **A second heatmap at the strict bilateral-cell scope** (2026-11-06, asked
  for by the `231` summary folder): `tables/17_top10_hub_matrix_bilateral_cells.csv`
  + `figures/clock_top10_hub_bilateral_cells_heatmap.html` — the same 14 × 27
  grid, same transmitter hue / 0–800 shade domain / BANC outlines / `*` hub
  marks, but each cell is `41`'s **bilateral-cell** synapse count and each row
  carries `43`'s scope name (`AN05B101(AN_multi_92)`, `MeVPLo2(MTe07)`).
  **68 filled cells, 7,481.5 FM-mean synapses** against the whole-type page's
  8,122.0. Gates: same filled-cell set as the network's 68 edges, no
  bilateral cell above its whole-type edge, row set = the shipped 14, unique
  scope names. The whole-type page stays published; the folder's copy is
  `bilateral-upstream-summary/figures/upstream_clock_matrix_bilateral_cells_heatmap.html`.
  Re-running `205` rolled vispath's render-timestamp layout key
  (`…#20261105140535` → `…#20261106213445`) on both pages, so heatmap
  settings saved in Chrome against the old key do not auto-restore.
- **Left/right concept page** (2026-11-07):
  `tables/18_top10_hub_lr_sides.csv` +
  `figures/clock_top10_hub_bilateral_sides_network.html` draw the 14 selected
  types to the **L clock side** and the **R clock side** over their strict
  bilateral cells (the 68 FM-shared edges only; the two sides add up to `41`'s
  bilateral mass). L 3,648.0 vs R 3,833.5 FM-mean synapses, per-type L/R
  correlation 0.97. The page states it in the simplest form — **one upstream
  node** (the 14 types) to the **left clock** and the **right clock** — blue =
  left, red = right, edge labels = mass and share; an earlier 14-node draft
  did not fit one page, so it was collapsed at the user's ask. vispath
  hardcodes dagre's spacing, so this page's nodeSep/rankSep are re-spaced
  after render (60/170) and gated on the page text.
  Records: `records/2026-11-05_type_mapper-clock-top10-hub-network/`,
  `records/2026-11-06_type_mapper-clock-top10-hub-network/` and
  `records/2026-11-07_type_mapper-clock-top10-hub-network/`.

### 2.79 Top-10 + hub upstream symmetry (`208`)

`data/clock-upstream-2hop/bilateral/top10_hub/symmetry/` computes the
ipsi/contra symmetry of the **strict bilateral cells** of the 14
top-10 + hub types. Symmetry factor = **contralateral clock synapses /
ipsilateral clock synapses** (raw weights, autapses removed); ipsi is the
cell's own soma side, contra the opposite side.

- **109 neurons** (FAFB 55 / MCNS 54) on the current population, up from 107
  when DNpe035 was in and SMP538 out. Median factor FAFB **1.10**,
  MCNS **0.96**, pooled **1.03**; mean 1.17 / 1.31 / 1.24.
- **Direction counts** (<1 / =1 / >1): FAFB **25 / 0 / 30**, MCNS
  **28 / 1 / 25**, pooled **53 / 1 / 55**.
- **Type extremes (pooled):** **aMe12 0.29** (strongly ipsilateral) to
  **SMP538 2.03** (strongly contralateral, the new addition), with SMP523
  1.87 and MeVPLo2 1.32 between; ipsi-biased aMe12, SMP285, PRW041, SLP270,
  SMP082, AVLP594; contra-biased SMP582, SMP509, AN05B101, DNpe053, SMP517,
  MeVPLo2, SMP523, SMP538.
- **Merged FAFB+MCNS:** pooled aggregate factor **0.936** (11,250 contra /
  12,023 ipsi), was 0.897 on the two-hub population; per-volume aggregates
  FAFB 0.974, MCNS 0.908. `tables/20_symmetry_by_type_merged.csv` and
  `figures/symmetry_factor_merged_by_type.{png,svg}`.
- Tables `17_symmetry_by_neuron.csv` (+ `pre_native`),
  `18_symmetry_summary.csv`,
  `19_symmetry_by_type.csv` and `20_symmetry_by_type_merged.csv` (both +
  `natives_strict` / `pre_display_strict`),
  figures `symmetry_factor_by_type.{png,svg}`,
  `symmetry_factor_merged_by_type.{png,svg}` and, since the user asked
  `231`'s folder to read as one population,
  `symmetry_factor_by_neuron_pooled.{png,svg}` — **both volumes on one
  axis**: all 109 bilateral cells plotted together, colour = volume, marker =
  soma side (circle L, triangle R). The axis is the **bounded share**
  `contra / (contra + ipsi)` on 0\u20131 with the balanced line at 0.5 (added
  at the user's request, replacing the log2 ratio on this page): 0
  all-ipsilateral, 1 all-contralateral, and a cell with no ipsilateral clock
  synapse reads 1.0 instead of the ratio's infinity. Ticks are **equal 0.1
  intervals**. Since 2026-11-07 the page is **rotated** — types down the y
  axis, share across x, the orientation the merged-by-type page uses, so the
  per-type cell counts read horizontally instead of at 90\u00b0 — and each
  type's summary is an **error bar: median with the interquartile range as
  capped whiskers (q1\u2013q3 over both volumes)**, not a single mark and not
  a confidence interval. Widest IQR MeVPLo2 0.443\u20130.670 (median 0.602) and
  SMP523 0.549\u20130.731 (median 0.686); narrowest SMP509 0.510\u20130.551.
  Canvas then halved again to **3.7 in**; the final mark (the user's
  clarification) is a **capped horizontal IQR line with the median as a
  short vertical line on it** — 'no marker' meant no diamond, not no
  median. Y ticks are the **MCNS type name alone** — since 2026-11-08 the
  FAFB name in parentheses is dropped (AN05B101, MeVPLo2, SMP082, PRW041,
  SMP509) and the canvas width is 3/4 of the earlier 4.8 in (**3.6 in**), the
  same 3/4-width rule applied to the share page; per-type cell counts stay in
  `19`/`20`. The y axis draws **visible tick marks** (0.8 pt, 3.5 px), matching
  the share page (2026-11-08). Both SVG pages run `73`'s `_regroup_svg_ticks_with_axis`, so each
  `axes_N` group holds the spine **and the tick marks**, while the tick-label
  groups (`xtick_*`/`ytick_*`) stay text-only — selecting the axis in PPT/
  Illustrator picks up its ticks, not the labels.
  The whisker, its caps and the vertical median tick share one line
  weight (1.2 pt). Soma sides are merged (2026-11-07): **orange triangle =
  FAFB, blue circle = male-CNS**, one point per cell, legend inside the
  axes. Since 2026-11-07 the page carries **no footnote**, sits on
  a 4.8 × 6.6 in canvas (+30 % width) and uses a fixed axes box
  (`subplots_adjust(left=0.33, right=0.98, bottom=0.135, top=0.86)`) shared
  with the to-clock share page, so the two align side by side; height later
  cut to two thirds (4.8 × 4.4 in) on both, keeping the shared box. Nothing was re-measured across all these edits: `17`\u2013`20` and the
  other two PNGs stay byte-identical, the only table change being the
  additive `contra_share` / `median_share` / `mean_share` columns. Pooled median share **0.508**, 53 cells below 0.5, 1 at 0.5, 55
  above — the same partition as `factor < 1 / = 1 / > 1`; range 0.090\u2013
  0.885, no cell fully contralateral. `17` gained `contra_share` and `18`
  gained `median_share` / `mean_share`, gated against `symmetry_factor`
  (`share = factor/(1+factor)`) and bounded to 0\u20131. The two-panel
  `symmetry_factor_by_type` and the merged-by-type factor page keep the
  ratio — they answer whether the volumes agree and what the aggregate
  factor is; the pooled page answers where the population sits.
- **The pages now say which scope they are** (2026-11-06 re-run; no value
  moved — the population was already strict-bilateral-only). Types are named
  by the native groups their **plotted** cells involve, so
  **`AN05B101(AN_multi_92/AN_multi_97)` → `AN05B101(AN_multi_92)`** (4
  neurons, 2 FAFB / 2 MCNS: the `AN_multi_97` pair is unilateral and never
  entered) — the only rename among the 14. A gate compares these trimmed
  names with `204`'s `13.pre_display_bilateral_cells` for the shared types,
  and `restrict_display` is imported from `204` rather than restated, so the
  coverage and symmetry families cannot drift apart. Merged page: strongest
  contra at the top (the old ascending sort plus `barh` put the largest bar
  at the bottom), labels `(N neurons · F / M)`. Per-neuron page: types run
  strongest type median first in both panels, tick labels carry the
  per-volume neuron count. Both footnotes state the scope and point at
  `230`/`41` for the unilateral cells that are absent.
  The README's addition list is read from `15`'s `hub_group` column.
  Record: `records/2026-11-06_type_mapper-clock-upstream-symmetry/`
  (the scope naming, then the pooled per-neuron page; `…-11-05/` is the
  four-group population re-run).

### 2.80 Top-10 + hub upstream summary table (`218`)

`data/clock-upstream-2hop/bilateral/top10_hub/summary/` puts the six
quantities the `top10_hub` lane produced on **one row per upstream type**:
ipsi and contra clock synapses, the symmetry factor, clock coverage by type
and by neuron, the cumulative coverage and the to-clock output share.

- **Coverage basis** is the FM-shared edge set of `14` (strict bilateral
  type edge above `connection_ratio_adj > 1 %` in both volumes), which since
  2026-11-04 **is** the whole-type set of `10` for these 14 types —
  `gate_against_10` fails if the two ever disagree.
  `clock_neurons_*` counts **distinct clock bodyIds** on those shared clock
  types (≥3 synapses, autapses removed, every cell of the type counted —
  the same population `14` reports per edge), so the cumulative columns are
  a true union. Verified equal to `14`'s per-edge sums for all 14 rows.
- **Ladder** (FAFB / MCNS unique clock neurons): SLP270 61/65 → SMP509
  106/117 → SMP082 132/137 → AVLP594 141/148 → AN05B101 155/171 → DNpe053
  173/192 → SMP523 180/197 → SMP517 187/200 → SMP582 **193/204**, where the
  top-10 plateaus (PRW041 adds nothing) — then the four hub additions rank
  **SMP538 193/204 → MeVPLo2 196/206 → aMe12 198/208 → SMP285 198/208**:
  **27/32 clock types, 81.8 % of FAFB and 84.9 % of MCNS clock neurons**.
  The swap of DNpe035 for SMP538 left the union unchanged, because SMP538's
  targets were already covered and DNpe035's cost none.
- **Symmetry** (from `20`, contra/ipsi): per type from **aMe12 0.29** to
  **SMP538 2.03** and SMP523 **1.87**; pooled over the 14 types **0.936**
  (11,250 contra / 12,023 ipsi), top-10 **1.009**, the 4 hub additions
  **0.647**.
- **To-clock share** (every synapse of every cell of the type as
  denominator, `18`'s method extended to all 14): **SMP523 44.3 %**,
  SLP270 **39.9 %**, SMP509 32.8 %, SMP538 18.5 %, SMP517 29.2 % against
  MeVPLo2 **3.2 %**, DNpe053 3.2 %, AN05B101 5.2 %. Scope totals: top-10
  **19,989/189,501 = 10.55 %** (reproduces `19`), the 4 hub additions
  4,226/67,444 = 6.27 %, all 14 **24,215/256,945 = 9.42 %**.
- **One scope.** The table briefly carried `_all` twin columns because `205`
  clipped a hub addition to its hub-clock edges; the user took the whole-type
  reading as the real one on 2026-11-04, so the clip was dropped in `205` and
  the twins removed here. Widened hub rows then read MeVPLo2 3 clock types /
  215.0 syn (coverage 11/10), aMe12 3 / 581.5 (8/8), SMP285 1 / 203.0 (8/8) —
  matching `228`'s table `34` cell for cell — and the current set adds
  SMP538 3 / 179.0 (17/19) while dropping DNpe035. Edges 63 → 67 → **68**,
  mass 7,876.0 → 8,067.0 → **8,122.0**, BANC-direct 42 → 44 → **43**.
  Superseded generations:
  `archive/2026-11-04_superseded-top10hub-hubscope/` and
  `archive/2026-11-05_superseded-top10hub-two-hubs/`.
- Tables `21_top10_hub_upstream_summary.csv` (per type) and
  `22_top10_hub_summary_totals.csv` (top-10 / hub-addition / all-14).
  Record: `records/2026-11-05_type_mapper-clock-upstream-summary/`.

### 2.81 The top-10 + hub bilateral upstream in four groups, rendered and plated (`219`–`221`)

`data/clock-upstream-2hop/bilateral/groups/` takes the **14 upstream types of
the `top10_hub` network** (`15` — the global top-10 by clock-target coverage
plus each hub's top-3 by synapses) that carry an FM-shared edge, splits them
by the clock type they reach, renders the groups through the **visualization →
skeleton** backend and lays them on an A4 portrait sheet in the DN3 sheet's
grammar.

- **Groups** (`219`), in priority order DN1pA → 5th-LNv+LNd_CRY+_ITP+ →
  s-CPDN3d1 → others: **DN1pA upstream — 5 types** (SLP270, SMP523, SMP582,
  PRW041, SMP285; 15/19/12 cells FAFB/MCNS/BANC, 22 FM-shared edges, 17
  BANC-supported, 2,139/3,213/580 synapses, 15 clock types), **5th-LNv +
  LNd_CRY+_ITP+ upstream — 2 types** (aMe12, MeVPLo2; 13/14/6, 6 edges, 3
  supported, 717/876/101, 4 clock types), **s-CPDN3d1 upstream — 4 types**
  (DNpe053, SMP082, SMP517, SMP538; 19/12/3, 21 edges, 8 supported,
  2,780/3,054/239, 14 clock types, hue `#8A6FB0`), **other clock upstream —
  3 types** (SMP509, AVLP594, AN05B101; 8/9/4, 19 edges, 15 supported,
  1,180/2,285/231, 16 clock types). DN1pA and 5th-LNv+LNd_CRY+_ITP+ are
  **disjoint** (`09`'s finding, re-derived and asserted at every build), but
  **s-CPDN3d1 is not**: SMP523 feeds DN1pA and s-CPDN3d1 and stays in DN1pA,
  so `23` carries `priority_overlaps = SMP523->DN1pA` on the s-CPDN3d1 row
  and `24` carries `hub_groups_fed` / `hub_groups_lost` — a gate refuses if a
  group that lost a type fails to name it, so no hub roster reads short by
  one member. 134 cell rows, and the FAFB+MCNS total **109 is gated against
  `20`'s per-type neuron census**, so the rendered population cannot drift
  from the published one.
- **Scenes** (`220`): per volume a type scene,
  one layer per group and one all-14-types layer; the group list is read from
  `23`, so a fifth hub group needs no edit here. **Tube** skeletons (line
  mode bakes DROCAT's banner into every export), native mesh at `04`'s
  per-column alpha, **1600×900**; type and group layers export **front and
  bottom**, the all-types layer adds **left**; expected cell counts are
  measured from `01`, never hardcoded. **`vnc_mesh` is on for male-CNS and
  BANC** — their native template's second half is the nerve cord, and that is
  where the descending and ascending upstream cells project — and **off for
  FAFB**, whose native template is brain-only. FAFB 55 cells / 14 types, MCNS
  54 / 14, BANC 25 / 10 types rendered (PRW041, SMP082 and aMe12 have no BANC
  cell, listed as skipped); 53/53/41 profiles per volume; shipped group scenes
  15,966,284 / 16,911,087 / 80,736,552 B — each under the §3 100 MB
  commit ceiling. **`--brain-only`** adds a second type scene per VNC-bearing
  volume with `vnc_mesh=False` (MCNS 42, BANC 30 per-type profiles; FAFB
  reuses its existing 42) under `type_profiles_brain`, for the deck's mesh
  pages: the shipped VNC scenes and `type_profiles` stay untouched, because
  the skeleton pages still use them.
- **Deck** (`221`): `figures/type_mapper-clock-upstream-groups.pptx`, **32 A4
  portrait pages, 98,638,436 B** — group overview **4 groups × (front, bottom)
  × 3 volumes**, **all 14 types together in front / bottom / left**, the
  per-type rows over **two pages packed to the row budget (8 + 6)**, one counts
  page with a subtotal per group, and then **pages 6–8: the same group overview
  and the same per-type pages cropped to the FULL MESH silhouette plus a 2 %
  pad** (the whole template, margin included), so no arbor can be cut by a box
  fitted to another cell. **Each group row names the types it plots**, under
  the view note, in
  `24`'s order (DN1pA: SLP270, SMP523, SMP582, PRW041, SMP285; 5th-LNv +
  LNd_CRY+_ITP+: MeVPLo2, aMe12; s-CPDN3d1: SMP082, SMP517, DNpe053, SMP538;
  Other clock: SMP509, AVLP594, AN05B101). **Pages 9–15 are the
  12-type >500-synapse section** added 2026-11-16 (overview, 8+4 per-type,
  counts, mesh copies); its own crops and annotations are in
  `selection_500/` and described in §2.85. **Pages 16–22 are that section's
  four hub groups** — 16 the group overview (DN1pA / s-CPDN3d1 / LNv-LNd trio
  / Other, one composite panel per volume, front+bottom), 17–18 the per-type
  rows inside them (8 + 4), 19 the counts with a subtotal per group, 20–22 the
  same three pages as full-mesh crops.
- **Two crop schemes, and the truncation that made the second one** (`27`'s
  `scheme` column). *skeleton* (pages 1–4) is `50`'s scheme — the cell's own
  ink box mirrored about the midline of THIS image, padded 2 % of the source —
  but the ink is no longer only the `dev > 90` skeleton: **`MCNS/AN05B101`'s
  bottom arbor reached row 1111 while its skeleton box stopped at 1073**, so
  the crop cut its faint terminal twigs. The box now unions the skeleton with
  the pixels `EXCESS_MIN = 12` darker than the **per-pixel median of that
  volume/view's own type profiles** (a fixed threshold cannot separate faint
  ink from the textured mesh; the consensus-share and white-top-hat
  discriminators both failed first). It widened **115 of 159** skeleton boxes —
  largest FAFB `s-CPDN3d1` / `DNpe053` bottom **+616×46 px**, front
  **+492×14 px** — and `27` keeps `box`, `ink_box`,
  `box_strong_ink_only`, `widened_px_w/h` so every page states what the term
  recovered, with a gate that refuses a crop whose box does not hold its own
  ink. *mesh* (pages 6–8) is **`50`'s 3..90 off-white template mask unioned
  with the cell's ink and padded 2 % of the source**, not
  `frames_of()["boxes"]["mesh"]`: that box is `05.content_bbox`, whose
  **luminance** threshold drops the pale blue/green/orange mesh edge and cut
  **164 px off FAFB front's right edge, 41 px off MCNS front's left, 27/16/7 px
  off the FAFB/BANC/MCNS bottom** — the mesh pages read as truncated. The
  padded silhouette now sits complete inside every panel (minimum margin
  36 px top/bottom, 64 px left/right), at the cost of a much smaller cell in
  each panel. **The nerve cord is drawn only where an AN*/DN* cell is
  plotted** (2026-11-08): per-type rows **DNpe053** and **AN05B101**, and the
  **s-CPDN3d1 / Other-clock** group rows (their members DNpe053 / AN05B101);
  every other mesh plot — 12 per-type rows and the DN1pA / 5th-LNv group
  rows — uses `220`'s `type_profiles_brain` (`vnc_mesh=False`), so the brain
  fills the panel. A group composite takes one scene for all its members
  (two camera fits cannot be mixed), which is why those two group rows keep
  the VNC. 126 of the 150 mesh crops are brain-only, 24 VNC (MCNS/BANC only;
  FAFB has no VNC mesh); `27` carries the `vnc_mesh` flag per row. Skeleton
  pages and their group composites still use the VNC profiles. **Which midline is
  used is recorded per cell in `27`'s `midline_basis`**: FAFB's front panels use
  the volume's projected midline (gated against the image's own mirror fit, 6 px
  floor); male-CNS and BANC front panels use the **image's own mirror fit**,
  because the nerve cord changes exactly the silhouette that projection is
  fitted on; bottom and left panels use the own fit as well. **309 crops
  (159 + 150), 0 touching the render frame, 0 needing the full-ink fallback** at
  this scope (the 65-type generation needed that fallback for two FAFB cells
  whose faint descending fibers lie inside the mesh band); `gate_page()` hashes
  every picture back off the saved slide and
  refuses a page whose panels are not the crops its rows asked for (a first
  build put the bottom crop in all twelve front panels, and the count gates
  could not see it because they read the same stale loop variable the page did).
  **Text-fit gates, both earned by looking:** `gate_label_fit` measures the
  label column against **Arial Bold** — the face the slide actually uses — which
  caught `5th-LNv + LNd_CRY+_ITP+` needing 14.2 mm in an 11.5 mm box, so the row
  labels drop the " upstream" suffix the page title already states; and
  `gate_head_fit` refuses a header block over the 12 mm above the column titles,
  because the mesh pages' titles wrapped to two lines and pushed the subtitle
  onto the panels. `preview_page` draws those same wrapped lines, so the PNG
  proves the slide instead of contradicting it (the first build passed every
  count gate while its PNG showed no type lists at all).
  **Page packing was a bug found by looking:** the split hardcoded "the two
  hub groups share one page", so the fourth group put **11 types on a page
  built for 8** and the labels collided with the panels in the lower half
  while every count gate stayed green — the pages now fill to
  `ROWS_PER_PAGE // len(PAGE_VIEWS)` types in `24`'s own order, a gate
  refuses an over-full page, and each page title names the groups actually
  on it. Group order and titles come from `23` in both `220` and `221`, so a
  further hub group reaches the deck without an edit.
- **Which cells the deck leaves out** (`230`): `tables/39` audits **every**
  bodyId of the 14 types in each volume — 178 cells, of which **134 plotted,
  34 unilateral, 1 strict but gated out, 9 with no ≥3-synapse clock edge** —
  with each cell's clock targets and synapses split L/R, the clock types it is
  strict on, and the types its edge clears 1 % on. It answers the panel note
  `2 (1|1)`: **AN05B101 is 4 cells in every volume**, and the 2 the deck omits
  in each one do innervate the clock but only on a single side (male-CNS
  `556836` 11 targets all-L, `520883` 7 all-R; BANC's two plain `AN05B101`
  1 and 4 targets; FAFB's two `AN_multi_97` cells 8 all-L and 6 all-R), so the
  strict bilateral rule, not a render gap, is what excludes them. The single
  `strict_gated_out` cell is BANC `SLP270` `…591982220`, strict only on DN1pD,
  whose BANC type edge fails 1 %. `230` imports `193`'s loaders rather than
  restating them, and its gates force the `plotted` rows onto `25`'s 134
  membership rows and the per-type counts onto `24`'s `cells_*`.
- Tables `23`–`26` (groups), `27` (every crop: scheme, box, ink box, the
  strong-ink-only box, how much the excess term added, symmetrized flag,
  drift, `vnc_mesh` flag, hash), `28` (counts), `39`–`40` (`230`'s cell audit),
  `deck_manifest.json` (both schemes and the page
  range of each); previews `figures/type_mapper-clock-upstream-groups/1-8.png`.
  The 5-page / 109-crop generation this replaces was overwritten **in place** at
  the same deck path (the deck is a regenerated deliverable, not an archived
  one); its manifest is preserved beside the record's current one. Records:
  `records/2026-11-05_type_mapper-clock-upstream-groups/`, `…-group-scenes/`,
  `…-group-deck/`, `…-group-cell-audit/`. Superseded: the 65-type generation at
  `archive/2026-11-04_superseded-upstream-groups-65types/` and the three-group
  two-hub generation at
  `archive/2026-11-05_superseded-groups-three-hub-set/`.

- **Coloured by type, not by group (2026-11-07).** Pages 1 and 2 follow
  the same rule, but *not* via vispath's `per_neuron` mode — that assigns
  colours in its own row order and scrambled the types. Every type is
  rendered as its own layer in its own hue (three views), and `221` composites
  pages 1–2 from those pictures by copying, per pixel, the RGB of the
  **darkest-luminance render** (elementwise, int32): identical mesh pixels
  survive, each arbor contributes its type's own shaded colour, and an overlap
  keeps one type's hue instead of a channel-wise blend. The earlier
  `ImageChops.darker` merge took the per-channel minimum, which turned the
  crossing aMe12 / MeVPLo2 arbors into a third, muddy colour (the user's
  report); the replacement leaves **0** blend pixels in the FAFB 5th panel.
  The palette itself is chosen for separation: a farthest-point pick of 14
  dark colours, then a per-group assignment, gated at **within-group CIE76
  dE >= 45** and a deck-wide minimum of **28.1**. The first ramp left
  s-CPDN3d1's grey / navy / olive / olive-green too close; the second still
  paired aMe12's indigo `#393B79` (Lab chroma 40) with MeVPLo2's brown
  `#6F4E37` (19), which read as one muddy tone in their shared panel. aMe12 is
  now **violet `#8E24AA`** (79), and MeVPLo2 — the user asked for a blue —
  is **`#173F8A`** (48.3): the 5th group's closest pair is **46.5** (blue vs
  violet) and the deck floor **28.1** (PRW041–SMP509), both above the 45/25
  gates. The user's rule: one type, one colour. `24` gained
  **`type_color`** — 14 distinct hues in the deck's row order
  (`TYPE_PALETTE`), each gated to be unique and to clear the same
  white-distance test as the group colours, because `50`'s ink classifier must
  still read a single tube as skeleton rather than mesh. `220` draws each type
  layer in its own hue in three views (front, bottom, left); the shipped group
  scene keeps the group hue and the all-types scene stays neutral grey for
  inspection, but the deck uses neither — pages 1–2 are per-type composites in
  `221`. Every page, group pages included, says `Cell colour = its type`
  (`24.type_color`), and the annotations carry the same hues: **page 1 writes
  each type name in its own colour**, and **page 2 carries a 14-name
  `Type colours:` key** in the same hues (python-pptx runs; the previews draw
  the identical runs). The current deck: 32 pages / 98,638,436 B (pages 9–15 are the 500-synapse section, 16–22 its four hub groups, 23–32 the 300-synapse section and group page), and inside
  the pptx all 24 pictures on page 1 hash-match their crops, every present
  type's hue is found in its panel in each volume (75/75 type×volume rows over
  the 24 panels; MeVPLo2 blue in all three), the FAFB 5th panel holds blue
  9,014 px / violet 17,413 px, and s-CPDN3d1's FAFB panel separates DNpe053
  purple 20,444 px / SMP082 olive 7,535 / SMP538 teal 6,670 / SMP517 red
  4,442. Records: `records/2026-11-08_type_mapper-clock-upstream-groups/`,
  `…-group-scenes/`, `…-group-scenes-brain-only/`, `…-group-deck/` (the 11-07
  and 11-05 generations remain as history in their own dated folders).

### 2.82 Per-clock-type top-5 bilateral upstream enrichment (`228`)

`data/clock-upstream-2hop/bilateral/enrichment/` asks the question from the
clock side: for each clock type, which FM-shared bilateral upstream types
carry it, and which of them are **over-represented on that clock type**.

- **Basis** is `10`'s 132 FM-shared edges over 31 clock types (non-clock
  presynaptic, `connection_ratio_adj > 1 %` in both volumes). Mass is the
  FAFB+male-CNS **mean** synapse count, never the sum.
- **Three shares per edge (T, C)**: `share_of_clock_input` = weight(T,C) over
  the clock type's total; `p_T(C)` = weight(T,C) over the upstream type's
  clock-directed total; `b(C)` = the clock type's share of the whole
  bilateral input pool. **enrichment = p_T(C) / b(C)**, with all three
  distributions gated to sum to 1.
- **Top-5 by mass, ranked uniquely** (`13`'s tie-breakers: synapses, then
  enrichment, then `pre_key`): 114 rows over 31 clock types. **20 clock types
  have fewer than 5 FM-shared upstream types**, so the list is usually the
  complete set rather than a cut — **5th-LNv has exactly one** (aMe12).
- **Concentration:** 13 clock types take ≥ 50 % of their bilateral input from
  a single upstream type — 5th-LNv 100 % aMe12, s-CPDN3bd1 76.0 % SMP509,
  APDN3a 75.1 % MeVPaMe1, LNd_CRY+_ITP+ 68.9 % aMe12, DN1a 62.6 % WED092,
  DN2 61.3 % SMP582, l-LNv 61.3 % aMe4, DN1pC 52.3 % aMe9.
- **Preferred targets** (≥ 50 % of the type's clock-directed mass on this one
  clock type, enrichment ≥ 3, ≥ 100 FM-mean synapses): **30 edges**, topped by
  DN1a←WED092 106.3×, DN1pE←SMP501 79.7×, APDN3b←WED184 61.5×, APDN3d←CL070_a
  43.5×, APDN3c←SLP465 34.5×, 5th-LNv←aMe12 30.5×, LNd_CRY+_ITP+←MeVPLo2
  25.6×. The mass condition is stated rather than assumed: most upstream
  types touch only 1–3 clock types, so a single-target type always has
  `p_T(C) = 1` and enrichment alone would call every one of them preferred.
- **The neurons themselves** (`tables/32`): per clock type per dataset the
  top-5 strict bilateral bodies by synapses, with the ipsi/contra split,
  L/R target counts, `clock_type_rank_of_its_type` and
  `rank_within_pre_key`; filtering to `is_leading_cell_of_its_type` gives the
  one-cell-per-type view (373 rows, 203 leading cells).
- **Deduplicated, one row per upstream type** (`tables/34`): the 114 top-5
  rows collapse to **57 unique types**, and those 57 carry **17,092.5 of
  17,744.0 FM-mean synapses = 96.3 %** of the FM-shared pool. Each row keeps
  its clock reach (`clock_types_in_top5` vs `clock_types_shared_total`, mean
  FAFB/MCNS clock targets), its mass over **all** its FM-shared clock edges,
  and `208`'s symmetry of its strict bilateral cells (ipsi = own soma side,
  contra = the other, raw weights, autapses removed, FAFB + male-CNS pooled;
  the 14 hub types are gated to reproduce table `20` cell for cell).
  **Pooled 34,297 ipsi / 21,438 contra = 0.625**, 36 types ipsi-heavier vs 21
  contra-heavier — the opposite of the hub set's 0.936. Most ipsilateral:
  aMe8 0.03, SMP335 0.09, aMe4 0.11; most contralateral: SLP368 5.85, OCG02c
  2.91, MeVPMe12 2.22. `tables/35` holds the per-cell split behind every row.
- **Per-edge symmetry (`tables/36`, `37`)** — the user's five columns:
  upstream type, the clock type the mass lands on, the symmetry factor as the
  **average of the FAFB and male-CNS per-volume factors** (`20`'s
  `mean_dataset_factor`), and ipsi / contra as the **FAFB+MCNS mean of the
  two volumes' raw counts**. 132 rows = the FM-shared edges, none with zero
  bilateral mass; median factor 1.05, range **0.08 (SMP335→DN1pD) to 11.54
  (SLP368→s-CPDN3d3)**, 63 rows ipsi-heavier vs 69 contra-heavier. The
  averaged and pooled factors differ by >10 % on 23 edges, which is why both
  are kept — averaging two ratios lets a small-ipsi volume count as much as
  a large one. `37` adds the per-volume counts and **every** clock type those
  cells contact (1,094 rows over 32 clock types): the FM-shared edges carry
  17,948 of the 28,994 FM-mean clock synapses of the bilateral cells
  (**61.9 %**), so a type's `36` rows do *not* sum to its `34` row — the
  remaining 38 % sits on clock types below the 1 % gate (aMe8: 374 of its
  2,386 FM-mean synapses). Gated to add back up to `34` over the full edge
  set, per volume.
- **Within-clock rank pair (`tables/38`, added 2026-11-05).** Every FM-shared
  edge gets its position in each clock type by **synapses** and by
  **coverage** (distinct target neurons of that clock type, FM mean — the
  same quantity `13`/`29` rank the pan-clock list by; `31` now carries
  `rank_in_clock_by_coverage` beside the synapse and enrichment ranks). 132
  rows over 31 clock types; **the two orders differ on 44 edges.** The three
  hub clocks: 5th-LNv has **one** FM-shared upstream type (aMe12, 287.5 syn,
  2/2 targets, 100 % of its clock input), LNd_CRY+_ITP+ **two** (aMe12 242.0,
  MeVPLo2 109.0 — both 2/2, so the orders agree), DN1pA **six**, where
  coverage promotes DNpe035 (8/8 targets, 91.0 syn) from 5th to **3rd** and
  pushes PRW041 and SMP582 (7/7–8) behind it. Gates: each rank column is a
  unique 1..n permutation per clock type and the synapse order equals `30`.
- Tables `30_top5_upstream_types_by_clock_type.csv`,
  `31_upstream_type_enrichment_all_edges.csv` (the auditable 132-edge basis),
  `32_top5_upstream_cells_by_clock_type.csv`,
  `33_clock_type_enrichment_summary.csv`,
  `34_top5_upstream_types_deduplicated.csv`,
  `35_symmetry_by_cell_deduplicated.csv`,
  `36_edge_symmetry_summary.csv`, `37_edge_symmetry_detail.csv`,
  `38_clock_type_synapse_vs_coverage_rank.csv`.
  Record: `records/2026-11-05_type_mapper-clock-upstream-enrichment/`.

### 2.83 Bilateral upstream summary folder (`231`)

`data/clock-upstream-2hop/bilateral-upstream-summary/` collects the three
result families of the bilateral upstream lane — **clock-target coverage**,
**to-clock output proportion**, **symmetry factor** — plus the cell audit that
explains who is *not* plotted, into one indexed folder with every source cited.

- **One population, one scope** (the user's rule, 2026-11-06): every file
  carries the **14** selected upstream types (the published top-10 plus `205`'s
  hub additions) and counts **only the strict bilateral cells** — the neurons
  that reach a clock type on both sides. At that scope: 68 FM-shared edges,
  109 bilateral neurons in FAFB+male-CNS (55 / 54) plus 25 BANC cells of direct
  support, coverage 6.5–63.0 targets, to-clock share 10.91 % top-10 /
  6.96 % hub additions / 9.94 % all 14, pooled symmetry factor 0.936.
  Unilateral cells, the other 51 FM-shared types and the whole-type columns are
  not in this folder; the published tables that carry them are what the index
  cites.
- **Each hub's upstream types are separated** (`tables/02`,
  `figures/upstream_types_by_hub_bilateral_cells`, from `204`'s `45`): for
  every hub group, the selected types that reach it bilaterally, ranked on the
  synapses they spend there, labelled `in_top10` / `in_hub_top3_shipped` /
  `in_both` with `rank_shipped` (whole-type — what `205` shipped) beside
  `rank_in_hub` (bilateral). **DN1pA** 5 types — SMP285 203.0 (hub top-3),
  SMP523 198.0 and PRW041 95.5 (**top-3 ∩ top-10**), SMP582 93.5, SLP270 86.5
  (top-10 only, 9 % of SLP270's bilateral mass).
  **s-CPDN3d1** 5 — SMP517 263.5 and SMP523 42.5 (**both**), SMP538 66.0 (hub
  top-3), DNpe053 63.0, SMP082 28.5 (top-10 only); the bilateral order drops
  SMP523 from shipped 2nd to 4th. **5th-LNv + LNd_CRY+_ITP+** 2 — aMe12 440.5
  (95 % of its bilateral clock mass) and MeVPLo2 77.0, both hub-only
  additions. **others** 3 — SMP509, AVLP594, AN05B101, top-10 types that reach
  none of the three hubs bilaterally, valued on their whole bilateral output.
  SMP523 appears under both hubs it feeds; the run gates the implied priority
  grouping against `219`'s published `24_upstream_type_groups.csv`.
- **Three ways an artifact gets here**, stated per row of
  `tables/14_sources_index.csv`: *copy* — hash-identical to the published file
  (10 tables incl. `204`'s `43`/`44`/`45`, 10 figures); *projection* — rows
  kept only for the 14 types and
  whole-type columns replaced by the bilateral-cell columns of the same
  published table, with every retained value compared back to its source cell
  and a guard that no outside type or whole-type column survives (tables `04`,
  `05`, `06`, `11`, `12`); *published for this scope* — `204`'s
  `43_top14_coverage_bilateral_cells.csv`,
  `44_pool_share_bilateral_cells.csv` and the page
  `top14_type_coverage_bilateral_cells`, added to the lane script because the
  summary folder must not own measurements the lane scripts own.
- **No new measurement.** Nothing is re-walked here; the scope is a restriction
  of published columns, and `204`'s `43` is gated to reproduce `13`'s bilateral
  columns for the ten types they share.
- **White-background PNGs** (2026-11-07): the lane's pages are transparent for
  slides, so each PNG copy in this folder is composited over white and
  pixel-gated against that composite (`transform = white-bg copy`); SVG, HTML
  and table copies remain byte-identical.
- **`selection_rules.md`** answers "how were the top-10 and the hub upstream
  neurons chosen", written from the records and with every number read back
  from the tables here: §1 the population and the ≥3 / 1 %-gate /
  strict-bilateral definitions (`193`), §2 the FM-shared edge set and what the
  14 carry of it (`202`, `204`'s `44`), §3 the ordinal coverage ranking with the
  tie that made an average rank unable to define the boundary, shown for all 14
  with both the published rank and the within-14 rank (`204`), §4 the per-hub
  top-3-by-synapses rule and the resulting additions aMe12 / MeVPLo2 / SMP285 /
  SMP538 (`205`), §5 what this folder counts and where the excluded cells are
  named (`204`, `230`), §6 the deck grouping (`219`), §7 the to-clock share at
  this scope.
- **The network view is in the folder too** (2026-11-06): `tables/14` is
  `205`'s bilateral-cell matrix and
  `figures/upstream_clock_matrix_bilateral_cells_heatmap.html` renders it
  interactively — 14 × 27, 68 filled cells, 7,481.5 FM-mean synapses,
  transmitter hue with a shared 0–800 shade domain and BANC-direct outlines.
- **Gates** beyond the hash check: the folder's edge set equals `205`'s shipped
  68 network edges, and the matrix page's data fills exactly those 68 cells; `01`'s neuron counts equal `230`'s bilateral cells per
  type; the symmetry rows are exactly the population table's FAFB/male-CNS
  cells; the hub rule re-derived from the published edges reproduces `15`'s
  shipped additions; every projection equals its source cell for cell.
- **Deliberate `AGENTS.md` §3 deviation:** a *cross-run* summary folder (the
  rule normally puts derived data inside one run's folder) — requested
  explicitly. The superseded copy-only generation, which mixed populations and
  scopes, is at `archive/2026-11-06_superseded/172302/`.
- **Figures are one page per question** (5 pairs): coverage of the 14, the
  hub split, the to-clock share, the merged symmetry factor by type, and
  `symmetry_by_neuron_pooled` — the per-neuron symmetry of **both volumes on
  one axis**, plotted as the bounded `contra/(contra+ipsi)` share on 0\u20131
  with types down the axis and each type's median shown as an IQR error bar
  (`208`'s `symmetry_factor_by_neuron_pooled`). It replaced
  `symmetry_by_neuron_per_volume` when the user asked for the FAFB and male-CNS
  panels merged, then lost the log2 axis, gained equal 0.1 ticks (now **0 :
  0.25 : 1**, 2026-11-08), was rotated
  and took the error bars; the two-panel ratio page stays published in the
  lane.
- Files: `README.md` (index + headline numbers), `selection_rules.md`,
  `tables/01`–`19`, `figures/` (`coverage_*`, `cumulative_coverage_*`,
  `upstream_types_by_hub_*`, `upstream_clock_matrix_*`, `output_*`,
  `symmetry_*`, plus three interactive pages: `upstream_clock_network.html`
  (the 14-type → 27-clock FM-shared network, plus the 5 clock types with no
  bilateral upstream as orphan nodes — 46 nodes),
  `upstream_bilateral_sides_network.html` (the L/R concept page) and
  `upstream_clock_matrix_bilateral_cells_heatmap.html`; PNG + SVG for the
  matplotlib pages), `manifest.json`. The cumulative pair (`tables/15`/`16` + their two pages)
  carries the union-based coverage curves: the 14 selected types end at
  196/242 FAFB and 208/245 male-CNS clock neurons, every gated bilateral type
  at 223/242 and 239/245. **2026-11-08:** the 14-type page's axes height is
  halved and a types-count page joins it
  (`figures/cumulative_coverage_top14_types`, from `204`'s `49`), unioning clock
  **types** instead of neurons — 27/31 in both volumes, same half-height axes;
  `figures/cumulative_coverage_all_gated_types` (from `204`'s `50`) does the
  same for the all-gated population, ending 32/32. All cumulative lines now use
  alpha 0.68 with no per-step markers.
  Record: `records/2026-11-08_type_mapper-clock-upstream-bilateral-summary/`
  (earlier generations `…-11-07/`, `…-11-06/`).

### 2.84 Clock → the 14 bilateral upstream types, reverse lane (`236`)

`data/clock-upstream-2hop/bilateral/clock_to_upstream/` is the mirror of the
upstream→clock lane: **clock types presynaptic to the 14 selected upstream
types** (`204`'s `43`), at the same >=3-synapse and >1 % adjusted-ratio gate
(denominator = the upstream/post type's full >=3 incoming mass). Bilateral is
measured on the **receiving** side (the user's clarification): an upstream type
receives bilateral clock feedback when its L and R cells both get clock input.
`tables/01` per-volume edges (`bilateral_receiving`), `02` the per-upstream-type
receiving summary (`receives_bilateral`), `03` the FAFB+MCNS shared edges.
Per volume: FAFB **31** edges / 27 bilateral-receiving, **9/9** receiving types
bilateral; male-CNS **27** / 26, **8/8**; BANC **20** / 13, **5/6** (SMP517
R-only). **FM-shared 21** edges over 8 of the 14 types, **20 bilateral-receiving
in both volumes** (only DN2→SMP523 is FAFB-R-only). Strongest FM-shared:
DN1pD→SMP285 525.5, s-CPDN3c2→SMP285 355.5, s-CPDN3d1→SMP285 283.0,
s-CPDN3d1→SMP523 193.0 (~22 % adj). Six types receive no FM-shared clock input
at the gate: AN05B101, DNpe053, MeVPLo2, PRW041, SMP082, aMe12. So the feedback is
essentially bilateral at the receiving upstream type, even though only ~a third
of individual clock neurons are themselves bilateral.
`figures/clock_to_upstream_FMshared_network.html` draws it in the `205` grammar:
clock sources (palette) → the 14 upstream targets (grey), edge hue = presynaptic
clock NT, solid = BANC direct / dashed = FAFB+MCNS only, width/alpha = F/M mean
synapses; the 6 unreached upstream types are orphan grey nodes (28 nodes / 21
edges). `figures/clock_upstream_combined_network.html` merges feedforward
(upstream→clock, 68) + feedback (clock→upstream, 21) = **89 edges / 43 nodes**;
upstream types that receive clock feedback (the target of a clock→upstream
edge) are **yellow** — AVLP594, SLP270, SMP285, SMP509, SMP517, SMP523, SMP538,
SMP582 — other upstream grey, clock palette. (Colouring simplified on
2026-11-08: it no longer marks reciprocal loops, only clock-input receipt.)
**Per-dataset hover, FM-only (2026-11-08):** all three networks (forward `205`,
reverse and combined `236`, plus the summary copy) use `202.render(fm_only=True)`:
**no BANC** anywhere (node hover shows only FAFB/MCNS native name + cell count or
roster size; edge labels and legend drop BANC), **all edges solid**, and **every
edge carries the per-dataset triple** — `FAFB <syn> [<NT>] conn X% / adj Y%;
MCNS <syn> [<NT>] conn X% / adj Y%` from `202.nt_by_dataset()` (majority
canonical NT) and `202.attach_connection_ratios()`. **Ratio definitions:** `conn`
is the plain connection ratio, edge mass / the post type's **threshold-free**
incoming mass (every pair, weight ≥ 1 — DROCAT's `connection_ratio` basis);
`adj` is the same edge mass / the post type's **≥3** incoming mass (the lane's
gate definition). The plain denominator contains the adjusted one, so **adj ≥
conn by construction** — gated on every edge (132 FM edges, both volumes; min
adj − conn 0.0023 FAFB / 0.0015 MCNS). The earlier tooltip's `Ratio` field was
the FAFB *adjusted* ratio, not a connection ratio, which is why it could read
above `Ratio (adj)` (the F/M mean); it now holds the mean plain connection
ratio. Forward targets also carry L/R counts. Verified: 0 BANC node/edge
entries, 0 dashed edges, and 68/21/89/68 edge labels all with FAFB+MCNS
syn+NT+conn+adj, no NaN. **Default metric = adjusted ratio** on every network
page (202's family/hub pages, forward `205`, reverse and combined `236`, and
the summary copy): `currentMetric` and the metric selector are seeded to
`ratio_adj`, re-asserted after a saved layout restores, and the line opacity is
binned 1-5 % / 5-10 % / >10 % to match the third legend group (1-5 % light,
5-10 % mid, >10 % full); the synapse-strength metric remains selectable.
**Three vispath fixes shipped 2026-11-08:** (1) the embedded Cytoscape's
`findEndpoints` projected a straight edge's arrow from the node centers even
when both endpoints are manual, so every anchored edge's arrowhead rotated (up
to 9.9° measured) and detached from its line — the vendored bundle is patched at
export to project from the manual endpoint (0° over all 68 edges; DROCAT
`b1174c7c`); (2) the geometry panel's X/Y fields act as display seeds rather than
a live move command, so a size edit no longer snaps a node back after a
drag/nudge/align (a genuine X/Y edit still moves it; `b1174c7c`); (3) restoring
an exported layout no longer overwrites the current **adj-ratio alpha** with the
layout's saved synapse-count `baseOpacity` — `edge_alpha` is re-asserted after
the saved edge styles, and its stored base is refreshed so highlight/unselect
cannot reintroduce the stale value (DROCAT `f5afdd4e`). Verified: a synthetic
layout with 0.35 on every edge renders every edge at its adj-bin alpha (68/68
forward, 21/21 reverse, 89/89 combined), including after a highlight cycle.
Record: `records/2026-11-08_type_mapper-clock-to-upstream-bilateral/`.

### 2.85 The 12-type >500-synapse bilateral summary and deck section (`257`–`260`)

The FM-shared pool has **12 upstream types with `synapses_fm_mean > 500`**:
SMP082 1,139.5, SMP517 1,076.5, aMe4 1,056.0, SLP270 997.5, SMP523 823.0,
SMP509 691.0, MeVPaMe1 649.0, aMe12 581.5, MeVPMe12 550.0, AN05B101 536.0,
DNpe053 522.0, AVLP594 505.5. They carry **58 FM-shared edges / 27 clock
types**; on strict bilateral cells they are **56 FAFB + 52 MCNS cells** plus
**24 BANC support cells**. Three are outside the shipped 14 (aMe4, MeVPaMe1,
MeVPMe12); five shipped types are below 500 and drop (SMP582, PRW041, SMP538,
MeVPLo2, SMP285). Selection is whole-type; every summary value is the
strict-bilateral-cell scope, the same as the 14 folder.

- **`selection_500/` (`257`)**: `tables/01_selection.csv` (rank by syn,
  F/M/mean synapses, coverage rank, targets, clock types, cells/sides,
  shipped-14 flag), `02_membership.csv` (the strict cells), `03_edge_scopes.csv`
  (the 58 edges), `04_type_volume.csv`, `05_clock_types.csv`,
  `06_type_colors.csv` (nine shipped hues kept; aMe4 `#FF1493`, MeVPaMe1
  `#8C564B`, MeVPMe12 `#00CED1`; floor 31.6 CIE76). Gate: 12 / 58 / 27 /
  56+52+24.
- **`data/clock-upstream-2hop/bilateral-upstream-500synpases/` (`258`,
  `260`)**: the parallel 12-type summary, same table/figure grammar (20 CSVs including the audit; 22 figure files including four interactive pages) and
  strict-cell scope. Projects coverage/edges/matrix/sides from `41`; computes
  output, symmetry and the cell audit for all 12 with the 204/208/230
  functions (9 shared types gate against the 14 values; 3 new types computed);
  keeps the all-gated cumulative as copied context. Results: **199/242 FAFB +
  212/245 MCNS** cumulative clock neurons (types added greedily by newly covered clock neurons), **27/31 FAFB + 27/31 MCNS** clock
  types, **108 strict cells**, **7.30 %** pooled to-clock share, symmetry
  **0.867** contra/ipsi. `260` adds the 12×27 bilateral-cell heatmap, the
  12→27 FM-shared network (58 edges / 44 nodes including 5 orphan clocks), the
  reverse clock→12-upstream network (10 edges / 22 nodes; 7 upstream types
  receive no FM-shared feedback) and the 12-type left/right concept page.
- **Scenes (`259`)**: one 12-layer type scene per volume (coverage-rank order,
  shared camera) plus a brain-only variant for MCNS/BANC; profiles in
  `selection_500/scenes/profiles_<VOL>.json` (FAFB reuses its brain-only set).
  BANC renders 10 types (SMP082 and aMe12 have no BANC cell).
- **Deck (`221`)**: pages **9–15** appended after the shipped 14 pages:
  9 all-12 overview front+bottom, 10–11 per-type rows (8 + 4), 12 counts,
  13–15 the same three pages as full-mesh crops. Row notes carry the FM-mean
  synapses and published coverage rank; `†` marks the three types not in the
  shipped 14; mesh pages draw the VNC only for AN05B101/DNpe053. **Pages
  16–22 add the 12-type hub groups in the 14-type grammar**: 16 group overview
  (DN1pA, s-CPDN3d1, 5th-LNv+LNd_CRY+_ITP++l-LNv, Other; one composite panel
  per volume, front/bottom), 17–18 per-type rows (8 + 4), 19 counts with a
  group subtotal, 20–22 the same as full-mesh crops. **Pages 23–32 append
  the 20-type >300 section and its group page** (all-20 overview, per-type 8 + 8 + 4, counts and
  full-mesh copies; 236 crops; page 32 adds 24 group crops). 901 crops; 32 pages / 98,638,436 B; pages
  1–4 and 6–22 stay picture-identical; page 5's syn column now reads
  F / M / B, matching its header (the old build printed M / F / B).
  Records: `records/2026-11-16_type_mapper-clock-upstream-500-selection/`,
  `…-500-summary/`, `…-500-scenes/`, `…-500-pages/`,
  `…-group-deck/`.

### 2.86 The 20-type >300-synapse bilateral summary (`297`–`300`)

The parallel 300-synapse cut of the same FM-shared pool: **20 upstream types
with `synapses_fm_mean > 300`** (the 12 above 500 plus aMe9, SMP373, aMe8,
MeVP15, SMP582, SMP338, SMP161, PRW041). They carry **75 FM-shared edges /
29 clock types**; on strict bilateral cells **92 FAFB + 96 MCNS** plus **41
BANC**. Nine are outside the shipped 14 (the three >500 newcomers plus aMe9,
aMe8, MeVP15, SMP373, SMP338, SMP161); the shipped types below 300 are
SMP538, MeVPLo2 and SMP285. Selection is whole-type; summary values are the
strict-bilateral-cell scope, exactly as in §2.85.

- **`selection_300/` (`297`)**: the same six tables as `selection_500/`;
  20 / 75 / 29 / 92+96+41; **Bokeh Category20's 10 dark hues in two rounds**:
  the 10 Other-clock types take one full round, the other 10 a second round
  with aMe12 green `#2ca02c`, aMe4 orange `#ff7f0e` and MeVPMe12 purple
  `#9467bd`. Hues repeat only across the two rounds, never inside a group.
  Within-group CIE76 minima: DN1pA **59.9**, s-CPDN3d1 **28.5**, LNv/LNd
  **100.6**, Other **27.7**; global uniqueness is intentionally not claimed.
- **`data/clock-upstream-2hop/bilateral-upstream-300synpases/` (`298`)**:
  the complete parallel folder — 20 tables (including the cell audit and
  population) and **22 figures** (the same six static pages plus their SVG
  twins, two copied all-gated pages, the 20×29 heatmap, the two networks and
  the sides page). Results: **207/242 FAFB + 218/245 MCNS** cumulative clock
  neurons, **29/31 + 29/31** clock types, **188 strict cells**, **9.57 %**
  pooled to-clock share, symmetry **0.577** contra/ipsi. `300` adds the
  interactive pages: 20×29 heatmap, 20→27 clock network (75 edges / 52 nodes
  including 5 orphan clocks), reverse clock→upstream network (14 edges / 32
  nodes; 14 no-feedback upstreams hidden) and the 20-type left/right concept
  page. Both networks now use the user's saved **20-type** layouts
  (`user_data/network_layouts/clock_upstream_20type_{forward,reverse}_layout.json`):
  all 52 / 32 positions and the saved zoom/pan, with the current Category20
  colours, font 16, node 60, 120×40 ellipses, feedback `#66BBE5` /
  no-feedback `#CCCCCC` (reverse: 14 no-feedback upstreams hidden).
- **Scenes (`299`)**: one 20-layer scene per volume, coverage-rank order,
  shared camera; FAFB 20/92 cells, MCNS 20/96, BANC 16/41 (PRW041, SMP082,
  SMP338, aMe12 have no BANC cell), plus brain-only MCNS/BANC variants.
- **Intra-type contralateral (`304`)**: `intra_type/` — direct same-type pairs
  at ≥3 synapses, all neurons of the type. **10/20** types have contralateral
  same-type connections in both FAFB and MCNS; **6/20** have none in either.
  FAFB 43/156 pairs and 456/1,251 synapses are contralateral; MCNS 51/128
  pairs and 963/1,893 synapses. Tables `01` per type×volume, `02` the FM view,
  `03` volume totals; record `records/2026-11-17_type_mapper-clock-upstream-300-intra-type/`.
- **GNG site distribution (`308`)**: `gng_site_distribution/` answers
  whether PRW041 and SMP582 mainly receive input in the gnathal ganglion,
  MCNS + FAFB only. FAFB uses the raw synapse table (pre sites from
  `pre_x/y/z`, post sites from `post_x/y/z`) and the FLYWIRE-transformed
  ROI meshes; MCNS uses the ROI count table (`CentralBrain - GNG` is the
  central-brain remainder). All annotated cells: PRW041 (FAFB native
  CB1230) **21/1,138** FAFB + **63/2,377** MCNS postsynaptic sites in GNG
  (**1.85% / 2.65%**), pre **1/2,365** + **1/2,128**; SMP582 **0/1,213** +
  **0/2,537** post, **0/1,657** + **0/1,520** pre. The 300 strict subset
  gives FAFB PRW041 **4/639** post (0.63%). GNG is input-biased for
  PRW041 but a small minority of input; SMP582 has no GNG sites. Tables
  `01`–`05` (cell, type/scope, coarse region, FAFB fine ROI, MCNS
  ROI rows), figure `fig1_gng_site_share.png|svg`; record
  `records/2026-11-18_type_mapper-gng-site-distribution/`.
- **Pre/post DV skeletons (`309`)**: `pre_post_dv/` draws the four
  volume×type scenes as DROCAT line skeletons with presynaptic sites
  (orange diamonds) and postsynaptic sites (blue circles), in lateral
  DV–AP and frontal LR–DV views; the GNG mesh is purple. FAFB uses the
  local raw synapse table; MCNS uses NeuPrint `male-cns:v1.0` `Synapse`
  nodes (`bodyId` owner, `type`, `location.coordinates`), fetched per
  cell and cached, then injected into `synapse_mode='pre_post'`.
  Counts: FAFB 2,365/1,138 (PRW041), 1,657/1,213 (SMP582); MCNS
  2,128/2,377, 1,520/2,537. Four interactive scenes, a four-row
  composite with 50-bin DV profiles, site counts/coordinates and
  manifest in the folder; record
  `records/2026-11-18_type_mapper-pre-post-dv-skeleton/`.
- **Coverage + intra-type (`310`)**: `coverage_intra_type/` merges the
  20-type coverage order with the `304` intra-type contralateral counts.
  Intra-type uses all neurons of the type (not the strict subset);
  FAFB/MCNS columns are the FM view, BANC is additional support. FM
  pattern: **10 both, 1 FAFB-only (SMP517), 3 MCNS-only (SMP509,
  SMP082, SMP161), 6 none**; **8 all three**, **15 any**, **SMP523
  BANC-only**. SMP082, SMP338 and aMe12 have no BANC neurons (`no
  cells`). Output `coverage_intra_type/01_coverage_with_intra_type.csv`
  (25 columns incl. neuron counts, pairs/synapses, shares, all-three/
  any/BANC-only flags); record
  `records/2026-11-18_type_mapper-coverage-intra-type-table/`.
- **Single-cell distributions (`311`)**: `neuron_distributions/` plots one
  point per strict bilateral cell for the 20 types, FAFB+MCNS only (188
  cells: 92 F + 96 M; 4–35 per type; BANC has no per-cell synapse field in
  `17`). Coverage is `12.clock_targets` (distinct clock neurons with ≥3
  synapses): median **16**, IQR 9–26, range 2–78. Synapses are
  `17.to_clock_synapses` (all synapses onto clock neurons, including sub-3
  contacts; not total outgoing and not the strict ≥3 sum): median **160.5**,
  IQR 82–257, range 13–846. The two rankings differ, so each page is sorted
  by its own type median (SLP270 leads both 68 / 632; aMe8 is second in
  synapses but sixth in coverage). Two tables, two PNG/SVG pairs, README
  and manifest; record
  `records/2026-11-19_type_mapper-neuron-distributions/`.
- **Greedy coverage copy (`321`)**: `coverage_greedy/` is a labeled copy
  of the cumulative coverage ordered by the largest **newly uncovered**
  clock-neuron set at each step (the greedy walk already stored in
  `15_cumulative_coverage_top20.csv` by `298`), not by each type's own
  coverage. Greedy order: SLP270, SMP509, DNpe053, SMP082, AN05B101,
  SMP582, aMe4, SMP517, AVLP594, aMe12, aMe8, SMP523, MeVPaMe1, aMe9,
  SMP373, SMP338, SMP161, PRW041, MeVPMe12, MeVP15; first 13 steps add
  ≥1 neuron (final 207/242 FAFB, 218/245 MCNS), last 7 add none. Figure,
  `tables/01_greedy_coverage_order.csv` (new F/M/mean, cumulative,
  type-coverage rank and shifts) and manifest in the subfolder; original
  SVG untouched. Record
  `records/2026-11-23_type_mapper-cumulative-coverage-greedy/`.
- **Upstream expansion deck (`313`/`314`/`317`)**: five A4 pages expanding
  pages 29–31. Pages 1–2: PRW041 and SMP582 pre/post sites on their
  skeletons, front view, merged/presynaptic/postsynaptic, MCNS and FAFB
  separate (12 images); full brain mesh, no VNC, FAFB mesh #FF7F0E, MCNS
  #1F77B4; GNG purple. Pages 3–4: the same PRW041 and SMP582 scenes with
  the **PRW (prow) mesh purple instead of GNG** (12 `_prw` images from
  `317`) — the input just dorsal to GNG arrives in PRW/FLA, not GNG.
  Page 5: MeVPMe12 contralateral intra-type connections,
  front/bottom, full brain mesh (no VNC), L skeleton pink `#CC79A7` and
  R green `#009E73`, only the paired contralateral synapses drawn at
  their midpoints in one colour `#333333` (4 images; 8/111 MCNS, 7/43
  FAFB directional pairs/synapses). Site size 5.5 on pages 1–4;
  pre `#E69F00`, post `#0072B2`. Deck
  `figures/type_mapper-clock-upstream-expansion.pptx` (5 slides, 6/6/6/6/4
  pictures, every embedded image hash matches its source; pages 1–2
  images byte-identical to the 3-slide generation); images,
  counts and pair table under
  `figures/type_mapper-clock-upstream-expansion/`; records
  `records/2026-11-19_type_mapper-clock-upstream-expansion/` and
  `records/2026-11-20_type_mapper-expansion-prw-pages/`.
- **Deck (`221`)**: pages **23–32** append the 20-type >300 section and its group page (all-20
  overview, per-type 8 + 8 + 4, counts, and the full-mesh copies); the deck
  is now **32 pages / 98,638,436 B**, with a cell-level gate that refuses a
  plotted neuron unless `01_bilateral_neurons` gives it both L and R targets
  of the same clock type (92 FAFB + 96 MCNS + 41 BANC strict cells).
- Records: `records/2026-11-16_type_mapper-clock-upstream-300-selection/`,
  `…-300-summary/`, `…-300-scenes/`, `…-300-pages/`.

### `data/clock-paths-32types/aMe12-masking/` — aMe12-anchored paths (188)

`analysis/188_ame12_masking_paths.py` re-reads the stored 32-type lanes and
keeps every path containing **aMe12**, the cholinergic relay anchored by the
user's **VT-Kir aMe12 + pan-clock** morning-startle experiment. **19,074**
aMe12 paths; **3,616 strict all-E** (every edge ACh/Glut); **7,024
E-compatible** (all known edges E, unresolved early edges allowed); **9,455
mixed E/I**. FAFB R7/R8 **7,945 aMe12 / 3,470 strict**; R1-6 **44 / 25**;
photo→DN **257 / 99 strict / 108 E-compatible** (DNc 80 strict, DNd 19).
Shared E-compatible: R7/R8 **2,204**, R1-6 **34**, photo→clock **606**,
photo→DN **155**, DNpe **14**. **MCNS R7/R8 is 0 strict / 6,838 mixed**
because its R7p/R8p edge is annotated histaminergic; the MCNS and FAFB signs
must not be pooled for an all-E claim. Strict families: LNd_CRY+_ITP+ **927**,
l-CPDN3 **600**, DN1a **580**, s-LNv **287**, l-LNv **84**, 5th-LNv **30**
(R1-6 5th-LNv 25). DNpe033/048: **18 paths / 14 E-compatible**. Type-level
inventory, **not a continuous bodyId path**; the Phase-3 bodyId run is the
continuity check. Full per-path tables live in the ignored
`data/processed/clock_ame12_paths/`; the compact tables and README are in the
deliverable. Record:
`records/2026-11-02_type_mapper-ame12-masking-paths/`. **Glut=I correction
(191):** these strict counts treat glutamate as E; under Glut=I only **294 /
19,074** aMe12 paths are strict ACh-only (**995** E-compatible).

### `data/clock-paths-32types/aMe12-masking/leg-circuit/` — descending to leg (189)

`analysis/189_ame12_descending_to_leg.py` extends the aMe12/photo→clock→DN
inventory to the VNC output side. FAFB is brain-only; MCNS and BANC provide
the VNC. **316** FM-shared `(photo source, first clock, DN family)` triples
(**158** BANC-supported, **158** conserved_all). MCNS DN→leg-MN: **8,164**
bodyId edges / **2,674** type pairs (**2,691** unique); **676** BANC-supported type pairs.
BANC-supported family leaders: DNg **DNg105→Tr flexor**, DNge
**DNge079→Tr flexor**, DNp **DNp10→ltm1-tibia**, DN_other
**DNa14→ltm1-tibia**, DNpe **DNpe045→ltm1-tibia**, DNd
**DNd05→Tr flexor**. Exact MCNS clock→DN→leg-MN: **41 type routes / 10
clock-family pairs**; **26** have BANC clock→DN, **1** has BANC DN→MN, and
**0** have both. GF/DNp01→TTMn is **90 MCNS / 74 BANC**, but there is **no
direct clock→DNp01** edge. The exact clock→DN link to the BANC-supported
leg-MN-driving DNs is missing from the **direct** 1 % edges; the typed
multi-hop follow-up (**190**) found **41,472** paths and **6,138**
BANC-supported chains, so the direct-edge result is depth-1 only. Record:
`records/2026-11-02_type_mapper-ame12-descending-leg/`.

### `data/clock-paths-32types/aMe12-masking/leg-circuit/typed-multihop/` — typed multi-hop (190)

`analysis/190_ame12_typed_multihop_to_leg.py` used DROCAT's typed lane
(type-pruned, strongest-first top-100 per pair, per-pair scope, simple
revisit, ≥3 synapses, >1 % exact) on MCNS: **32 clock labels × 14
BANC-supported DN targets**. 448 pairs (400 certified, 34 exhausted, 14
no_path), 0 phantoms, `time_capped=false`, `filter_complete=true`.
**41,472 paths / 41,459 multi-hop; 19,323 strict all-E under Glut=E; 19,676
E-compatible; 961,668 path×MN rows; 9,641 chains; 6,138 BANC-supported
chains; 30,928 unique paths with BANC DN→MN support; 31 clocks, 10 DNs, 32
leg-MN types.** Top chains: **DN1pA→DNge035→leg MNs** (77 strict all-E under
Glut=E, 6–7 hops), **5th-LNv→DNge035** (73), **l-CPDN3→DNg74_b** (strict
all-E under Glut=E). The direct-edge `189` result is depth-1 only. Type-level
paths validated by layered bodyId reachability, not bodyId witness rows; BANC
support is the DN→MN leg, not a BANC clock→DN path. **Glut=I correction
(191):** only **490 / 41,472** typed paths are strict ACh-only; **8,552**
all-ACh composite type pairs survive; the top DNg105/DNge079/DNg93/DNg74_b
chains are GABAergic and not all-E. Full path/chain tables in
`data/processed/clock_network_32types_paths/clock_to_legDN_typed_v1/MCNS/summary/`;
raw typed run in the sibling `{discovery,production}/`. Record:
`records/2026-11-02_type_mapper-ame12-typed-multihop-leg/`.

### `data/clock-paths-32types/aMe12-masking/glut-inhibitory/` — Glut=I summary (191)

`analysis/191_glut_i_circuit_summary.py` re-scores all three legs with
**E=ACh only; I=Glut/GABA/Hist**. **aMe12 photo→clock:** 19,074 paths,
**294 strict ACh-only**, 995 E-compatible, 17,728 mixed. **Typed clock→DN:**
41,472 paths, **490 strict ACh-only**, 505 E-compatible, 40,937 mixed.
**BANC-supported DN→MN:** 676 type pairs; DN NT **108 ACh / 19 GABA / 12
Glut / 1 unclear**. **All-ACh composite:** **8,552 type-level pairs** across
**6 clocks, 4 ACh DNs, 25 MNs** (5th-LNv→DNge049 **108**;
LNd_CRY+_ITP+→DNge035 **60**; l-CPDN3→DNg100 **42**; LNd_CRY-→DNge035
**24**). The dominant circuit is mixed/inhibitory; most BANC-supported DNs
are GABA/Glut, so the final leg is inhibitory. Full tables in
`data/processed/clock_ame12_glutI/`. Record:
`records/2026-11-02_type_mapper-ame12-glut-inhibitory/`.

### `data/clock-paths-32types/aMe12-masking/all-photo-clock-MN/` — all-photo circuit (192)

`analysis/192_all_photo_clock_MN_paths.py` removes the aMe12 filter and
composes the FM-shared photo→clock lanes (photo + OCG) with the typed
MCNS clock→DN→MN chains under Glut=I. **2,747** photo→clock paths:
**671 aMe12 / 2,076 non-aMe12**; 4 strict ACh-only (all OCG02c), 314
E-compatible, 2,428 mixed. **6,138** BANC-supported clock→DN→MN chains;
**538,560** composite type-level rows: **132,858 aMe12 / 405,702
non-aMe12**; **0 strict ACh-only** end-to-end. Top non-aMe12 circuits:
R1-6→L3→Dm20→MeVPMe12→aMe3→aMe8→s-CPDN3a2 (96 photo paths) → DNg100/
DNg105/DNg93/DNg74_a → leg MNs; R1-6→s-CPDN3d3 (84). Top non-aMe12
relays: L3 527, PS280 485, MeVC5 481, aMe8 467, MeVP14 334, Cm31b 301.
The `191` 8,552 all-ACh subset uses the native FAFB aMe12 lane, not this
shared photo lane. Full composite in
`data/processed/clock_ame12_glutI/all_photo_clock_MN_composite.csv`. Record:
`records/2026-11-02_type_mapper-photo-clock-MN/`. **Rule 1:** clock and
premotor I/E are annotation only, not filters; the connectivity summary is
`08_connectivity_summary.csv` — **2,747** photo→clock paths (671 aMe12 /
2,076 non-aMe12), **6,138** BANC clock→DN→MN chains, **538,560** composite
rows (132,858 / 405,702). **By clock type:** `09_by_clock_summary.csv`
(32 rows; per-clock photo×chain combos sum to 538,560; 41,472 typed
clock→DN paths; 31 clocks pair with the same 198 BANC chains; l-LNv has 27
photo paths, 0 typed clock→DN paths and 0 chains; aMe12 is a minority of
photo input in all 32 clocks).

### `data/clock-paths-32types/aMe12-masking/shared-leg-network/` — shared DN/leg-MN block (194)

`analysis/194_shared_leg_network.py` intersects the BANC-supported
clock→DN→MN chain sets over the **31** clocks with typed output. The
shared block is **10 DNs × 32 leg MNs / 198 BANC pairs**; every one of the
31 clocks reaches all 10 DNs and all 32 MNs. It carries **30,928** typed
clock→DN paths, **1,295** MCNS DN→MN bodyId pairs and **41,642 BANC
synapses**. **29 / 32** MNs receive from ≥2 DNs; **3** from all 10
(Ti extensor, Tergotr., Sternotrochanter); **3** have one DN input
(MNhl60←DNg93, MNml78←DNg100, Ta depressor MN←DNg74_b). DN NT: **6 GABA
/ 4 ACh**. aMe12 and non-aMe12 photo routes both reach the full block
(30 shared clocks; non-aMe12 reaches 32). **l-LNv** has 27 photo paths
but no typed clock→DN path and is input-only. The vispath page
`figures/shared_leg_photo_clock_DN_MN_summary_network.html` has **85
nodes / 785 edges** in four pinned layers — 11 photo sources → 32 clocks
→ 10 shared DNs → 32 shared leg MNs — with **277** photo→clock (2,747
paths; 1–9 hops), **310** clock→DN (30,928; 2–8 hops) and **198** DN→MN
edges. Edge width = connection count; style = median hop band (solid ≤5,
dashed 6–7, dotted ≥8); groups: Photo / Clock / Shared DN / Shared leg
MN. Preview `figures/..._preview.png` (1800×1250). Tables `01`–`09`;
README and manifest in the folder. Record:
`records/2026-11-02_type_mapper-shared-leg-network/`.

### `data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/` — excitatory output (195)

`analysis/195_shared_leg_excitatory_network.py` keeps only the **ACh
DN→MN output**: the filter is the DN (premotor) NT under Glut=I, and
**MN transmitters are ignored** (no MN NT column is read; all 25 MNs are
kept regardless of their own transmitter). **4 ACh DNs — DNg100,
DNge035, DNge049, DNp10 — and 25 shared leg MNs**, **61 BANC pairs**.
All **31** clocks reach all 4 ACh DNs; **12,328** typed clock→DN paths,
**350** MCNS bodyId pairs, **6,601 BANC synapses**, **6,173 MCNS
synapses**. **20/25** MNs receive from ≥2 ACh DNs; **3** from all 4
(Ti extensor, Tergotr., Sternotrochanter); **5** single-DN
(MNml78/Sternal adductor←DNg100; Ta levator/ltm/ltm2-femur←DNp10). The
page `figures/shared_leg_excitatory_output_network.html` has **71 nodes /
454 edges** (11 photo sources, 31 clocks, 4 ACh DNs, 25 MNs; 269
photo→clock, 124 clock→DN, 61 DN→MN) in four pinned layers; groups:
Photo / Clock / Excitatory DN / Shared leg MN. **Strict all-hop ACh-only
= 0** (4 strict photo paths; 77 strict clock→DN paths across 6 clocks;
no intersection; the zero is from the clock→DN leg, not the MN
transmitter). Strict core `10_strict_ACh_subset.csv`; check
`11_strict_all_hop_check.csv`; summary records
`MN_NT_used_in_E_filter = none (DN NT only)`. Preview
`figures/..._preview.png` (1800×1250). Tables `01`–`11`; README and
manifest in the folder. Record:
`records/2026-11-02_type_mapper-shared-leg-excitatory/`.

### `…/shared-leg-excitatory-network/strict-ACh-clock-DN/` — strict path view (196)

`analysis/196_strict_ACh_clock_DN_network.py` visualizes `195`'s **77
strict ACh-only typed clock→DN paths**: **15 pairs / 6 clocks / 4 ACh
DNs**, hops **4–7** (median 6; 1/8/65/3 at 4/5/6/7). Clock totals
LNd_CRY+ 28, 5th-LNv 16, l-CPDN3 13, LNd_CRY+_ITP+ 11, LNd_CRY- 6,
LPN 3; DN totals DNg100 29, DNge035 23, DNge049 22, DNp10 3. The 77
complete paths expand to **115 nodes / 169 unique edges / 105
non-clock relay types** (plus clock relays LNd_CRY+/LNd_CRY-); top
relays SMP470 22, CB0244 21, SMP315 19, LNd_CRY+ 17, pC1_15c 14. The
summary page `figures/strict_ACh_clock_DN_summary_network.html` has
**10 nodes / 15 edges**, crossing-minimised, labels outside, edge width
= path count, banner “77 strict ACh-only paths · 6 clocks · 4 ACh DNs ·
15 clock→DN pairs · hops 4–7”, hover counts/hops/best ratio. Preview
`figures/..._preview.png` (1800×1250). The 115-node relay page was
generated but not kept (dagre hairball); full path/relay data in
`02_strict_paths.csv`, `03_relay_usage.csv`, `06_relay_nodes.csv`,
`07_relay_edges.csv`. Tables `01`–`09`; README and manifest in the
folder. Record:
`records/2026-11-02_type_mapper-strict-ACh-clock-DN/`.

### `…/strict-ACh-clock-DN/direct/` — direct conservation view (197)

`analysis/197_strict_ACh_DN_MN_conservation_network.py` removes the hop
nodes and groups the 25 MNs into **5 leg-MN classes** (Coxa/thorax 10,
Femur 2, Tibia 4, Tarsus 1, Unassigned 8): **6 clocks → 4 ACh DNs → 5
classes**, **15 nodes / 31 edges**. **15 dashed clock→DN edges** carry the
77 strict ACh paths; no on-edge hop labels — the legend summarizes 4–6
hop (one pair 7), and per-pair values are in table 03/hover; width =
strict paths. **16 solid
DN→class edges** aggregate **direct MCNS DN→MN bodyId edges** (no
intermediate layer; width = MCNS bodyId pairs; 350 total; 6,601 BANC
synapses); class nodes are visual aggregation only. Conservation from the
1% clock→DN type graphs, **gated 15/15**: every clock→DN pair is
**FAFB+MCNS+BANC** (shortest hops FAFB 3–4 / MCNS 4–5 / BANC 3–5; teal);
DN→class is **MCNS+BANC** (FAFB no leg MN; amber). **MN transmitters
ignored**; DN NT must be ACh. Page
`figures/strict_ACh_clock_DN_legMNclasses_conservation_network.html`:
labels outside, on-edge `hop` labels, conservation legend, groups 6/4/5,
edge groups 15/16; hover card bottom-right; preview
`figures/..._preview.png` (1800×1250). Tables `01`–`09`; class map
`07_leg_MN_classes.csv`; gate `08_conservation_gate.csv`; README and
manifest in the folder. Record:
`records/2026-11-02_type_mapper-strict-ACh-DN-MN-conservation/`.

### `data/clock-paths-32types/clock-to-MN_all-excitatory/` — standalone package (200)

`analysis/200_clock_to_MN_all_excitatory_package.py` copies the `197`
class-grouped network into a self-contained deliverable (copy, not move;
`197` stays canonical). **15 nodes / 31 edges**: **6 clocks → 4 ACh DNs →
5 leg-MN classes**; **15 dashed clock→DN edges** with no on-edge hop labels
(legend summarizes 4–6 hop; one pair 7; per-pair values in table 03;
77 strict ACh paths); **16 solid DN→class edges** aggregating direct
MCNS DN→MN bodyId edges (350 MCNS bodyId pairs; 6,601 BANC synapses); 25
MN types (Coxa/thorax 10, Femur 2, Tibia 4, Tarsus 1, Unassigned 8).
Clock→DN conservation gate **15/15 PASS** (FAFB+MCNS+BANC 1% type graphs;
shortest hops 3–5); DN→class MCNS+BANC (FAFB no leg MN). Tables `01`–`09`
plus `10_strict_paths.csv` (77); page
`figures/clock-to-MN_all-excitatory_network.html` and preview; the page
title and localStorage key are patched for independence; `manifest.json`
hashes every packaged file. **Additional superclass × hop-layer view:**
`figures/clock-to-MN_all-excitatory_superclass-hop_network.html`
(24 nodes / 42 edges; 6 clocks + 14 H1–H6 class-layer nodes + 4 DNs;
acyclic; no on-edge hop labels) with tables 11–15 and preview. Record:
`records/2026-11-02_type_mapper-clock-to-MN-all-excitatory/`.

### `data/clock-paths-32types/clock-to-MN_all-excitatory/` — superclass hop view (201)

`analysis/201_clock_to_MN_superclass_hop_view.py` aggregates each
intermediate position of the 77 strict paths by MCNS superclass
(cb_intrinsic / descending_neuron / ascending_neuron / vnc_intrinsic),
with clock relays separate. **24 nodes / 42 edges**: 6 clocks + **14
H1–H6 class-layer nodes** + 4 ACh DNs; all 77 paths represented; 107
relay types (105 non-clock + 2 clock relays); **acyclic gate passes** (all
edges forward). Node color = superclass; edge width = strict path count;
no on-edge hop labels. Layer-node counts: cb_intrinsic H1–H5 (5),
descending H3–H5 (3), ascending H4–H6 (3), vnc H4 (1), clock_relay H1/H2
(2). Tables `11`–`15`; page
`figures/clock-to-MN_all-excitatory_superclass-hop_network.html` and
preview. The primary 15/31 page and its conservation gate are unchanged;
the superclass view is structural and excludes the 5 leg-MN classes.
Record: `records/2026-11-02_type_mapper-clock-to-MN-superclass-hop/`.

### `data/clock-paths-32types/clock-to-MN_all-excitatory/photo-clock-MN/` — photo → clock → MN (235)

`analysis/235_clock_to_MN_photo_network.py` adds the **strict ACh photo →
clock** paths to the same clock → ACh DN → leg-MN core. The photo-to-clock
3 % shared paths are filtered to the six existing strict clocks and to every
non-clock presynaptic hop (including the photo source) being FAFB+MCNS
consensus ACh; clock-presynaptic hops are ignored as in the photo lane. The
shared table stores mapped paths; the lane's source store bridges mapped →
native and the photo3pct/ocg3pct production rows supply `nt_types`.

**18 nodes / 43 edges** = 14 / 30 core after removing **LNd_CRY-** (no
all-excitatory photo input; 6 paths + 1 clock→DN edge dropped) + 4 photo
nodes + 35 all-excitatory paths / 13 photo edges. The photoreceptor source transmitter is **ignored**,
so R1-6/R7/R8 join OCG02c; targets are 5th-LNv, LNd_CRY+, LNd_CRY+_ITP+,
LPN and l-CPDN3, orange dashed. Tables `16_photo_clock_paths.csv`,
`17_photo_clock_edges.csv`, `18_photo_clock_nodes.csv`; page
`figures/clock-to-MN_all-excitatory_photo-clock-MN_network.html` + preview;
manifest. Record:
`records/2026-11-07_type_mapper-clock-to-MN-photo-network/`.

### 2.82 Dataset-level two-layer non-clock baseline (`222`)

`data/clock-upstream-2hop/dataset_baseline/` is the non-clock control for
`183`/`187`/`196`: the same L1 (W→T) / L2 (V→W) type-edge construction at
`connection_ratio_adj > 1 %` plus ≥3 synapses, applied to every non-clock
target type. The 32 clock labels and the 242/245/197 roster are removed
from targets, L1 and L2; the published `post_in` denominator is kept.
Signs: E=ACh; **I=GABA+Glut+histamine**; O=DA/Ser/Oct/Tyr; U separate
(the His=O crosswalk is kept because the clock plates use His=O).

- **Targets.** 7,987 / 11,706 / 10,328 canonical keys; **2,233 / 3,600 /
  3,648** have ≥5 neurons; 171,051 / 259,089 / 197,733 L1 edges and
  3,575,021 / 5,618,470 / 3,752,012 L2 type routes. The headline is the
  equal-weight-per-type mean of the ≥5 set; all-types, neuron-weighted
  and pooled L2-weight are companions.
- **Headline (five-segment E/I/O).** FAFB / MCNS / BANC direct shell
  **39.9 / 43.4 / 38.8 %**, all-three **62.0 / 67.0 / 61.5 %**,
  all-three + modulatory **69.9 / 68.3 / 74.7 %**. F/M paired mean
  **38.9 / 61.3 / 66.3 %**; central-only all3+mod **64.8 %**. U is
  5.0 / 3.9 / 5.2 % of all L2 weight.
- **Clock overlay.** The 32 clock types in the same non-clock graph sit
  at **40.4 / 71.7 %** (F/M type-level); realised `183` gives
  **44.1 / 74.9 %**. The `196` all-L2 crosswalk matches to `1.1e-16`;
  the five-segment EIO columns of the 196 row are left empty because
  `196` folds U into Other.
- **Robustness.** His=O (MCNS O 1.4→1.8 %, BANC 13.2→13.6 %), Glut=E,
  type-level NT, agreement ≥0.8 (retains 89.2 / 97.4 / 82.7 % of L2
  weight), strict denominator (adds 489/473/332 edges, loses none),
  all-types and pooled. Pooled is optic-lobe-heavy (visual ~48 % of
  MCNS L1 weight; via repetition 37–39×).
- **Realisation audit.** 119 sampled targets; median realised weight
  share **98.9 %** (IQR 94.0–100.0 %); median max segment shift **0.3 %**.
  The worst sampled target is SLP316 (BANC, 12.3 % realised weight);
  DNES1 (FAFB) shifts 60.9 pp — the type-level route is an approximation
  for targets whose L1 bodies are not the ones receiving the L2 input.
- **Clock-style view (`223`).** The ≥5-neuron types are split into **32
  equal-count bins** sorted by all3+mod and drawn next to the 32 clock
  types (realised `183`, His=I); the clock is **upper-middle, not
  top**: all3+mod mean at the **59.6 / 66.2 / 57.5th** all-type
  percentile (central 60.5 / 73.7th where a category exists), direct at
  **52.4 / 62.7 / 30.8th** (central 54.1 / 68.3th). BANC's low direct
  percentile is predicted-NT-driven. `CLOCK_COMPARISON.md`, tables
  `11`–`14`, figures `type_composition_ranked_<ds>`,
  `clock_vs_baseline_composition`, `clock_percentile_rank`, and the
  36-row `clock_bars_fm_with_dataset_baseline` (32 F/M-averaged clock
  rows + FAFB/MCNS clock-type means + FAFB/MCNS dataset rows, E→E split
  visual/other); record
  `records/2026-11-04_type_mapper-dataset-2hop-clock-compare/`.
- **E→E visual split (`224`).** The 222 E→E L2 cells are split by
  source category for the dataset rows: FAFB E→E visual **11.70 %** /
  other **19.72 %** (combined 31.42 %, n=7,987); MCNS **8.78 %** /
  **25.20 %** (33.98 %, n=11,706). The clock E→E visual/other is the
  existing `196` per-clock mean. `15_ee_visual_dataset_rows.csv`,
  `16_ee_visual_by_type_<ds>.csv`; record
  `records/2026-11-04_type_mapper-dataset-2hop-ee-visual/`.
- **E→E sensory variant (`234`).** Additive 7-segment version of the 36-row
  clock bars, `clock_bars_fm_with_dataset_baseline_sensory.{png,svg}`, carving
  an **E→E sensory** wedge out of E→E other, sharing the visual colour
  (`#FDB863`) while the visual wedge carries a `///` slash hatch and the
  visual→sensory border is a solid black line. Sensory = non-visual modality
  (`232`) **plus the central relay types on sensory→clock paths (`233`),
  treated as sensory**. Per-clock sensory fraction of E→E ≈ **20.7 % FAFB /
  16.2 % MCNS**; the 32 clock rows carry a mean sensory wedge of **3.95 %** of
  EIO; rows still sum to 1. `19_clock_bars_sensory_rows.csv`; record
  `records/2026-11-09_type_mapper-clock-bars-sensory-ee/`. A raster-bars
  variant, `clock_bars_fm_with_dataset_baseline_sensory_raster.svg`, embeds the
  plotted bars as one image (spines/ticks/labels/legend stay vector). The
  original `223` figure and `14` are untouched.
- **Files.** `README.md`, `CLOCK_COMPARISON.md`, `manifest.json`, 23
  tables (`00`–`16` + `19`, with `02`, `13` and `16` per volume), 12 PNG+SVG
  figure pairs. Records:
  `records/2026-11-04_type_mapper-dataset-2hop-shell/`,
  `records/2026-11-04_type_mapper-dataset-2hop-clock-compare/`,
  `records/2026-11-04_type_mapper-dataset-2hop-ee-visual/` and
  `records/2026-11-07_type_mapper-clock-bars-sensory-ee/`.

## 3. Which basis a count on these files carries

Every number below is the *same query* on the *same* `circadian_clock` population, differing
only by basis. Naming a count without its basis is the failure mode this section exists to
stop (`AGENTS.md` §9).

| Count | Basis | Where it comes from |
| --- | --- | --- |
| **242** | the §0 source population (21 FAFB types) | `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`, `cell_type == 'circadian_clock'` Neuron table: `data/clock_native/fafb_circadian_clock.csv` (`14`). |
| **212** | source-side clock neurons *claimed* by a male-CNS adopted flow | `analysis/02` — so 30 clock neurons are out-map members of in-map types |
| **219 / 207** | union of the exported CSV's `*_body_ids` **pool** columns (**MCNS / BANC** — measured 2026-09-29; the earlier ordering label here was inverted) | `mapping_*.csv` pool columns, parsed with `ast.literal_eval` (the cells are Python **set literals**, so a comma split fakes orphan ids); a pool answers "how many neurons do the involved types have" |
| **205 / 204** | pool union over the pair's flows, **disclosure included** (BANC / MCNS) | `flow_is_claimed`'s complement is disclosure |
| **198 / 204** | the **claim set** — adopted flows only (BANC / MCNS) | `analysis/02_clock_claim_set_bodyids.py`. Only this basis may back "the mapping maps X neurons" |
| **7** | male-CNS neurons that **two FAFB clock types validly map at once** — `s-CPDN3C`∩`s-CPDN3D` on 42274/94735/124307, `5th-LNv`∩`LNd_CRY+_ITP+` on the four `5thsLNv_LNd6` | `15`'s `valid_target_body_ids` (= `01`'s `all_valid_target_body_ids`), asserted equal to `03`'s curated-override roster; BANC's is 0. Not 10: `16`'s `mapper_ambiguous_neurons` counts *pool mentions*, and three of those ten are pool neighbours of the conflict, not parties to it |
| **245 / 198 settled** | the count of rows carrying **exactly one** FAFB clock type in `settled_type` — male-CNS 245 of 245 (34 from a curated pick, 211 from a sole named type) and BANC 198 of 198 (189 sole, 6 curated `SMP217`, 3 human-retyped) | `data/clock_validated_expanded/*.csv` (`26`, `27`), rule in `16.settled_type()`. A **labelling** basis, not a claim basis: it is 245 even though the mapping claims 204, because the 26 `route_added` settle to `24`'s working allocation and the 6 BANC rows to a hand assignment. Where nothing has settled a two-type neuron the cell is **blank**, never a guess — measured 0 blanks on both tables today, and a naive first-token read would disagree with 5 male-CNS rows |
| **22 coded → 16 removed** | BANC's **revalidation**, as the curator's final 2026-10-05 pass left it: of `15`'s 198 BANC claims, **22** neurons were rejected after looking at each one — the letters are `f` 10 (fragments only) and `x` 12 (wrong typing), since `s` was retired that day when its three rows became `x`. **`x` splits on the curator's second column**: 6 named a type of §0 (`DN2`, `DN1pC`, `DN1pD` ×2, `s-CPDN3A`, `s-CPDN3D`), so `16.token_for()` writes `retyped_clock` and `27` keeps them; 6 named nothing clock-like — 4 a `(non-clock)` name (`SMP202`, `SMP531`, `CB0386`, `SMP344a`), 2 nothing — and are `unmatched_excluded`. All 22 sit on `claimed` rows. **The published table is the earlier 18-coded/3-corrected cut (198 rows / 183 claims) and is frozen by instruction**; the re-run measures 197 / 182 (`27 --dry-run`, recorded in `records/2026-10-05_banc-revalidation-final-pass/`) | `user_data/tmvev_banc_unmatched_annotations.csv` (the curator's 77 dispositions of one cell's `unmatched` pool targets: 22 coded, 55 left empty **on purpose** because "the miss is the ranking, not the trace", and those 55 stay). Tokens live in `16`'s `match_annotation` (they sat in `custom_annotation` from 2026-10-04 to 10-05), types in `custom_annotation`. **A disposition is not a tier and not a type**: `mapper_status` still says `claimed` (§9), `settled_type` is blank for an uncorrected one, and only `27` acts on them. Records: `records/2026-10-05_banc-human-verified-type-assignments/` (the first 3 corrections), `records/2026-10-05_banc-revalidation-final-pass/` (22 coded, 6 retyped, 16 removed) |
| **197** | `27`'s revalidated population — a workspace intermediate (`data/type_mapping/FAFB-to-BANC/BANC_clock_revalidated_197.csv`; the published copy archived at `archive/2026-10-05_superseded-validated-197/`), and the removal certification `35` builds on — **not the published validated table** (re-pinned 2026-10-05 evening on the user's authorisation): `16`'s 213 minus the 16 rejections the curator's final pass left uncorrected; 6 further rejections carry a human-verified type and STAY, so its claims are **182**. The archived predecessor `BANC_validated_198.csv` (198 rows / 183 claims, the morning 18-coded/3-corrected cut) answered as "198" until that evening | `analysis/27_banc_validated_197.py` → `data/clock_validated_expanded/BANC_validated_197.csv`. **This does not replace the 198 row above**: `15`/`16` are untouched, and a caption saying "BANC maps 198" cites those, not this file. Drawn as BANC's column on deck page 3 and the grid's third row (`28`), placed and coloured by `settled_type` — 185 rows on the mapper's sole named type, 6 on the curator's `s-CPDN3A` assignment, 6 on a human-verified correction |
| **198 (verified)** | BANC's **validated population as published** (2026-10-05 evening): `27`'s 197 + `35`'s one verified addition (`SMP540`, settled `DN1pD`); claims **182**. The name collides with the archived morning cut (198 rows / 183 claims) — the manifests disambiguate | `analysis/35_banc_validated_plus_verified.py` → `data/clock_validated_expanded/BANC_validated_198.csv`; BANC's column on deck pages 3–4 — rendered 2026-10-05 evening on stamp `validated2` (working figure — DROCAT dirty; quotable after a committed-DROCAT re-render) |
| **183** | the claims that survived the revalidation **as published through 2026-10-05 day** — 198 − 15 uncorrected rejections, all `claimed`; archived with `BANC_validated_198.csv`. **182** is the live claim figure (198 − 16, the curator's final pass), behind both live tables: `27`'s workspace 197 and the published `BANC_validated_198.csv` (197 + 1 verified, §2.21) | per-row codes and definitions in `records/2026-10-05_type_mapper-banc-validated-198/run_manifest.json → removed_rows` / `retained_retyped_rows` (15 / 3 — the archived table's run) and `records/2026-10-05_type_mapper-banc-validated-197/run_manifest.json` (16 / 6 — the live one); `records/2026-10-03_type_mapper-banc-validated-196/run_manifest.json` is the first cut |
| **245** | the **route population**: 204 claim + 15 pool-only + MCNS `CB4091` (20) + `SMP217` (6), and exactly the closure of its 42 MCNS types | `_plan/plan-mcns-clock-route-to-banc.md` §0 — the request's "255" is not reachable from any committed export. Now a neuron table: `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (`23`), whose closure check is `245 = 219 ∪ the 26`, 0 in either difference, against the MCNS→FAFB cell's own 42 `query_types`; and a published table with the allocation on it: `data/clock_validated_expanded/MCNS_validated_245.csv` (`26`), same 245 ids, `16`'s nine columns (its `match_annotation` empty, and `26` refuses any token there) plus the derived `settled_type`, the 26 carrying a `custom_annotation` letter while `fafb_mapped_type` stays blank — **so 245 is a population basis, never a claim basis: the claims are still 204** |
| **107 / 101 of 242** | FAFB neurons the **reverse** route reaches: 107 with a verdict row, 101 at the verified tier | `MCNS-to-FAFB/TM VEV/…/validation/validation_results.csv` — all 107 are inside the 242, across all 21 clock types |
| **204 vs 219 in one run** | the MCNS→FAFB `family` cell scanned **204** sources (claim basis) while `set_coverage.source.total_queried` says **219** (pool basis) | same run folder — `CB4091`/`SMP217` (26 neurons) were excluded at stage 1 with `empty target pool`, so neither basis is 245 |
| **198(39) vs 205(42)** | BANC claim vs evidence reach, in types (`docs/AUTO_TYPE_MAPPING.md`, "Evidence reach (all flows)") | the reason `figures/type_mapper-mapping_graph-*.html` is labelled reach: the three reach-only types (LMTe01, LTe71, CB3767) are exactly 7 of the nine A−B neurons |
| **162** | BANC's own `Class == 'circadian_neuron'`, a different label in a different volume | `analysis/08` — never comparable to 198 without the A/B set arithmetic |
| **133** | BANC `Sub Class == 'DN3'` — a **column**, exact match. `contains('DN3')` would return **145** by sweeping in `APDN3` (12) | `analysis/08`, printed as `DN3_subclass_values` in its manifest |
| **64** | set **D**, the 14 conventional clock `type` names in `user_data/banc_clock_type_set.csv` — a **curation**, not a BANC label. ⊆ A (D−A = 0), ∩ C = ∅, and it adds 0 to A∪B∪C | `analysis/08`; per-name counts in its manifest's `curated_D_by_name` |
| **213** | **A ∪ C** — the widest BANC clock basis this repo publishes (A∪B is 207). Equals A∪B∪C, because **B ⊆ A ∪ C**: the mapper's 198 claims split 153 / 45 between BANC's `Class` and its `Sub Class == 'DN3'` | `analysis/08`'s membership table row count; `banc_native_annotations.csv` partitions it as DN3 133 / DN1p 27 / *(no Sub Class)* 18 / APDN3 12 / LNd 12 / LPN 7 / DN1a 4, of which **51 carry no `Class` at all** Now also a neuron table: `data/clock_native/banc_clock_annotated.csv` (`14`), whose four-criterion union is the same 213. Deck pages 5–6 (`21`) draw it as BANC's column basis and carry the split on the page: **198 claims + 7 evidence_reached + 2 pooled + 6 hand-assigned `SMP217`**; the 213 may be cited as "BANC calls these its clock neurons", never as what the mapping maps — that is the 198 row above. |
| **52** | set **M**, the 10 male-CNS conventional clock `type` names in `user_data/mcns_native_clock_types.csv` — the only definition available, since male-CNS carries no clock value in any of its 53 local index columns **nor in any of the 50 the NeuPrint server reports** (per-cell scan over all 176,422 neurons, 2026-09-30, which also found the server's data identical to the index cell for cell). All 52 are inside the 204 MCNS claims (M−B = 0) | `analysis/13_mcns_native_clock_sets.py`; same population as the adopted `plot-3d_MCNS_native_clock_*` scene — neuron table `data/clock_native/mcns_native_clock.csv` (`14`), which carries the separated FAFB names |
| **152** | the 204 male-CNS claims **minus** M — the mapping's reach beyond the conventional nuclei | `13`, panel `B_not_native`. The same 152 is `29`'s exclusive cell `claimed, no native clock name`, reached from the other direction |
| **195 / 18** | BANC's `Sub Class != ''` / `== ''` — the Sub Class axis over its 6 labels (DN3 133, DN1p 27, APDN3 12, LNd 12, LPN 7, DN1a 4). The 18 blank are a **value**, not missing data: 16 of them are the three LNv names, 2 are `SLP463` | `analysis/29_annotation_breakdown.py`, block `category`. Sub Class is single-valued, so its labels plus the blank sum to 213 exactly — the check that the census is complete |
| **52 and 52** | two unrelated 52s that must never be quoted as one: BANC's **fine typed** (its 10 nucleus names) and male-CNS's set **M** (its 10 curated names) | `29`'s `category` block on each side, and `13`/`14` for M. Neither contains the other — they are counts of neurons in different volumes, and the coincidence is arithmetic, not biological |
| **98** | BANC's Class-carrying neurons with **no name of their own** (162 − 64) — tier 2 of the `type → Class → Sub Class` ladder | `29`, blocks `tier`/`residue`. With tiers 1 = 64 and 3 = 51 these three close to 213 with 0 unresolvable, which is what makes them quotable as a partition where the `category` block is not |
| **143 / 6** | BANC neurons whose only `type` is an accession id but which **the FAFB mapper names** a clock type for (143: s-CPDN3A–E 125, DN1pC–E 14, l-CPDN3 2, DN2 2), and the 6 (`SMP217`) with **no fine name from either source** | `29`, block `coverage`. **Not an annotation count** — `fafb_mapped_type` is the mapping's answer, so "BANC names 207 of its clock neurons" is wrong twice over: 64 are BANC's own names, and 6 of the 213 have nothing but a curator's assignment |
| **219** | male-CNS's **roster basis**: `16`'s whole table, 204 adopted claims + 15 neurons reached only through a type's pool. Drawn as male-CNS's column on deck page 2 and the grid's second row, beside BANC's 213 on the same axis. **Not a claim basis** — the claims are still 204, and a caption saying "the mapping maps 219" belongs to the pool row above | `analysis/21_banc_full_clock_pages.py` (`load_mcns_basis`, gated to partition as 204 + 15 and to be a superset of the claims), placed by `row_type_of` and recorded row-by-row in `records/…-banc-213-pages-banc213/mcns219_rows.csv` |
| **21 vs 40 vs 43** | three different "how many types" counts that must never be quoted as one: **21** is §0's FAFB clock `type` count and the number of rows every plate is ordered by; **40** is male-CNS's OWN `type` labels among its neurons (40 over the 204 claims and over the 219 roster — the 15 pooled neurons add no new label — and 42 over the 245 it is validated on, where `24`'s `CB4091`/`SMP217` join); **43** is BANC's own labels over its 213 roster and its 198 validated neurons, against 39 over the 198 claims | `28`'s `panel_populations()` derives all nine from the id sets, and deck page 4 captions each panel with its own pair. The 43 includes accession ids (`CB*`, `SMP*`) that BANC's index carries as `type`; AGENTS.md §7 row 27's "43 BANC types both sides" is the same count from the other direction |
| **66** | BANC's **annotated granularity tier**: the curated 64 clock names ∪ the 2 `SLP463` neurons whose `fafb_mapped_type == 'DN2'` — a tier, so it mixes an annotation with a mapping result. Quote **64** for "BANC names these itself" (`29`), and 66 only with the `OR fafb_mapped_type == 'DN2'` clause attached | `31`, row `t2 / annotated (64 named + 2 DN2)`; gated `annotated == named + dn2_extra` with `dn2_extra == 2`, and the 2 are disjoint from the 64 |
| **127** | BANC's **coarse DN3 tier** = `Sub Class == 'DN3'` (**133**) minus the 6 unmapped `SMP217`, which get their own tier so the four granularity rows partition 213. Not the column's count — that reads 133, two rows above | `31`; gate `127 + 6 == 133` |
| **52 / 152 / 15** | male-CNS's three **disjoint** tiers over 219 — typed / map-claimed / map-reached — the partition reading of `29`'s chain 52 ⊂ 204 ⊂ 219. The 152 is the same set as the `152` row above, reached as a tier rather than as a difference | `31`; `typed − claimed = 0` and `typed ∩ pooled = 0` gated, which is why no "both" cell exists here |
| **5** | the BANC `Sub Class == 'APDN3'` neurons a FAFB clock flow **names but never adopts** (`LMTe01` ×4, `LTe71` ×1) — an **evidence-reach** count, sitting in `16` as `evidence_reached` and in `31`'s ladder inside `annotated`, because their curated names count while their claims do not | `data/clock_mapped/fafb_clock_to_banc_v888.csv` (`15`): `APDN3→LMTe01` valid 4 / claimed 0, `APDN3→LTe71` valid 1 / claimed 0, `APDN3→APDN3` valid 7 / claimed 7; per-bodyId witness in `31`'s `declined_apdn3_witness` |
| **685 / 249 / 62** | the settled map as one **padded per-dataset table**: **685** filled member cells (242 FAFB + 245 male-CNS + 198 BANC), spread over **249** rows because the three volumes size 7 of the 21 types differently, with **62** blank padding cells (FAFB 7 · male-CNS 4 · BANC 51). The 249 is a *layout* count of `max(counts)` per type — never a neuron count, and it must not be quoted as a population | `analysis/67` → §2.46; per-block heights and the three tallies in the run's `combine_manifest.json` |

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
| `2026-10-02_type_mapper-clock-population-pop2/` | the claims overlay (`pop2`): its own page was page 2, then page 5, and `28` now folds it into page 4 — its panels remain page 4's inputs: the same 21-type overlay, now reading its colours from `04.load_palette` so it cannot drift from page 1. `crop_bounds` identical to page 1's boxes, panels at exactly the plate's cell scale |
| `2026-10-02_type_mapper-banc-clock-sets-sets5/` | deck page 5 now, page 3 when written (`sets5`): the four BANC definitions (A 162 / B 198 / C `Sub Class 'DN3'` 133 / D curated 64) over **12 panels** at 90.00 × 28.79 mm, 6 rows × 2 — the two BANC definitions now partitioned in all three parts, `(A−C) ⊔ (A∩C) ⊔ (C−A)` = 80 + 82 + 51 = 213. 1231 s for 1205 neuron-draws = 1.02 s per neuron. **A grade regression to note**: `sets4` was the one render-derived page whose pixels were quotable (`df2e14e`, clean); re-cutting it here ran on a dirty tree, so page 3 is working again. `08` edits its own page in place, so a clean-head `08 --stamp sets6` re-grades it without touching pages 1–2 |
| `2026-10-02_type_mapper-mcns-clock-sets-mcns2/` | deck page 6 now, page 4 when written: male-CNS set **M** (52, curated from 10 `type` names) vs the 204 claims — **M ⊆ B measured** (M − B = 0, B − M = 152), which is why the page has three panels and a name table rather than five. Re-rendered only because `05` rebuilds the deck; it now inherits `04.MESH_ALPHA` |
| `2026-10-03_type_mapper-banc-213-pages-banc213/` | deck page **2** now (its plate page; the overlay page it wrote as 6, then 8, is folded into page 4 by `28`): the plate and the overlay re-drawn with BANC on its own **213**-neuron annotation (`16` = `14` = `08`'s A ∪ C, symdiff 0 proved before rendering) while male-CNS 204 and FAFB 242 stay page 1's and page 2's bytes. Geometry measured off page 1 to **0.004 mm**; 5 rows marked `*` (APDN3 7→12, l-LNv 5→6, s-CPDN3A 30→36, s-CPDN3C 20→22, s-CPDN3D 39→40) and 16 of 21 BANC cells byte-equal to page 1's because the 213 crop box came out identical. Column 269.3 s + overlay 245.1 s, everything else reused. **Not quotable**: `provenance.json` says `c50233e` dirty, and the two render stages ran earlier under `bda285c`/`c50233e` by DROCAT's commit times, so the chain spans trees |
| `2026-10-04_type_mapper-validated-plate-and-grid-validated1/` | deck **page 3** (the validated-basis plate: male-CNS **245** / FAFB 242 / BANC **196**, placed and coloured by `settled_type`, 8 gutters marked `*`) and **page 4** (the **nine snapshots**: 3 bases × 3 volumes of population overlays at 1.6× the plates' millimetres), plus the **reorder** to 6 pages that puts the three plates and the grid at 1-4, leaves the BANC-sets and male-CNS-sets pages at 5-6, and **drops** `07`'s and `21`'s single-basis overlay pages as subsumed by the grid — and the **front-matter rewrite**: pages 1-4's head boxes reduced to one title line plus one note line, because python-pptx boxes do not clip and a LibreOffice render showed the long provenance notes drawing through the first two rows of profiles. `28` re-derives `16.settled_type()` over all 441 rows (**0** disagreements; curated 34/6, mapper-unique 211/190) rather than trusting the column, and both new columns came out with the crop boxes of the pages beside them, so the scale gate holds page 1's mm to **0.004 mm**. 654.4 s of rendering (107.4 + 256.2 columns, 63.5 + 227.3 panels), FAFB and four panels reused byte-for-byte. **Not quotable**: `3a5593b` dirty — but one tree, unlike `banc213`'s chain. Four defects caught here are in `AGENTS.md` §7's register: a reorder invariant keyed on slide part names, a digest comparison across two truncations, two stages sharing one sidecar key, and log lines naming the wrong script. **Re-run the same afternoon** (same folder, §5) when `21` moved page 2's male-CNS column to the 219 roster: the grid's second row now reads **219** / 242 / 213 with male-CNS's panel taken from `population-banc213/MCNS` instead of `pop2`, the row gutters are **derived** from `panel_counts()` rather than typed in `ROWS`, and `run_manifest.json` carries `same_folder_previous_run` with the digest of the `record.md` it replaced. **Captions re-cut**: each panel now reads `m neurons / k native types`, where k is counted over the same id set as m (`panel_populations()` returns both, so they cannot describe different populations) — 40/21/39, 40/21/43, 42/21/43, where the page used to say `/ 21 types` nine times and 21 is the FAFB row count, not the volume's label count |
| `2026-10-04_type_mapper-banc-213-pages-banc213/` | `21` re-published with **male-CNS drawn on its whole `16` roster (219 = 204 claims + 15 pool-only)** instead of reusing page 1's 204 pixels, so page 2 is now one basis read on both mapped volumes and only FAFB carries over. Three rows grow: `s-CPDN3B` 22→23, `s-CPDN3C` 16→22, `s-CPDN3D` 25→33, placed by the same law BANC's column uses (`row_type_of`: the curator's assignment, else the mapper's type, never a disposition token, and a `;` cell without a curated pick refuses). The crop box and camera are **gated equal to page 1's** for both re-drawn columns, and the cell census against page 1 is 16 byte-identical + 5 differing on each side, with `s-CPDN3A`/`s-CPDN3E` differing by 171/317 px of ~400k ink despite unchanged membership — DROCAT re-simplifies a tube mesh for a scene holding more neurons, which is why the tolerance exists and why the framing is gated separately. Also fixed here: `render_params.json`'s per-column marker keys (a shared key set let BANC's marker vouch for male-CNS's pixels), `rendered_this_run` derived from `own_slide`'s fact rather than from `secs is not None`, and the reuse/deck-ownership gates. 80.2 s column + 45.5 s overlay, `d235e6c9` **dirty** ⇒ working pixels |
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
| `2026-10-05_type_mapper-mapping_graph-20261003_230026/` | shape B's composed graph on the **curated re-baseline** — 103 nodes over **85 edges**, the 85 verified equal to `15`'s two published pair tables, plus the 2×2-cross reading of what the 87 → 85 drop actually removed. Its layout is the file beside the view, not a `user_data/` input (§2.4) |
| `archive/2026-10-05_superseded-mapping-graph/records/2026-09-28_type_mapper-mapping_graph-20260928_113626/` | the superseded 87-edge generation and **the origin of the reach-vs-claim reading** of BANC's 42 type names (that argument is re-used by the record above, unchanged); the archived folder is the only copy of the pre-rebaseline graph |
| `2026-09-28_type_mapper-banc-only-clock-neurons-nine/` | the nine A−B neurons, both mapper directions |
| `2026-09-28_type_mapper-cb4091-homolog-scene/` | the adopted FAFB scene, and why its label is not a mapper result. **Home changed 2026-10-03:** it now sits in the allocation pack at `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/scene_CB_homolog_candidates/plot-3d_…-CB4091_homolog_candidates/`, folder name unchanged so this record's `scene_manifest.json` still verifies all 14 SHA-256 at the new path |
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
| `2026-10-04_native-and-mapper-clock-tables/` | `16` writes the curator's three disposition tokens into BANC's `custom_annotation` for exactly the 17 neurons `27` removes — 9/4/4, all `claimed`, **17 differing cells and nothing else**, male-CNS's table byte-identical. Why a token is not a FAFB type: `settled_type` blanks it (`curator_invalidated`) and `21` falls back to `fafb_mapped_type`, with the published 213-neuron plate census reproduced exactly |
| `2026-10-04_type_mapper-mcns-validated-245/` | `26`'s second pass: the **ninth** column `settled_type` (245 × 10, `9084fe22…`) — the rule, its four bases, why it lives in `16.settled_type()`, the measured 5-of-8 first-token disagreements, five gates demonstrated on seeded defects (including two code mutants), and what the column does *not* make the table: claims still 204, and the `ready`/`hold` grade still lives only in the manifest |
| `2026-10-04_type_mapper-banc-validated-196/` | `27`'s second pass: the **tenth** column on the BANC side (196 × 10, `88150edb…`) — 190 sole-named + 6 curated `SMP217`, 0 blank, and the finding that BANC has no multi-valued cell so the double-claim branch never fires there. Three refusals plus the case that must *not* refuse (clearing the 6 annotations leaves 6 honest blanks, basis `none`) |
| `2026-10-04_type_mapper-annotation-breakdown/` | `29`: §2.16's two breakdown tables (`ed56c8ca…` / `d5796910…`), 73 count rows in all. The measurement worth keeping is a **nesting**, not a number: `fine annotated − Class = 0` on BANC, so its three annotation columns give a two-step ladder (64 / 98 / 51 closing to 213 with 0 unresolvable), while male-CNS is one chain 52 ⊂ 204 ⊂ 219 with the named set entirely inside the claims. Gates reproduce `08`'s A/C partition and `14`'s basis as *set equality* against the roster before writing; `16`'s two digests re-checked unchanged after. Also caught here: the only clock names any other BANC layer offers the accession-named neurons are two hemibrain `auto:` propagations that contradict the mapper, so a *curated* name appearing in one of those layers now refuses the run rather than quietly widening 64. No DROCAT module ran, so `drocat_dirty: true` records the tree, not a number's provenance |
| `2026-10-04_type_mapper-annotation-tiers-plate/` | `30`: deck **pages 7 and 8**, one panel per row of §2.19's two tier tables (12 BANC + 4 male-CNS), at 1.85× and 2.596× the grid page's panel millimetres — 6 + 2 panels reused by exact bodyId-set equality against `08`'s and `13`'s membership CSVs, 5 + 2 scenes drawing 240 + 16 neuron-draws, and **one** diagram (BANC's `neither` = 0). The record's measurement worth keeping: replacing the breakdown pages leaves exactly one row on either volume that has no neurons to draw, where §2.16's page had 39 of 73 — which is what a tier ladder buys over a category census. It also carries the drop mechanics (old pages removed by title through `28.drop_pages` after the append, per-page picture digests keyed by title, `before − dropped + appended` gated) and the idempotency proof (second run: `replaced: true`, 6 s, previews byte-equal). **Not quotable** (`d235e6c9` dirty) for the 7 new scenes. The superseded breakdown plate is at `archive/2026-10-04_superseded-tiers-plate/records/` |
| `2026-10-04_tmvev-pipeline-viz-series/` | §2.18's three hand-rendered flowchart generations in `data/TMVEV_pipeline_viz_series/` (per-file SHA-256 in `run_manifest.json`), the audit that corrected the user's sketch (four invented node names, three wrong dependencies), the four user interventions behind generation 02, the run-order serialization rationale, the roster-bypass decision, and the same-day review round that produced generation 03, overwritten in place three times at the user's instruction (finale split into `Validated mapping` / `Validated fills`; human-friendly names converged onto the pipeline's own terms — `Forward expansion`, `Backward matches`, `Morphology qualification`; two user-end verification edges; r3's topology: scan → Forward expansion directly, the roster path through Morphology, Homolog matches merged into Gap fill). No connectome data and no DROCAT pipeline call — the renders ran on a **clean** tree at both head reads (`8883cdd` → `d235e6c9`, the commit between touching nothing on the render import path), verified in-browser with screenshots kept in the record |
| `2026-10-04_type_mapper-annotation-tiers/` | `31`: §2.19's two tier tables (BANC 12 rows / male-CNS 4) and the **number check the request asked for**, which moved two of them — 66 is the curated 64 plus the 2 mapper-typed `SLP463` rows, and 127 is `Sub Class 'DN3'`'s 133 minus the 6 unmapped. Every partition is gated three ways (sums to the population, pairwise disjoint by bodyId, covers it) and a row carrying no `group` is never summed, which is what lets the overlapping `t0` counts sit in one file with the disjoint `t1`/`t2` ones. Also carries the declined-`APDN3` answer at bodyId level — all 5 resolve in `expansion/target_matches.csv` (jaccard 0.238–0.343, `n_scanned` 137,871, morphology on 4/5) with **0** adjudication rows anywhere — and the `15`-cell parse trap that hid it in the first probe (`;`-joined vs set literal). `drocat_dirty: true`, but no DROCAT module ran: three `read_csv` of committed tables, so the input digests are the contract |
| `2026-10-04_tier-ladder-flowcharts/` | §2.20's three vispath flowcharts of the tier ladders — the two per-volume figures from the user's hand-drawn edgelists (moved from `~/Downloads`, two spelling/quote defects normalized) and the merged `MCNS<-FAFB->BANC` bottom-up figure from the user's merged sketch, whose review moved exactly ONE weight (claimed → annotated = **65**, by the measured 65-claimed + 1-pooled cross-tab) and surfaced two deliberate name-collision hovers (`coarse DN3: 133` = the t0 column, not t2's 127; `bodyId-level claimed` = 198+7 on BANC vs the claim set on MCNS). **Every count gated at render time** against §2.19's rows, `16`'s `mapper_status`, the curated-set cross-tab and the FAFB parquet (flow conservation; the 82-neuron Venn cell gated as every-in-edge-equals-out-flow, never a sum; `mapped` gated both as 213−6 and as its in-flow sum; the name-embedded counts and weights gated against re-measured truth). **Unified the same day:** the user found the merged reading more powerful and illustrative, so both per-volume edgelists were rewritten to their merged-file chains verbatim (one shared library, `tier_ladders_render.py`, which the merged render imports — the three figures cannot drift) and the superseded top-down versions archived. Fit-on-load injection v5: a 30 s correcting loop (the template's deferred re-fits keep firing ≥15 s — measured), shrink-only zoom cap, panned into the VISIBLE canvas below the ribbon and up to the Edit palette's left edge (which overlays the canvas' right ~270 px). Clean tree `b66e929`; working figures by construction, not data products |
| `2026-10-05_type_mapper-banc-verified-population-214/` | `32`: the 214-row verified population — the roster verbatim plus the neuron no mapper flow mentions, with the empty-`pool_category` witness and the both-branches backward top-1 as gates |
| `2026-10-05_type_mapper-smp540-map-back-evidence/` | `33`: the instruments at n=1 — backward unanimous, window 6/6 never strong, connectivity rank 1/21 (LOO own-rank 1.6), `adopt ready`, 4 counter-evidences; three scratch passes archived under `archive/2026-10-05_superseded-smp540-scratch/` |
| `2026-10-05_type_mapper-smp540-map-back-pack/` | `34`: the 25-file pack (mapping CSV, evidence tables, the hashed scene copy, the bounding README) |
| `2026-10-05_type_mapper-banc-validated-197/` | `27`'s re-pinned 197 — since the folder alignment a WORKSPACE intermediate whose manifest certifies the removal set `35` consumes (input-sha gated); the published copy is archived at `archive/2026-10-05_superseded-validated-197/` |
| `2026-10-05_type_mapper-banc-validated-198-verified/` | `35`: the live `BANC_validated_198.csv` — composed from the ROSTER minus the certified removals plus the one verified addition (claims 182, `b54416237de9…`, byte-identical through the derivation change), the recomposition proven against the archived 197 cell for cell, the grade in the manifest only, `28` re-pinned |
| `2026-10-05_type_mapper-validated-plate-and-grid-validated2/` | deck pages 3-4 on the aligned basis — BANC's column plated on the 198-verified table (`DN1pD` 8, twelve `*` rows), the grid's third row captions reading 198; two latent render-path bugs fixed (`28`'s unstored `tiers` key; `21`'s fresh-overlay 2-tuple return, unexercised since `validated1`) |
| `2026-10-06_type_mapper-symmetry-per-type/` | `36`: the three per-dataset symmetry files (page 1–3 bases, sides from each volume's own index, totals gated to the published counts) |
| `2026-10-06_type_mapper-banc-unclassified-side-assignment/` | `37`: the validated skeleton-density side assignment for the 6 empty-`Soma side` neurons (207/207 labeled agreement at threshold 446,270 nm inverted; CV mean 0.9906), consumed by `36` |
| `2026-10-06_type_mapper-symmetry-counts-and-swarm/` | `38`: pages 1-3 annotated (189 boxes, pictures unchanged) + the swarm page inserted after the grid (deck now 9 pages, previews re-emitted); the failure ledger includes an archive-then-crash that briefly left `figures/` without the deck |
| `2026-10-06_type_mapper-symmetry-statistics/` | `39`: the Friedman/Wilcoxon-Holm table whose within-basis p values `38` marks on the swarm page |
| `2026-10-06_type_mapper-page4-population-scenes/` | `40`: the nine tree-legend scene HTMLs in `figures/` (untracked, sha256-cited), same neuron sets and colours as page 4's panels |
| `2026-10-10_type_mapper-connectivity-clock-comparison-settled685/` | `54`: the connectivity Comparison backend driven over the settled 685 — 21 × 21 intra matrices on all three volumes, 21 × 3 cross overview with all anchors formed (the tier-0 first pass dropped the two `+` labels and is archived), the zero-connection BANC member gated and named (§2.37) |
| `2026-10-11_type_mapper-connectivity-clock-comparison-settled685/` | `54` second pass: the per-neuron level joins — 245/242/197² bodyId matrices per volume + 21 × 21 type-avg, label matrices byte-identical to the first pass, whose folder moved to `archive/2026-10-11_superseded/001900/` (§2.37) |
| `2026-10-11_type_mapper-topfront-plate-pages-banc03/` | `56`: the banc03 plate copy at 11 pages — front\|top pair pages after pages 2 and 3, tops re-rendered from the fronts' own scenes (§2.39) |
| `2026-10-10_type_mapper-morphology-clock-comparison-settled685/` | `55`: the morphology Comparison backends on the same population — three intra 21 × 21 label matrices (every member compared), one cross run over all six ordered pairs with null baselines, plus the derived label-mean view (§2.38) |
| `2026-10-11_type_mapper-morphology-clock-comparison-settled685/` | `55` third pass: the LabelMapper axes landed DROCAT-side, so the same drive re-ran into four fresh folders — bodyId axes read `{bodyId}_{label}({native})`, `members.csv` gains a `label` column, `morph_labeltype_matrix.csv` per pair gated equal to `55`'s derived label means (§2.38) |
| `2026-10-12_type_mapper-connectivity-clock-comparison-settled685/` | `54` on DROCAT's split-report backend (`674aa53`): the 184 MB single `report.html` becomes a 189 KB hub + three per-dataset reports, 151/153 core files byte-identical to the pass it replaced; the unrecorded DROCAT-side driver generation was deleted, not retro-documented (§2.37) |
| `2026-10-12_type_mapper-connectivity-clock-comparison-tier0-21anchors/` | `54 --lane tier0`: 21/21 inter-dataset anchors on the tier-0 overlay after DROCAT `5e80190`, with the male-CNS per-neuron cross-lane gap measured — and re-read on 10-13 as a dirty-tree artifact (§2.37) |
| `2026-10-13_type_mapper-connectivity-clock-comparison-settled685/` | **`54` custom lane on the clean head `78ffc8e` (`drocat_dirty: false`) — this folder's first quotable generation**; four-generation hash census: 121 core files identical everywhere, the 30 that moved are male-CNS's per-neuron + type-avg files and they moved once (the 10-12 dirty pass), so the lanes are one reading at both granularities on a commit (§2.37) |
| `2026-10-13_type_mapper-connectivity-clock-comparison-tier0-21anchors/` | `54 --lane tier0` 23 minutes later on the same head: 21/21 anchors, 151/153 files identical to its own 10-12 pass, and its 30 male-CNS per-neuron files byte-identical to the custom folder — the certification the 10-12 record asked for (§2.37) |
| `2026-10-13_type_mapper-morphology-clock-comparison-settled685/` | `55` intra + cross on that same head: every intra data file and every cross matrix and `morph_v2` score byte-identical to 10-11, while the **null bars of the two pairs into FAFB moved** (seeded per dataset but sampling a cache-narrowed universe) — so a bar is never citable, a score is (§2.38) |
| `2026-10-13_type_mapper-intra-vs-inter-similarity-settled685/` | **`58` (new): per-type cohesion tested on the per-neuron matrices** — label-permutation p, BH over the 21 types of one cell, **two statistics per type** (delta and the scale-free rank against the whole matrix) across 57 cells — 1,093 of 1,197 cohesive, the failures concentrated on FAFB's `5th-LNv` (intra *below* inter in all three NBLAST cells and in FAFB's `vector_v2` cell), NBLAST generally (16/63 against `vector_v2`'s 53/63) and BANC's downstream connectivity cells (§2.40) |

Superseded runs and process records sit in `archive/<date>_…/` mirroring their original path
(§3), and `.gitignore` has to match that nesting — `archive/**/data_raw/` (the single-level
`archive/*/data_raw/` once left 48 MB sitting as untracked candidates). `records/` holds the
newest only, so the table above is a 2026-09-29 snapshot: `records/README.md` is authoritative
and a new record folder can land here before this file is re-checked.

## 5. What is not in git

**The one exception inside an ignored prefix that IS tracked whole:**
`data/profiling_and_comparison/similarity_statistics/` (16 files, 2.8 MB — `58`'s six tables, `59`'s four
PNG+SVG pairs and figure manifest, and its own README). The `data/profiling_and_comparison/*` rule ignores
it, so it is force-added under §3's small-table exception — because it is a *deliverable*, not a render,
and it keeps only the latest generation (a re-run replaces the files in place).

- The ignore rules are **prefix-specific**: `.gitignore` holds `data/raw/*`, `data/processed/*`,
  `data/type_mapping/*` and — since `54`/`55` filed the similarity comparisons there — `data/profiling_and_comparison/*`, so those four trees are ignored with force-added exceptions. The four
  deliverable folders are *not* ignored and are tracked normally — `data/clock_native/`,
  `data/clock_mapped/`, `data/clock_native_and_mapper/` and `data/clock_validated_expanded/` (the
  small CSVs `14`, `15`, `16`, `26`, `27`, `29` and `31` write — **13 files** measured: 3 native tables, 2
  pair-level mapping tables, 2 per-neuron rosters, 2 published tables carrying `settled_type`, 2
  annotation breakdowns and 2 tier tables; `git check-ignore` exits 1 on every one of them). Tracked
  exceptions elsewhere are force-added, small, and few: the per-neuron evidence CSVs above, the README
  files that label a folder's producer, and `user_data/`.
- Large run data still lives *in this repo*, ignored — `11` relocated 4.65 GiB of scenes and
  `06`'s ingest cores sit beside them; the 35 MB homologs run, the 11.9 MB CB* scene (since 10-03 inside the allocation pack at `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/scene_CB_homolog_candidates/`) and the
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
| a **column meaning two things**: `custom_annotation` held a settled FAFB type, and a curator disposition written into it (`unmatched_fragments`) would have been published by `16.settled_type()` as that neuron's type and rejected by `21` as "not one of §0's 21 types" on a re-run | the token is a distinct value class: `settled_type()` returns blank with basis `curator_invalidated`, `16` refuses a neuron carrying both kinds, `27` refuses any token that survives into the 196 or disagrees with its code, and `21` skips a token when choosing a plate row. Six refusals seeded in `/tmp/probe_disp`; the plate census replayed against `banc213_rows.csv` and matched |
| a **letter-keyed vocabulary where a token vocabulary was needed**: the curator's `x` now means two things — `retyped_clock` when they name a type of §0, `unmatched_excluded` when they name nothing clock-like — so `set(DISPOSITIONS.values())` (three values, letter-keyed) silently omits every corrected neuron, and `21`/`29`/`27` would count 6 neurons that STAY as rejections. What made it visible is the near-miss underneath: `27`'s removal rule asked only whether `human_verified_type` was *filled*, so the 4 rows the curator verified as **non-clock** types (`SMP202`, `SMP531`, `CB0386`, `SMP344a`) would have been kept — the strongest rejection of the four reading as a correction | `16.token_for(code, verified)` is the only classifier and `16.disposition_tokens()` the only vocabulary; `29` counts coverage through it, `21` reads its plate guard from it, and `27`'s removal list *and* its roster cross-check both call `token_for`, so no consumer can re-derive the split its own way. A `(non-clock)` name is censused per bodyId into `16`'s manifest (`human_verified_nonclock_names`) and an **untagged** foreign name aborts the run rather than being guessed. Measured pair: `27 --dry-run` with the filled-column rule reads 10 kept / 12 removed, with the token rule 6 kept / **16** removed |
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
| **a partly filled index column read as an annotation scheme.** BANC's own index carries four propagated cell-type layers and an `Alternative Cell Type(s)` column, and they look like naming sources: `malecns_cell_type` is filled on 80 of the 213 and `hemibrain_cell_type` on 173, so either used as a basis silently loses the rest. Measured the other way, the first draft of `29` asserted "no other layer names the accession-named neurons" at **0** hits — then stripping hemibrain's `auto:` prefix, which is the honest anchor, produced **2** (`auto:DN1pA` on `SLP463`, `auto:LNd` on `aMe13`), each contradicting the FAFB mapper's own name for that neuron. A claim of absence is a measurement, not an inference from column names | `29` prints each layer's `filled/213` on the row that quotes it, and **refuses the run** if a *curated* (non-`auto:`) clock name appears in any of the five layers, so the published 64 cannot widen silently and the 2 auto hits stay where they belong — in the note |
| **an id cell split on the wrong delimiter reads 1 neuron where there are 4.** `15` writes its `*_body_ids` cells `;`-joined while `01`'s raw export writes Python **set literals** (`{'123', '456'}`) — `15` and `16` each keep a parser for the form they read, but a **hand probe** written against one silently mis-reads the other. Splitting `15`'s `APDN3→LMTe01` cell on `,` returned **1** id, so the first probe of the 5 declined `Sub Class 'APDN3'` neurons reported "valid 1 / claimed 0" and the finding looked like a near-empty edge case instead of 4 of 5. Nothing raises: the count is simply wrong, and the pair table is the one file whose cells are not a single id | `31`'s `ids_of()` accepts both forms (`,`→`;`, strip quotes/braces) and the witness publishes `valid_of_the_5` / `claimed_of_the_5` as **id lists**, so a mis-parse moves a listed set rather than only a number; the corrected reading (valid 4, claimed 0) is in §2.19 and the tiers record |

## 7. How to check this index

DROCAT's cite checker reaches this repo, run from the DROCAT root:

```
python scripts/maintenance/verify_doc_cites.py --docs clock-production
```

It walks every `*.md` here — this file, `AGENTS.md`, `records/`, `archive/` — asserts each
`path:LINE` cite resolves, and that the symbol named next to it is within ±3 lines. Re-measured
2026-10-04: **24 cites, 22 ok, 2 stale**, both stale ones in
`archive/2026-09-26_records-trim/…/record.md`, which states what the panel looked like on
2026-09-26 and is not rewritten (§3 append-only; the panel has since moved ~+300 lines). This
file contributes 6 cites and 0 stale; `AGENTS.md` and `README.md` one each, `records/` 10, and
`archive/` the remaining 6 — which is where both stale ones sit.

One of those two was reachable, and fixing it is worth knowing how the checker reads a line:
`AGENTS.md`'s plate-spec cite (line 539 of `ui/config.py`) is **accurate** (`"brain_mesh": "native"` is line
540), but it reported stale because the subject, `` `brain_mesh='native'` ``, sits on the *previous*
wrapped line and is not a bare backticked identifier anyway — so the only symbol the line offered
was `neuron_alpha`, from the next clause, which is indeed nowhere near 539. `TICK_RE` collects
identifiers from the citing line alone, and `check_cite` passes if **any** of them lands in the
window. The fix was to write the subject as a bare token on the same physical line as the cite
(`` `brain_mesh` = `native` `` … `ui/config.py:539`), which is the same advice the paragraph below
gives in a different form: name the symbol, and name it **on the line that cites the number**.

The reason the count is so low is deliberate: rows above cite **symbols and grep-able strings**
for anything that moves — every `analysis/` script and DROCAT's hottest files. Bare `:NNNN`
cites are invisible to that checker (`CITE_RE` needs a path before the colon), so a new row
should name the function, not the line. Column-level meaning of a DROCAT run's own files is
still the run's `_UserGuide_please_read_me.html`; the toolkit-wide map is
`docs/ARTIFACT_INDEX.md`, whose §7 now points here.


## DROCAT workflow visualization (2026-11-09)

Current figure: `data/DROCAT-workflow-viz/workflow_network.html` (52 nodes/51 edges), with SVG/PNG and native saved-state exports. The author's latest `network_layout_2026-11-09 (1).json` is preserved as author_current_layout.json; all positions and full view settings are restored. Producer: analysis/240_drocat_workflow_viz.py; record: records/2026-11-09_DROCAT-workflow-viz/record.md.

Save persistence fixed: startup defaults no longer override the restored state. Native Save persists browser edits; Save HTML downloads a portable copy embedding current layout, styling and anchors. Fresh-file reopening and subsequent Save/reload are verified, including colour/width/anchor edits (html_save_review.json, review_html_save.mjs). Prior rim and undo fixes remain. Source/output hashes: manifest.json. Earlier generation archived under archive/2026-11-09_workflow-before-html-save-fix/. Editorial schematic, not biological measurements.

Shared backend revision: Save HTML is now implemented in DROCAT vispath, embedding graph/style/view state and reopening without browser storage. The workflow delegates to it. The right-panel node editor offers text size and colour (picker/hex/reset); overrides persist in JSON/HTML. Backend suite: 158 passed, 3 skipped. Workflow portable roundtrip passed again. Previous artifact revision archived at `archive/2026-11-09_workflow-before-backend-portable-save/`.

Committed backend/panel generation: DROCAT `7d190a97` (clean). Right-panel node geometry, text and outline cards use aligned controls; outline hex follows selection. Regenerated HTML/SVG/PNG/layout outputs and verified workflow portable saving again. Previous artifact record/output archived at `archive/2026-11-09_workflow-before-committed-panel-refinement/`.

Font-style generation: clean DROCAT `057a4dd2`. Node text card now includes Bold, Italic, font family and Reset style, with mixed-selection indicators and saved-state/undo support. Suite: 158 passed, 3 skipped. Workflow HTML and exports regenerated; authored positions and portable saving verified again. Prior output archived at `archive/2026-11-09_workflow-before-font-style-controls/`.

Latest backend refresh: regenerated HTML and exports from the updated local backend (dirty state/source hash recorded). Exact author positions and portable saving verified, with no browser errors. Prior output archived at `archive/2026-11-09_workflow-before-backend-refresh-151207`.

2026-11-10 refresh: workflow HTML and exports regenerated from the current local backend. Authored layout and portable saving verified; no browser errors. Prior generation archived at `archive/2026-11-10_workflow-before-backend-refresh-170715`.

2026-11-10 Save HTML naming: current source filename plus `_YYYYMMDD_HHMMSS.html` in browser local time. Backend browser test passed and HTML/exports regenerated. Prior output archived at `archive/2026-11-10_workflow-before-timestamped-save-045207`.

2026-11-10 manual-layout revision: imported the author’s network_saved.html, retained enlarged dataset boxes and all geometry/anchor overrides, refined local alignments, and renamed display labels to DROCAT/web UI/Connection. Producer: `analysis/241_refine_manual_workflow.py`; source snapshot and coordinate refinements accompany current HTML/SVG/PNG. Portable save verified; previous generation archived at `archive/2026-11-10_workflow-before-manual-alignment-045957`.

2026-11-10 naming/palette revision: explicit phantom-excluded type-level label; morphological analog/connectivity homolog finding; Alignment; NeuronBridge batch analysis with directional batch matching and multi-line co-labeling. Dataset fills import project theme colours; Type validation matches Type mapping. Full rationale: `data/DROCAT-workflow-viz/naming_review.md`. HTML/SVG/PNG and QA updated; previous generation archived at `archive/2026-11-10_workflow-before-names-colours-051047`.

2026-11-10 latest author import: workflow_network_20261110_133142.html; all author positions, opacities and the transparent DROCAT logo placeholder retained. Interface/access peers share blue; renamed NeuronBridge integration, EM ↔ LM and Path finding; Type validation bold. Regenerated and browser-verified. Prior generation: `archive/2026-11-10_workflow-before-interface-theme-053459`.


2026-11-10 editable PowerPoint export refresh: regenerated from DROCAT `8c45c86f` plus the current working-tree changes (source hashes and dirty state in provenance). Latest author positions and styling retained (52 nodes, 51 edges). The HTML embeds the offline PPTX library and offers a PPTX button for one native editable text box per multiline label; PowerPoint SVG Convert to Shape may still split positioned SVG text. Browser checks passed for exact author positions, portable HTML roundtrip, appearance and anchors; zero browser errors. Prior generation archived at `archive/2026-11-10_workflow-before-pptx-export-141543/`.

2026-11-10 fully native PPTX refresh: regenerated from DROCAT `14b0800e` and the current working-tree changes (provenance records source hashes/dirty state). The workflow PPTX contains 104 native graphic objects (background, 52 nodes, 51 arrows) and 52 native label frames, in separate Graphics and Labels groups. All 51 arrows use native line-end arrowheads; there are zero picture objects and zero embedded media files. Dashed lines preserve native custom dash/gap lengths; dotted lines use native sysDot with round caps. Regression suite: 179 passed, 3 skipped. A transformed fixture verifies dashed/dotted/curved/double-headed arrows, opacity and exact endpoint placement; the fixture and complete workflow were rendered through LibreOffice for visual inspection. Native dot preset was chosen after the tiny custom dash rendered as short pills in LibreOffice. Browser portable save/appearance/anchor checks passed with zero errors. Source layout retained exactly. Prior generation: `archive/2026-11-10_workflow-before-native-pptx-144101/`.

2026-11-10 author layout import: `workflow_network_20261110_143706.html` (SHA-256 `b4d5879d49f3a9a2df0fe9eb828fc66cc70518a55f8cc87d54ef946937f061f8`). Embedded saved state preserved exactly, including positions, styles and anchors. Browser portable save roundtrip passed with 52 nodes and 51 edges, zero errors. Native PPTX has Graphics and Labels groups and 51 native arrows. Previous generation archived at `archive/2026-11-10_workflow-before-author-import-145417/`.


2026-11-10 single line spacing: regenerated from DROCAT c8374433; all 69 text paragraphs use native 100% line spacing. Authored layout and portable saving verified. Prior generation: `archive/2026-11-10_workflow-before-single-spacing-160813/`.
