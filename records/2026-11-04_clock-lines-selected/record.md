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

## Next

- If the user edits the workbook, re-run `217`; delete the types whose sheets
  should change, since skip-existing keeps finished ones.
