# 2026-10-26 — bulk cleanup of outdated ignored data

**Action.** Removed **118 outdated ignored/untracked targets** — **5,723 files /
21,343,002,925 bytes (21.34 GB)** — after mirroring every target to
`/Volumes/KRL_2/clock-production-cleanup-2026-10-26/` and verifying the copy.
One target was restored after the copy: `archive/2026-09-28_pre-mapper-rerun/data_raw/`
(55 files / 17,689,729 bytes) is explicitly retained by `ARTIFACT_INDEX.md` §2
and `records/README.md` because §3's archive rule keys on `data_raw/`.

**Backup.** `/Volumes/KRL_2/clock-production-cleanup-2026-10-26/` — the requested
`/Volumes/KR_MAC_BACKUP` is an APFS volume with role **Backup** (Time Machine);
its root carries an ACL denying writes to everyone, so it cannot hold this copy.

## What was removed

| Group | Targets | Files | Bytes | Why |
| --- | ---: | ---: | ---: | --- |
| `r7r8-prefix` | 4 | 85 | 8,888,193,722 | `scoped_layered_v1` is the pre-fix **bounded / capped** lane (the FAFB run alone records 27,161,311 bodyId paths and `type_pruned_complete=false`); record `93` states the type-simple lane writes no bodyId CSV and supersedes it. `scoped`, `scoped_env1000`, `scoped_env10000` are pre-fix BANC envelope experiments; `93` reads only `scoped_env100000`. |
| `archive-profiling-renders` | 81 | 1,133 | 4,516,121,871 | `visualization/` HTMLs and `report*.html` from superseded `54`/`55` generations (2026-10-10…18). Every CSV matrix, `parameters.json` and run record remains in place. The cited `archive/2026-10-19_superseded-connectivity-reports/` and the hardlinked `2026-10-18_tier0-lane-retired/` were excluded. |
| `tm-sweep-scenes` | 6 | 1,638 | 3,583,268,030 | 3D scene renders of the 2026-09-28 `restrictive` / `pooling` / `aggressive` parameter sweeps, superseded by the `family` and full-map runs. Only each run's `visualization/` was removed; its result core, manifests and `report.html` stay. |
| `archive-raw` | 13 | 1,631 | 1,809,449,283 | Pre-2026-10-03 superseded raw exports (`pre-sets*`, `pre-full*`, `pre-pop2`, `pre-mcns2`, `pre-smp227*`, `pre-mapper-rerun`, `superseded-unmatched-annot-*`). The `pre-mapper-rerun` tree was restored; the remaining raw exports are provenance-only. |
| `archive-clock-network` | 8 | 676 | 1,196,751,340 | Old `63`/`64`/`65` run cores whose tracked tables/deliverables remain. The two pairscope pilots were excluded because `93` reads their `route_paths_type.csv` files. |
| `pairscope-pilot-bodyid` | 4 | 4 | 933,754,297 | The archived pilot's `route_paths_bodyId.csv` files only. `93` reads the sibling `route_paths_type.csv` files, which stay. |
| `archive-apdn3-deck` | 1 | 526 | 345,128,777 | The superseded APDN3 subtype-deck run data under `archive/2026-10-21_superseded-apdn3-subtype-deck/data/`; the current deck and its record stay tracked in `figures/` and `records/` (the emptied archive shell was removed). |
| `morphology-uncited` | 1 | 30 | 70,335,605 | `morphology_comparison_…_20261020_211728` is an uncited intermediate; `…_20261020_200714` (the before-evidence), `…_20261020_212314` (NBLAST source) and `…_20261021_161936` (current vector_v2) stay. |

## Guards

- **No tracked file was removed.** `git ls-files` under every target was empty;
  `git status` shows no `D` entries after the deletion.
- **No live reader was removed.** Kept: `scoped_simple_v1` and
  `scoped_env100000` (`93`–`97`), the pairscope pilots' type paths (`93`), the
  `photo-to-clock/{2pct,5pct}-pilot/` trees (`110` reads `2pct-pilot` tables),
  the `family` and full-map TM scenes, the cited 2026-10-19 report set, and the
  hardlinked tier-0 lane.
- **No symlink was broken.** `find . -type l -xtype l` returns nothing.

## Verification

- Copy: 119/119 targets matched by file count, byte total and the
  sha256 over the sorted `relpath|size` list. The restored target was re-verified
  at 55 files / 17,689,729 bytes / `904e5ee9…`.
- Manifests: `manifest_all.tsv` (119 targets, sha256
  `9c7c4f862d81f6ad60f267fcc5203571639574a3b85702989c6eefedae20185e`) and
  `manifest_removed.tsv` (118 net removals, sha256
  `88df61d40dd5c879faa64da169cd312dc538377299907c5ce7ec09d3fd5ccfba`).
  Both are copied to the backup under `_manifest/`.
- Disk: `du -sh .` fell from **64 GB to 44 GB** (21.36 GB decimal staged;
  21.34 GB net removed).

## Caveats

- Historical `record.md` files and archived manifests may name the removed
  archive paths (`*/data_raw/…`, archived run cores, old `visualization/` and
  `report*.html`). Those paths now resolve only in the backup; the run
  matrices, manifests, records and figures that were kept remain in place.
- The backup is on `/Volumes/KRL_2`, not `/Volumes/KR_MAC_BACKUP`; the latter is
  a Time Machine-managed volume and rejects writes at its root.
