# 320 — Figure 4B and Figure S6A pages with the connectivity violin (native shapes)

- Date: 2026-11-22
- Script: `analysis/320_fig4_panelb_connectivity.py` (single pass, all gates green)
- Source deck: `article-level/KRL-clock-connectome-A4-20261119.pptx`
  (sha256 `8c5c2f22…`, unchanged by the run)
- Source figure: `data/profiling_and_comparison/figures/floor_scatter/floor_scatter_group_violin_hierarchical_seaborn_combined_morph_connectivity.svg`
  (sha256 `812a4a6a…`), rows `group_tests_hierarchical_combined_morph.csv`
- Output: `article-level/KRL-clock-connectome-A4-20261119_fig4-panelB-connectivity.pptx`
  (two pages, 3,104,948 B, sha256 `f774ce99…`)
- Interpreter: `~/anaconda3/envs/drocat-4.5.0/bin/python`
- DROCAT: `8a0a56dc` (clean)

## Task

Copy deck page 6 (Figure 4) and page 17 (Figure S6) into a new PPTX and
replace their composite violin panels with the connectivity SVG, converted to
editable PowerPoint shapes, at the existing panels' plot size, line weight and
label positions. The source deck is left untouched.

- Page 6, panel B — s-CPDN3A-E, k≤30, the SVG's bottom row (axes_4–6).
- Page 17, panel A — APDN3, k≤6, the SVG's top row (axes_1–3).

## Method

Each panel is a native-shape group (page 6: `Group 6195`; page 17:
`Group 892`) with three axes sub-groups (MCNS/FAFB/BANC), a theme-tinted
non-DN3 band, a dashed A-E baseline, axis titles, a method legend and — on
page 6 only — two red window boxes. The script keeps all of those and swaps
only the data marks:

- Removed every gold/purple/teal data shape from the sub-groups — the old
  jaccard / rank_union / vector_v2 partitions: **1,044** shapes on page 6
  (348 per volume) and **180** on page 17 (60 per volume).
- Read the gold marks from the SVG: page 6's 116 per volume (29 violins,
  29 Q1–Q3 bars, 29 median ticks, 29 means); page 17's 20 per volume (5 of
  each, k=2..6).
- Mapped each SVG axes rectangle onto the existing article axes rectangle
  (page 6: 1.539/3.413/5.287 in lefts, 1.684×0.921 in; page 17:
  1.499/3.460/5.311 in, 1.423×0.779 in); same x range, and the SVG's
  row-level y range onto the page's identical range: bottom row −0.05…0.85,
  top row −0.05…0.95. The row limit is one value across all three volumes
  (319 computes it from the row's maximum, FAFB-driven in both rows), not a
  per-volume limit.
- Re-emitted the marks as DrawingML `custGeom` freeforms with the panels'
  **0.185 pt** outline weight; violin fill alpha 0.35, mean marker alpha 0.6.
- Legends: each gold swatch stays; its label "Jaccard" becomes "Connectivity"
  (text boxes widened to 0.65 in so the word stays one line); the obsolete
  "Rank correlation" and "Morphology similarity" entries were deleted;
  "non-DN3 mean" and "A-E baseline" remain.
- PowerPoint renders new custGeom children of a group at the group's child
  origin rather than its frame origin (LibreOffice applies the documented
  chOff translation). Page 17's panel group carried a 0.2844 in child-space
  offset, so the first build showed the violins ~0.28 in too low in
  PowerPoint. The build now normalizes every panel group's child space to
  its frame (chOff=off, chExt=ext) and shifts the existing children by the
  same offset, so their absolute positions are unchanged and every child
  coordinate is absolute in both renderers.
- The notes panes were updated in the new deck: the replaced panel's source
  line ("B:" on page 6, "A:" on page 17) now cites
  `floor_scatter_group_violin_hierarchical_seaborn_combined_morph_connectivity.svg`
  (bottom row / top row). Every other note line is unchanged.
- The new deck contains only the two replaced pages; the slide-number fields
  are frozen to the literal original page numbers (6 and 17).

## Results

- Page 6: 348 new freeforms (29 violins + 29 quartiles + 29 medians + 29
  means per volume); 512 `custGeom` shapes on the page in total.
- Page 17: 60 new freeforms (5 of each kind per volume).
- The 22 + 3 pictures, the axes, bands, baselines, red window boxes and every
  label remain; no picture was added.
- The source deck's sha256 is unchanged; the output is a 3,104,948-byte,
  two-page deck.

## Verification

- Gates: source deck unchanged; two slides; 1,044 + 180 method shapes removed
  and 348 + 60 connectivity freeforms inserted, with the stated per-volume
  counts; both panels keep their three axes sub-groups; both legends say
  "Connectivity"; both notes panes cite the new SVG and no longer the old
  file; 22 / 3 pictures preserved; no picture holds the violin.
- Value verification (reproducible): `panel_value_verification.csv` reads
  every group's placed min, max, Q1, Q3, median and mean back from the
  emitted freeforms and compares them with the table. All **102 groups**
  (87 on page 6, 15 on page 17) match; max |deviation| 1.07e-6 (page 6) and
  1.33e-6 (page 17), i.e. EMU rounding. Examples: page 17 MCNS k=2 placed
  0.447–0.726, k=6 0.167–0.816; page 6 MCNS k=2 0.159–0.214.
- Independent pixel check on the LibreOffice render (300 dpi): page 17 MCNS
  k=2 gold pixels span 0.445–0.723 and k=6 0.167–0.813, matching the table.
- The only x difference from the old page is the removed dodge: the old
  three-series violin put the gold body at x_rel 0.0946 of the axes (the
  left of three dodged bodies), while the new single series sits at the
  k centre 0.1154 — exactly where the old middle (rank_union) body was.
  That is a ~0.03 in (0.75 mm) rightward shift by design, not a conversion
  displacement; both panels' k centres match the host tick grid and the
  standalone SVG.
- Rendered through PowerPoint itself (AppleScript PDF export → 150 dpi):
  after the child-space normalization page 17's violins sit at the table
  values in PowerPoint too (MCNS k=2 0.447–0.726, k=6 0.167–0.816), matching
  the LibreOffice render; page 6 was already correct in PowerPoint (its
  group has no child offset).
- Rendered through LibreOffice (PDF → 150 dpi PNG) and inspected: page 1
  shows the Figure 4 page with the gold s-CPDN3A-E violins; page 2 the S6
  page with the gold APDN3 violins, its band, baseline and `Connectivity`
  legend, panels B–D untouched, page number 17.
- The pre-existing label wrapping/overlap on page 6 is unchanged (y tick
  labels wrap, "Group number" titles overlap); S6's labels were already
  clean. Both were kept as they are.

## Decisions

- Shape replacement rather than a new plot: the panels' axes, bands,
  baselines, red boxes and titles are article annotations that must survive;
  only the data marks come from the new SVG.
- One review deck for both pages, each with its original page number frozen;
  the source deck is never written.
- The new marks use the existing panels' 0.185 pt stroke weight, not the
  SVG's 0.5/0.55 pt, so the line weight matches the surrounding pages.
- The row-level y limit is shared across volumes (the SVG's own rule); an
  earlier draft used per-volume limits and was corrected by measuring the
  emitted shapes against the table.
- The notes keep their panel-by-panel format; only the replaced panel's
  source file is re-pointed, so the other panels' provenance is untouched.
- The new single-series violins are centred on the k positions (not at the
  old gold series' left-dodge offset); the host ticks and the standalone
  figure use the same centres.
- The panels' child coordinate spaces are normalized to identity, so the
  PowerPoint/LibreOffice difference in group-offset handling cannot move
  the new marks; the existing shapes stay at their absolute positions.

## Next steps

- None required.