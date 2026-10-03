# 2026-10-03 — 2×2 grid staged into `data/raw` (result cores; not docked)

**Question.** The finished grid (`records/2026-10-03_tmvev-grid2x2-family/`) lives in DROCAT's
disposable `local_data/`. How do its results get inside this repo without waiting on task #13, and
without `06` destroying the live curated runs?

**Action.** The four cells' **result cores** were **copied** (not moved — the queue stays intact so the
canonical `06 → 11` path is still available once #13 lands) into
`data/raw/type_mapping/_incoming/tmvev-grid2x2-20261003/<run>/`, with the file set taken from `06`'s own
`core_files()` (`SKIP_SUBDIRS = ("visualization",)`), and every file SHA-1'd on both sides of the copy.

| staged cell | files | core | scenes left in `local_data/` | started | finished | head at launch | run's own `git_rev` / dirty |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `banc_v888` / curated | 28 | 5.9 MB | 0.64 GB | 00:08:49 | 01:26:10 | `dc24a1d` | `dc24a1d` / **true** |
| `male-cns:v1.0` / curated | 27 | 2.8 MB | 0.41 GB | 01:26:12 | 02:24:45 | `5c6b4fe` | `5c6b4fe` / true (at start: **false**) |
| `banc_v888` / full | 28 | 7.3 MB | 0.77 GB | 02:30:27 | 04:14:11 | `5c6b4fe` | `5c6b4fe` / true |
| `male-cns:v1.0` / full | 27 | 4.7 MB | 0.48 GB | 04:44:18 | 05:54:27 | `4117338` | **`2f3da73` / false** |

**110 files, 20.7 MB, 0 hash mismatches** (`staging_manifest.json`, per-file digests included). The
2.2 GB of scenes deliberately stayed where they are: `11` owns that relocation and leaves a symlink
behind, and `06` would refuse to ingest a queue it has already copied.

## Why not just run `06`

Measured, not assumed:

```
$ python analysis/06_tmvev_ingest.py --queue local_data/tmvev-grid2x2-20261003 --dry-run
[06] 4 completed run(s) over 2 cell(s): FAFB-to-BANC/family, FAFB-to-MCNS/family
[06] would copy FAFB-to-BANC/family = type-map-validation_FAFB_to_BANC_20261003_023027 (2 candidates): 28 files, 7.3 MB
[06] would copy FAFB-to-MCNS/family = type-map-validation_FAFB_to_MCNS_20261003_044418 (2 candidates): 27 files, 4.7 MB
```

`06`'s cell key is `(direction, mode)` (`by_cell.setdefault((info["direction"], info["mode"]), …)`),
and `mode_of_live()` reads only `parameters.json["validation_mode"]` — which cannot say `route_scope`
(the gate-2 finding of the same day: 54 keys, no scope key, and no file in a run folder mentions it).
So ingesting this queue today would **(a)** drop both `curated` cells silently, keeping only the newer
`full` stamp per direction, and **(b)** archive the live 09-28 curated family runs as "the cells they
replace" — i.e. evict the published basis' evidence from `data/raw/…/TM VEV/`. The sibling session holds
48+/56− uncommitted hunks in `analysis/06_tmvev_ingest.py` (their diff *restates* the
one-run-per-`(direction, mode)` rule, so #13 is not in it), so `06` is edited in its own commit and this
run waits.

## What each staged folder carries

`_scope.txt` (21 lines) beside the core: `target`, **`route_scope`** (from the launch record, since
`parameters.json` cannot state it), `validation_mode`, `started_at` from the run's own
`pipeline_progress.jsonl` first event, `finished_at` from `grid_summary.tsv`, head/dirty at launch, the
trimmed run fingerprint, and the gate-2 measurement (`route_basis` / `via_mid` counts) that lets a
reader verify the scope from the artefacts. It also states plainly that **a staged folder is not docked
evidence** and names the scene path still in `local_data/`.

Both timestamps are recorded because the queue's own `grid_summary.tsv` had one column named `started`
that was written at **completion** (fixed in `2aa11e4`); reading it as a start would make every cell
appear to begin the instant it ended. The start values above come from the staged runs' ladders, and
`git rev-parse`-at-launch is kept separately because cell 4's launch sample (`4117338`, 5 dirty) and its
own fingerprint (`2f3da73`, clean) straddle the sibling's commit by three seconds.

## Citation rule from here

Cite the grid's numbers from `records/2026-10-03_tmvev-grid2x2-family/record.md` (which quotes the run
folders directly), or from these staged cores **labelled as staged**. Do not cite
`data/raw/type_mapping/FAFB-to-*/TM VEV/…` for the 2026-10-03 grid — nothing landed there, and the
09-28 runs in it are still the live cells for `family`.

## Same day, later: renamed into a permanent home, and the scenes moved in

`_incoming/` was a holding name, so the tree was renamed to
**`data/raw/type_mapping/full-map TM VEV/`** and every cell relabelled
`type-map-validation_FAFB_to_<X>_family_<scope>_<stamp>` — e.g.
`type-map-validation_FAFB_to_BANC_family_curated_20261003_000849`.

- **Both labels go in the name** (`<mode>_<scope>`) because `parameters.json` states the mode and
  cannot state the scope. Deliberately `06.labelled()`-compatible: it returns a name unchanged once
  `_family_` is present, so a future ingest keeps the scope instead of stacking a second token.
- The name is composed with `06`'s own `labelled()`/`stamp_of()`, not by hand: a naive
  `rsplit("_", 1)` inserts the label **after the date**
  (`…_BANC_20261003_family_curated_000849`), which `stamp_of()` no longer reads as stamped and which
  `06`'s refuse-to-downgrade compare would then mis-rank — the same class of bug §6 already records
  for lexical stamp compares.
- **All 110 core digests were re-verified after the rename**, 0 mismatches. The first version of that
  check failed on *correct* data: it compared `len(core_files(dst))` (29, because `_scope.txt` is in
  the core) against the manifest's recorded copy count (28). A gate that fires on the right thing is
  a broken gate — it now checks the recorded paths only and lists the additions separately.
- The rename script aborted on that bad check after renaming one cell, so it was made **idempotent**
  (skip a cell whose new name already exists) and re-run. The emptied `_incoming/` also refused to
  `rmdir`: a 6 KB `.DS_Store` Finder had dropped into it between the rename and the cleanup. Moved to
  `/tmp` rather than deleted, then the directory was removed.
- `analysis/11_relocate_tmvev_scenes.py` then moved the **2.2 GiB of scenes** (84 folders, four cells)
  into these run folders and left a relative symlink at each queue path. That needed one change: its
  discovery globbed `*/TM VEV/type-map-validation_*` only, and this tree is one level up, so it now
  takes both shapes — still by run-folder **prefix**, never by folder name. `--dry-run` first:
  **13 runs**, the 9 docked cells reporting `already relocated · 0 dead links` (8 × 21 plus the
  40-folder MCNS→FAFB one) and the 4 grid cells queued for the move. After the real run all
  **84/84** `report.html` scene hrefs resolve in the repo copy *and* through the symlink, re-checked
  independently of `11`'s own assertion. Manifest: `records/2026-10-03_tmvev-scenes-relocated-20261003/`.
- Each cell now carries a regenerated `_scope.txt` (22 lines: cell, folder, mode-vs-scope provenance,
  gate-2 counts, launch head/dirty, start and finish, run fingerprint, core digests, the rename, the
  scene relocation, and its STATUS) and `_scenes_not_here.txt` (`06`'s note shape plus `11`'s
  addendum), and the parent a `README.md` stating that the name records the generation while **two of
  the four cells are `curated`** — so a scope is read from a folder's own name, never from the parent.

## Next steps

1. #13 — `06` gets a `route_scope`-aware cell key (its own commit, once the sibling's hunks land).
   The key should read the scope from `_scope.txt` / the launch record, and the *corroborating* check
   stays `mapping_export.csv → route_basis/via_mid`.
2. Then `06 --queue <absolute path>/data/raw/type_mapping/_incoming/tmvev-grid2x2-20261003` → four
   docked cells, then `11` for the scenes. Both halves of that are measured, not assumed:

   ```
   $ python analysis/06_tmvev_ingest.py --queue …/_incoming/tmvev-grid2x2-20261003 --dry-run
   [06] 4 completed run(s) over 2 cell(s): FAFB-to-BANC/family, FAFB-to-MCNS/family
   [06] would copy FAFB-to-BANC/family = …_023027 (2 candidate(s)): 29 files, 7.3 MB
   [06] would copy FAFB-to-MCNS/family = …_044418 (2 candidate(s)): 28 files, 4.7 MB
   ```

   `discover()` needs only `type-map-validation_*` subdirs whose `pipeline_progress.jsonl` carries a
   `run_done` event — all four staged copies do — so the staging is queue-shaped and ingestable as it
   stands. Note the **+1 file per cell** against the queue dry-run (29/28 vs 28/27): `_scope.txt` is
   inside the core, so the scope travels into the docked folder instead of being lost. The same run also
   re-demonstrates the 4-into-2 collapse from the staging side. `--queue` resolves relative paths
   against DROCAT, so pass the absolute path here.
3. ~~If `local_data/` must be reclaimed before then, the scenes are the only remaining loss.~~ Done:
   `11` has moved all 84 scene folders (2.2 GiB) into these cells and left relative symlinks at the
   queue paths, so `local_data/tmvev-grid2x2-20261003/` is now ~20 MB of duplicate cores plus four
   symlinks and can be reclaimed at any time — the queue's own `report.html` still resolves through
   the link. The cores stay copied in both places so `06` can ingest from either side.
