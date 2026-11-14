# 196 — upstream-gate thresholds  (2026-11-04)

**Question.** How much do the layer-1 sign composition and the
layer-2 motif distribution depend on the type-edge adjusted-ratio
gate used in `187`?

**Method.** The `183`/`187` L1/L2 construction rebuilt at three
gates: ≥3 synapses with no ratio gate (`syn3`), >1 % adjusted ratio
(`adj1`, the published version) and >5 % (`adj5`). NT majority is
counted over the participating neurons per edge; shares are
synapse-weighted, on the all-L2 and E/I denominators.

**Counting basis.** Type-edge weight = Σ ≥3-synapse bodyId-pair
weights. Motif share = Σ weight of its L2 rows / denominator. L2
weight is the full type-edge weight, repeated across clock types
sharing the via type, as in `187`. Route/neuron counts are
reported but not the denominator.

**Headline (FAFB+MCNS mean, all L2 weight).** Direct shell **32.8 / 34.3 / 30.6 %** and all-three shell **57.6 / 59.8 / 53.9 %** at syn3 / adj1 / adj5. L1 ACh share **45.5 / 44.8 / 40.0 %**.

**What changes.** The aggregate stays in the same regime: the mean
direct shell spans 30.6–34.3% and the all-three shell 53.9–59.8%. The 1%→5% move is the largest: direct -3.6 pp, all-three -6.0 pp; E→E visual +9.1 pp, E→E other -7.7 pp.

**Weight concentration.** At 1% only 29.0 / 21.8 / 35.8% of L1
edges and 8.3 / 4.7 / 12.6% of L2 routes survive, while 81.2 /
79.0 / 80.9% of L1 weight and 18.4 / 15.6 / 40.6% of L2 weight
remain; the dropped edges are spread across motifs. At 5% the
L2 weight mass is 2.6 / 1.9 / 3.6% of 3-syn.

**Retention (FAFB / MCNS / BANC).** L1 edges retained at 1 % vs
3-syn: 29.0% / 21.8% / 35.8%; at 5 %: 6.9% / 4.7% / 8.2%. L2 routes retained at 1 %: 8.3% / 4.7% / 12.6%; at 5 %: 0.5% / 0.2% / 0.7%.

**Rank stability.** Spearman ρ across the 32 clock types (all-three
+ modulatory, FAFB+MCNS mean): syn3–adj1 0.691; adj1–adj5 0.510; syn3–adj5 0.123. Top-10 overlap: syn3–adj1 7/10; adj1–adj5 7/10; syn3–adj5 4/10.

**Validation.** The 1 % rebuild reproduces `183`'s L1 and L2 tables
cell for cell and `187`'s motif-matrix weights; `09` records the
checks. The aggregate is rebuilt and compared with the ignored
parquet cache before use.

**Visualizations.** The main figure set is rendered at the **1 %**
gate (`figures/`): L2 motif distribution, L1 composition,
per-clock stacked composition and per-clock all-three + modulatory
heatmap. Rows and ranks are sorted by **all-three + modulatory**
(I→E + I→I + E→I + Other = 1 − E→E). All figures show the
**FAFB+MCNS mean only**; per-volume values remain in the tables.
The three-gate comparisons are in `figures/comparison/`. Every
figure is written as PNG **and** SVG (PPT-safe text, white
background, no top or right spine, thin edge line per stacked
row), and the per-clock composition bars fill the axis with no
inter-row gap.

**Caveats.** Anatomy, not physiology; synapse weight ≠ functional
strength; the 5 % gate is a dominance filter, not absence of weaker
routes; BANC predicted NT is excluded from the verdict.

**Provenance.** DROCAT `4be59fc52e213e0ee053bffda71b791ee56b67ea`, dirty=False; script
`analysis/196_clock_upstream_thresholds.py`.
