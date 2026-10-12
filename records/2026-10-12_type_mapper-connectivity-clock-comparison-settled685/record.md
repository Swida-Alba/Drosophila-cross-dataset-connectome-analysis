# 54 — the connectivity comparison re-run on the split-report backend

**Date**: 2026-10-12 00:54 → 01:16 · **Script**: `analysis/54_connectivity_clock_comparison.py`,
no flag changed (default `--stamp settled685`) · **DROCAT**: head `22fac37` on `v4.5.0`,
`drocat_dirty: true` with 43 entries — and **six of them are on this read path**
(`src/comparison/{comparison_analyzer,comparison_parameters,data_loader,html_report_generator,
metrics,query_resolver}.py`), unlike the 2026-10-11 pass whose dirty set sat in the
Cross-Dataset Paths lane. The report split itself is committed (`674aa53`, 2026-10-11 21:47).
**Grade**: working figure, **not quotable** (§8).

## Why this pass exists

The split-report generation on disk had not come from `54`. It was
`profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261011_210648/` (645 MB), written by DROCAT's scratch
driver `local_data/rerun_profiling_report_split.py`, which calls `ConnectivityProfileComparer`
directly (line 17), replays `…_135428/parameters.json` (line 20) and points `output_dir` at
this repo's `data/profiling_and_comparison` (line 47). Concretely: no record folder and no
`run_manifest.json` existed for it (§5), and its tracked predecessor stayed live beside it (§3).

The user's instruction was to remove that folder and re-run the profiling on the updated
backend rather than to retro-document the driver's output. Removal evidence before the
delete: `git ls-files` → **0 tracked files** under it, `lsof +D` → no open handles, and
`20261011_210648` cited by nothing in `records/`, `docs/`, `ARTIFACT_INDEX.md` or
`archive/`. Nothing in git and no citation was lost; the bytes are what this pass regenerates.

## Determinism witness — the backend update moved no numbers

Against the archived `…_135428/` generation, over the 153 files this run's manifest pins:
**151 byte-identical, 2 differing**, and both differences are self-describing metadata:

- `parameters.json` (7371 → 7370 B): exactly two fields differ — `timestamp`, and
  `custom_mapping_file`, whose old `_clock_production` segment now reads
  `clock-production`. The 2026-10-11 rename reaches live provenance for the first time here;
  the byte delta is that one character.
- `README.txt` (2520 → 2865 B): the backend's own report-shape paragraph, now describing the
  hub plus `report_<dataset>.html` set and the shared `plotly.min.js`.

Every result file is unchanged: intra label 21 × 21 × 3 volumes, intra bodyId
245 / 242 / 197 square, `type_avg_bodyid_*` 21 × 21, `cross_dataset/all_types/results/` and
`cross_dataset/mapping_summary.csv`. Same single no-profile member
(`720575941487532610`, BANC, gate-confirmed 0 connection rows), same partner folding
(MCNS −227, FAFB 0, BANC −103), same 21 cross anchors. This pass is therefore the same
reading at a new report shape — it does not supersede any number.

## Deliverable

`data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261012_011618/`
(645 MB on disk). The report set is the point of the re-run: `report.html` 189 KB hub +
`report_male-cns_v1_0.html` 6.8 MB + `report_flywire_FAFB_v783.html` 6.7 MB +
`report_banc_v888.html` 4.6 MB + shared `plotly.min.js` 4.6 MB, replacing the single 184 MB
`report.html`. Results core force-added per §3 and sha-pinned in `run_manifest.json`:
**153 files, 39.2 MB**.

## Superseded generation

`…_20261011_135428/` (805 MB) moved whole to
`archive/2026-10-12_superseded/020239/data/profiling_and_comparison/` — its 153 tracked core
files as `git mv` renames (staged as `R100`, content untouched), its 184 MB `report.html` and
other renders beside it, untracked. One live profiling generation remains, as §3 requires.

## Gates (all ten green)

Label map re-pivots to its three sources (242/245/198, 685 unique bodyIds, member sets equal
per label × dataset); the 21 labels are §0's clock types; connection cache present for all
three datasets; `parameters.json` states this run's mapping file and partner grouping at the
custom level; intra label matrices 21 × 21 on all three; intra bodyId matrices square over the
settled members only (245 / 242 / 197); type-avg 21 × 21; cross overview rows are the 21 labels
(all anchors formed); every member without a profile is zero-connection in its own cache;
`report.html` carries the `Partner grouping` chip.

That last gate was the one at risk from the backend change — 54:394-400 reads only
`report.html`, and the split moved the chip's emitters to `profile_comparator.py:14185`/`14226`
(hub and per-dataset). Measured on the artifact: the hub still carries it, so the gate passed
unmodified and did not have to be re-pointed at the per-dataset files.

## Next steps

- Quotability needs DROCAT committed: the six dirty `src/comparison/` modules are imported by
  this run, so repeat `54` on a clean head before any figure cites these matrices (§8).
- `55`'s four morphology folders are NOT owed a re-run on this account: their backends
  (`src/morphology_comparison.py`, `src/comparison/morph_cross_dataset.py`) were last modified
  2026-10-11 12:28, before the 13:55 generation, and the report split landed only in
  `profile_comparator`. They share the dirty-head caveat, not the re-run.
