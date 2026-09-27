# 2026-09-27 — TM VEV ingest, queue `tmvev-clock-matrix-20260927`

**Asked for:** run `circadian_clock` (FAFB `flywire_FAFB_v783`, 242 neurons) through TM
VEV against `male-cns:v1.0` and `banc_v888` in all four modes, and save the data.

**Command:** `PY=<drocat python> scripts/maintenance/run_tmvev_matrix.sh --source
flywire_FAFB_v783 --targets "male-cns:v1.0,banc_v888" --modes
"restrictive,family,aggressive,pooling" --types circadian_clock --out
local_data/tmvev-clock-matrix-20260927`, then `analysis/06_tmvev_ingest.py --queue
local_data/tmvev-clock-matrix-20260927`.

This record covers the **six cells that had closed** when it was written. BANC
aggressive and BANC pooling were still running; `06` skips a run with no `run_done`
event, so re-running it after the queue closes adds them (idempotent for these six).

## Ingested

| Cell | Run | Files | Core MB | Wall s | rev |
| --- | --- | --- | --- | --- | --- |
| MCNS/restrictive | `…_FAFB_to_MCNS_20260927_010058` | 27 | 2.3 | 3,248 | `f8c2005` |
| MCNS/family | `…_20260927_015520` | 27 | 3.1 | 3,156 | `f8c2005` |
| MCNS/aggressive | `…_20260927_024809` | 27 | 4.9 | 4,041 | `dcee2fb` |
| MCNS/pooling | `…_20260927_035536` | 31 | 2.9 | 2,768 | `dcee2fb` |
| BANC/restrictive | `…_FAFB_to_BANC_20260927_044235` | 27 | 5.0 | 3,420 | `dcee2fb` |
| BANC/family | `…_20260927_053947` | 27 | 6.7 | 4,909 | `dcee2fb` |

**Every cell carries `git_dirty: true`.** The queue started on a clean `f8c2005`, and
DROCAT's head then moved to `dcee2fb` (docs + vispath only — nothing on this path), but
a sibling session was editing the working tree throughout:
`src/comparison/profile_comparator.py` (mtime 02:32, +343/−133) and
`src/morphology_comparison.py` (02:38) are both imported by the TM VEV path
(`mapping_validation.py`, `morph_cross_dataset.py`, `body_id_resolver.py`). So these are
**two different pipelines inside one matrix**, and none of it is quotable under §5.
The user chose to let it finish rather than restart after a commit.

## Two ladder FAILs, and the measurement that localises them

`scripts/verify_tmvev_run_exports.py` passes every closed cell on its own schemas
(22 PASS, 0 schema FAIL for MCNS/restrictive; its 2 FAILs are the `nan` issue below).
The cross-cell checks fail only on **BANC**:

| Check | male-CNS | BANC |
| --- | --- | --- |
| run null bar across the ladder | **identical** 0.1429839803800293 in all three modes | **moved**: 0.26322382066027344 (restrictive) → 0.26030200666219083 (family), relative spread 1.1e-2 |
| null sample size | n = 1071 in both | **n = 1053 → 1057** |
| `examinees.csv` rows | 118 → 118 → 118 | 922 → **825** (shrank) |
| `gap_fill_levels.csv` rows | 8 → 153 → 153 | 55 → 461 |
| source claim (`assigned`) | 115 → 115 → 115 | **68 → 71** |
| target pool / holes | 204/219, holes 14 → 5 → 5 | 198/200, holes 0 → 0 |
| scene self-checks | 21/21 per cell, 0 `!` lines | 21/21 per cell, 0 `!` lines |

The bar is the p95 of the `jaccard ≤ 0.05` backdrop sample, so a sample that changes
size between two modes *is* the backdrop moving — which is the thing #60 fixed
(2026-09-24: "the backdrop excludes only the invader feed and the pool"). On the same
query on 2026-09-25 BANC read `n=1053` with an identical bar across all three modes, so
the invariant held then and does not hold now.

**What this does not prove.** The two BANC cells ran 57 min apart against an
uncommitted, actively-edited morphology path, so the likeliest cause is the sibling
session's edits, not a committed regression. The discriminating test is a back-to-back
BANC restrictive + family pair on one committed tree (~2.5 h); until then the BANC
ladder must be read cell-by-cell, and the nesting claim is untested on this data.
Male-CNS is internally consistent (identical bars, monotone bins) even though it spans
two revs.

## A DROCAT-side defect worth its own commit

`expansion/target_matches.csv` (the stage-5e export added by `85ceaf0`) writes the
literal string **`nan` into `target_type`** for the appeared targets that carry no type
— 54 of 370 on MCNS/restrictive — and `report.html` renders them as 54 `<td>nan<`
cells, which is what the shipped auditor's two FAIL lines report. Verified against
`datasets/male-cns_v1_0/male-cns_v1_0_allneurons_neuron_df.csv`: all 54 bodyIds
(39971, 46595, 56442, 61276 …) really are untyped and sit outside every branch pool, so
the data is right and only the label is wrong — the pipeline's own vocabulary for that
case is `untyped`. Not patched here (§1).

## Cost, re-measured: the stage ladder gained a stage

`85ceaf0` added **stage 5e "target matches"**, which scans every appeared target bodyId
back against the whole source universe. It was not in the 2026-09-25 ladder this queue
was budgeted from. Measured per stage, seconds (stage sums close to the total exactly):

| Cell | 1 | 2 scans | 5 morph | 3 | 5d | exp | **5e** | 4 scenes | total | 09-25 total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MCNS/restrictive | 15 | 485 | 632 | 0 | 423 | 61 | **664** | 969 | 3,249 | 1,519 |
| MCNS/family | 15 | 436 | 705 | 13 | 522 | 78 | **936** | 451 | 3,156 | 1,592 |
| MCNS/aggressive | 16 | 444 | 1,606 | 12 | 432 | 69 | **1,010** | 451 | 4,041 | 2,553 |
| MCNS/pooling | 14 | 378 | 607 | 0 | 313 | 51 | **548** | 404 | 2,768 | — |
| BANC/restrictive | 14 | 201 | 1,686 | 0 | 394 | 12 | **688** | 425 | 3,420 | 2,458 |
| BANC/family | 14 | 208 | 2,215 | 27 | 524 | 12 | **969** | 940 | 4,909 | 2,937 |

Male-CNS/restrictive went 1,519 s → **3,249 s** (+114 %), split between 5e (664 s) and
scenes (378 → 969 s). 5e grows with the mode, because the appeared-target set does
(664 → 936 → 1,010 s across the male-CNS ladder), and it is the second-largest block on
every cell except BANC/family, where morphology still dominates. BANC/aggressive — still
running when this was written — spent **3,962 s** in 5e alone, the largest single block
in the matrix so far. Budget the 2×4 matrix at **~9 h, not the ~6 h** the 09-25 ladder
implies.


## Stopped at 6/8 — the queue was killed by the user at 10:45

Cell 7 (`banc_v888`/aggressive, started 07:01:40) was **3 h 44 min** in and sitting on
**scene 5 of 21**: scenes 1–4 took 3.5 min total (09:24→09:27), then scene 5 ran 76+ min
at ~1.5 cores and 7.2 GB RSS. It was computing, not hung (CPU time advanced 47 s per 30 s
wall), but the per-scene cost was not extrapolable, and cell 8 had not started.

The reason to stop rather than wait is a fact about the pipeline, not a mood: **a cell's
evidence CSVs are written in stage 6, after its scenes.** The closed male-CNS/aggressive
run proves it — last scene folder 03:54:46, every CSV 03:55:30. So cell 7 had produced
**no evidence at all** after 3.7 h, only 321 MB of scene HTML, and killing it during
scenes forfeits the whole cell. Its non-scene stages cost 4,566 s (76 min), i.e. about
what scene 5 alone had taken.

`kill -TERM` on the queue script (PIDs 45226, 72841) first so it could not launch cell 8,
then on the run (72842); its multiprocessing resource-tracker child exited with it. The
user's Chrome and the rest of the machine were untouched.

**State left behind:** `manifest.tsv` has 6 rows and no `DONE` marker;
`type-map-validation_FAFB_to_BANC_20260927_070148/` holds only `pipeline_progress.jsonl`
and `visualization/` and is **not a run** — `06` skips it for want of a `run_done` event
(verified by `--dry-run` after the kill), so it cannot be ingested by accident. Delete it
before the rerun, or it will sit in the queue dir as a 321 MB red herring.

**To resume:** re-run only the two missing cells, and decide scenes deliberately —

```
cd <DROCAT> && PY=<drocat python> scripts/RunMappingValidation.py \
    --source flywire_FAFB_v783 --target banc_v888 --types circadian_clock \
    --mode aggressive --label matrix_banc_aggressive --scene-selfcheck \
    --output-dir local_data/tmvev-clock-matrix-20260927      # drop the scene flag for --no-visualize
# then the same with --mode pooling, then:
python _clock_production/analysis/06_tmvev_ingest.py --queue local_data/tmvev-clock-matrix-20260927
```

Budget 76 min per BANC cell without scenes; with scenes, the aggressive cell's scene cost
is unbounded by any measurement on disk. Do this **on a committed, quiet DROCAT tree** —
the reason the BANC ladder failed is unresolved precisely because this matrix spanned an
actively edited working tree, and a clean back-to-back restrictive+family pair is the
test that settles whether #60's invariant still holds on BANC at all.


## Decision, 11:35 — the whole matrix will be re-run once DROCAT's tree settles

The two-cell resume was considered and **abandoned by the user**: `src/comparison/mapping_validation.py`
itself was modified at 11:26:08 (the three dirty pipeline files carry +452/−157), so a
partial resume would have run cells 7 and 8 over an engine still being rewritten — and the
open question (is the BANC null-bar/ladder FAIL real, or an artifact of the edited tree?)
needs *one* code version across the whole ladder, not two more cells on another one.

**Plan when the tree is committed and quiet:** re-run all 8 cells into a fresh queue dir,
then `06` ingests it and archives these six under the newest-only rule (24 MB live + 24 MB
archived — the per-cell archive path is already built and tested).

    cd <DROCAT> && PY=<drocat python> scripts/maintenance/run_tmvev_matrix.sh \
        --targets "male-cns:v1.0,banc_v888" \
        --modes "restrictive,family,aggressive,pooling" \
        --types circadian_clock \
        --out local_data/tmvev-clock-matrix-<date>
    python _clock_production/analysis/06_tmvev_ingest.py \
        --queue local_data/tmvev-clock-matrix-<date>

**Cost, from this matrix's own stage ladder:** the six closed cells took 21,644 s and the
two unfinished ones project at ~13,200 + ~4,000 s, i.e. **~10.8 h cold**. It should come in
under that now: stage 4's dominant cost is a one-time skeleton-warming lead per cell
(measured 383–926 s), and this run left `cache/banc_v888/skeletons` at 5,190 files, of
which **2,231 were fetched during cell 7 alone** at 2.2 s each. Budget **9–10 h** and read
the real rate off the first cell's `pipeline_progress.jsonl`.

**What cell 7 proved about the "hang" I reported at 10:45:** it was never stuck. It was
fetching, and the scene cost is bounded and normal — my read of one 76-minute scene as
pathological was wrong, and the corrected model is in the cost section above.

## Follow-up at 11:32 — the `nan` defect is half fixed, and my ingested reports are stale

A sibling session regenerated `report.html` inside all four closed male-CNS run folders
(11:32:11–11:32:18) and is running its own `matrix_mcns_restrictive_nanfix` into
`local_data/tmvev-nanfix-20260927/`. Measured on the `…_010058` cell:

| file | live after the regen | what `06` ingested at 10:15 |
| --- | --- | --- |
| `report.html` | **0** `>nan<` cells | 54 `>nan<` cells (01:55 build) |
| `expansion/target_matches.csv` | **still 54 `,nan,` rows** | still 54 |

So the fix is at the **report layer only**: the auditor's "no blank-cell leakage" FAIL is
resolved for regenerated reports, but its "no float placeholder in an identity column"
FAIL is not — the export still writes `nan` into `target_type`, which is the half that
AGENTS §9 cares about, since a downstream reader with default pandas options widens that
column and never sees a string at all.

**Consequence for this record's artifacts:** the ingested `report.html` copies are the
pre-fix build. Deliberately not re-ingested — the full 8-cell rerun supersedes all six
cells anyway, and `06`'s hash check will re-copy anything whose source has moved. Re-check
with: `python analysis/06_tmvev_ingest.py --queue local_data/tmvev-clock-matrix-20260927`
(it reports `already ingested, N files re-hashed clean` per cell, or refreshes the ones
that changed).

## Also in this run



- Cell 1's stage-2 seed scanned **212 source neurons of 242**, reproducing the type
  mapper's source claim envelope exactly; the per-type shortfalls (s-LNv 7/8,
  s-CPDN3B 23/25, s-CPDN3C 18/32, s-CPDN3D 24/37) are the row-evidence-refined pools,
  and out-map expansion returned 300 candidate rows for the **30** unclaimed sources.
- Scenes are NOT ingested (0.4–0.8 GB per cell). Each run folder carries
  `_scenes_not_here.txt` with the absolute path in DROCAT's `local_data/`.
- `type_mapper-clock_profiles_and_mapping.pptx`, a 16.6 MB deck-shaped file, appeared at
  this repo's root at 02:23 during this work. It is not produced by any script here and
  is not byte-identical to the committed plate; left untouched and untracked.
