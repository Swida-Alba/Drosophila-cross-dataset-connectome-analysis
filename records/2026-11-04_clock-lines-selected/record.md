# 2026-11-04 — selected split-GAL4 lines as their own summary sheets

## Question

The user hand-picked driver lines per clock type in a spreadsheet
(`/Users/apple/Desktop/clock-lines.xlsx`, copied to
`user_data/clock_lines_selected.xlsx`) and asked for a summary of those
selected lines. Explicit constraint: **additive only** — the existing
`data/NB_clock-lines/*.pdf` top-30 generation is not touched, read or
rewritten.

## Method

- `analysis/217_nb_splitgal4_selected_pdfs.py --workers 1`.
- The workbook is read with openpyxl and normalized:
  - shorthand s-CPDN3 names (`a1`, `ab1`, `c2`, `d3`, …) → `s-CPDN3a1`, …;
  - the row `5th-LNv and LNd_CRY+_ITP+` expands to both types;
  - `/` means "nothing selected" — `s-CPDN3c1`, `s-CPDN3d1`, `s-CPDN3d2`,
    `DN1pE` are skipped and reported; `l-CPDN3` is absent from the sheet;
  - the query-marked token `IS75400?` is read as `IS75400` and the
    interpretation is printed, not applied silently.
- Result: **94 (type, line) pairs over 27 types**, every pair present in
  `clock_type_split_lines_all.csv` (so the selection is a subset of what the
  split-GAL4 search actually matched, not a free-typed list).
- Download and sheet exactly as `200`/`216`: `_download_flylight_images_with_category(
  category=['SplitGAL4'], formats=['png'], image_types=['mip'], max_files=12,
  simple_mode=False)`, the `mip → vt_total → cdm → aligned` projection-kind
  ladder, `_generate_image_summaries` 3×2 landscape black, Ghostscript `/ebook`
  `JPEGQ90`, `chflags nohidden`, working images deleted per type.
- `pdfunite` then concatenates the per-type sheets, in workbook row order, into
  one `all_selected_lines.pdf`.
- Outputs land in the new subfolder `data/NB_clock-lines/selected/`
  (`<type>.pdf`, `all_selected_lines.pdf`, `selected_lines.csv`,
  `image_kinds.csv`, `pdf_manifest.csv`, `pdf_provenance.json`, README) —
  derived data inside the folder of the data it derives from, per AGENTS.md §3.

## Result

- **27/27 sheets, 762 images, 155 pages (1–17 per type), 13.5 MB**, plus
  `all_selected_lines.pdf` (the 27 sheets concatenated in workbook row order).
- Every one of the 94 selected lines drew on the **`mip` tier** —
  whole-mount multichannel + signals MIPs — and **no line was dropped**
  (`dropped=-` in every row of `pdf_manifest.csv`).
- Coverage per type is complete: `lines_with_images == lines_selected` for all
  27, verified by `214` from the delivered PDFs (`pdfinfo` pages,
  `pdfimages -list` images, `pdftotext` line labels).
- Smallest sheets are honest singletons: `s-CPDN3c2` and `s-CPDN3cd1` each have
  one selected line (`IS75400`) with one MIP on FlyLight, so they are 1 image on
  1 page.
- Spot-checked visually: `DN1pA` page 1 (`SS32041`) is signal-only beside the
  merged GFP + nc82 projection; its page 2 samples are grey-dominant because
  that is the line's own expression, not a different image kind.

## Incident

`LNd_CRY-.pdf` appeared on disk as `LNd_CRY- 2.pdf` — a Finder-style duplicate
name, so the first combine silently produced 26 parts. The content was correct
(2 pages, 12 images, `LNd_CRY-`'s selected line `SS36676`); it was renamed and the
combined sheet regenerated at 27 parts. Cause not established — the folder was
open in Finder while the pass ran — but `214`'s `missing pdf` row is what caught
it, which is why the verifier counts sheets from the delivered files rather than
trusting the build log.

## Decisions

- A subfolder rather than a suffix in `data/NB_clock-lines/`, so the 32 top-30
  PDFs and their manifest stay byte-identical and the selection has its own
  manifest and provenance.
- `selected_lines.csv` keeps `source_label` and `source_row` next to the
  normalized `clock_type`, so every row traces back to the cell it came from.
- `217` carries the guards `216` learned: refuse to start while another `217`
  is alive, rebuild rather than trust a 0-image PDF, reject an image-free sheet
  as `empty PDF`, and merge `pdf_manifest.csv`/`image_kinds.csv` by type so a
  partial pass cannot truncate them.

## Caveats

- Four types have no selection (`/`) and `l-CPDN3` is not in the sheet, so 27 of
  32 types get a sheet.
- Lines are downloaded per type, so a line selected under two types is fetched
  once per type (the pair count is 94 over 89 unique lines).
- `rank_split` in `selected_lines.csv` is the line's rank among that type's
  split-GAL4 matches — the selection is not rank-ordered.

## Page labels (2026-11-14)

The user asked for the clock type on every page, beside the line name.
`analysis/218_nb_selected_page_labels.py` reads each page's existing label span
with PyMuPDF — position, 14 pt Helvetica-Bold, white — and right-aligns the type
to end 12 pt left of it, so the header reads e.g. `DN1pA  SS32041 (1/2)`. No
image is re-rendered and no existing file is written: the 27 source sheets are
read-only, and output lands in the new
`data/NB_clock-lines/selected/labeled/` (`<type>.pdf` × 27,
`all_selected_lines.pdf`, `label_manifest.csv`, `provenance.json`).

**27 sheets, 155 pages stamped, combined 155 pages / 13.5 MB.** Verified against
the sources: identical page counts, identical embedded-image counts (762), and
every labeled page's text contains both its type and one of its selected lines.
`218` clamps the type 12 pt from the left edge, so the longest name
(`LNd_CRY+_ITP+`, ~104 pt at 14 pt) still sits clear of the line label.

## Workbook revision (2026-11-14)

The user cleared `APDN3d` to `/`. Re-synced and re-ran:

- **96 pairs over 27 types (91 unique lines)** — `APDN3d` out; `l-CPDN3`
  (3 lines) was already in the workbook since 2026-11-13. An earlier version of
  this section called `l-CPDN3` a 2026-11-14 addition: it was new only relative
  to the stale 2026-11-04 Desktop copy this session had snapshotted, not
  relative to `data/NB_clock-lines/user_selection.xlsx`. Corrected here rather
  than left as a wrong provenance claim.
- Combined sheet **159 pages / 785 images / 13.9 MB**; `APDN3d`'s plain and
  labeled sheets moved to
  `data/processed/clock_driver_lines/nb_selected_superseded_20261114/`.
- `218` re-stamped all 27 sheets and `214` verified both folders at 27/27 clean.

**One workbook, not two.** `data/NB_clock-lines/user_selection.xlsx` (cited by
`article-level/figure_index.md` and read by `253`) and
`user_data/clock_lines_selected.xlsx` (read by `217`) were byte-identical copies
of the same file. The NB copy is now the single source for `217`, `220` and
`253`; the `user_data` copy was retired to
`…/nb_selected_superseded_20261114/clock_lines_selected.retired-duplicate.xlsx`
and its `user_data/README.md` index row removed. `253` additionally stopped
hardcoding its own layout claims: the split point, the no-selection list and the
workbook sync date are computed per run, which is how the 16/16-after-`APDN3a`
change (was 15/17 after `l-CPDN3`) got reported correctly. Verified after the
switch: `253` reports "selection matches selected_lines.csv" (+0/−0 drift) and
gates green.

## Line multiplicity question (2026-11-14)

`analysis/219_selected_line_multiplicity.py` answers "which selected lines label
more than one type", joining the selection against
`clock_type_split_lines_all.csv`:

- **Inside the workbook** only 5 lines are duplicated — the five from the
  `5th-LNv and LNd_CRY+_ITP+` cell, applied to both types by design.
- **In the search** 84 of the 91 unique lines match more than one clock type;
  only **7 are exclusive** to the type they were selected for
  (`IS32696` APDN3a, `IS37510`/`SS00645`/`SS00675`/`SS87651` l-LNv, `SS00681`
  s-LNv, `IS74085` DN1a), and those 7 are exactly the `clean` set (matched types
  == selected types).
- Breadth spans 1–32 types: `SS36774` (selected for `LNd_CRY+`) matches all 32.
- Outputs: `line_type_multiplicity.csv` (per line: types matched, rank in its
  own type, best rank elsewhere, top-5 types) and `multiplicity_summary.md`.

## Labeling matrix (2026-11-14)

`analysis/220_selected_line_type_matrix.py` writes
`data/NB_clock-lines/selected/matrix/`: a **91 lines × 32 types** presence
matrix built from the workbook alone — a cell is filled exactly where the user
wrote that line under that type. The user then corrected the first version twice:
it must use **their selection, not the NeuronBridge data**, and the workbook
lines are **not ranked**, so appearance order is all the ordering that exists.
The retired NB-derived coverage/rank/cells matrices went to
`data/processed/clock_driver_lines/nb_selected_superseded_20261114/matrix_nb_derived/`.

**96 assignments over 2,912 cells (3.3 %)** — 86 lines under one type, **5 under
two** (`SS00639`, `SS24263`, `SS36428`, `SS30460`, `MB122B`, all from the
combined `5th-LNv and LNd_CRY+_ITP+` cell), and **5 types with no line**
(`DN1pE`, `APDN3d`, `s-CPDN3c1`, `s-CPDN3d1`, `s-CPDN3d2`). Rows follow workbook
appearance order; columns the canonical 32-type order. Outputs: 1/0 CSV, tidy
long CSV, PNG + PPT-safe SVG, hoverable HTML (each tick cites its workbook row),
and `matrix_summary.md`.

Two fixes came out of checking the numbers rather than trusting the render:
the wide CSV was written with `fillna(1)`, which made every cell look assigned
(it is now `notna().astype(int)`, verified at 96 ones), and `order_in_cell` was
renamed **`appearance_in_cell`** in `217`/`220` because it is listing position,
not a rank. The figure also needs `bbox_inches="tight"`; without it matplotlib
reserves ~2.5 in of blank margin left of the row labels and the group gutter
lands in it.

## Next

- If the user edits the workbook, re-run `217`; delete the types whose sheets
  should change, since skip-existing keeps finished ones.
