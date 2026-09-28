# 2026-09-28 — TM VEV matrix, 8/8 on one committed tree

**Asked for:** re-run the `circadian_clock` matrix (FAFB → male-CNS v1.0 and BANC v888,
all four modes) now that the type-mapper and TM VEV changes have landed, and save the data.

**Command:** `PY=…/envs/drocat-4.5.0/bin/python scripts/maintenance/run_tmvev_matrix.sh
--source flywire_FAFB_v783 --targets "male-cns:v1.0,banc_v888" --modes
"restrictive,family,aggressive,pooling" --types circadian_clock --out
local_data/tmvev-clock-matrix-20260928`, then `analysis/06_tmvev_ingest.py --queue …`.

## Result: 8/8 exit 0, one tree, and yesterday's BANC failure is gone

**Every cell recorded `git_rev 8bd99e6`** — one code version across the whole matrix,
which is what the 09-27 run could not claim (it spanned `f8c2005` and `dcee2fb` with the
morphology path being edited underneath). `git_dirty` still reads `true`, but the dirty
set was verified at launch to be **10 files, all `docs/` or `vispath`, none on the TM VEV
import path** (checked by grepping `git status --porcelain` for `mapping_validation`,
`morph_cross_dataset`, `body_id_resolver`, `mapping_visualization`, `visualize_skeleton`,
`profile_comparator`, `morphology_comparison`, `type_mapping_panel`,
`connectivity_profiler` — no match).

### The invariant that failed yesterday

| | 2026-09-27 (dirty morphology path) | 2026-09-28 (committed) |
| --- | --- | --- |
| BANC run null bar across r/f/a | `0.26322382066027344` → `0.26030200666219083` **moved** | **`0.26551648521462784` identical in all three** |
| BANC backdrop sample n | 1053 → 1057 **moved** | **1054 in all three** |
| BANC `examinees` | 922 → **825 (shrank)** | 854 → 854 → 854 (flat) |
| BANC source claim | 68 → **71 (moved)** | 71 → 71 → 71 (flat) |
| male-CNS null bar | identical `0.1429839803800293` n=1071 | identical `0.1429839803800293` n=1071 |

So the nesting violation was the uncommitted edits shifting the backdrop mid-queue, **not
a regression in the shipped code**. #60's pinned backdrop holds on both datasets.

### Full ladder, both datasets

| dataset | rung | examinees | deep | relatives | levels | holes | reached | pool/mapped | src claim |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| male-CNS | restrictive | 118 | 0 | 0 | 8 | 14 | 8 | 204/219 | 115+63 |
| male-CNS | family | 118 | 218 | 164 | 153 | 5 | 27 | 204/219 | 115+63 |
| male-CNS | aggressive | 118 | 2045 | 164 | 153 | 5 | 27 | 204/219 | 115+76 |
| BANC | restrictive | 854 | 0 | 0 | 60 | 0 | 60 | 198/200 | 71+50 |
| BANC | family | 854 | 463 | 3060 | 2962 | 0 | 84 | 198/200 | 71+50 |
| BANC | aggressive | 854 | 2450 | 3060 | 2962 | 0 | 84 | 198/200 | 71+55 |

Monotone everywhere, no shared row's category moves, **21/21 scene self-checks in all
eight cells with zero `!` lines**. Cross-cell checker: **0 FAIL over 8 runs**.

### What actually moved between the two days — measured row-by-row, correcting this section's first version

The first version of this paragraph cited "`relatives` 462 → 3060, fill levels 287 → 2962"
and called the 09-27 BANC cells "superseded, not contradicted". Both are wrong. Joining each
archived 09-27 cell to its 09-28 replacement row by row (row order checked first, because a
dict join on `source_bodyId` silently drops rows where one source contributes two lines):

- **Wrong columns.** BANC family's real counts are `relatives.csv` **537 → 3060** and
  `gap_fill_levels.csv` **461 → 2962**. (462/287 were other cells' bins, mis-transcribed.)
- **male-CNS is byte-stable across the days.** All four cells: 223 rows in the same order,
  0 verdict differences, 0 connectivity differences, identical verdict distribution
  (verified 140 / verified_strong 51 / borderline 26 / unmatched 6), null bar
  `0.1429839803800293` n=1071 both days.
- **BANC family is contradicted only in its disclosure bins.** Graded: 0 connectivity
  differences, 2 verdict moves of 223 (`verified → borderline`), 2 category moves of the 198
  pool pairs. What multiplied is out-of-cap disclosure — `parameters.json →
  backward_evidence.beyond_cap` **247 → 2735**, advice-level rows **382 → 2878**, relatives
  537 → 3060 — while rows carrying an actual `bar_value` went 79 → 84 and backward evidence
  high/medium/low moved by one (52/25/201 → 53/24/213).
- **BANC restrictive IS contradicted at pair level:** 17 kept targets moved, **24 of 223
  verdicts moved** (18 toward `verified`, 6 away), 8 of 198 pool categories moved;
  distribution verified 106 → 111, unmatched 53 → 41, borderline 48 → 55. Morphology
  coverage rose 179/223 → 190/223 (`morph_pairs_requested` 2689 → 2708).

The mechanism is the **qualification floor**, not the tier vocabulary. `track_a_null_bar` is
the p95 of the run's own null morph sample and `track_a_null_bar_lo` its **median**, and both
feed `compute_branch_bars()` as per-branch floors (**defined in
`src/comparison/morph_bars.py:78`, called by `src/comparison/mapping_validation.py`** with
`null_bar=` / `null_bar_lo=`; cited by symbol because that call site moved while the queue
ran). BANC
lost the cross-cell bug and gained a lower floor: bar 0.26322 (r) / 0.26030 (f) → **0.26552
in both**, and `null_bar_lo` 0.010702 (r) / 0.005086 (f) → **0.001900 in both**. A lower floor
admits more candidates, which is exactly what the `beyond_cap` / advice / relatives
multiplication measures; the graded side tracks the bar with no slack, since restrictive's
`bar_value` p10 *is* its null bar (0.2632 → 0.2655). No commit in `dcee2fb..8bd99e6` touches
the relatives / advice / `beyond_cap` generation (`git log -S` on each returns nothing), so
this is a **recalibrated** run, not a re-specified one — and the 09-27 cells ran on an
uncommitted `profile_comparator.py`, so their bars never belonged to a committed pipeline.

The right sentence: male-CNS needs no re-derivation; BANC family's graded claim stands and
only its disclosure widened; **BANC restrictive's 09-27 graded readouts are contradicted**
for 24 of 223 sources, in both directions.

## The one FAIL the shipped auditor found — **corrected 2026-09-29: it is input drift, not a cut bug**

`scripts/verify_tmvev_run_exports.py`: **399 PASS, 1 FAIL** —
`banc_v888: aggressive keeps family's window rows [463 vs 463, 5 displaced]`.
The 5 rows are real and unchanged in this account: **2 source neurons, 5 blank-category rows**
(out-of-scope reconciliation rows, never rendered, never counted toward a fill) —

- 4 of the 5 sit in a **perfect tie**: `s-CPDN3C` source `…010300` against four targets all at
  `jaccard 0.0` and an *identical* `rank_union −0.47259599980486583`. Family's top-4 kept
  `{ORN_VM5v, Dm13, ORN_VM7v, Mi9}`; aggressive's kept `{C2, Lawf2, Dm15, T2a}`.
- The 5th: `APDN3` `…028096 → MTe52`, where aggressive kept a row with **lower** `rank_union`
  (−0.4011) than the one family kept (−0.3913).

**What this record claimed on 2026-09-28:** that the cut is positional in the frame rather than
chain-ordered, because "neither kept set is bodyId-first". **That reading is wrong** (DROCAT-side
`cb1221a` refuted it, and the refutation re-measured here from the ingested runs confirms it):
the cut is `order_by_chain` under a per-band budget, so a chain cut legitimately returns a set
that is not bodyId-first — inferring the mechanism from the shape of the output was invalid.

**The actual cause: the four BANC cells did not run against the same store.** Read from each
ingested run's own `parameters.json → input_fingerprint`:

| cell (`FAFB_to_BANC_*`) | `scanned_target_universe` | `target_vectors_built` | `mapper_snapshot` bytes | mtime_s |
| --- | --- | --- | --- | --- |
| `restrictive_20260928_044254` | 102,144 | 102,144 | 46,537,089 | 1790541774 |
| `family_20260928_053740` | 102,144 | 102,144 | 46,686,909 | 1790545060 |
| `aggressive_20260928_074527` | **102,145** | **102,145** | **48,774,889** | 1790552727 |
| `pooling_20260928_100810` | 102,145 | 102,145 | 48,774,730 | 1790561290 |

**Four cells, four stores.** The vector store grew *while the queue ran*: one target neuron
joined the universe between `family` and `aggressive`, and the snapshot put on ~2.09 MB in the
same interval. `rank_union` is normalized over that universe, so a new target moves the tie
block's margins and the `APDN3 → MTe52` comparison — the 5 displaced rows, with no change in cut
logic. All four cells share `git_rev 8bd99e6`, which is exactly why "same code" was the wrong
control: **the invariant a ladder needs is an identical `input_fingerprint`, not an identical
commit.** The MCNS half shows what that looks like: its four cells share universe 172,516 and a
byte-identical snapshot of 49,083,434, and that ladder came out byte-stable.

Recipe (exact-zero gate — MCNS must print 1, BANC 4):

```
python - <<'PY'
import json, pathlib
for short in ("MCNS", "BANC"):
    stores = set()
    for p in sorted(pathlib.Path(f"data/raw/type_mapping/FAFB-to-{short}/TM VEV").glob(
            "type-map-validation_*/parameters.json")):
        fp = json.loads(p.read_text())["input_fingerprint"]
        stores.add((fp.get("scanned_target_universe"),
                    (fp.get("mapper_snapshot") or {}).get("bytes")))
    print(short, len(stores), sorted(stores))
PY
```

**Materiality is unchanged from the original account and still nil for grading:** no graded row
changes category, no bin or fill count moves. What changed is who owns it: nothing in DROCAT's
cut needed fixing, and what remains open is that a queue can straddle a store change — now
visible because `analysis/06` records each cell's store identity (`store` per run, `store_drift`
per volume in `ingest_manifest.json`, and it prints the ⚠ above).

Re-hashing this ingest on 2026-09-29 re-verified all 8 cells (228 core files, 0 mismatches) and minted
no record folder: `06` now returns without one when it copies nothing (AGENTS.md §5), which is
why the census above lives in this record rather than in a duplicate `2026-09-29_…ingest…`.

## Pooling cells

| cell | bar | rows_cut | morph scored/attempted | qualified | capped | dropped | gate_applied |
| --- | --- | --- | --- | --- | --- | --- | --- |
| male-CNS | `either`, top-3 | 1 | **546/546** | 452 | 0 | 50 | true |
| BANC | `either`, top-3 | **8894** | **663/663** | 479 | 0 | 108 | true |

Both score every unit they attempted (`scored == attempted`), so neither pool is a missing
measurement. BANC's `rows_cut` of 8894 is the `2N` per-source cap doing real work on that
universe — worth naming if the BANC pool is ever quoted as "what the bar admitted".

## Cost

Sum of cell walls **35,831 s = 9.95 h** (01:19:20 → 11:17:26), against the 9–11 h this
launch budgeted from the 09-27 stage ladder. Per stage (seconds, sums close on the total):

| cell | 2 scans | 5 morph | 5d | 5e | 4 scenes | P | total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MCNS restrictive | 446 | 612 | 353 | 583 | 424 | — | 2,490 |
| MCNS family | 424 | 725 | 522 | 756 | 414 | — | 2,935 |
| MCNS aggressive | 403 | 1,564 | 420 | 1,023 | 455 | — | 3,959 |
| MCNS pooling | 396 | 591 | 316 | 564 | 409 | 456 | 2,797 |
| BANC restrictive | 210 | 1,638 | 396 | 588 | 416 | — | 3,274 |
| BANC family | 209 | 1,916 | 512 | **3,485** | 1,478 | — | 7,653 |
| BANC aggressive | 208 | 3,369 | 514 | **3,681** | 725 | — | 8,549 |
| BANC pooling | 209 | 1,728 | 433 | 628 | 497 | 575 | 4,098 |

Stage 5e is now the largest single block on the two expensive BANC cells (3,485 and
3,681 s) — it scales with the appeared-target set, which the wider modes grow. Warm caches
kept MCNS 23–26 % cheaper than 09-27 (restrictive 2,490 vs 3,255 s).

## Saved

`data/raw/type_mapping/FAFB-to-{MCNS,BANC}/TM VEV/<run>/` — **8 runs, 228 core files,
49.6 MB** (27–32 files per run: the evidence CSVs, `report.html`, `set_coverage.json`,
`parameters.json`, `morphology_calibration.json`, `pipeline_progress.jsonl`,
`_scenes_not_here.txt`). Largest single file 8.1 MB (BANC aggressive's `report.html`),
far under §3's cap. The six 09-27 cells were moved to `archive/…/data_raw/` by `06`'s
newest-only rule; scenes (0.4–1.2 GB per cell) were at that time left in DROCAT's
`local_data/` and named in each run folder — **superseded same day:** `analysis/11`
relocated all 168 scene folders (4.65 GiB) into these run folders as `visualization/`,
because `report.html` links them relatively and every one of the 21 links per cell was dead
in the copy. See `records/2026-09-28_tmvev-scenes-relocated-20260928/record.md`.

Idempotence verified without a rewrite: `06`'s own `discover → describe → core_files →
already_ingested` over the live queue resolves **8 cells, 8/8 byte-identical, 0 stray
files in any destination, 0 bytes written** — each source run holds exactly 21 scene
HTMLs, which is what stayed behind. The repo's `TM VEV/` folders contain no run folder
that is not `20260928`, so the newest-only rule is satisfied on disk, not just in git.
The tree was verified this way rather than by re-running `06` for real because a re-run
would also rewrite this record's `provenance.json` against DROCAT's *current* head, which
is now dirty on a vispath file a sibling session is editing — a different fact, wrongly
recorded.

### Folder names now carry the mode (later the same day)

The eight destinations were `…_FAFB_to_{MCNS,BANC}_<stamp>`, i.e. DROCAT's own names, so
four cells of one direction sat in one listing distinguishable only by timestamp. They are
now `…_<target>_<mode>_<stamp>/` (`type-map-validation_FAFB_to_BANC_family_20260928_053740`),
migrated by `git mv` (236 files, one rename each, no content edit) and the same label
applied to the six archived 09-27 cells. `06` produces labelled names from here on, and its
refuse-to-downgrade guard compares the `YYYYMMDD_HHMMSS` stamp rather than whole names — a
string compare across the label boundary would rank `restrictive` after `2026…` and report
every live run as newer, ingesting nothing (§7).

Verification after the rename, this time by running `06` for real: **8/8 "already
ingested, 228 files re-hashed clean"**, and the regenerated `ingest_manifest.json` keeps
both names per cell (`run` = DROCAT's unlabelled folder, `dest` = the labelled one here),
which is the mapping a reader needs to find the scenes in `local_data/`. That re-run also
rewrote `provenance.json`, and it now reads **`drocat_dirty: true` at `7d78fe4`** — the
state of DROCAT's tree at the re-verification, not at the 11:36 ingest (which was clean).
The eight folders' own `parameters.json → input_fingerprint` (`8bd99e6`, dirty) remains the
authority for what produced the data. The eight `_scenes_not_here.txt` files predate the
label, so they do not carry the sentence `06` now writes about the name mapping; nothing
else in them changed.

Read with `scripts/verify_tmvev_run_exports.py local_data/tmvev-clock-matrix-20260928` and
each run's `report.html`; serve a run folder over `http://` for its scenes.
