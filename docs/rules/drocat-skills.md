# DROCAT's bundled agent skills — index, obligations, and what they do not say

Pointer from `AGENTS.md` §1. Read this **before driving any DROCAT surface** — a
UI tab, a backend module, a `scripts/` runner, or a TM VEV validation run. It exists
because §1 mandates using the skills, and because a session that reaches a skill
cold burns a whole context window on `type-mapping-validation/SKILL.md` alone.

Every fact below is a citation, not a recollection. Line numbers were checked on
2026-10-11 against DROCAT's working tree; re-verify any that carries a decision.

## Where the skills live, and whether you can invoke them

- Path: `<DROCAT>/skills/<name>/SKILL.md`, where `<DROCAT>` is
  `drocat_backend.DROCAT` — resolve it there, never as a literal path (§1).
- **Reachability differs from availability.** The workspace root is this repo, and
  the skills sit one level up in DROCAT, so only `type-mapping-validation` is
  exposed for `Skill` invocation in a `clock-production` session; the other four
  exist on disk with valid frontmatter but must be read as files. Check your own
  skill listing each session: if the name is listed, invoke it; if not, `Read` its
  `SKILL.md`. Do not conclude a skill is missing because it is not invokable.
- All five have `agents/` and most have `modules/`, `references/`, `scripts/`
  subfolders. `skills/drocat-backend/modules/*.md` is the layer-2 per-module
  contract — that is where a comparer's parameters and output files are described.

## Which skill covers which job

| Skill | Layer | Use it when | Files that matter here |
| --- | --- | --- | --- |
| `drocat-install` | 0 | Environment repair, fresh machine, conda env `drocat-4.5.0` | `SKILL.md` |
| `drocat-usage` | 1 | Reproducing **one UI tab's** analysis end-to-end without opening the UI (pathfinding, Connectivity, Morphology, NeuronBridge, FlyLight, skeleton/path visualization) | `SKILL.md`, `tabs/<tab>.md`, `scripts/run_direct.py` |
| `drocat-backend` | 2 | Composing **several** tabs' functions, or setting a parameter the UI does not expose — this repo's normal case | `SKILL.md`, `modules/*.md`, `references/module-index.md`, `scripts/run_module.py` |
| `type-mapping-validation` | 1+2 | Any TM VEV run, ingest, scene relocation, gap-fill proposal (operations `06`, `11`, `20`, `22`, `27`, `32`, `35`) | `SKILL.md` (long — read the sections named below, not the whole file) |
| `repository-audit` | meta | Auditing a repo's code/docs/exports/skills systematically, i.e. the pass that produced this file | `SKILL.md`, `references/` |

Routing rule of thumb: **one tab → layer 1; across tabs → layer 2; mapping
validation → its own skill.** `AGENTS.md` §7's register names the operation, this
table names the skill to read before running it.

## What each skill obliges you to do (only the parts that bite)

**Layer 2 (`drocat-backend/SKILL.md`).**
- Finish the operation in-session: prepare the smallest safe composition, execute
  it in the versioned environment, validate the artifacts, then report command,
  output paths, counts, warnings and the scientific limitation (§"Completion
  contract").
- Never guess a backend signature — probe it with `inspect.signature` at import
  time (§"Verify a signature before composing"). This is the rule that saves you
  when a skill module's constructor sample is stale; see the note on
  `label_mapping_file` below.
- Run with Python 3.11 in `drocat-4.5.0`, `PYTHONNOUSERSITE=1`, and `PYTHONPATH`
  covering `src/`, the repo root and `vispath-subproject/src`. The launchers
  (`skills/drocat-backend/scripts/run_module.py`,
  `skills/drocat-usage/scripts/run_direct.py`) resolve the root for you.
- Always set an output folder. `ComparisonParameters.output_folder` defaults to
  `'.'`, so an unset value writes `cross-dataset_*` folders into the repo tree
  (§"Test isolation"). Use absolute paths.
- Never print or commit `config.json` or any token; read credentials through the
  repository's token manager. Never write `ui/local_config.json`. Do not clone a
  second DROCAT copy.
- Keep `showfig=False` and bound the run (`edgeN_limit`, `max_paths_bodyid`,
  `graph_edge_limit_bodyid`) until the output validates. Never silently switch
  datasets, lower a threshold, or disable a validation to make a run pass.

**Layer 1 (`drocat-usage/SKILL.md`).**
- Reproduce the tab's own parameters rather than a hand-picked approximation, and
  inspect the produced artifacts before claiming the run succeeded.
- A LabelMapper preset is **tier-0 identity**: labels are taken as given and are
  never re-resolved through the automatic type mapper. The legacy
  `group_map_csv` entry point is retired and raises.
- `src/comparison/mapping_validation.py`'s `local_data/` output is disposable by
  design — which is exactly why ingest (`06`) and relocation (`11`) exist here.

**TM VEV (`type-mapping-validation/SKILL.md`).**
- Run through `scripts/RunMappingValidation.py` with
  `--source/--target/--types`, and **always pass `--scene-selfcheck`** — three
  checks per scene (legend leaf, geometry, population). The skill states it as a
  requirement, and DROCAT's own matrix runner obeys it
  (`scripts/maintenance/run_tmvev_matrix.sh:72`).
- **Always pass `--label`.** Its default is `'run'`
  (`scripts/RunMappingValidation.py:76`), and it is recorded in the run's
  `parameters.json` (`run_label`) and report but **not** in the folder name — so an
  omitted label leaves cells whose own parameters cannot tell them apart.
- Folder shape is `type-map-validation_<SRC>_to_<TGT>_<YYYYMMDD_HHMMSS>`; modes are
  `restrictive | family | aggressive` (nested) plus the parallel unsupervised
  `pooling`, and `--route-scope curated|full` runs are **not comparable** to each
  other. Verify exports with `scripts/verify_tmvev_run_exports.py <queue>`.
- One scene per parent by default.

## The LabelMapper facts the skills do not state yet (verified in source, 2026-10-11)

- `label_mapping_file` is a real constructor parameter on all three comparison
  backends: `src/morphology_comparison.py:233`,
  `src/comparison/morph_cross_dataset.py:1598`,
  `src/comparison/profile_comparator.py:10351`, sharing one preset grammar
  (a LabelMapper JSON preset). The helper is
  `src/utils/label_utils.py:144` `build_body_id_label(..., label_of=...)`.
- Axis grammar with a preset: `{bodyId}_{label}({native})` where the parenthetical
  keeps the side marker; the parenthetical is **dropped** when the label already
  *is* the native name, and an unmapped bodyId — or no preset at all — yields
  byte-identical legacy labels. Head digits remain the bodyId, so any axis parser
  that splits on `_` and takes the head still works.
- New outputs when a preset is supplied: `members.csv` gains a `label` column;
  the cross-dataset run writes `morph_labeltype_matrix.csv` **beside** the native
  `morph_type_matrix.csv` and adds a `label` column to `overview.csv`; the preset
  path is echoed in `parameters.json`.
- **Two documentation gaps to know you are working around**: the layer-2 module
  docs omit `label_mapping_file` from their constructor samples
  (`modules/morph-cross-dataset.md:44-58`, `modules/profile-comparator.md:18-34`)
  and the cross module's output contract does not list
  `morph_labeltype_matrix.csv`. So a constructor sample in a skill module is not
  the full API — probe the signature.
- **A preset's `format` key is honoured since DROCAT `5e80190` (2026-10-12).** It
  used to be decorative — no file under `src/` contained the grammar string, and
  only `source_mapping` / `target_mapping` shape was validated. Now
  `PRESET_FORMAT_TAG = 'drocat_custom_groups/v1'` (`src/comparison/label_mapper.py:27`)
  and `verify_preset_format` (`:34`) **refuse** a preset that declares no tag or an
  unknown one, and the export/Settings-store paths emit the tag
  (`:316`, `:583`). `54:184-198` still re-pivots the map against its three source
  tables — shape validation is not population validation — but it no longer has to
  stand in for a format check.

## Constraint that decided an architecture here (closed by DROCAT `5e80190`, 2026-10-12)

**The history.** The tier-0 preset path could not build inter-dataset connectivity
anchors for any standard label containing `+`: `_build_anchor_profiles` tested
`_looks_like_pattern` *before* the exact-type branch, and `+` is in that charset.
Our two `+` labels — `LNd_CRY+`, `LNd_CRY+_ITP+` — were pattern-matched, their
licensed BANC names are not profile rows, and both anchors dropped: the cross
overview came out **19 × 3 instead of 21 × 3**, and nothing in
`parameters.json`, the warnings or `report.html` said an anchor had gone
(measured 2026-10-10; recorded in
`analysis/54_connectivity_clock_comparison.py:32-48` and
`records/2026-10-10_type_mapper-connectivity-clock-comparison-settled685/`).

**What the fix provides.** A tier-0 user label is a literal by definition and
resolves before the pattern branch; an intended pattern (`LNd_CRY.*`) still
expands; and anything that anchors nothing is named in `parameters.json →
dropped_inter_anchors`, echoed in `README.txt`, the log and a report chip.

**The standing rule, unchanged in effect.** The connectivity lane keeps the
**custom-group** drive (`custom_mapping_file`, members already mapped per dataset
during extraction), because that is what the deck's matrices and this repo's
records were built on — not because the tier-0 path is broken. `55` keeps
`label_mapping_file`, which is and always was safe for morphology (it builds no
`+`-keyed cross anchors). Follow `54`'s split rather than "improving" it by
switching the article's numbers to `label_mapping_file`; when the tier-0 lane
itself needs measuring, `54 --lane tier0` does it and writes its own record
folder beside the custom-lane one.

## When a skill and DROCAT's source disagree

Trust the source, cite the lines, and record the disagreement — then file it as a
DROCAT-side issue report at this repo's root (`DROCAT_issue_<topic>.md`). **Never
patch DROCAT from an article session** (§1): the fix is DROCAT's own commit, after
which provenance here is re-recorded.

**All 14 filed reports were archived on 2026-11-14** to
`archive/2026-11-14_DROCAT-issue-reports/` — filenames unchanged, statuses as
below; no report sits at the root as of that date. The root is again free for a
future filing.

**Open, filed 2026-10-13**: `DROCAT_issue_heatmap_toggle_labels_dead.md` — the
interactive heatmap's "Hide/Show Labels" button is dead in every page DROCAT's
vispath template emits (340 pages under `data/profiling_and_comparison/`), because
`Plotly.restyle` throws on the nested key `colorbar.title.text` before the
`Plotly.relayout` that carries `showticklabels` can run. Reproduced in a browser
against the generated files, isolated call by call, with a verified one-key fix. It
costs review throughput, not a number: no CSV, matrix or statistic is involved.
Do not patch the emitted HTML here — re-render `54`/`55`'s visualization folders once
DROCAT commits, and re-provenance the run records.

Resolved, and archived on 2026-11-14 with its status block, because the finding is
the evidence for the rule above:
`DROCAT_issue_tier0_plus_label_anchors.md` — closed by DROCAT `5e80190` +
`8719a99` (2026-10-12), each finding re-read in the source before the status was
flipped.
Implemented and archived on the day it was filed:
`archive/2026-10-11_superseded/223931/DROCAT_issue_morph_comparison_labelmapper_axes.md`.

The archived reports not covered by the status lines above:

- `DROCAT_issue_heatmap_per_cell_style.md` — RESOLVED 2026-10-18, DROCAT `798c025d` + `3119e8d5` (the `cell_fill`/`cell_outline` API used by `66`).
- `DROCAT_issue_vispath_arrowhead_alpha_blend.md` — fixed at DROCAT `58401e24` (composite translucent arrowheads on canvas and export); the report's header still reads OPEN because its status block was never flipped, but the patch script shipped and the guard is gone from the vendored bundle. Re-render pages drawn before it.
- **OPEN**: `DROCAT_issue_network_node_label_semantics.md` (filed 2026-11-02, implementation-ready) — one `A(B)` node-label semantic across Cross-Dataset > Paths and vispath networks.
- **OPEN (toolkit side)**: `DROCAT_issue_vispath_padded_rim_anchors.md` (filed 2026-11-09) — native anchors use content dimensions, ignoring padding/border; `240` carries a guarded artifact-only correction, and `vispath.py`'s `nodeHalfSizes` still reads `numericStyle(width/height)/2` at DROCAT `ba000de7`.

