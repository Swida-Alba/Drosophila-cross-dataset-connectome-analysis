# `clock-production`

Article codebase and derived data for the research written from
[DROCAT](https://github.com/Swida-Alba/Drosophila-cross-dataset-connectome-analysis).
DROCAT is the backend and stays the backend: every pipeline module, dataset table
and cache lives in the parent checkout and is read from here through
`drocat_backend.py`. Project rules — data, analysis, records, git — are in
[AGENTS.md](AGENTS.md); read them before adding scripts or data.

To cite a file this repo produced — which script wrote it, which DROCAT symbol it drove,
which record certifies it, and which *basis* its count sits on — use
[ARTIFACT_INDEX.md](ARTIFACT_INDEX.md).

Pending analyses and implementation handoffs are indexed in
[todo-list/README.md](todo-list/README.md). Start there for the connectivity-first
clock-candidate exploration and vector_v2–NBLAST benchmark plan.

```
analysis/         numbered analysis scripts, driving DROCAT
todo-list/        pending analysis plans and implementation handoffs
data/raw/         immutable DROCAT exports          (git-ignored)
data/type_mapping/ the mapping workspace            (ignored; result cores force-added)
data/clock_*/     the small published tables         (in git)
data/processed/   regenerable derived files         (git-ignored)
figures/          the current deliverables          (in git, newest only)
user_data/        hand-curated inputs, indexed      (in git)
records/          one dated folder per deliverable run
archive/          everything superseded, mirrored by path
```

## Git model

This folder is a repository of its own, with history unrelated to DROCAT — the
effect of an orphan branch, without the coupling: a real branch of DROCAT would
delete this folder every time you `git switch` back to `v4.5.0`.

- branch `clock-production`; `archive/clock-connectome` holds the two commits
  inherited from the retired `~/Desktop/clock-connectome` skeleton (local only)
- **published** as the rewritten `clock-production` branch of the
  [DROCAT GitHub repository](https://github.com/Swida-Alba/Drosophila-cross-dataset-connectome-analysis/tree/clock-production):
  code and records only — `analysis/`, `records/`, `docs/`, `README.md`,
  `AGENTS.md`, `ARTIFACT_INDEX.md`, `drocat_backend.py`, `.gitignore`,
  `.gitattributes` and `publish_clock_production.sh`. `data/`, `figures/`,
  `archive/`, `workspaces/`, `article-level/`, `_plan/`, `todo-list/` and
  `user_data/` stay on this machine; `data/` and `figures/` regenerate by
  re-running `analysis/` in order against DROCAT, and the records carry the
  expected file digests
- publishing is repeatable and rewrites history: `./publish_clock_production.sh`
  mirrors this folder, strips the excluded paths with `git-filter-repo`, and
  force-pushes the single leaf branch — which never merges into `v4.5.0`; this
  checkout stays the source of truth
- a standalone checkout of the published branch is not inside a DROCAT tree,
  so `drocat_backend.py` needs `DROCAT_ROOT` pointing at your DROCAT clone;
  check the branch out with `git worktree add ../clock-produced clock-production`
  (or `git clone --branch clock-production --single-branch`), never by
  switching branches inside a DROCAT checkout
- DROCAT still ignores this folder through `.git/info/exclude`, a local file,
  so `v4.5.0` carries no commit for it

## Reaching the backend

`drocat_backend.py` is the only module that resolves DROCAT. `DROCAT_ROOT`
overrides the parent-directory default (the Windows re-test clone, CI).

```python
import drocat_backend as be

be.use_drocat()                      # DROCAT root + src/ on sys.path
from comparison.mapping_validation import categorize_pool_targets

record = be.new_record("01-clock-subgraph")   # records/2026-09-26_01-clock-subgraph/
be.write_provenance(record)                    # + provenance.json
be.TYPE_MAPPING                            # data/type_mapping/ (moved out of data/raw/ on 2026-10-03)
be.USER_DATA / "clock_cell_lists.csv"          # hand-curated input
be.output_root()                      # DROCAT's ui/local_config.json default_output_dir
```

### Backend map (paths relative to the DROCAT root)

The pipeline docs are authoritative for behaviour — they change; this table only
says where to look.

| Backend | DROCAT location | Feeds |
| --- | --- | --- |
| Type-mapping validation pipeline (TM VEV) driver | `scripts/RunMappingValidation.py` | `type-map-validation_<src>_to_<tgt>_<ts>/` run folders |
| TM VEV engine | `src/comparison/mapping_validation.py` (`MappingValidationConfig`:154, `categorize_pool_targets`:1788) | verdicts, pool categories |
| Pooling / report / scenes | `src/comparison/mapping_validation_pooling.py`, `mapping_validation_report.py`, `mapping_validation_visualize.py` | `report.html`, scene HTMLs |
| Run gates | `scripts/verify_tmvev_run_exports.py`, `scripts/verify_tmvev_run_parity.py` | export + verdict-parity assertions |
| Cross-dataset comparison | `src/comparison/comparison_analyzer.py`, `html_report_generator.py`, `metrics.py`, `type_coverage.py` | `cross-dataset_*/` runs |
| Morphology search benchmark | `src/morphology_comparison.py`, `src/morphology.py` | MRR / Hit@k / AUC tables |
| Connectivity + skeleton caches | `src/synapse_cache.py`, `src/build_connection_cache.py`, `src/build_connectivity_profile_cache.py` | per-neuron profiles |
| Dataset table resolution | `src/flywire_ids.py:118` `resolve_flywire_dataset_dir` | `datasets/<name>/…synapse_table.parquet` |
| Bundled neuron indexes | `neuron_indexes/<dataset>_v<ver>/neuron_index.parquet` | type vocabularies |
| Pipeline docs | `docs/technical/TYPE_MAPPING_VALIDATE_EXPAND_VISUALIZE_PIPELINE.md`, `docs/core-features/TypeMappingValidateExpandVisualize_Guide.md`, `docs/core-features/CrossDatasetComparison_Guide.md` | conventions, output layout |
| Agent skill copies | `skills/type-mapping-validation/`, `skills/drocat-usage/` | run recipes per tab |

Datasets on disk: `banc_v626`, `banc_v888`, `flywire_FAFB_v783`,
`hemibrain_v1_2_1`, `male-cns_v0_9`, `male-cns_v1_0`, `manc_v1_0`, `manc_v1_2_1`,
`manc_v1_2_3`, `optic-lobe_v1_1`.

## Running

Call the interpreter by absolute path. There is no conda env named `DROCAT`, and
`conda activate DROCAT && python …` fails silently into the base interpreter
(different pytest, different pandas), so a green run there is not this project's
result.

| Machine | Interpreter |
| --- | --- |
| macOS (this box) | `/Users/apple/anaconda3/envs/drocat-4.5.0/bin/python` |
| Windows re-test box | `C:\Users\krlen\anaconda3\envs\drocat-4.5.0\python.exe` (console code page 936) |

Real-data run output: `be.output_root()` →
`/Users/apple/Local/connection_data/DROCAT_data`. The literature collection and
the article's structure drafts stay where they are, under the DROCAT checkout's
ignored `background_research/` — `article_plan/analysis/` still holds the
clock-motif scripts that produced Fig 7, and `clock_motif_evidence.md` documents
them; nothing here re-implements them.

## What DROCAT tooling does NOT see this folder

Deliberate, and verified 2026-09-26: `tool.black`'s `extend-exclude` in
DROCAT's `pyproject.toml` lists `clock-production`, so a `black .` from the app
root skips these files; `pyrightconfig.json` `include` is an explicit list that
omits this folder; `pytest` `testpaths` is `tests`. So formatting and type
checking here are this repo's own business — run tools from inside `clock-production`.
