# The type-mapping tree moved out of `data/raw/` to `data/type_mapping/`

**Date** 2026-10-03 · **Asked for:** "move the type_mapping/ folder outside the raw/ to the data/
directly. and update all records and indices."
**Kind** a structural relocation of a data tree, not an analysis run — recorded the way `11`'s
scene relocations are, because every path in the repo pointed through it.

## What moved

`git mv data/raw/type_mapping data/type_mapping` — one rename for the whole tree:

| Measure | Value |
| --- | --- |
| tracked files carried | **250** at the new path, **0** left at the old (`git ls-files` both sides) |
| bytes on disk | 7.6 GB, same volume (`/dev/disk3s5`), so the move is a rename, not a copy |
| untracked bulk that came along | the scene folders — a directory rename takes them whether or not git sees them |
| history | one rename per file (the §3 rule for a tracked move: `git mv`, never delete-and-re-add) |

The tree's shape did not change: `FAFB-to-BANC/`, `FAFB-to-MCNS/`, `MCNS-to-FAFB/`, `bridges/`,
`full-map TM VEV/`, the root-level `plot-3d_MCNS_native_clock_*` scene and
`banc_only_clock_neurons.csv` (force-added under §3) all moved as children.

## Why this is not just a `mv`

1. **`.gitignore` keyed on the old prefix.** The rule is `data/raw/*`; the 7.6 GB of scenes was
   invisible only because it sat under that path. Left alone, every scene folder becomes an
   untracked `git add` candidate the moment the tree moves. `.gitignore` gained
   `data/type_mapping/*` **before** the `git mv`, and a second rule
   `archive/**/data/` — because `be.archive_superseded()` mirrors the original path under the date
   folder, so a superseded copy of a data file arrives as `archive/<date>_superseded/<HHMMSS>/data/…`,
   which no rule covered (the existing one keys on `data_raw/`, the shape `06` writes). Demonstrated
   on the one real case: the pre-move location of `MCNS_clock_route_population_245.csv`
   (`git check-ignore -v` → `.gitignore:35`, was `??` before).
2. **DROCAT holds 13 symlinks that point INTO this repo.** `11` leaves a link at each queue path
   (`local_data/<queue>/type-map-validation_*/visualization`) so DROCAT's own auditor still resolves
   the scenes. Their stored text contains `data/raw/type_mapping/…`, so the move dangling-ed all 13.
   Re-pointed by target string (`data/raw/type_mapping` → `data/type_mapping`), then verified from
   both sides.
3. **The path is code, not prose.** 16 analysis scripts and `drocat_backend.py` resolved it. A
   textual `data/raw/type_mapping` → `data/type_mapping` would have left the 11 places that build
   it as `be.RAW / "type_mapping"` pointing at a directory that no longer exists — a split-brain
   tree. Both forms were rewritten, and the path now resolves in **one** place,
   `drocat_backend.TYPE_MAPPING`, next to `RAW`/`PROCESSED`, per §4's "paths through `drocat_backend`".

## What was rewritten

`148` path tokens + `11` `be.RAW` forms across **54 files**: `drocat_backend.py`; the 16 scripts
that read or write the tree (`01 06 08 09 10 11 12 13 15 16 22 23` and their docstrings); `AGENTS.md`
(§2's layout block and its direction/glob paragraphs); `README.md`; `ARTIFACT_INDEX.md` (the §2.1/§2.2
pattern rows and the §3 basis rows); `records/README.md`; `user_data/README.md`; `_plan/`; every dated
record and run manifest that cites a path — **including the archived ones**, per the user's call that
no reference stay dead. Post-sweep census: `grep -rn "data/raw/type_mapping"` over `*.py *.md *.json
*.sh` = **0**, and `grep -n 'RAW / "type_mapping"' analysis/ drocat_backend.py` = **0**.

Deliberately **not** rewritten: `archive/2026-09-28_pre-mapper-rerun/data_raw/type_mapping/` (17 MB) —
it is a superseded run copy, and §3's archive rule keys on `data_raw/`. Moving it would make an
archived generation look like a live one.

## Proof the tree still works after the move

- `analysis/11_relocate_tmvev_scenes.py --dry-run` → **13 run folders inspected**, each
  `already relocated · 0 dead links` (21 scenes per cell, 40 for the MCNS→FAFB one). This is the
  register's own test for a discovery glob that silently sees nothing: the same command reported
  "8 runs · 0 dead links" over 40 dead links once, because its glob listed directions by target.
- Queue side: **13 symlinks, 0 dangling** (`readlink` + `exists()` over `local_data/**/visualization`).
- Every script byte-compiles (`py_compile analysis/*.py drocat_backend.py`), and `be.TYPE_MAPPING`
  resolves to an existing directory while `be.RAW` still exists for the other producers
  (`skeleton_profiles`, `homologs`, `lm_reference`, `morphology`, `profiling`).
- `23` re-ran after the move and re-derived the same 245 rows with the same SHA-256, discovering the
  MCNS→FAFB cell through the new glob.

## The two clock-table folders were renamed in the same breath

The same request also asked for `data/mapped_clock` → `data/clock_mapped` and
`data/native_clock` → `data/clock_native`, so the deliverable folders read as
*noun-qualifier* (`clock_mapped`, `clock_native`, `clock_native_and_mapper`, and now
`clock_validated_expanded`) instead of two word orders in one tree.

| Measure | Value |
| --- | --- |
| files moved | **5** (`git mv`, one rename each — the §3 rule): 2 in `clock_mapped`, 3 in `clock_native` |
| staged as renames | `R100` on all five, so git saw no content change |
| ignore rules needed | **none** — `data/raw/*` and `data/processed/*` were the only `data/` prefixes in `.gitignore`, and these two folders sat outside both, which is why they were ordinary tracked files rather than §3 force-adds (`git check-ignore` exit 1 on the renamed paths and on the new `clock_validated_expanded/`) |
| references rewritten | the same sweep as the tree: `14 15 16 18 21 23 24` and `26`, `AGENTS.md` §7, `ARTIFACT_INDEX.md`, `records/README.md`, `_plan/`, and the dated records and their manifests |
| also rewritten | `user_data/banc_mapped_type_annotations.csv`, whose `evidence_run` cells cite `15`'s and `14`'s tables by path — **7 tokens**. That file is hand-curated and committed, so the edit was gated: the two columns `16` actually reads (`bodyId`, `assigned_fafb_type`) hash **identical** before and after (`4c952fab98a7362c…`), and the header and row count are unchanged, so no published number can have moved |
| post-sweep census | `data/mapped_clock` / `data/native_clock` → **0 hits** outside `data/`, and 0 inside it (`*.json`, `*.md`, `*.txt`) |

**Proved by re-running the producers, not by trusting the sweep:** `15 --stamp 20261003_rename_check`
and `16 --stamp 20261003_rename_check` both ran after the rename — `15` writing into `clock_mapped`
and `16` reading `clock_native` + `clock_mapped` — and every digest is the same as before the re-run:

| file | SHA-256 before = after |
| --- | --- |
| `data/clock_mapped/fafb_clock_to_banc_v888.csv` | `576669876433cbed` *(all five values in this table are the digests as of this re-run; three of them moved again the same evening when* `15` *gained the all-valid columns — see* `2026-10-03_type_mapper-double-claim-column/`)* |
| `data/clock_mapped/fafb_clock_to_mcns_v1_0.csv` | `1d3af4e5626fcd23` |
| `data/clock_native_and_mapper/BANC_native_and_mapper.csv` | `80dabfb42397ffd0` |
| `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` | `216881977a77a946` |
| `data/clock_native/{fafb_circadian_clock,mcns_native_clock,banc_clock_annotated}.csv` | `8bd9fe55c58a3024`, `d479049ab3edd3ba`, `8be739211e91bdaf` |

`15` re-reported 42 pairs / 198 claimed / 207 pool and 43 / **204** / 219 with `claim_basis_matches_03:
true` on both, and `16` re-passed every gate (`10`'s nine neuron-for-neuron, `08`'s `(A ∪ C) − B = 15`,
`rows_without_own_type` 0, MCNS ambiguity 10 / annotated 8). **`14` was not re-run**: its output path is
the one constant `OUT_DIR = "clock_native"`, and `16` just read those three files from that path and
reproduced its tables byte-for-byte, which is the evidence a re-run would have produced — while opening
a 10-03 folder that supersedes `2026-10-02_native-clock-annotation-tables/` for nothing.

A rename that had missed a producer would have written a *new* folder and left the tracked one stale;
instead both trees hold one file each and the digests match, so the same argument the 10-03 baseline
record uses (byte-identity across a re-run) carries here too.

## Grading

DROCAT `c50233e`, `drocat_dirty: true` (`provenance.json`) — but nothing here ran DROCAT: the move
touches no module, and §5's flag grades code that produced pixels or numbers. What it did produce is
paths, and every one of them is re-verified above.

## Decisions

1. `data/type_mapping/` is a **workspace, not an export drop** — that is the reason for the move and
   it is now written into `AGENTS.md` §2: `06` re-reads a live cell to refuse a downgrade, `11`
   re-reads it to relocate scenes, `23` reads a cell's `parameters.json` as an input. `data/raw/`
   keeps its §3 meaning of "written once by an export script, then never edited".
2. Dated records keep their numbers; only their path citations moved. A reader who wants the literal
   path a 09-28 run wrote to has this record and the redirect line in `records/README.md`.
3. A direction root may hold a derived table (`FAFB-to-MCNS/MCNS_clock_route_population_245.csv`,
   same session) — see `data/type_mapping/README.md` for what belongs at each level.

## Next

1. Nothing to re-run. If DROCAT's queue is ever cleared, `11` re-creates the links from its own
   relocation manifests; the re-pointed targets are the ones `11` would write today.
2. `06`'s cell key still excludes `route_scope` (task #13 in the 10-03 grid record); this move does
   not touch that.
