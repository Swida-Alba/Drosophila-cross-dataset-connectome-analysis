# 2026-11-03 — GAL4 (Gen1 R/VT) driver lines for seven clock types

## Question

`199`/`200` covered split-GAL4 only. The user asked for the **GAL4** lines of a
chosen subset — `s-CPDN3c1, c2, cd1, d1, d2, d3` and `DN1pE` — stored separately
from the split-GAL4 folder.

## Method

- `analysis/215_nb_gal4_lines_subset.py --workers 4`: one
  `NeuronBridgeFinder.find_lines_batch` per type over that type's FAFB bodyIds
  (`flywire_FAFB_v783`, `match_type='cds'`, region Brain, no image download),
  then rank and flag the top 30.
- `analysis/216_nb_gal4_pdfs.py --workers 1`: per type, download the top 30
  lines' FlyLight images through
  `_download_flylight_images_with_category(category=['GAL4/LEXA'],
  formats=['png'], image_types=['mip'], max_files=12, simple_mode=False)`,
  build the 3×2 landscape black contact sheet, compress with Ghostscript
  `/ebook JPEGQ90`, unhide, delete the working images. Sequential with
  skip-existing, as for `200`.
- `analysis/214_nb_driverline_pdf_verify.py --folder NB_clock-lines-gal4
  --top clock_type_gal4_lines_top30.csv`: measure pages / embedded images /
  line labels / hidden flag from the delivered PDFs.

## The filter that had to be fixed

The first version of `215` kept lines whose `library` contains `GAL4`, and
returned **4,518 rows that were all split-GAL4**. NeuronBridge does not spell
GAL4 in the Gen1 library names: the classic enhancer-trap drivers match as
`FlyLight Gen1 MCFO v1.1` / `FlyLight Annotator Gen1 MCFO v1.1`, while split
lines match as `FlyLight Split-GAL4 Drivers` / `… Omnibus Broad`. A name filter
on `GAL4` therefore selects exactly the wrong pool. `215` now selects by
**excluding** lines whose libraries are all Split-GAL4, and reads `driver` from
the line-name prefix (`R`/`VT` → GAL4, `A` → LexA). Every retained line is a
Gen1 R/VT GAL4 line; no LexA `A`-line appeared.

## Result — table

- **4,595 GAL4 type–line rows**, **210 top-30 rows** (30 per type), stored in
  `data/NB_clock-lines-gal4/` (separate from `data/NB_clock-lines/`).
- Lines per type: s-CPDN3cd1 796, s-CPDN3c2 696, s-CPDN3d1 661, s-CPDN3d2 691,
  s-CPDN3c1 632, s-CPDN3d3 562, DN1pE 557.
- **Zero line overlap** with the split-GAL4 top-30 sets — the two folders are
  disjoint driver pools, not a re-cut of one another.
- Cross-check against the `184`–`189` EM→LM screen: every s-CPDN3 type's top
  GAL4 lines are `VT002670`, `R11B03`, `R42G03`, `VT039429`, `R31B01`,
  `R18H03` — the same broad s-CPDN3 drivers that screen measured
  (`R11B03` 224/316 cells, `VT039429` 150, `R31B01` 116). Independent agreement
  between an EM→LM type-query ranking and an NB CDS line ranking.

## Result — PDFs

**7/7 PDFs, 1,670 images, 335 pages (47–50 per type), 60.9 MB** in
`data/NB_clock-lines-gal4/`. Every PDF holds all 30 of its top-30 lines
(`lines_with_images=30`, `missing_lines` empty) and no PDF carries the macOS
hidden flag — measured from the delivered files by `214`, because `216` deletes
each type's working images after its PDF is moved. Per type: s-CPDN3c1 230,
s-CPDN3c2 240, s-CPDN3cd1 240, s-CPDN3d1 230, s-CPDN3d2 230, s-CPDN3d3 260,
DN1pE 240 images. Gen1 sheets are ~8 MB each versus ~4.4 MB for the split-GAL4
ones: the 40x Gen1 MIPs are larger than the SS collections' images.

Two pages were opened as images to confirm the lane is the right one: `DN1pE`
page 3 (`R65D05`, whole-brain multichannel + signals MIPs) and `s-CPDN3c1` page 2
(`R42G03`). Both are the FlyLight tab's default fluorescent MIPs, not MCFO
sparse-labeling clones.

## Decisions

- The requested types are stored in their own folder rather than merged into
  `data/NB_clock-lines/`, so the split-GAL4 generation the user is already
  inspecting stays untouched.
- `214` was generalised with `--folder/--top` instead of writing a second
  verifier.
- **Number reassignment.** These three scripts were first written as `211`/`212`
  /`213`; a parallel session in the same worktree had already taken `211`–`213`
  for the ascending-neuron lane (`211_ascending_to_clock_paths.py`,
  `212_ascending_clock_shared.py`, `213_ascending_clock_networks.py`), so they
  became `214_nb_driverline_pdf_verify.py`, `215_nb_gal4_lines_subset.py`,
  `216_nb_gal4_pdfs.py`. The verifier's earlier name was
  `211_nb_splitgal4_pdf_verify.py`.
- The `DN1pE` pilot ran with `--keep-runs` so its images could be inspected
  before committing to all seven types; after the PDF verified (240 images, 30
  lines) its 192 MB working folder was deleted, because `216` reproduces it.

## Caveats

- These `215`/`216` runs used the base anaconda interpreter
  (`/Users/apple/anaconda3/bin/python`, 3.11.5, pandas 1.5.3), not the
  `drocat-4.5.0` env; DROCAT is imported by path through `drocat_backend`, and
  the NB/FlyLight lane needs only `requests` plus the PDF writer. DROCAT was
  `e087fd53` clean.
- `216`'s download lane is DROCAT's `GAL4/LEXA` category (Gen1 collection, VT
  lines via the flimg CDN, then MCFO and RawImages fallbacks), so a line's
  images may come from a different collection than the one NB matched it in.
- The `keep` column in `clock_type_gal4_lines_top30.csv` is blank for editing
  but `216` does not read it yet — it draws every top-30 line.

## Image-kind redo (2026-11-04)

The user rejected the first PDF generation's images and asked for a re-download
so that **every line shows the whole-mount GAL4 projection** — GFP signal against
the nc82 neuropil counterstain (the attached reference pair: signal-only plus
merged).

What was actually in those sheets: DROCAT's `image_types=['mip']` pattern is
`_(mip|signals_mip|multichannel_mip)\.png$`, and the VT/CDN lane does not honour
it — a single call returned, for the same line, `*_multichannel_mip.png`,
`*_signals_mip.png`, `*-CDM_n.png`, `…-JRC2018_…-aligned_stack.png` and
`*_total.jpg`. The R lines happened to resolve to the MIP pair, so they looked
right; the VT lines (about half of every top-30) came through as CDM or
JRC2018-warped stack images, which is the mismatch the user saw.

`216` now reduces each line to one **projection kind tier** before building the
sheet, and records which tier it used in `image_kinds.csv`:

1. `mip` — `*_multichannel_mip.png` / `*_signals_mip.png` (newer scans)
2. `vt_total` — `*_total.jpg` / `*_ch2_total.jpg` (2013-era VT scans; verified to
   be the same GFP + nc82 look, e.g. `VT002670`)
3. `cdm` — `*-CDM_n.png`
4. `aligned` — `*-aligned_stack.png`

A line with none of these is dropped and listed in `pdf_manifest.csv →
dropped_lines`, never silently blank.

Two intermediate generations were superseded and kept out of the main folder,
under the ignored prefix at `data/processed/clock_driver_lines/
nb_gal4_pdfs_superseded_20261104/`: the original mixed-kind set (7 PDFs, 1,670
images) and a strict-MIP-only trial that kept only 17 of 30 `s-CPDN3c1` lines —
that trial is what showed the VT `_total.jpg` files are legitimate, so the tier
ladder replaced the single-pattern filter.

**Verified against the reference.** Page 1 of the rebuilt `DN1pE.pdf` is
`VT002670`'s two tier-2 files side by side — signal-only next to the merged GFP +
nc82 projection — which is the image pair the user attached. The tier ladder
reproduces the requested look for the older VT scans rather than dropping them.

**Orphan race.** `pkill`-ing the parent of a `--workers 1` pass left its
multiprocessing child finishing the queue, so a strict pass and the tier pass
wrote the same working folders and PDFs at once. The result was one 0-image
1-page `s-CPDN3c1.pdf` (accepted as `ok` because only page count was checked)
and two stale strict sheets that the new pass then reported as `cached`. Four
guards came out of it, all in `216`: refuse to start while another `216` is
alive; treat an existing 0-image PDF as absent and rebuild it; reject a freshly
built sheet with no embedded images (`status = empty PDF`) instead of moving it
into place; and merge `pdf_manifest.csv` (and `image_kinds.csv`) by type, because
a pass that rebuilds one type was otherwise truncating the manifest to one row.
Per-line completeness was then checked by counting the top-30 line names in each
PDF's text, not by page count.

**Final generation.** 7/7 PDFs, **1,574 images, 323 pages (44–49 per type),
59.6 MB**, every PDF carrying all 30 of its lines and **no line dropped**: 17–20
lines per type on the `mip` tier and 10–13 on `vt_total` (per type in
`pdf_manifest.csv → image_kinds`). A failed attempt to re-derive the tiers from
the delivered PDFs was removed: Ghostscript `/ebook` re-encodes every cell to
JPEG, so `pdfimages -list` cannot tell a source PNG from a source JPG — the
tally only exists as recorded at build time.

## Next

- The user inspects the seven PDFs and marks `keep`; a kept-lines-only rebuild
  needs a `--use-keep` filter in `216`.
