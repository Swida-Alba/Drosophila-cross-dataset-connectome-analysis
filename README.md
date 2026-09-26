# `_data_production` — article codebase and derived data

Research-article material derived from [DROCAT](https://github.com/Swida-Alba/Drosophila-cross-dataset-connectome-analysis).
**DROCAT is the backend**: every pipeline module, dataset table and cache stays
in the parent checkout (`..`) and is read from here by path. This repo holds only
article-facing scripts, the cited evidence tables, and figures.

## Git model

`_data_production/` is a repository in its own right, with history unrelated to
DROCAT (the effect of an orphan branch, without the checkout coupling — a real
branch of DROCAT would delete this folder every time you `git switch` back to
`v4.5.0`).

- branch: `data-production`
- remote: **none configured yet** — this lives on this machine only
- DROCAT ignores it through `.git/info/exclude` (a local file, so no commit on
  `v4.5.0` and nothing here can be staged into the app by accident)
- to publish it later as a standalone branch of the same GitHub repo:
  `git remote add origin https://github.com/Swida-Alba/Drosophila-cross-dataset-connectome-analysis.git && git push -u origin data-production`

## Reaching the backend

`drocat_backend.py` is the single place that resolves DROCAT. `DROCAT_ROOT`
overrides the parent-directory default (the Windows re-test clone, CI).

```python
import drocat_backend as be
be.use_drocat()                      # DROCAT root + src/ on sys.path
from comparison.mapping_validation import categorize_pool_targets

be.DATASETS / "banc_v888" / "banc_v888_synapse_table.parquet"
be.CACHE / "hemibrain_v1_2_1" / "connections.parquet"
be.output_root()                     # DROCAT's ui/local_config.json default_output_dir
be.write_provenance(out_dir)         # provenance.json beside the artifacts
```

## Rules

1. **Never copy a DROCAT module into this repo.** If a pipeline behaves wrongly
   for the article, fix it in DROCAT and re-record provenance. A local fork of
   `mapping_validation` is how a published number stops being reproducible.
2. **Every artifact folder carries `provenance.json`.** `drocat_dirty: true` means
   the run used an uncommitted DROCAT tree, so the number ties to no commit — it is
   a working figure, not a quotable one, until DROCAT is committed and re-run.
3. **Raw inputs stay in DROCAT.** `.gitignore` blocks parquet/hdf5/nifti/zips/pickle;
   one file over 100 MB makes the push rejectable, and the only way back is a
   history rewrite. Evidence CSVs under `analysis/out/` are tracked on purpose.
4. Regenerable scratch goes in `scratch/` (ignored). Never delete a superseded run
   folder — DROCAT's convention is a `RETIRED.txt` naming the replacement.

## Running

Call the interpreter by absolute path. There is no conda env named `DROCAT`, and
`conda activate DROCAT && python …` fails silently into the base interpreter
(different pytest, different pandas), so a green run there is not this project's
result.

| Machine | Interpreter |
| --- | --- |
| macOS (this box) | `/Users/apple/anaconda3/envs/drocat-4.5.0/bin/python` |
| Windows re-test box | `C:\Users\krlen\anaconda3\envs\drocat-4.5.0\python.exe` (console code page 936) |

Real-data caches and run output: `/Users/apple/Local/connection_data/DROCAT_data`,
read through `be.output_root()`; `datasets/`, `cache/` and `neuron_indexes/` sit in
the DROCAT checkout.

## Backend inventory this article draws on

Paths are relative to the DROCAT root. The pipeline docs are authoritative for
behaviour — they change; this table only says where to look.

| Backend | DROCAT location | Feeds |
| --- | --- | --- |
| Type-mapping validation pipeline (TM VEV) driver | `scripts/RunMappingValidation.py` | `type-map-validation_<src>_to_<tgt>_<ts>/` run folders |
| TM VEV engine | `src/comparison/mapping_validation.py` (`MappingValidationConfig`:154, `categorize_pool_targets`:1788) | verdicts, pool categories |
| Pooling / gap-fill / report / scenes | `src/comparison/mapping_validation_pooling.py`, `mapping_validation_report.py`, `mapping_validation_visualize.py` | `report.html`, scene HTMLs |
| Run gates | `scripts/verify_tmvev_run_exports.py`, `scripts/verify_tmvev_run_parity.py` | export + verdict-parity assertions |
| Cross-dataset comparison | `src/comparison/comparison_analyzer.py`, `html_report_generator.py`, `metrics.py`, `type_coverage.py` | `cross-dataset_*/` runs |
| Morphology search benchmark | `src/morphology_comparison.py`, `src/morphology.py` | MRR / Hit@k / AUC tables |
| Connectivity + skeleton caches | `src/synapse_cache.py`, `src/build_connection_cache.py`, `src/build_connectivity_profile_cache.py` | per-neuron profiles |
| Dataset table resolution | `src/flywire_ids.py:118` `resolve_flywire_dataset_dir` | `datasets/<name>/…synapse_table.parquet` |
| Bundled neuron indexes | `neuron_indexes/<dataset>_v<ver>/neuron_index.parquet` | type vocabularies |
| Pipeline docs | `docs/technical/TYPE_MAPPING_VALIDATE_EXPAND_VISUALIZE_PIPELINE.md`, `docs/core-features/TypeMappingValidateExpandVisualize_Guide.md`, `docs/core-features/CrossDatasetComparison_Guide.md` | conventions, output layout |
| Agent skill copies | `skills/type-mapping-validation/`, `skills/drocat-usage/` | run recipes per tab |

Datasets on disk: `banc_v626`, `banc_v888`, `flywire_FAFB_v783`, `hemibrain_v1_2_1`,
`male-cns_v0_9`, `male-cns_v1_0`, `manc_v1_0`, `manc_v1_2_1`, `manc_v1_2_3`,
`optic-lobe_v1_1`.

## Caveats already paid for (verify before quoting)

- **BANC connectivity cache is ROI-pair granular, not neuron granular** (measured
  2026-09-23). Whole-graph BANC statistics come from
  `datasets/banc_v888/banc_v888_synapse_table.parquet`; the cache is fine for
  per-neuron lookups only.
- **`cache/hemibrain_v1_2_1/connections.parquet` carried ~20.6k rows in another
  dataset's id space** (measured 2026-09-23) — inert for id-keyed joins, corrupting
  for whole-table counts. Re-check against `cache_manifest.json`.
- **Read `validation/validation_results.csv` with `dtype={"source_bodyId": str,
  "target_bodyId": str}`.** Blank targets widen 18-digit FAFB ids to float64 and
  silently round them, which empties every join.
- **`matched` is a target-side `category`, not a source-side `verdict`**; the mutual-best
  pair count in `pair_summary.csv` is `best`. Never mix the two in a caption.
- **Never state an enrichment factor without naming its null** — uniform-random vs
  degree-matched differ by more than an order of magnitude on the clock subgraph.
