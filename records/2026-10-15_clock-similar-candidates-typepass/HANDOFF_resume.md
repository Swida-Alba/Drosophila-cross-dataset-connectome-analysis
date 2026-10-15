# Resume note — revision-5 type-level pass, paused 2026-10-15 ~21:45

**Why this exists:** the Mac was taken offline mid-run. Nothing is scheduled to restart;
every process was stopped deliberately and no partial output was left in a state that a
resume would trust. Read this before re-running anything.

## State at the pause

| Piece | State |
|---|---|
| Plan | revision 5 (§16) committed (`83cd2ad`); code committed (`fff18ee`), pause-flag commit follows this note |
| FAFB v783 homologs | **21 of 21 groups' searches complete** — 16,037 rows, 2,452 distinct candidate cells, 6,868 rows inside the clock core, sort monotonicity verified 21/21, 3,846 s. **But the export tree holds 20 folders, not 21**: `LNd_CRY+` and `LNd_CRY-` both slug to `lnd_cry`, so the second group's export overwrote the first's rendered scenes. The fix (below) renames only those two labels, so step 1b re-runs exactly those two groups (~6 min) and every other folder keeps its name and still skips. The pilot's own tables were built in memory and are unaffected in row count; the rebuild reads folders, which is where the missing one mattered |
| MCNS v1.0 homologs | **7 of 21 groups' searches complete** (5th-LNv, APDN3, DN1a, DN1pA, DN1pB, DN1pC, DN1pD), 3,466 rows, all `sort=ok`. Exports: `…/backend_runs/clock-similar-candidates-v2r4-7eb85fd5ae/male-cns_v1_0/` — **6 folders on disk**: DN1pD's folder was deleted on purpose after the interruption (its search had written results but its scene render was cut mid-way), so DN1pD re-runs cleanly |
| Tables | FAFB rows exist only in `snapshots/FAFB__*.csv|parquet` (taken before the MCNS pass could overwrite them). The canonical tables are NOT current — the rebuild step below is what makes them authoritative |
| Remaining MCNS groups | 14: DN1pD (re-run), DN1pE, DN2, LNd_CRY+, LNd_CRY+_ITP+, LNd_CRY-, LPN, l-CPDN3, l-LNv, s-CPDN3A…E (5) — of which s-CPDN3B/C/D carry the straddling cells and are the slow ones (exact bodyIds for 26 cells ≈ 30 min each) |
| Stages never started | `visualize`, `morphvalues`, `report` |
| Backend | DROCAT `2b892f9d` **dirty** → every number is working evidence (AGENTS.md §5) |

## Resume commands (from the clock-production root)

```bash
PY=/Users/apple/anaconda3/envs/drocat-4.5.0/bin/python
CFG=analysis/config/clock_similar_candidates_v2.json

# 1. finish the male-CNS searches, skipping the six groups whose exports already exist
TZ=Asia/Shanghai PYTHONNOUSERSITE=1 $PY -u analysis/60_clock_similar_candidates.py \
  --config "$CFG" --stage homologs --dataset 'male-cns:v1.0' \
  --skip-existing-exports --stamp typepass

# 1b. re-run FAFB's two LNd_CRY groups, whose folder names collided (the other 19 skip)
TZ=Asia/Shanghai PYTHONNOUSERSITE=1 $PY -u analysis/60_clock_similar_candidates.py \
  --config "$CFG" --stage homologs --dataset flywire_FAFB_v783 \
  --skip-existing-exports --stamp typepass

# 2. assemble both volumes' tables from ALL export folders (no re-searching)
TZ=Asia/Shanghai PYTHONNOUSERSITE=1 $PY -u analysis/60_clock_similar_candidates.py \
  --config "$CFG" --stage homologs --rebuild-from-exports --stamp typepass

# 3. cohort selection from the backend's own visualization ranking
TZ=Asia/Shanghai PYTHONNOUSERSITE=1 $PY -u analysis/60_clock_similar_candidates.py \
  --config "$CFG" --stage visualize --stamp typepass

# 4. production vector_v2 values for the rendered cohort (values only, no baseline)
TZ=Asia/Shanghai PYTHONNOUSERSITE=1 $PY -u analysis/60_clock_similar_candidates.py \
  --config "$CFG" --stage morphvalues --stamp typepass

# 5. the study README + summary tables
TZ=Asia/Shanghai PYTHONNOUSERSITE=1 $PY -u analysis/60_clock_similar_candidates.py \
  --config "$CFG" --stage report --stamp typepass
```

Expected wall time: step 1 ≈ 1.3 h (the s-CPDN3 groups dominate), step 2 seconds, step 3
seconds, step 4 tens of minutes (FAFB targets need skeleton acquisition from the local
release bundle), step 5 seconds.

## Checks that must pass on resume

1. Step 1 prints `skipped — export exists` for exactly 6 groups, step 1b for 19, and the
   export trees then hold **21 FAFB folders and 21 MCNS folders** (the stale
   `flywire_FAFB_v783_lnd_cry` folder from before the rename is ignored by the rebuild's
   newest-wins rule; it can be deleted once the two renamed folders exist).
2. Step 2's manifest counts 42/42 groups with rows, and `homolog_pairs` holds **FAFB
   16,037 rows + MCNS's** — not MCNS alone (the scoped-write defect of the first pass).
3. Step 3's `rendered_neurons` never exceeds 6 types × 10 kept per group, and its
   `pairs_to_score` matches step 4's `pairs_requested`.
4. Step 4 reports no store activity and no `is_qualified` column anywhere.

## Do not

- Do not re-run FAFB searches beyond the two LNd_CRY groups in step 1b: 19 groups, ~58 min,
  already exported under unchanged folder names.
- Do not let one dataset's scoped pass write the tables alone — `write_scoped_frame` now
  keeps the sibling's rows, but a stage run with `--dataset` still only refreshes its own
  half, so always follow a scoped homologs pass with the rebuild.
