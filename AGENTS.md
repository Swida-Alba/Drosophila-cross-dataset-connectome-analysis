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
  FAFB ids (§7).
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
- Connectome exports are large, so **`data/` is git-ignored** (see
  `.gitignore`). Small text tables (< ~1 MB) that a published result depends on
  may be force-added with `git add -f` — that exception exists because a force-
  added table is the only versioned copy of a run DROCAT has since moved past.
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

## 7. Data caveats already paid for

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
