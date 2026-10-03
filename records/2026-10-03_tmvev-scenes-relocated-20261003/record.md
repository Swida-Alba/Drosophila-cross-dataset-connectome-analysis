# 2026-10-03 — TM VEV scenes relocated: the 2×2 grid's four cells

**Question.** The grid's cells were copied into `data/raw/type_mapping/full-map TM VEV/` as result
cores only, so each `report.html` still linked 21 scene folders that existed only in DROCAT's
disposable `local_data/` — the exact silent defect `11` was written for (a structurally valid report
whose every scene link is dead).

**Script.** `analysis/11_relocate_tmvev_scenes.py` (then `--dry-run` first, then the real move).
`relocation_manifest.json` beside this file is its own output.

**Datasets / parameters.** source `flywire_FAFB_v783`; targets `banc_v888`, `male-cns:v1.0`; types
`circadian_clock`; `--mode family`; `--route-scope curated|full`; four `family` cells of the 2×2 grid.

**One change to `11` was needed.** Its discovery globbed `*/TM VEV/type-map-validation_*` — the docked
shape only — and these cells live one level up, because `06` cannot dock a scope-spanning queue
(task #13). It now matches **two shapes by the run-folder prefix**, never by a folder name, so a
future direction or a future homing shape is visible without editing this again. That is the standing
rule this file already carries: the 09-29 lesson was a `FAFB-to-*` list that sat over 40 dead links.

**Measured, before the move.** `--dry-run` inspected **13 run folders**: the 9 docked cells each
reported `already relocated` with **0 dead links** (8 × 21 folders plus the 40-folder MCNS→FAFB one),
and the 4 grid cells were queued at 21 folders each — 0.64 / 0.77 / 0.41 / 0.48 GB.

**Result.** Moved **4 runs, 84 scene folders, 2.15 GiB** with `os.replace` (same volume, so a rename —
no extra disk) and a **relative symlink** left at each queue path. `11` asserts its own gate; the links
were then re-checked independently of it: **84 of 84 `report.html` scene hrefs resolve both in the repo
copy and through the symlink**, 0 dead either way. `local_data/tmvev-grid2x2-20261003/` is now ~20 MB
of duplicate result cores plus four symlinks and can be reclaimed whenever; DROCAT's auditor still
resolves the scenes through the link.

**Decisions.** Nothing published moved: no `TM VEV/` cell was written, so the 09-28 curated runs remain
the live cells for `family` and the article's bases stay 198 / 204 (§9). The grid's per-cell scene
provenance is now in each folder's `_scope.txt` and `_scenes_not_here.txt`.

**Next steps.** #13 gives `06` a scope-aware cell key; then `06 --queue "<abs>/data/raw/type_mapping/
full-map TM VEV"` docks these four as four, `11` re-runs as a no-op that re-audits the links, and
`ARTIFACT_INDEX.md` §2.2 promotes the readings with their per-cell bases. Also still open: this folder
is missing from `records/README.md`, which a sibling session holds uncommitted.
