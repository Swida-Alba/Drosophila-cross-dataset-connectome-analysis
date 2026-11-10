# 2026-11-10 — KRL_2 backup root reorganized for the archive move

**Question.** Prepare `/Volumes/KRL_2` to receive the repository's `archive/`
bulk ("move all archived data to KRL_2 as before") so the move is a single
ready operation. No data moved today; the go signal is the maintainer's.

**Action.**

- Created the standing root `/Volumes/KRL_2/clock-production/`.
- Moved `/Volumes/KRL_2/clock-production-cleanup-2026-10-26/` (20 GB one-shot
  backup of the 2026-10-26 bulk cleanup) into it as
  `/Volumes/KRL_2/clock-production/cleanup-2026-10-26/` — a same-volume
  rename, zero bytes copied.
- Re-verified the backup after the move: **119/119 manifest targets** match
  `_manifest/manifest.tsv` by file count and sha256 over the sorted
  `relpath|size` list (single-file targets digest `basename|size`).
- Created the empty destination `/Volumes/KRL_2/clock-production/archive/`.
- Wrote `/Volumes/KRL_2/clock-production/README.md` — layout, the move
  protocol (the 2026-10-26 procedure), and the measured pre-move state.

**Pre-move state measured today.** Repo `archive/` = 236 folders / 6.6 GiB,
spanning 2026-09-26 → 2026-11-10. Of that, **3,758 files / 2.62 GB (decimal)
are git-tracked** (largest: `2026-10-18_tier0-lane-retired` 1,170 files,
`2026-10-18_superseded` 757, `2026-10-13_superseded` 374) — tracked files
stay in the repo because git history is their recovery path, exactly as the
2026-10-26 cleanup treated them. The untracked bulk ≈ 4.4 GB is the move
candidate. 27 folder names overlap with `cleanup-2026-10-26/archive/` because
that cleanup moved only their untracked heavy subsets; the upcoming `rsync`
runs without `--delete`, so the current trees merge alongside the 2026-10-26
copies.

**Decisions.**

- Archive data continues to land in the repo `archive/` as usual until the go
  signal; the move is one operation, not a standing sync.
- The historical path `/Volumes/KRL_2/clock-production-cleanup-2026-10-26/`
  cited by `records/2026-10-26_type_mapper-bulk-cleanup/record.md` is left
  unchanged there as provenance; this record supersedes the location.

**Next.** On the go signal: build the untracked target list under `archive/`,
`rsync -aR --files-from … -r` into `/Volumes/KRL_2/clock-production/`, verify
(count / bytes / `relpath|size` digests), grep the indexes for explicit-retain
exceptions and restore any, delete the verified targets from the repo, write
`records/<date>_…-archive-move/` with both manifests, and copy the manifests
to `/Volumes/KRL_2/clock-production/_manifest-<date>/`.
