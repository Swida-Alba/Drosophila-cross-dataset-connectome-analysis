# 60 — revision-5 type-level homolog pass: preflight of the pass and a paused first half

**Date:** 2026-10-15. **Status:** **PAUSED mid-run** (Mac taken offline) — see
`HANDOFF_resume.md` in this folder for exact state and commands.
**Script:** `analysis/60_clock_similar_candidates.py` (`--stage homologs`).
**Plan:** revision 5, §16 of `todo-list/plan-2026-10-14-clock-similar-candidates.md`.
**Datasets:** `flywire_FAFB_v783` (complete), `male-cns:v1.0` (7 of 21 groups).
**Backend:** DROCAT `2b892f9d`, dirty → working evidence only.

## Question

Revision 5 replaced the cohort design (plan §15 measured what it cost) with: one
Connectivity **Find Homolog** run per clock type at the **UI's own defaults**, that run's
own embedded **top-6-candidate-type** visualization, then production vector_v2 similarity
**values only** for the neurons those scenes rendered. This record covers step 1 (+2's
rendering) up to the pause; `visualize`, `morphvalues` and `report` have not run.

## What ran

- **FAFB v783 — 21/21 groups searched.** Each of the 21 settled types searched by type name
  (settled label IS the native type, §0), gated so a name must resolve back to exactly the
  settled roster; no group needed the bodyId fallback. 16,037 pair rows, **2,452 distinct
  candidate cells**, 6,868 rows land inside the clock core, sort monotonicity in the
  requested metric (`jaccard`) verified on 21/21 groups, **3,846 s** total (~183 s per
  group, flat in member count — the name path amortizes a group's candidate
  neighbourhood across its members). One defect found by counting folders afterwards:
  `LNd_CRY+` and `LNd_CRY-` slug to the same folder name, so the export tree holds 20
  folders for 21 groups and one group's rendered scenes were overwritten. Fixed by a
  uniqueness pass over the 21 labels that renames only those two; the two groups re-run
  in 6 minutes on resume (see `HANDOFF_resume.md`), and no other folder name changed.
- **male-CNS — 7 of 21 groups.** 5th-LNv, APDN3, DN1a, DN1pA, DN1pB, DN1pC, DN1pD;
  3,466 rows, all `sort=ok`. Exports on disk; DN1pD's folder was deleted at the pause
  (search written, scene render cut) so it re-runs whole.

## The finding that shaped the MCNS half (plan §16.2, revised by measurement)

The first MCNS attempt sent each group's exact member bodyIds, as §16.2 originally said.
Measured: **~134 s per cell** on that path (APDN3's 12 cells took 1,604 s), because the
numeric path re-expands the candidate neighbourhood per unit — ~8.8 h projected for one
volume. Two measurements then licensed a better shape:

1. **All 42 male-CNS native types resolve dataset-wide to exactly their roster cell sets**
   — a name query never drags in a non-clock cell.
2. **Only three native types straddle two settled labels** — `5thsLNv_LNd6`, `CB4091`,
   `SMP227`, the article's own subdivision cases.

So each group is now planned as its wholly-inside native **names** plus exact bodyIds only
for the straddling cells, with every name gated on resolving inside the group: FAFB 21
name units / 0 ids, MCNS 39 name units / 30 ids. APDN3 re-measured at **650 s** under the
new shape (2.5× faster), and the ordinary name groups run at ~170-320 s.

## MCNS relabeling, as implemented

Candidate settlement is joined per `target_bodyId` against `MCNS_validated_245.csv`;
`native_type` and `settled_label` stay separate columns, `outside:<native type>` names
everything that does not join, and `is_same_type` in the backend export is never read as a
settled-level statement. The three straddling natives are why a settled group cannot be
queried by name alone there — and why the group's own search never pulls in its sibling
group's cells.

## Not claimed

No candidate result, no qualification, no Figure 3 evidence. `visualize` (the top-6-type
cohort), `morphvalues` (vector_v2 values) and `report` were never started; when they run,
the outputs are values and rankings with **no null sample, no bar and no verdict**, per the
author's directive.

## Deliverables so far

- `data/profiling_and_comparison/clock_similar_candidates/backend_runs/<run_id>/<dataset>/<group>/`
  — the backend's own exports + rendered scenes, both volumes, on disk (git-ignored).
- `…/manifests/homologs_manifest.json` (FAFB, complete) and
  `checkpoint_…_homologs.json`; `…/snapshots/FAFB__*.{csv,parquet}` — the FAFB tables taken
  before the second scoped pass could overwrite them.
- This record + `provenance.json` + `HANDOFF_resume.md`.

## Next (after resume)

`--skip-existing-exports` to finish MCNS, `--rebuild-from-exports` to assemble both
volumes' tables, then `visualize` → `morphvalues` → `report`; the record is completed and
the operation register's row `60` refreshed at that point.
