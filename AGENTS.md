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
  FAFB ids (§9 → `docs/rules/data-caveats.md`)).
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
- **Which skill covers which job, what each one obliges you to do, and where the
  skills now lag DROCAT's source are indexed at `docs/rules/drocat-skills.md`.**
  Read it before driving any DROCAT surface; it also states which comparison lane
  each script drives and why (the `+`-bearing tier-0 anchor defect behind that
  split was fixed DROCAT-side on 2026-10-12; the lane choice did not change), and
  lists the DROCAT-side issue reports filed from this repo.
- **Never copy a DROCAT module into this repo, and never edit DROCAT's pipeline
  code from an article session.** A local fork of `mapping_validation` is how a
  published number stops being reproducible. If a pipeline behaviour blocks a
  figure, fix it in DROCAT as its own commit, then re-record provenance here.
- Dataset versions matter. Record which dataset every analysis used (e.g.
  `flywire_FAFB_v783`, `hemibrain_v1_2_1`) and never mix versions within one
  analysis unless the mixing is intentional and documented.

## 2. Repository layout

Where every artifact lives and what each directory is for. Kept in full at `docs/rules/repository-layout.md`.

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
- **Derived data lives in the folder of the data it derives from, not beside it.** A statistic or figure computed from a run's outputs belongs inside that run's data folder as one self-contained subfolder (README + tables + figures), force-added whole, not in a new top-level directory — the user's rule, 2026-10-13, which moved `statistics/` to `data/profiling_and_comparison/similarity_statistics/`. Such a subfolder keeps **only the latest generation**: a re-run replaces the files in place and superseded manifests go to `archive/`.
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
- Deliverables are not records; see `docs/rules/records-rules.md`.
- `article-level/article_keynotes.md` is the user's notebook: read it, but
  create or edit it only when the current request explicitly says so; analysis
  output goes to `records/`.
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
- Published as the rewritten `clock-production` branch of the DROCAT GitHub
  repo (code only, via `publish_clock_production.sh`); never merged into
  `v4.5.0` (see `README.md`).

## 7. Reusable operations

Every analysis operation asked for so far, with its command and outputs. The full section -
including the per-operation notes after the table, and the four traps that fail silently - is in
`docs/rules/reusable-operations.md`. Read it before re-running or extending any operation below.

| # | Operation |
| --- | --- |
| 01 | Type-map the §0 clock population into both … |
| 02 | Recompute the claim set (adopted flows only) … |
| 03 | Per-type membership for plates and figures, … |
| 04 | Render profiles through visualization → … |
| 05 | Minimal-crop the cells and build the A4 … |
| — | TM VEV (the other producer): validate §0's … |
| 06 | Ingest finished TM VEV runs into this repo … |
| 07 | Overlay all 21 clock types into one panel per … |
| 08 | BANC's clock population defined four ways — … |
| 09 | Ingest an exported graph view plus the … |
| 10 | Name the A−B neurons — BANC's own … |
| 11 | Relocate a TM VEV run's scenes into its … |
| 12 | Render a named set of BANC skeletons for … |
| 13 | male-CNS's native clock set M against the 204 … |
| 14 | Export the native clock annotation tables for … |
| 15 | Export the FAFB `circadian_clock` type … |
| 16 | Combine the native annotation and the mapper … |
| 21 | Append the roster pair to the deck — the … |
| 22 | Draw the 22 curated `unmatched` BANC neurons … |
| 23 | Write the 245-neuron route population as one … |
| 24 | Allocate the 26 `route_added` neurons to a … |
| 25 | Pack that allocation into one self-contained … |
| 26 | Publish the 245-neuron route population with … |
| 27 | Remove the rejections nobody corrected from … |
| 28 | Add the validated-basis plate (male-CNS 245 / … |
| 29 | Count how deeply each volume's clock … |
| 30 | Give every row of `31`'s tier ladders a panel … |
| 31 | Rewrite `29`'s depth reading as tier ladders … |
| 32 | Write BANC's verified population as one row … |
| 33 | Assemble the map-back evidence for that one … |
| 34 | Pack that evidence into ONE self-contained … |
| 35 | Publish the validated table with the verified … |
| 36 | Per-type left/right symmetry of the deck's … |
| 37 | Assign a side to BANC's side-unannotated … |
| 38 | Write the left/right counts onto deck pages 1 … |
| 39 | The statistics of the symmetry among the … |
| 40 | Page 4's nine population panels as rendered … |
| 41 | The validated `SMP227` split as an … |
| 42 | The expanded `CB4091` / `SMP217` allocation … |
| 43 | Re-draw the four existing network views on … |
| 44 | Export a layout backup for each live network … |
| 45 | Rename `22`'s deck to the article's … |
| 46 | The 22 curated BANC `unmatched` neurons as an … |
| 47 | The `5thsLNv_LNd6` double claim as an edge … |
| 48 | The simple, type-level version of the male … |
| 49 | `41`'s and `47`'s networks merged into one … |
| 50 | The crop review (the user, 2026-10-09, after … |
| 51 | BANC's two no-flow settlements as an edge … |
| 52 | The crop schemes drawn on the neurons they … |
| 53 | The settled-type label map exported as the … |
| 54 | The clock populations' connectivity profiles … |
| 55 | The same population's morphology compared — one multi-dataset suite folder holds every volume's intra matrices (both methods) and the six ordered cross pairs … |
| 56 | Top+front pair pages for the banc03 plate … |
| 57 | A top-views grid page after plate page 4, from page 4's own scenes … |
| 58 | Per-type cohesion: is each clock type closer to its … |
| 59 | The cohesion census drawn, one figure per … |
| 60 | Type-level Find Homolog at the UI defaults → top-6-type visualization → vector_v2 values only (rev 5); preflight + pilot measured the cohort shape (rev 4) … |
| 62 | Per-type top-3 analogues of `60`'s pair table, ranked by `rank_union` and by `jaccard` separately, then drawn as four `legend_mode='tree'` skeleton pages … |
| 63 | Per-dataset intra-clock direct network at the full-connection baseline (FAFB/MCNS synapse≥1, BANC≥3) via the Connection>Network backend … |
| 64 | Cross-dataset conservation: FAFB∧MCNS conserved clock connections + BANC agreement, standard-≥3 and density-aligned (`auto`) regimes, direct + non-clock one-interlayer, via the Cross-dataset>Paths backend … |
| 65 | BodyId-level transmitter conservation under the 100% within-type rule (the type-edge `nt_type` is a `first`-aggregate that hides heterogeneity) … |
| 66 | Draw each clock edge's conservation class with its value (unique / shared by 2 / conserved in 3 as Greys / Greens / Oranges ramps on one 0–800 domain, white = none, one parallel colourbar each), each conserved-in-3 edge coloured by the FAFB+male-CNS majority (ignoring unknown; white→NT ramps so shade = synapses; grey = pair-disagreed) and outlined where BANC differs, and, per volume, a white→theme page and a transmitter version whose ramps run theme→NT, with both metrics embedded (synapses 0–800, connection ratio 0–1), via vispath's per-cell `cell_fill`/`cell_outline` API … |
| 67 | Expand `53`'s LabelMapper into one padded per-dataset table of the 21 clock types (7 cols: validated_type + FAFB/MCNS/BANC bodyId and native type), sections in the plate order parsed from `docs/type_order.md`, each block max(FAFB,MCNS,BANC) rows tall, short columns blank … |
| 68 | Standalone bodyId-level connectivity + morphology comparisons for APDN3, s-CPDN3A-E and s-CPDN3B/C/D as **direct runs** of the current UI backends (54-style tier-0 label-overlay connectivity with bodyId level ON; 55-style one-folder morphology suite with both methods, the LabelMapper type cards and the matched-label cross), all three volumes, plus a within/between summary computed from the direct group bodyId matrices … |
| 69 | Split `63` by soma side (`separate_hemispheres` + `symmetry_analysis`): ipsi (L-L & R-R) vs contra (L-R & R-L), conserved = both mirror directions present, then eight heatmaps (per class the all-three consensus + one volume page, one shared domain per class) and four networks (combined 42-node, inter-hemisphere, ipsi/contra 21-node with weight-bin opacity) … |
| 70 | Regroup the s-CPDN3B/C/D neurons into three groups per volume from the connectivity `rank_corr_union overall` and morphology `vector_v2` bodyId scores separately and jointly (spectral clustering on `(s + 1) / 2` affinities, equal-weight joint affinity), then draw the joint groups through the visualization → skeleton backend (`layer_map_csv`, tree legend, tube skeletons, native brain mesh) … |
| 71 | Hemisphere-balanced separation tests for APDN3 / s-CPDN3A-E against the non-DN3 floor (DN2), keeping only jaccard, vector_v2, NBLAST and rank_union: 10 seeded draws at equal left/right counts, k=2–30 (A-E; APDN3 caps at 6), scored by the minimum within-group `jaccard overall`, and drawn as a scatter with the floor (PNG + PPT-safe editable SVG) … |
| 72 | Re-emit the live connectivity report sets (54 21-type + the three 68 standalone groups) from their saved matrices without re-scoring: embed Plotly on the first heatmap card of `report.html` and every `report_<dataset>.html`, keep jaccard/cosine/rank_union in one column × three rows, archive the old reports and the hidden metric heatmaps, and keep all five CSV matrices … |
| 73 | Create custom figures under `data/profiling_and_comparison/figures/`: a filled floor scatter (minimum-size-2 repair for skipped high-k draws), the 21-type type-average bodyId Jaccard heatmaps in `docs/type_order.md` order without clustering, and APDN3 + s-CPDN3A-E bodyId Jaccard heatmaps grouped by type with within-type clustering, all rendered through the vispath heatmap backend … |
| 74 | The bodyId layer under the clock type matrix: the same Network query at `skip_bodyId=False`, twice per volume (floor 1 = pre, floor 3 = the article floor) — per-type bodyId coverage with and without autapses, and per-pair weight + `connection_ratio` + floor-conditioned `connection_ratio_adj`, drawn as two PPT-safe PNG/SVG pages (needs DROCAT `c868dd3`; `--figure-only` redraws from the tracked tables) … |
| 75 | Append the validated soma side to BANC's validated 198 as a new table (`BANC_validated_198_somaSide.csv`): the 192 `banc_v888` `Soma side` values plus the six empty SMP217 neurons from `37`'s validated skeleton-density rule — 101L/97R, per-type equal to page 3's symmetry table, original columns untouched … |
| 76 | Per-type bodyId coverage as vispath heatmap pages: presynaptic / postsynaptic coverage per volume (white → the volume's brain-mesh hue, pinned 0–100 %) and the three-volume average coloured like `clock_conservation_heatmap_heatmap.html` (class = volumes carrying the pair: Greys 1 / Greens 2 / Oranges 3), Show Values one decimal except `100`, zero seeded into the ignore list (needs DROCAT `4e1107d`) … |
| 77 | Clock-to-clock connections through **one non-clock relay neuron** with **no direct synapse at any weight**: Complete Paths (`path_mode='all'`, `max_interlayer=1`, standard ≥3, source = target = the 21 clock types), keep one non-clock intermediate, scan the raw cache for direct pairs at ≥1, rank by the weaker hop (`min_weight`); tables `16_one_interlayer_*` |
| 79 | The **13 clock pairs that relay through one non-clock neuron in all three datasets** (`77`-qualified) as one 21-node vispath network (strength = Σ all parallel route bottlenecks; three-volume mean; dropdown **Relayed Synapses / Connection Ratio / Adj. Ratio**), plus one relay page per volume, one resolved-intermediate page, one solid conserved-intermediate page (8 routes / 6 classes / 14 edges) and the exportable edge-arrow legend. Details in `docs/rules/reusable-operations.md` |
| 80 | **R7/R8 → the 21 clock types at ≥3, max 3 interlayers, budgeted + corridor** — one direct FNC run per volume; source = every R7/R8-family bodyId (2,672/2,629/1,843), target = the 685 clock bodyIds; budgeted tau 8/9/3 (bitten/bitten/complete), corridor 2,423/9,366/1,478 routes; all 42 group-pairs and 21 types reached; BANC 23.5 % untyped relays. Details in `docs/rules/reusable-operations.md` |
| 131 | The **31-type regrouping's intra-clock direct network**: a 31-label LabelMapper derived from `data/clock_validated_31types/combined_31types_per-dataset.csv` (14 non-DN3 + 4 APDN3 + 12 s-CPDN3 + l-CPDN3; 242/245/198), the same Connection > Network backend and ≥3 floor as `63`, outputs file-identical `01_baseline_network_*` tables in `data/clock-network-31types/` (FAFB 319 / male-CNS 339 / BANC 205 edges; 31 labels each), plus the map JSON/CSV and a README; the conservation/hemisphere/relay lanes stay 21-type |
| 132 | The **31-type per-volume pages** mirroring `66`'s 21-type pair: 31 × 31 network (white → theme, 0–800) and transmitter (dominant NT, dotted = not 100 % consistent) for FAFB/MCNS/BANC; 319/339/205 cells, 51/0/18 dotted edges, plus `07_nt_per_type_edge_*`. Details in `docs/rules/reusable-operations.md` |
| 133–150 | The **31/32-type figure mirrors** (32 canonical) and the FAFB+MCNS **FMshared** set: conservation, coverage, hemisphere, relay, I/O and conserved matrices; 54 figures each, 28 FMshared. Details in `docs/rules/reusable-operations.md` |

## 8. Reproducibility state of each artifact

Per-artifact reproducibility state and the commit each state was measured at. Kept in full at `docs/rules/reproducibility-state.md`.

## 9. Data caveats already paid for

Caveats already resolved - read before re-deriving a count or questioning a number. Kept in full at `docs/rules/data-caveats.md`.

## 10. This file's size budget

`AGENTS.md` must stay under **24,000 bytes**. Qoder injects it whole into every request and only
warns when it is oversized - it does not truncate - so an oversized file makes every request in
this workspace fail outright. Mechanism, measured numbers and the lossless-move census are in
`docs/rules/document-size-budget.md`.

Rules for editing this file:

1. Check before committing: `wc -c AGENTS.md` must print under 24,000.
2. Detail goes to `docs/rules/<topic>.md`, with a pointer left here - never the reverse.
3. A pointer names its file and says when to read it.
4. Move whole sections verbatim; do not paraphrase a section into its doc file.
