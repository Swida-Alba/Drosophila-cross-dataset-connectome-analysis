# The pack re-published: two sentences in its README corrected, nothing else moved

**Date** 2026-10-04 · **Script** `analysis/25_pack_cpdn3_allocation.py` (twice, same stamp path)
**Why:** `25` generates the pack's `README.md` from its own docstring, so a sentence that is wrong in
the script is wrong in the deliverable. Two were, found while the user's `settled_type` column was being
added to `26`/`27`.

## What was wrong, and what it says now

| claim | measured | now says |
| --- | --- | --- |
| the pack README pointed at `26`'s table and explained that the letters arrived "without adding a ninth column" | the table gained a ninth column on this date by the user's instruction (`26`'s pass, `settled_type`) | the letters ride `custom_annotation`; `settled_type` is the derived ninth and, for these 26 rows, is exactly the letter below — still not a claim, and the `ready`/`hold` grade still lives only in `26`'s `run_manifest.json` |
| `pack_manifest.json` **hashes every file** | **69** SHA-256 digests over **85** files: 1 mapping CSV + 26 evidence tables + 42 collected run files. The CB* scene's 14 files are verified against `records/2026-09-28_type_mapper-cb4091-homolog-scene/scene_manifest.json` rather than re-listed, and the README and the manifest itself are not hashed | the counts, and which files are covered by which manifest |

The second is the kind of claim this repo has been burned by: "hashes every file" is a sentence about an
artifact, and once believed it stops being checked. Re-deriving it from the manifest and the directory
took one pass; the corrected sentence quotes both numbers so the next reader can re-measure.

## What did not move

| | |
| --- | --- |
| `CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv` | `18feda82eb2d44df…` — **unchanged**, and the run re-asserted both censuses: window rule `CB4091` C 14 / D 6, `SMP217` A 6; internal frame D 15 / B 5, A 6; frames agree 12/26; `adopt` `ready` 12 / `hold` 14 |
| the CB* scene | still inside the pack at `scene_CB_homolog_candidates/plot-3d_FAFB_CB1537_CB1789_etc5_20260928_223502-CB4091_homolog_candidates/`, 14 files, 11.9 MB, all re-hashed against the 09-28 manifest ("already in the pack", so no move happened) |
| `data/clock_validated_expanded/*.csv` | `898f676f506594be…` / `88150edbdc1f…` — `26`/`27` were not re-run, because `25` writes no value either script reads: `26` checks the pack's **census** and its two `runs/*/allocation.csv` (`7d72d218ee64…`, `a95f3a7ccfa5…`), neither of which changed |
| `24`'s run folders and pair cache | 42 files, same digests; `scratch archived: nothing to move` — the three superseded passes have been in `archive/2026-10-03_superseded-cpdn3-scratch/` since 10-03 |

`25` remains assemble-only: it computes nothing, refuses if the assembled allocation disagrees with the
run folder it read, refuses a `CB*` in `fafb_allocated`, and refuses an allocation outside AGENTS.md §0's
21 clock types. Re-running it on the same day is a no-op that re-hashes: `be.new_record()` keys on
date + topic, so this folder is the same one the first pass of today created, not a duplicate.

## Grading

Provenance is DROCAT `f35e96599c3f`, `drocat_dirty: true`. Nothing in this pass touched a measurement —
no instrument was re-run — so the pack keeps the grade it was published with on 2026-10-03: `24` ran on
`c50233e` **dirty**, and AGENTS.md §5 makes these letters a working allocation, not a quotable one.

---

**2026-10-05 rename, user instruction:** the pack folder is now
`data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/` (was
`data/processed/CB4091_SMP217_map_back_FAFB/`; renamed together with the BANC pack, which gained
the `BANC_candidate_` prefix the same way). The folder moved with a plain `mv` — it is untracked
(§3) — and its CONTENT is untouched: every digest in the `pack_manifest.json` here and in the pack
still verifies; only the `data/processed/…` path prefix in the manifest's own layout fields is
historical. `26` re-verified green against the renamed folder the same evening (`--dry-run`: 245
rows, every letter traced to `runs/AtoE`/`runs/AtoD` by content), and `25`'s `--out` default was
updated to the new path so a rebuild lands in place.
