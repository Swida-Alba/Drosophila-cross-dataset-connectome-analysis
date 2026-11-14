# 234 — clock-bar variant with E→E sensory  (2026-11-09)

**Question.** Show the non-visual sensory share of E→E as its own wedge in the `223` clock-bar figure.

**Method.** 196 adj1 L2 E→E routes split by upstream modality; **central relay types on the sensory→clock paths (`233`) are treated as sensory**. The per-clock (F/M mean) / dataset sensory fraction of E→E multiplies the row's E→E eio and is subtracted from E→E other. Additive variant; the original figure and `14` are untouched.

**Result.** 32 clock rows carry a mean E→E sensory wedge of **3.95%** of EIO; rows still sum to 1. Seven segments: I→E, I→I, E→I, O, E→E visual, E→E sensory, E→E other.

**Outputs.** `tables/19_clock_bars_sensory_rows.csv`; `figures/clock_bars_fm_with_dataset_baseline_sensory.{png,svg}`; `figures/clock_bars_fm_with_dataset_baseline_sensory_raster.svg` (bars as one embedded raster image; spines/ticks/labels/legend stay vector).

**Style.** E→E visual and E→E sensory share the visual colour (`#FDB863`); the visual wedge carries a `///` slash hatch so the two remain distinguishable, sensory is plain, the visual→sensory border is a solid black line, and the plotting area is square (583.4 × 583.4 pt; width widened, height unchanged). The `///` hatch is materialized as explicit clipped `<line>` elements in the SVG, because PowerPoint drops SVG pattern fills on conversion to shapes; the legend's visual swatch keeps its outline.

**Caveats.** Sensory = modality cell_class / sensory superclass (not visual, `232`) **plus the central relay types on sensory→clock paths (`233`)**, per the user's instruction; the fraction is of E→E weight, applied to the row's E→E eio. Summary rows use the volume mean / equal-type fraction.

**Provenance.** DROCAT `f5afdd4e01497fdf37721fd811ede4a8a48c7cf3`, dirty=False; script `analysis/234_clock_bars_sensory_ee.py`.
