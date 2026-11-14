# 223 — clock-style view and clock-vs-baseline comparison  (2026-11-04)

**Question.** If the non-clock types of `222` are put into the clock plates' per-row composition grammar, what does the baseline look like, and where do the 32 clock types actually sit in it?

**Method.** The `222` >=5-neuron non-clock types are sorted by all3+mod and split into 32 equal-count bins; each bin's composition is the equal-type mean of its members. The clock rows are the realised `183` construction at His=I; each clock type's percentile is its mean rank in the all-type and central-only non-clock distributions. The 36-row clock bars (32 F/M clock rows, the FAFB/MCNS clock-type means and the FAFB/MCNS dataset rows) split E→E into visual/other: the clock split is the existing `196` per-clock mean; the dataset split is `224`/`15`. Outputs: `CLOCK_COMPARISON.md`, tables `11`-`14`, figures `type_composition_ranked_<ds>`, `clock_vs_baseline_composition`, `clock_percentile_rank`, `clock_bars_fm_with_dataset_baseline`.

**Result.** The clock is upper-middle, not the top of the non-clock distribution: all3+mod mean at the FAFB/MCNS/BANC all-type percentiles 59.6 / 66.2 / 57.5; the central-only percentiles are in `12`. BANC's low direct percentile is predicted-NT-driven and stays outside a FAFB+MCNS verdict.

**Caveats.** Bins are a display device, not cell classes; the clock panel is the realised `183` construction while the bins are the type-level non-clock graph (same-graph type-level values are in `11`/`12`); BANC predicted NT; anatomy, not physiology.

**Provenance.** DROCAT `4be59fc52e213e0ee053bffda71b791ee56b67ea`, dirty=False; script `analysis/223_dataset_baseline_clock_compare.py`; inputs `data/clock-upstream-2hop/dataset_baseline/tables/02_*`, `07`, `15`, and the `196` per-clock mean `07`.

**2026-11-05 figure tweak.** `clock_bars_fm_with_dataset_baseline` was re-rendered from table `14` with the 36-row plotting area at 3/4 of its 2026-11-04 height: axes **583.40 → 437.03 pt**, `figsize` height **9.4 → 7.26 in**, width unchanged at 9.6 in. No table or other figure changed; the two figure hashes in `manifest.json` and `run_manifest.json` were refreshed.

**2026-11-05 follow-up.** Axis height reverted to the 9.4 in layout (**583.40 pt**). The single slash-separated y-axis label was replaced by three in-plot group headers: **32 clock types (F/M mean)**, **clock-type means (per volume)** and **all-type dataset rows**. Figure width stays 9.6 in; removing the y-axis label widened the axes slightly (512.67 → 523.15 pt). Hashes refreshed.

**2026-11-05 SVG object groups.** The y-axis label and original 9.4 in layout are restored (the temporary block headers were removed). The SVG is post-processed into four PowerPoint-selectable groups: `y-labels` (36 tick labels + y-axis label), `x-labels` (6 tick labels + x-axis label), `on-bar-values` (178 numeric labels) and `other-objects` (title, legend, bars, axes). The PNG is byte-identical to the 2026-11-04 original (`8df8d648…`); hashes refreshed.

**2026-11-05 x-axis percent.** The x tick labels of `clock_bars_fm_with_dataset_baseline` now read 0 %–100 %, matching the on-bar values; the axis label is unchanged. The `x-labels` SVG group holds the six percent labels plus the axis label. Hashes refreshed.

**2026-11-05 merged bars.** The 216 bar segments of `clock_bars_fm_with_dataset_baseline` are wrapped in place into one `bars` group inside `other-objects`, so the whole bar stack is a single object in PowerPoint while the row edges and axes background keep drawing above it. The PNG is unchanged (`357de9021a60`); the SVG hash was refreshed in both manifests.
