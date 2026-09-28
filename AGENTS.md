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
├── analysis/        # analysis scripts (Python, driving DROCAT)
├── data/
│   ├── raw/         # immutable exports from DROCAT — never edit by hand
│   │   └── type_mapping/<direction>/{type_mapper_results, TM VEV}/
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

`data/raw/type_mapping/` separates its producers on purpose:
`type_mapper_results/` is the cross-dataset type mapper (`analysis/01`, type-level
pairs with bodyId pools), `TM VEV/` is reserved for
`scripts/RunMappingValidation.py` (bodyId-level validation of that mapping), and
`bridges/` is direction-agnostic — the mapper's bridge *vocabulary* as graphs
(`analysis/09`), never citable as a pair's export. Each folder carries a README stating
which producer writes it and which filename shape belongs to which — the three must never
be cited as each other.

**Two adopted shapes sit inside `FAFB-to-MCNS/TM VEV/` by the user's choice (2026-09-28/29),
not by producer design:** `plot-3d_*` (a standalone skeleton scene) and
`homologs_*` (a Find Homologs run). They are *not* TM VEV output and must never be cited as
validation evidence — `06` and `11` key on `type-map-validation_*`, so their globs and the
21-scenes-per-run invariant ignore both shapes (verified). Note also that
`homologs_MCNS_to_BANC_*` sits under a `FAFB-to-MCNS/` directory: adjacency was chosen over
direction-accurate placement, so **read the folder's own name and its record before quoting
its datasets.**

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
- Connectome exports are large, so **`data/` is git-ignored** (see
  `.gitignore`). Small text tables (< ~1 MB) that a published result depends on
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

Every analysis operation asked for so far, with the command that repeats it and
the files it produces. Interpreter paths: §"Running" in `README.md`; `DROCAT_ROOT`
overrides the parent checkout.

| # | Operation | Command | Outputs |
| --- | --- | --- | --- |
| 01 | Type-map the §0 clock population into both volumes (the app's own exports) | `python analysis/01_type_mapping_clock_baseline.py` | `data/raw/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/mapping_*_<stamp>.{csv,html}` (producer marked `type_mapper` in `run_summary.json`), `records/<date>_type_mapper-baseline/` |
| 02 | Recompute the **claim set** (adopted flows only) vs the pool union | `python analysis/02_clock_claim_set_bodyids.py` | process record → `archive/2026-09-26_records-trim/records/2026-09-26_clock-claim-set-vs-pool-union/` |
| 03 | Per-type membership for plates and figures, applying the curated male-CNS assignment and scoring it against the cited evidence | `python analysis/03_clock_profile_groups.py` | `data/processed/<producer>-clock_profile_groups.json`; process record archived with 02's |
| 04 | Render profiles through visualization → skeleton's backend | `python analysis/04_export_clock_profiles.py --skeleton-mode tube --stamp <name>` | `data/raw/skeleton_profiles/<producer>-<stamp>/{FAFB,MCNS,BANC}/<TYPE>.png` (63 cells, ignored); its run manifest is archived |
| 05 | Minimal-crop the cells and build the A4 portrait plate — add `--single-page` for all 21 rows on one page | `python analysis/05_profile_plate_pptx.py --stamp <name> [--single-page] [--gap-mm 0.25]` | `figures/<producer>-clock_profile_plate.pptx` + `figures/<producer>-clock_profile_plate_<n>.png` (previous set → `archive/<date>_superseded/`), `records/<date>_<producer>-clock-profile-plate-<stamp>/{record.md,plate_manifest.json,provenance.json}`, cells → `data/processed/<producer>-plate_cells_<stamp>/` |
| — | **TM VEV** (the other producer): validate §0's mapping at bodyId level over the whole opposite universe. Runs in DROCAT, strictly sequentially, ~6 h for 2 targets × 4 modes | `cd <DROCAT> && PY=<drocat python> scripts/maintenance/run_tmvev_matrix.sh --targets "male-cns:v1.0,banc_v888" --modes "restrictive,family,aggressive,pooling" --types circadian_clock --out local_data/tmvev-clock-matrix-<date>` | `<queue>/{manifest.tsv,queue.log,<label>.log,type-map-validation_FAFB_to_<X>_<stamp>/}` — read with `scripts/verify_tmvev_run_exports.py <queue>` |
| 06 | Ingest finished TM VEV runs into this repo (results core; scenes follow via `11`, which must be run after it) | `python analysis/06_tmvev_ingest.py --queue local_data/<queue-dir> [--dry-run]` | `data/raw/type_mapping/FAFB-to-{MCNS,BANC}/TM VEV/<target>_<mode>_<stamp>/{validation,expansion,gap_fill,mapping,pooling}/… + report.html + set_coverage.json + parameters.json + _scenes_not_here.txt`, previous run of the same cell → `archive/<date>_pre-<stamp>/<HHMMSS>/data_raw/…`, `records/<date>_tmvev-ingest-<queue>/{ingest_manifest.json,provenance.json}` |
| 07 | Overlay all 21 clock types into one panel per volume and add it as a new deck page, at the plate's scale | `python analysis/07_clock_population_panels.py --stamp <name> [--no-page] [--neuron-alpha 0.2]` | `data/raw/skeleton_profiles/<producer>-population-<stamp>/<COL>/{page HTML, profile, <COL>.png}`, a new LAST page on `figures/<producer>-clock_profile_plate.pptx` + its `_<n>.png` preview, `records/<date>_<producer>-clock-population-<stamp>/` |
| 08 | Compare BANC's own `Class=='circadian_neuron'` (162) with the 198 the FAFB clock maps onto it: per-neuron export + six labelled panels (A, B, **A∪B 207**, A∩B 153, B−A 45, A−B 9) | `python analysis/08_banc_clock_sets_vs_mapped.py --stamp <name> [--no-figures] [--no-page]` | `records/<date>_<producer>-banc-clock-sets-<stamp>/{banc_clock_set_membership.csv, banc_clock_set_summary.csv, run_manifest.json, provenance.json}`, `data/raw/skeleton_profiles/<producer>-banc-sets-<stamp>/<SET>.png` (+ `preview.png` under `--no-page`), its page on `figures/<producer>-clock_profile_plate.pptx` + the `_<n>.png` preview |
| 09 | Ingest an exported **graph view** plus the curated state that makes it reprovable — shape A: a Net-Viz `plot-network_` run folder + edge list + layout; shape B: a type-mapping **panel** `mapping_graph_<stamp>.html` + its saved layout (`--network-html … --kind mapping_graph`) | `python analysis/09_bridge_flow_network.py [--stamp <YYYYMMDD_HHMMSS>] [--dry-run]` or `… --network-html <html> --layout <json> --kind mapping_graph` | `figures/<producer>-<kind>-<stamp>.html` (the view; a viewer re-save may sit beside it as `<same>-layout-bak.json` — index that in the run's record, with the measured difference from the `user_data/` layout), for shape A also `data/raw/type_mapping/bridges/<producer>-flow_network-<stamp>/{_sankey,_heatmap,_xlsx,_guide}` and `user_data/type_mapper_bridges_{edgelist.csv,layout.json}`; for shape B `user_data/type_mapper_mapping_graph_<stamp>_layout.json` (tracked: hand-made inputs, so DROCAT cannot regenerate them), `records/<date>_<producer>-<kind>-<stamp>/{record.md,run_manifest.json,provenance.json}` |
| 10 | Name the **A−B neurons** — BANC's own `circadian_neuron` that FAFB's clock does not claim — and read each one in BOTH mapper directions | `python analysis/10_banc_only_clock_neurons.py` | `data/raw/type_mapping/banc_only_clock_neurons.csv` (9×24, force-added per §3 — a published claim rests on it), `records/<date>_<producer>-banc-only-clock-neurons-nine/{per_type_reverse.csv, record.md, run_manifest.json, provenance.json}` |
| 11 | Relocate a TM VEV run's **scenes** into its ingested folder (they were skipped by `06`, which left every `report.html` scene link dead) | `python analysis/11_relocate_tmvev_scenes.py [--dry-run] [--run <substring>]` | `…/TM VEV/<run>/visualization/plot-3d_*` (git-ignored), a symlink back at the queue path, an append-only addendum in each `_scenes_not_here.txt`, `records/<date>_tmvev-scenes-relocated-<stamp>/{relocation_manifest.json,record.md,provenance.json}` |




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
MB of archived runs sitting as untracked candidates), and **refuses to downgrade** a cell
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
`05 → 07 → 08`, and `08` alone is safe to re-run. Each append is verified additive: page 1
still holds 63 pictures that hash-match their plate cells.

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
`ui/config.py:539`) with `vnc_mesh=False` and `mesh_roi=[]`; `neuron_alpha=0.5`;
**column order male-CNS – FAFB – BANC** (the reference volume sits between the two
it is mapped onto, `05.COLUMNS`); and a per-dataset brain outline hue so the
columns are identifiable by their template — male-CNS `#1F77B4`, FAFB `#FF7F0E`,
BANC `#2CA02C`, all at `--mesh-alpha 0.02`. `brain_mesh_color` takes the alpha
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

**Things that fail silently, so they are gated rather than remembered:**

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
- *Ladder store drift.* A cross-cell invariant ("aggressive keeps family's window rows")
  compares runs, and identical `git_rev` does **not** make them comparable: the four 09-28 BANC
  cells share `8bd99e6` yet ran against four different stores (`scanned_target_universe`
  102,144 → 102,145 mid-queue, mapper snapshot +2.09 MB), which moves `rank_union` — a
  universe-normalized quantity — and with it a tie block. This read as a DROCAT cut defect and
  was not (I-3, refuted by `cb1221a`). `analysis/06` now records `store` per cell and
  `store_drift` per volume in `ingest_manifest.json`, and prints `⚠ … ran against N different
  stores` — treat that line as blocking for any ladder claim, and read
  `parameters.json → input_fingerprint` before quoting cross-cell deltas.
- *No-op re-runs.* `06` and `11` re-hash what is already in place and used to mint a fresh
  dated record folder holding a duplicate manifest; both now return **without** a record when
  they copied nothing (AGENTS.md §5), which is why the 09-29 re-verification of the matrix
  lives in the 09-28 ingest record instead of beside it.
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

**Look at the output.** Several of the traps above produced files that passed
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
on a stable head before filing it as a defect.

**And one commit's lesson is itself worth the rule: `git_rev` is not the control.** What
"survived the clean re-run" was filed as a DROCAT defect (I-3: the top-N window cut claimed
positional rather than chain-ordered). It is not a cut bug — the cut is `order_by_chain` under
a per-band budget, and a chain cut legitimately returns a set that is not bodyId-first, so
inferring a mechanism from the *shape* of the kept rows was invalid. The 09-28 BANC ladder's
four cells ran against **four different stores**: `scanned_target_universe` grew 102,144 →
102,145 mid-queue and the mapper snapshot put on ~2.09 MB, which moves `rank_union`
(a universe-normalized quantity) and with it the tie block and one `APDN3` row. The MCNS
ladder, whose four cells share universe 172,516 and a byte-identical snapshot, came out
byte-stable — that is what a comparable ladder looks like. **Read
`parameters.json → input_fingerprint` for the store, not only for the commit** (06 records
`store` per cell and `store_drift` per volume, and warns when a queue straddles a store
change).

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
- **Subgraph edge overlap cannot validate a mapping over a dense class** — on the
  clock sets, observed presence and the within-branch-pool null differed by less
  than two points.
