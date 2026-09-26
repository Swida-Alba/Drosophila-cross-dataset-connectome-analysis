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
│   └── processed/   # derived files — regenerable by scripts in analysis/
├── user_data/       # manually prepared data (curated by hand, not from DROCAT)
└── records/         # one dated folder per analysis run
```

## 3. Data rules

- `data/raw/` is append-only: written once by an export script, then never
  edited, renamed or deleted. Corrections happen downstream in
  `data/processed/`, never in place.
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
  (the profiling run behind `user_data/mcns_5thsLNv_LNd6_assignment.csv` is 7.2 MB).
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

- Every analysis run gets a folder `records/YYYY-MM-DD_short-topic/` containing
  `record.md` (date, question, script(s) run, dataset + version, key parameters,
  main results, decisions, next steps), `provenance.json`, plus the figures and
  small summary tables from that run.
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
| 01 | Type-map the §0 clock population into both volumes (the app's own exports) | `python analysis/01_type_mapping_clock_baseline.py` | `data/raw/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/mapping_*_<stamp>.{csv,html}`, `records/<date>_type-mapping-clock-baseline/{record.md,provenance.json,run_summary.json}` |
| 02 | Recompute the **claim set** (adopted flows only) vs the pool union | `python analysis/02_clock_claim_set_bodyids.py` | `records/<date>_clock-claim-set-vs-pool-union/{record.md,claim_set.json}` |
| 03 | Per-type membership for plates and figures, applying the curated male-CNS assignment and scoring it against the cited evidence | `python analysis/03_clock_profile_groups.py` | `data/processed/clock_profile_groups.json`, `records/<date>_clock-profile-groups/{groups_summary.json,provenance.json}` |
| 04 | Render profiles through visualization → skeleton's backend | `python analysis/04_export_clock_profiles.py --skeleton-mode tube --stamp <name>` | `data/raw/skeleton_profiles/<stamp>/{FAFB,MCNS,BANC}/<TYPE>.png` (63 cells, ignored), `records/<date>_clock-profile-plates-<stamp>/run_manifest.json` |
| 05 | Minimal-crop the cells and build the A4 portrait plate | `python analysis/05_profile_plate_pptx.py --stamp <name>` | `records/<date>_clock-profile-plate-<stamp>/{clock_profile_plate.pptx,plate_preview_<n>.png,plate_manifest.json,record.md}` (cropped intermediates ignored) |

**Plate spec the article settled on (04/05 defaults):** tube mode; viewport
1600×900 at scale 2; `brain_mesh='native'` (the tab's own default,
`ui/config.py:539`) with `vnc_mesh=False` and `mesh_roi=[]`; `neuron_alpha=0.5`;
one shared **minimal** content box per column (never padded to a square), then
aspect-fitted into a slot whose height is derived from the columns' own aspects.

Useful switches on 04: `--types A,B` (subset; colours stay stable because the
palette is sliced from the global type order), `--columns FAFB,MCNS,BANC`,
`--viewport 1600x900`, `--views front`, `--auto-crop`, `--neuron-alpha 0.5`,
`--brain-mesh none|native`, `--skeleton-mode line|tube`.

**Run order:** 04 and 05 read `data/processed/clock_profile_groups.json`, which
§3 keeps untracked because 03 regenerates it — so a fresh clone runs 01 → 02 → 03
before 04/05. The plate's cropped intermediates under `records/*/cropped/` are
ignored for the same reason.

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
- *Preview canvas.* One shared preview canvas makes the slides overprint each
  other and the labels look garbled — that is a preview defect, not a deck one.
  05 writes `plate_preview_<slide>.png` per slide, and the deck is inspected
  through it because the geometry gates cannot see a bad layout.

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

| Artifact | DROCAT commit | Quotable? |
| --- | --- | --- |
| 01/02 mapping + claim-set numbers | `d7da979`, **dirty tree** | no — re-run after DROCAT commits |
| 04/05 profile plate | `d7da979`, **dirty tree** | no — same |

`drocat_dirty: true` means the modules that produced the artifact were uncommitted
at the time, which is exactly the state §5 refuses to publish.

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
  own panel carries the same warning (`ui/components/type_mapping_panel.py:404-408`,
  which names 205-vs-198 on this query).
- **Subgraph edge overlap cannot validate a mapping over a dense class** — on the
  clock sets, observed presence and the within-branch-pool null differed by less
  than two points.
