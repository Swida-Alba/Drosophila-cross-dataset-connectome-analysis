# 238 — module summary, merged clock nodes  (2026-11-09)

**Result.** 60 edges / 1,488 paths / 26 nodes (from 110 edges / 43 nodes). s-CPDN3* merged except s-CPDN3d1; DN1pB-E merged; APDN3* merged. Saved layout reused; merged nodes at member centroid.

**Provenance.** DROCAT `0c382a09422a134a685be5ba05c3b404e487c8a9`, dirty=False.

**DROCAT-side fix (committed).** The export dash-density bug is fixed at the source in DROCAT `0c382a09` (sanitizeSvgForOffice materializes dashed shafts as width-scaled fill geometry; jsdom regression harness + test added). The merged page was regenerated to embed it; the temporary article-side `__vpDashExportFix` wrap was removed from `238` and the page. The baked 26-position layout is preserved. Verified in-browser: dashed test shaft -> 10 fill polygons, no stroke-dasharray.
