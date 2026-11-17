# 2026-11-17 — the new archive bulk moved to KRL_2 (second pass)

**Question.** Repeat the 2026-11-10 archive-move protocol for the archive data
that landed in the repo since: which new untracked files exist under
`archive/`, and can they leave the internal disk the same verified way?

**Action.** Every untracked file under `archive/` — **761 files /
850,218,386 bytes (0.85 GB) across 13 top-level folders** (the 2026-11-10
workflow-generation series, `2026-11-11/13/16/17_superseded` and the
2026-11-13 module-type-heatmap generations, 2026-11-16 symmetry-swarm
figures) — was copied with `rsync -aRL --files-from … -r` from the repo root
into `/Volumes/KRL_2/clock-production/`, whose `archive/` mirrors
repo-relative paths. No symlinks existed under `archive/` this pass, no file
was held open by a writer (no `lsof` hits), and no manifest name collided with
the 2026-11-10 move (0 of 81 prior top folders reappear). The root-level
`archive/.DS_Store` (Finder metadata) was excluded from the list.

**Verification.** All **13/13 folders** matched by file count, byte total and
the sha256 over the sorted `relpath|size` list (`manifest.tsv`, sha256
`81a292b1…`); the destination folders were new names, so each walk covered
exactly the moved set. Because every copied target was removed,
`manifest_removed.tsv` is byte-identical to `manifest.tsv`.

**Deletion.** **761 files / 0.85 GB removed** plus **351 emptied directory
shells** (5 of the 13 top folders were fully untracked; 8 keep their tracked
remainder). Guards after the deletion:

- `git status` shows **0 `D` entries** — no tracked file was touched.
- **0 symlinks repo-wide**, so no link can dangle.
- The explicit-retain tree `archive/2026-09-28_pre-mapper-rerun/data_raw/`
  (55 files) was not a target and **remains in the repo**, as does every
  tracked archive file.
- `archive/` now holds **3,981 files = 3,925 tracked + the 55 retained + one
  `.DS_Store`**, across 182 top folders (187 before), and shrank from
  **3.6 GiB to 2.8 GiB**.

**Where things live now.** The moved bulk resolves only at
`/Volumes/KRL_2/clock-production/archive/<repo-relative path>`; manifests are
copied to `/Volumes/KRL_2/clock-production/_manifest-2026-11-17/`. Historical
records and index prose naming moved paths are provenance and were left
unchanged. No explicit-retain statement was added to the indexes since
2026-11-10 (grep of `records/README.md`, `ARTIFACT_INDEX.md`,
`docs/rules/` — the only retain rule remains the `pre-mapper-rerun/data_raw/`
tree).

**Next.** New archive data keeps landing in the repo `archive/` (§3); the next
move repeats this protocol into the same volume root.