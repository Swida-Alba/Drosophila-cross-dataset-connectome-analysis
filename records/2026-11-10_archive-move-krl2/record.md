# 2026-11-10 — the archive bulk moved to KRL_2

**Question.** Move the repository's archived data to KRL_2 "as before" — the
backup-first protocol of the 2026-10-26 bulk cleanup — freeing the internal
disk while the tracked archive content stays in git.

**Action.** Every **untracked file under `archive/`** — **15,595 files /
4,479,050,563 bytes (4.48 GB) across 81 top-level folders** — was copied with
`rsync -aRL --files-from … -r` (the `-r` follows `--files-from`) from the repo
root into `/Volumes/KRL_2/clock-production/`, whose `archive/` mirrors
repo-relative paths. The **95 relative symlinks** (all `*_profile.json` dedup
links inside `archive/2026-10-18_superseded/175202/`) were copied
**dereferenced** (`-L`): their targets are tracked and stayed in the repo, so
link copies would dangle on the volume; the volume copy is self-contained and
the manifest records referent sizes.

**Verification.** All **81/81 folders** matched by file count, byte total and
the sha256 over the sorted `relpath|size` list (digests in
`manifest.tsv`, sha256 `5196a684…`). The volume tree contains exactly the
moved set — the destination `archive/` was created empty on 2026-11-10.

**Explicit-retain exception.** `archive/2026-09-28_pre-mapper-rerun/data_raw/`
— **55 files / 17,689,729 bytes** — is explicitly retained by
`ARTIFACT_INDEX.md` §2 and `records/README.md` (§3's archive rule keys on
`data_raw/`). It was **copied and verified** (external redundancy, exactly as
the 2026-10-26 cleanup treated it) but **not deleted**; it stays in the repo.

**Deletion.** After verification: **15,540 files (4.46 GB) removed** plus
**2,774 emptied directory shells** (67 folders were fully untracked; 14 more
keep their tracked remainder). Guards after the deletion:

- `git status` shows **0 `D` entries** — no tracked file was touched.
- **0 symlinks remain repo-wide** (the 95 moved were the only ones), so no
  link can dangle; `analysis/35`'s witness
  `archive/2026-10-05_superseded-validated-197/…/BANC_validated_197.csv` is
  tracked and stayed in place.
- `archive/` now holds **3,813 files = 3,758 tracked + the 55 retained**,
  and shrank from **6.6 GiB to 2.4 GiB**; repo total 82 GB.
- Open handles at copy time were two Finder thumbnailers (read-only PNG
  previews), no writers.

**Where things live now.** The untracked archive bulk resolves only at
`/Volumes/KRL_2/clock-production/archive/<repo-relative path>`; tracked
records, manifests, tables and decks stay under the repo's `archive/`.
Historical `record.md` files and index prose that name moved paths are
provenance and were left unchanged, as in 2026-10-26. Manifests are copied to
`/Volumes/KRL_2/clock-production/_manifest-2026-11-10/`
(`manifest_removed.tsv` = net removals, 80 folders, sha256 `54a16f14…`).

**Next.** New archive data keeps landing in the repo `archive/` as usual
(§3); a future move repeats this protocol into the same volume root.
