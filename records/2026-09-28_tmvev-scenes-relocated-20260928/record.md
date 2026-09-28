# 2026-09-28 — TM VEV scenes relocated into the repo (and why 168 report links were dead)

**Asked for:** the data belongs in `_clock_production`, git-ignored where it is too large to
commit, and indexed properly — pointing at the `_scenes_not_here.txt` line that says the 21
scene HTMLs (416 MB) "were NOT copied".

**Command:** `python analysis/11_relocate_tmvev_scenes.py` (dry-run, then applied, then
re-run to prove idempotence).

## The defect this closes, measured before touching anything

`report.html` links its scenes **relatively** — `href='visualization/plot-3d_<ABBREV>_branches_<TYPE>_<ts>/branches_<TYPE>.html'`.
So `06`'s core-only copy produced a report whose every scene link was dead:

| Check on the MCNS/family cell | Before |
| --- | --- |
| distinct scene hrefs in the ingested `report.html` | 21 |
| resolving inside the repo's run folder | **0 of 21** |
| resolving in DROCAT's queue folder | 21 of 21 |

Nothing complained — not `06`, not the shipped auditor (which validates the **queue**, where
the scenes still were), not the report itself. Across the 8 cells that is **168 dead links**.

## What was done

Each run's `visualization/` **moved** from `local_data/tmvev-clock-matrix-20260928/<run>/`
into its ingested folder `data/raw/type_mapping/FAFB-to-{MCNS,BANC}/TM VEV/<run>/visualization/`
(same volume, so a rename — no extra disk), and a **relative symlink** was left at the old
queue path pointing at the new location.

| | Value |
| --- | --- |
| runs relocated | 8 of 8 |
| scene folders moved | 168 (21 per run) |
| bytes | 4.65 GiB (0.39–1.21 GB per run) |
| scene HTMLs with a `visualization_manifest.json` beside them | 168 / 168 |
| report hrefs resolving in the repo copy after the move | **168 / 168, 0 dead** |
| report hrefs resolving through the queue symlink | 168 / 168 |
| queue dir size | 4.7 GB → **48 MB** |

**No regression on DROCAT's side:** `scripts/verify_tmvev_run_exports.py
local_data/tmvev-clock-matrix-20260928` still passes the scene-completeness check on all 8
runs (8/8 "every scene folder rendered or says it failed") and still reports **399 PASS /
1 FAIL** — the one FAIL being the positional window cut on a tie block, unchanged
(`_plan/issues-2026-09-28-tmvev-report-wording-and-carryover-defects.md` I-3).

## Git status — ignored, not committed, but indexed

`data/raw/*` (`.gitignore:14`) already covers the scenes, so `git status` after the move shows
**no scene files at all** — only the 8 `_scenes_not_here.txt` files (tracked, force-added),
each **appended** with a dated addendum line rather than rewritten (§3 append-only), plus
this record and `relocation_manifest.json` (per-run folder list counts, bytes, symlink
target, and the link-resolution result). That manifest is the index: it is what a reader or a
future session consults to know which 4.65 GiB sits where and that it was verified.

## Rules changed alongside

- `AGENTS.md` §3 gained the rule this implements: large run data lives **here** and stays out
  of git; ignored ≠ unindexed.
- §7 lists `11` and marks `06 → 11` as one operation, and the "fails silently" register gained
  the dead-scene-links case (a structurally valid report with 21 broken links and no error).
- `06`'s docstring and its `_scenes_not_here.txt` template now say to run `11`, so the next
  ingest does not recreate the gap.

## Caveat

The scenes are **not backed up by git** — that is the point of the 100 MB rule, and it means
`data/raw/.../TM VEV/<run>/visualization/` is now the only copy that matters: if DROCAT's
`local_data/` is cleaned, the symlinks dangle but the data survives here; if **this** folder is
deleted, the scenes are gone for good and only the manifest would prove they existed. Re-run
the queue (`scripts/maintenance/run_tmvev_matrix.sh`) to regenerate them if that ever matters.
