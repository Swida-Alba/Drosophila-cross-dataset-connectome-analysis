# 2026-11-17 — superseded `clock_network` run bulk moved to KRL_2 (first data/ pass)

**Question.** `data/processed/clock_network/` had grown to **21.02 GiB** beside its
32-type regeneration `data/processed/clock_network_32types_paths/`. Which parts are
the superseded 21/31-type lane, and can they leave the internal disk the same
verified way as the `archive/` moves?

**Target and carve-out.** The full folder was copied as one snapshot; the
**current figure inputs were kept in the repo** and the rest was removed:

- **Moved — 24 lanes / 7,305 files / 21,965,403,160 bytes (20.46 GiB).**
  The six module productions whose same-named 32-type versions live in
  `data/processed/clock_network_32types_paths/`
  (`clock_net_module_paths_3pct_v1`, the three
  `clock_net_module_type_paths_1pct_sparse_*` lanes,
  `clock_net_module_type_paths_2pct_visceral_v1`,
  `clock_net_module_type_paths_3pct_v1` — 12.73 GiB), the 63–65 v4 lane
  (`clock_net_a3_*`, `clock_net_fm_*` — 4.9 GiB), the r7r8 lanes
  (`clock_net_r7r8_*` — 1.9 GiB), the photo lanes
  (`clock_net_photo_to_clock_*`, `clock_net_r1r6_hbeyelet_to_clock_v1` — 0.7 GiB)
  and `clock_net_one_interlayer_v1` (94 MiB).
- **Kept — 55 entries / 420 files / 599,768,680 bytes (0.56 GiB):**
  `nt_net_*_v4` and `coverage_*_v3_f{1,3}` (read by the current 31/32-type figure
  scripts `analysis/132`, `134`, `141`, `143`; `74` also reads coverage),
  `network_*` (`69`), the `nt_body_32types_*.csv` extracts, the
  `conserved_*.csv` extracts and the rerun logs. The folder is now **573 MiB**.

**Why the split.** The six module productions are superseded by the 32-type lane;
all current module scripts (`163`, `164`, `203`, `208`, `165`, `167`, `176`, `178`)
resolve them through `cs32.PROCESSED_RUNS` (`clock_network_32types_paths`), not the
old root. The a3/fm, r7r8, photo and one-interlayer lanes are the historical
21-type producers (`63`–`122`); no current (≥130) figure script reads them. The
retained `nt_net_*` and `coverage_*` folders are the actual inputs of the current
31/32-type figure re-renders, so they stay until those scripts are retired.

**Preconditions.** **0 tracked files** under the prefix (`git ls-files` empty;
`data/processed/*` is ignored), **0 symlinks** anywhere in the tree, one
`.DS_Store` (excluded from the copy), no `lsof` reader of the target (the two hits
were `clock_network_32types`, a different folder), and no explicit-retain rule in
`records/README.md`, `ARTIFACT_INDEX.md` or `docs/`. **37 analysis scripts cite the
old root**; the current ones read only the retained lanes. Historical index prose
and records naming moved paths are provenance and were left unchanged, as in the
`archive/` protocol; re-running a historical producer needs its lane restored from
KRL_2.

**Copy and verification.** The full folder was copied from the repo root with
`rsync -aR --files-from … -r --exclude=.DS_Store . /Volumes/KRL_2/clock-production/`
(no `--delete`). Destination:
`/Volumes/KRL_2/clock-production/data/processed/clock_network/`. The full snapshot
is **7,725 files / 22,565,171,840 bytes (21.02 GiB)**, sha256
`358ba5213afbbfbffad3949bcd5899f2baf28a59e269bac19ef6884e9741be63` over the sorted
`relpath|size` list; the destination manifest is byte-identical (`MATCH`). The
removed subset is 7,305 files / 20.46 GiB, sha256
`13b151d715115d5baa76b814fea59e096ff31fb30a661e223f03a8454f44234a`; the kept set
is 420 files / 0.56 GiB, sha256
`e5128fd66bf6f9caabc5b1a2ebf9c36c2dfea8d26e76a0f0ec8a6a817641ab70`.

**Deletion.** Every moved file was checked at the destination for existence and
size **before** deletion (0 missing, 0 size mismatch), then the 24 lane folders
were removed. Guards afterwards: `git status -- data/processed/clock_network` is
empty (**0 `D` entries from the move**; the repo's three pre-existing tracked
deletions — `data/NB_clock-lines/selected/APDN3d.pdf`,
`data/clock-paths-32types/clock-to-MN_all-excitatory/photo-clock-MN/tables/19_removed_LNd_CRY-_paths.csv`
and `user_data/clock_lines_selected.xlsx` — are unrelated and were left
untouched), the kept set still matches its manifest exactly (420 files / sha256
above), the folder is **573 MiB**, and the repo is **72 GiB** (from 93 GiB). The
three empty `banc_direct_finding` shells went with their lanes.

**Where things live now.** The moved bulk resolves only at
`/Volumes/KRL_2/clock-production/data/processed/clock_network/<lane>/`; the
retained current inputs remain in the repo at their original paths. Manifests are
copied to `/Volumes/KRL_2/clock-production/_manifest-2026-11-17_data-clock-network/`
(`manifest.tsv`, `manifest_removed.tsv`, `manifest_kept.tsv`). This is the first
`data/` move under the KRL_2 root; the root mirrors repo-relative paths.

**Next.** If the 0.56 GiB retained set is later retired, its snapshot is already
on KRL_2; delete it only after the four current 31/32-type figure scripts stop
reading it. A historical re-run restores its lane from the volume first.
