# FlyLight SS36428 adopted as the `5thsLNv_LNd` morphology-variant LM reference

**Date** 2026-10-02 · **Script** `analysis/19_adopt_flylight_lm_reference.py --stamp lmref1`
**Source** `…/DROCAT_data/flylight-downloads_SS36428_20261002_222902/` (DROCAT's FlyLight Image
Download tab, `line_name=['SS36428']`, generated 2026-10-02 22:31:13, no warnings recorded)
**Now at** `data/raw/lm_reference/5thsLNv_LNd_morphology_variants_LM_reference_SS36428_20261002_222902/`
**Labelled by** the user, 2026-10-02 · **In git?** no — 254.9 MB, §3 keeps `data/` ignored

## What was moved

| | |
| --- | --- |
| files | **98** (96 PNG + the run's `_UserGuide_please_read_me.html` + its summary PDF) |
| bytes | **254,887,832** — PNGs 112,160,149 (median 1.08 MB each), summary PDF **142,727,683** |
| kinds | `multichannel_mip` 32 · `signals_mip` 32 · `JRC2018_Unisex_20x_HR-CDM` 32 · guide + PDF 2 |
| collections | 10 slide sets over 3 dates: `20180420_46_A5`, `20180720_31_F1…F6`, `20180824_21_B1/C1/C5` |
| magnifications | 20× whole-brain on every collection; 63× on `31_F2`, `31_F3`, `21_C1` |
| regions | `brain`, `ventral`, `dorsal_medial`, `left_dorsal`, `right_dorsal`, `left_optic_lobe`, `right_optic_lobe` |
| sex field | `-f-` on every file (female) |

The 32 `…-JRC2018_Unisex_20x_HR-CDM_<n>.png` are the same images registered into the
**JRC2018_Unisex_20x_HR** template — the only ones placeable against an EM render in a shared space,
which is what makes this folder usable beside the male-CNS skeletons rather than merely pretty.

## Verification, and the two things caught on the way

1. **Hash the move, not the intent.** Every file was SHA-256'd before the move and again after:
   **98/98 digests and byte counts identical**, and the guide + every image resolves through the
   symlink left at the path DROCAT wrote (`…/flylight-downloads_SS36428_20261002_222902 → repo copy`),
   checked by opening the guide through the link — same device discipline as `analysis/11`.
2. **A lower-casing sanitizer destroyed the label, and it mattered.** `19` first wrote
   `5thslnv_lnd_morphology_variants_lm_reference_…`. `5thsLNv_LNd6` is matched by exact `==` wherever
   it is queried (AGENTS §0's lesson about `contains`), so a case-folded label cannot join back to the
   name it describes. The folder was renamed to restore the case — `5thsLNv_LNd_morphology_variants_
   LM_reference_SS36428_20261002_222902` — the symlink re-pointed, and **all 98 digests re-verified
   unchanged after the rename**; the sanitizer now strips only illegal characters. The manifest carries
   both `label` and `label_as_given` plus a note, so the rename is not invisible history.
3. **Nothing was written inside the run folder** — it is DROCAT's export and `data/raw/` is
   append-only (§3). The label, the census and the citation rules live in `lm_reference/README.md` and
   in this record, which is also why the folder keeps DROCAT's own file names untouched.

## What this reference is, and what it is not

It is the **LM anatomy behind the `5thsLNv_LNd6` question**: that male-CNS name carries 4 neurons the
mapping splits **2 → `5th-LNv` and 2 → `LNd_CRY+_ITP+`**, and `16`'s cluster-split test concluded the
name conflates two groups rather than that the mapper disagreed with itself. A Split-GAL4 line whose
signal shows up at 63× in `brain`, `ventral`, `dorsal_medial` and both `optic_lobe` sub-regions is
exactly the kind of driver that labels both of those populations, which is the thing being looked at.

**No script consumes it and no number rests on it.** It joins to no dataset column — no `bodyId` maps
to an image here — so it cannot be cited as evidence that a FAFB type maps to a male-CNS cluster; that
claim still needs a flow, a pool, or a validation run (`15`/`16`/TM VEV). Recorded that way on purpose:
the repo has already been bitten once by an adopted folder whose *name* was read as a result (the
`plot-3d_…-CB4091_homolog_candidates` scene (now in the allocation pack), whose label the mapper contradicts, and
`plot-3d_MCNS_native_clock_…`, where "native" is a curation not a column).

## Provenance

`provenance.json` says DROCAT `23468ad` on `v4.5.0`, `drocat_dirty: true` — but §5's caveat does not
bite here the way it usually does: `analysis/19` imports **no DROCAT module** (it moves files and
hashes them; its only toolkit-side import is this repo's own `drocat_backend`), so every number in this
record is a digest or a byte count of a file that already existed. What DROCAT produced is the download
itself, and its authority travels inside the adopted folder: `_UserGuide_please_read_me.html` records
`line_name=['SS36428']`, "generated 2026-10-02 22:31:13" and "No warnings were recorded for this run".

## Next

`19`'s operation row belongs in `AGENTS.md` §7 beside `11`/`12`, and its folder contract is now in
`data/raw/lm_reference/README.md` and `ARTIFACT_INDEX.md` §1/§2.10; the §7 edit is pending because
`AGENTS.md` carries the sibling session's uncommitted hunks. If the LM images are ever put next to the
EM renders, the join needs to be written down as a curation file in `user_data/` (image → `bodyId`),
because nothing in either dataset carries it.
