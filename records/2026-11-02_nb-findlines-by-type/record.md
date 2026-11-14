# 2026-11-02 — NB Find Lines per validated clock type

> **Superseded 2026-11-02.** The image and PDF data from this pass was deleted
> per the user's request; the split-GAL4-only table is in
> `records/2026-11-02_nb-splitgal4-lines/` and `data/NB_clock-lines/`. This
> record is kept for provenance only.

## Question

The user asked for one NeuronBridge Find Lines run per validated clock type,
with the FlyLight image download enabled, so the per-type results can be
inspected directly. This is a working inspection set, not a new final line
table.

## Run

- `analysis/190_nb_findlines_by_type.py --top 10 --workers 4 --force`.
- Queries: each type's FAFB bodyIds (`flywire_FAFB_v783`), one run per type.
- `match_type='cds'`, region Brain, `download_images='flylight'`, top 10
  lines, **up to 12 images per line** (`image_types=['mip']`,
  `max_download_images_per_line=12`), non-simple mode, PDF summary.
- DROCAT `e087fd53` clean; env `drocat-4.5.0`.

## Result

- **32/32 runs completed**; **2,832 downloaded images** across 32 types
  (44–119 per type; 117 lines have fewer than 12 available MIPs).
- Each run's `line_summary.csv` contains **all** matched lines (656–1,887 per
  type), ranked by weighted score; images are downloaded for the top 10 lines.
- VT lines use the FlyLight VT CDN's `*_total.jpg`; Gen1 lines return
  40x-central MIPs where that is the available file.
- FAFB only. Male-CNS was not run in this pass.

## Outputs

- `data/processed/clock_driver_lines/nb_findlines_by_type/index.csv` — type,
  query count, all-line count, top line, image count, PDF and run folder.
- `data/processed/clock_driver_lines/nb_findlines_by_type/<type>/<run>/` —
  `line_summary.csv`, per-bodyId `*_lines.csv`, `images/<line>/*` (up to 12),
  `parameters.json`, `run.log`.
- `README.md` and `provenance.json` in the same folder.

## PDFs moved to the standalone folder

The 32 `images_summary.pdf` files were **moved** to:

`data/NB_clock-lines/<type>.pdf`

Source (working data):
`/Users/apple/Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit/clock-production/data/processed/clock_driver_lines/nb_findlines_by_type/<type>/<run>/images_summary.pdf`.
The standalone folder has a `README.md` citing that source, a `manifest.csv`
with each source run folder and original PDF path, and a `source_index.csv`
with the pre-move paths. The source run folders retain `line_summary.csv`,
`images/`, `parameters.json` and `run.log`; the source `index.csv` now points
`pdf` at the new location and keeps `pdf_source` as the original path. Total
3.98 GB; five PDFs exceed 100 MB, so the folder is a local deliverable, not a
git candidate as-is.

## Top-ranked line per type (NB weighted score)

| Type | FAFB cells | Lines | Images | Top line |
| --- | ---: | ---: | ---: | --- |
| s-LNv | 8 | 1448 | 91 | SS49963 |
| l-LNv | 8 | 777 | 44 | MB381B |
| 5th-LNv | 2 | 738 | 89 | R44H10 |
| LNd_CRY+_ITP+ | 2 | 656 | 110 | SS24263 |
| LNd_CRY- | 6 | 1082 | 73 | SS36676 |
| LNd_CRY+ | 4 | 876 | 105 | R18F07 |
| LPN | 6 | 1436 | 101 | R65D05 |
| DN1pA | 8 | 841 | 85 | SS00470 |
| DN1pB | 4 | 973 | 64 | VT030306 |
| DN1a | 4 | 993 | 82 | SS33078 |
| DN1pE | 4 | 1146 | 85 | VT002670 |
| DN1pC | 4 | 1140 | 96 | VT002670 |
| DN1pD | 8 | 1192 | 65 | VT002670 |
| DN2 | 3 | 765 | 84 | SS00470 |
| l-CPDN3 | 2 | 715 | 104 | VT002670 |
| APDN3b | 2 | 876 | 66 | SS23879 |
| APDN3a | 4 | 942 | 72 | SS02943 |
| APDN3d | 2 | 726 | 80 | SS01038 |
| APDN3c | 4 | 919 | 119 | SS31867 |
| s-CPDN3a2 | 10 | 1346 | 94 | R11B03 |
| s-CPDN3a1 | 16 | 1616 | 102 | SS29337 |
| s-CPDN3ab1 | 16 | 1775 | 94 | VT002670 |
| s-CPDN3b1 | 19 | 1887 | 100 | R31B01 |
| s-CPDN3bd1 | 8 | 1252 | 94 | SS00470 |
| s-CPDN3c1 | 12 | 1198 | 85 | VT002670 |
| s-CPDN3c2 | 8 | 1317 | 80 | VT002670 |
| s-CPDN3d1 | 12 | 1404 | 95 | VT002670 |
| s-CPDN3d2 | 10 | 1373 | 95 | VT002670 |
| s-CPDN3cd1 | 14 | 1640 | 94 | VT002670 |
| s-CPDN3d3 | 7 | 1177 | 104 | VT002670 |
| s-CPDN3e2 | 14 | 1678 | 90 | SS32586 |
| s-CPDN3e1 | 11 | 1523 | 90 | SS32586 |

## Next

- Inspect `images_summary.pdf` or the `images/<line>/` files per type.
- Re-run one type with a larger `--top` for more lines:
  `python analysis/190_nb_findlines_by_type.py --types <type> --top 30 --force`.
- Male-CNS per type can be added as a separate pass if needed.
