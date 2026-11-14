# 2026-11-02 — split-GAL4-only NB Find Lines table per clock type

## Question

The previous per-type NB Find Lines pass downloaded images for the top 10 lines
of any library. The user asked to rerun with **split-GAL4 lines only, top 30 per
clock type**, keep an editable type × line table, and delete the previous large
image/PDF data while keeping the records.

## Run

- `analysis/199_nb_splitgal4_table.py --workers 4`.
- One `find_lines_batch` per type: FAFB bodyIds (`flywire_FAFB_v783`),
  `match_type='cds'`, region Brain, **no image download**.
- Split filter: the per-bodyId `*_lines.csv` `library` must contain
  `Split-GAL4` (`FlyLight Split-GAL4 Omnibus Broad` or `FlyLight Split-GAL4
  Drivers`).
- Lines ranked by NB weighted score; split lines re-ranked within each type;
  top 30 flagged. DROCAT `e087fd53` clean; env `drocat-4.5.0`.

## Result

- **32/32 types**; **18,379 split-GAL4 type–line rows**; **960 top-30 rows**
  (exactly 30 per type).
- Full table: `data/NB_clock-lines/clock_type_split_lines_all.csv`.
- Top-30 table: `data/NB_clock-lines/clock_type_split_lines_top30.csv`.
- Columns: `clock_type, rank_split, top30, keep, line, library,
  weighted_score, coverage_ratio, match_count, matched_cells,
  agg_mean_score, agg_max_score, rank_all, n_queries, matched_bodyIds,
  source_run`.
- `keep` is blank for editing; write `TRUE`/`yes` for the lines to keep.
- `rank_all` is the line's rank among all libraries before the split filter.

## PDF summaries — 32/32 complete (2026-11-03)

The user asked for per-type PDF summaries as before, with **all** images each
line returned (up to 12), so inspection can happen inside the PDF instead of
beside loose image files.

- `analysis/200_nb_splitgal4_pdfs.py --workers 1` — per type: download
  (`_download_flylight_images_with_category`, `category=['SplitGAL4']`,
  `formats=['png']`, `image_types=['mip']`, `max_files=12`, `simple_mode=False`,
  region Brain) → `_generate_image_summaries` (3×2/page, landscape, black) →
  move to `data/NB_clock-lines/<type>.pdf` → Ghostscript `/ebook` `JPEGQ90`
  → delete the working images. An existing PDF is skipped, so the run is
  interruption-safe: **one type at a time, finished types never revisited.**
- `analysis/202_track_pdf_progress.py` — rewrote `PROGRESS.md` and appended
  `progress.csv` every 30 s while the run lived.
- `analysis/214_nb_driverline_pdf_verify.py` — re-measured every delivered PDF
  (`pdfinfo` pages, `pdfimages -list` embedded images, `pdftotext` line labels,
  `ls -lO` hidden flag) and rewrote `pdf_manifest.csv` from those measurements,
  because the working images no longer exist to be counted.

Result: **32/32 types**, **7,982 images**, **1,605 pages** (45–55 per type),
**142 MB** delivered. Ghostscript cut each type from a **~480 MB** uncompressed
contact sheet to **~4.4 MB** (mean over the 11 types whose `bytes_raw` was
recorded; ratio 99–113×), so the set would have been ~15 GB without it. All 32
report `status=ok` with `lines_with_images=30` and no line missing; no PDF
carries the macOS hidden flag. Image counts differ per type (179–298) because
FlyLight hosts fewer than 12 MIPs for some lines.

Failures paid for on the way:

- `analysis/201_nb_splitgal4_pdfs_fast.py` bypassed DROCAT's downloader with
  collection-prioritised S3 prefix guesses to escape the scan cost. It is
  **abandoned**: the guessing silently dropped lines (e.g. `LNd_CRY-.pdf` built
  with 1 of 30 lines) and it has no skip-existing guard.
- Parallel workers (4 and 8) sat idle in the S3 scan; throughput is ~50 KB/s per
  connection, so the sequential pass is what finished. 8 workers remain *inside*
  one type (`NeuronBridgeFinder(max_workers=8)`), which is where they help.
- A restart with a mangled `--types` argument re-ran all 32 types and overwrote
  complete PDFs with partial ones. Fixed by the skip-existing check now at the
  top of `_run_one`, and PDFs are now only rebuilt when their own file is absent.
- The Ghostscript temp file was a dotfile, so `os.replace` left `UF_HIDDEN` on
  every PDF and the Finder showed nothing. Temp renamed to
  `<type>.compressed.tmp.pdf` plus an explicit `chflags nohidden`; `214` asserts
  it.

- `data/NB_clock-lines/pdf_manifest.csv` and `pdf_provenance.json` record the
  generation (DROCAT `e087fd53`, clean).

## Next

- The user inspects the 32 PDFs and writes `keep` in
  `clock_type_split_lines_top30.csv`; `200` currently draws every top-30 line
  and would need a `--use-keep` filter for a kept-lines-only rebuild.

## Deleted previous data

Per the user's instruction, the previous large data was deleted:

- `data/processed/clock_driver_lines/nb_findlines_by_type/` — the 32 image runs
  (about 3.0 GB; 2,832 images, line_summary tables, per-body tables).
- `data/NB_clock-lines/*.pdf`, `manifest.csv`, `source_index.csv` — the 32
  moved summary PDFs (about 3.7 GB).

The previous record `records/2026-11-02_nb-findlines-by-type/` and its
provenance are kept for provenance only. The new working run folders
(`data/processed/clock_driver_lines/nb_splitgal4_by_type/`) were removed by
`199` after the tables were written. The 184–189 driver-line screen data was not
touched.

## Caveats

- Split filter is by the FlyLight `library` string in the per-body match tables,
  not by a hand list of lines.
- A line can appear under several clock types; each row is a type–line pair.
- The table pass (`199`) downloaded no images; the PDF pass (`200`) downloaded
  every image it needed and then deleted them, leaving one PDF per type as the
  only image copy.
- `matched_bodyIds` is the list of clock cells the line matched; `match_count`
  is its length.
