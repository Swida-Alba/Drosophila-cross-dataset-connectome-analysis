# 54 — the per-neuron level joins the connectivity comparison, then the LabelMapper axes

**Date**: 2026-10-10 23:39 → 2026-10-11 00:08 (second pass) and 2026-10-11
13:54 (third pass) · **Script**: `analysis/54_connectivity_clock_comparison.py` ·
**DROCAT**: third pass on `2604fec` with 31 dirty entries all in the
Cross-Dataset **Paths** lane (`comparison_analyzer`, corridor/strength report
sections) — none on this read path (`profile_comparator`,
`morphology_comparison`, `morph_cross_dataset`, `label_utils` are the
committed fixations `6fbe2d4`/`91febbf`) · **Grade**: working (`drocat_dirty:
true` per §5, but the read path is the committed fixations)

## Third pass (2026-10-11 13:54) — the {bodyId}_{label}({native}) axes

The issue report's fixation plan landed DROCAT-side (`6fbe2d4` tier-0
LabelMapper identity + label axis format on the profiling lane;
`91febbf` the morph family; `c19276a` docs; `517b1e0` `group_map_csv`
retired). The profiler's `_axis_label` upgrades a resolved bodyId to
`{bodyId}_{label}({native})` whenever a user label mapper is loaded — and
`54`'s custom-group drive loads exactly that mapper from
`custom_mapping_file` — so the SAME call, re-run, produces label-axed
per-neuron matrices. No parameter changed; the gate did:

- every bodyId axis's label part must equal the member's settled label;
- axes must carry the `({native})` parenthetical exactly when the settled
  label differs from the native type — measured **MCNS 213/245, BANC
  169-in-map / 168-in-matrix (the zero-connection member has no axis at
  all), FAFB 0/242** (FAFB's settled labels ARE the native types, and the
  landed format drops the parenthetical when they agree — the gate's first
  draft demanded a global floor of formatted axes and refused a correct
  FAFB, then an exact-count version refused a correct BANC by including the
  no-axis member; the expectation is now per member present in the matrix);
- two checker bugs recorded because both refused CORRECT artifacts before
  printing a right answer (§7): an int-vs-string id lookup (StopIteration),
  and the two expectation errors above.

Deliverable: `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261011_135428/`
— same populations and label-level matrices as the second pass (the
custom-lane drive is unchanged), now with `bodyid_similarity_*` and
`type_avg_bodyid_similarity_*` axes carrying the settled labels. The
second pass's label-level-only folder (`…_000409`) is archived.

## Second pass (2026-10-10 23:39 → 00:08) — bodyId level ON

The user, on reading the first pass: **"they should include the bodyId-level
data. please modify the scripts and rerun."** The first pass had skipped the
bodyId level on purpose (`skip_bodyId_level=True`, "the label level is the
product") — reversed here.

## Run

Same drive as the first pass (custom-group lane, `group_partners_by_mapping=True`,
panel defaults) with one change: **`skip_bodyId_level=False`**. The backend's
multi-dataset mode then computes, per dataset, on top of the 21 × 21 label
matrices:

- `bodyid_similarity_{metric}_{direction}.csv` — N × N per-neuron matrices
  (245 × 245 male-CNS, 242 × 242 FAFB, 197 × 197 BANC; METRIC first in the
  filename, unlike the label level's direction-first `similarity_{direction}_{metric}.csv`
  — the first re-gate refused on the wrong word order and `--skip-run`
  re-gated without paying the run again), tree-legend axis labels
  (`{bodyId}_{instance}` / `{bodyId}_{type}_{L|R}`);
- `type_avg_bodyid_similarity_{metric}_{direction}.csv` — 21 × 21, the
  per-neuron scores folded by settled label.

The **cross-dataset overview stays at the label level**: the backend's
multi-dataset inter view is defined on anchors (labels), and its own docs
bound bodyId matrices to the intra-dataset level. 45 minutes of compute
(profiles re-extracted per process; 29,890 pairs × 5 metrics × 3 directions
per volume).

## Determinism witness

All **45 label-level matrices are byte-identical** to the first pass's —
turning the bodyId level on did not move a single label number (`cmp` over
every `similarity_*.csv` in both run folders: 45 identical, 0 differing).
The two passes are one reading at two granularities, not two results.

## Deliverable

`data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261011_000409/`
(759 MB on disk — `report.html` alone is 161 MB with the 245 × 245 plotly
cards). Results core force-added and sha-pinned: **153 files, 39.1 MB** —
the first pass's 63 plus the 90 bodyId-level and type-avg CSVs. The
superseded label-level folder (`…_20261010_225142`) is archived whole at
`archive/2026-10-11_superseded/001900/data/profiling_and_comparison/` — its
63 tracked files as `git mv` renames, its 812 renders beside them (§3).

## Gates (all green)

Everything from the first pass (label map re-pivot; 21 × 21 intra; 21 × 3
cross with all anchors formed; the zero-connection BANC member
`720575941487532610` named by the no-profile gate), plus the new per-neuron
gates: every `bodyid_similarity_jaccard_overall.csv` is square, aligned,
and its axis bodyIds — parsed from the tree-legend labels — are exactly the
volume's settled members (an unknown id refuses); the type-avg matrices are
21 × 21; `bodyid_level_skipped` is False in the run's own return.

## Grade

**Working record, not yet quotable**: `drocat_dirty: true` on DROCAT
`5cded7d8`. Per §5, repeat on a committed DROCAT before quoting.
