# 239 — materialize exported SVG dashes  (2026-11-09)

**Problem.** vispath's SVG export bakes `stroke-dasharray = 3w,2w` (width-scaled), which reads sparse on thick edges, and PowerPoint/Illustrator 'convert to editable object' re-maps stroke-dasharray to a preset dash style, changing line density.

**Fix.** `239` replaces each dashed stroke path with explicit gap-separated line segments (real geometry, no stroke-dasharray), reproducing vispath's width-scaled edgeDashPattern: dash=max(1.5,3*w), gap=max(1.2,2*w) so thicker edges get longer dashes AND gaps exactly as the HTML; dotted becomes round-cap dots. C/Q curves flattened first. Being geometry, the density survives editable conversion. Applied to Downloads exports (49)-(52) -> `*_ppt.svg`; verified by headless render (width-scaled dashes).

**Root cause (upstream).** The width-scaled dash pattern lives in DROCAT vispath (`edgeDashPattern` / export). Not edited here (article session); file a DROCAT issue if the exporter itself should emit dense/materialized dashes.

**Provenance.** DROCAT `f5afdd4e01497fdf37721fd811ede4a8a48c7cf3`, dirty=False.

**Superseded at source.** DROCAT `0c382a09` now materializes dashed shafts in sanitizeSvgForOffice itself, so new exports are conversion-safe without this post-process. `239` remains useful for already-exported SVG files produced before that commit.
