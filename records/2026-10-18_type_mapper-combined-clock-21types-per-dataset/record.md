# 67 — combined 21-type per-dataset clock table

Run: 2026-10-18 15:57:29

Question: expand `53`'s LabelMapper into a padded, per-dataset 7-column table of the 21 clock types, its sections ordered by `docs/type_order.md` (the user, 2026-10-18: "sort by the docs/type_order.md").

Script: `analysis/67_combined_clock_21types_per_dataset.py`

Inputs: LabelMapper CSV (membership + member order) + `docs/type_order.md` (section order only) + the three published source tables (FAFB 242 native `type`, MCNS 245, BANC 198).

Result: `data/clock_validated_expanded/combined_clock_21types_per-dataset.csv` — 249 rows, 21 sections of height max(FAFB, MCNS, BANC) in plate order (l-LNv · s-LNv · 5th-LNv · LNd_CRY+_ITP+ … s-CPDN3E), 685 filled bodyId cells (242/245/198) over a 249 × 3 grid, so 62 are padded — every one inside a section, and not spread evenly: FAFB 7, male-CNS 4, BANC 51.

Stated, not smoothed: FAFB's native `type` equals `validated_type` on all 242 rows because `53` pivots FAFB on `type` while MCNS/BANC settle on `settled_type`; MCNS differs on 213 and BANC on 169. Row position aligns sections only — it pairs no neurons across volumes. And `type_order.md`'s own MCNS/FAFB/BANC labels disagree with these settled tallies on 12/21 types; the doc is read for order, never for a number, and the differences are listed in the manifest.

Multiple passes in this one date+topic folder (§5 allows a folder to be UPDATED). The record of each earlier pass is kept beside this one: `record-20261018_154105.md`, `record-20261018_154938.md`, `record-20261018_155158.md`, `record-20261018_155225.md`, `record-20261018_155451.md`, `record-20261018_155645.md`, each paired with its own `combine_manifest-<stamp>.json` — this file describes only the table now on disk, whose digest is in `combine_manifest.json`.

Next: none pending.
