# 250 — intra-clock threshold sweep (synapse 1–50)

**Date.** 2026-11-12  **Stamp.** v1

**Question.** How do FAFB / male-CNS / BANC intra-clock networks align as the synapse-count threshold rises 1→50 — edge survival, conservation census, pairwise similarity?

**Script.** `analysis/250_intra_clock_threshold_sweep.py`.

**Datasets.** flywire_FAFB_v783 (242), male-cns:v1.0 (245), banc_v888 (197); canonical 32-type LabelMapper.

**Method.** The Cross-dataset > Paths threshold-alignment backend (`comparison.threshold_alignment`) on each volume's lowest-floor type-edge extract — FAFB/MCNS the `161` floor-1 tables (729/679 pairs), BANC its native ≥3 (225). Frozen-cone `weight >= t` filter for t=1..50; no per-threshold backend re-run. A second group applies the same filter to `connection_ratio_adj` (pair synapses / post-type incoming mass at ≥ the volume floor) for r=0..10 % in 0.1 % steps. BANC's synapse curve is drawn from t=3; on the synapse axis every BANC-involving quantity (union, census classes, BANC shared sets and pair similarities) is blank at t=1–2 — only FAFB–MCNS shared is defined there. On the adj axis BANC starts at 0. The shared-edge census figures carry the three pairwise sets only (no conserved series). Metrics: E(t), E(t)/N, unique/shared-2/conserved-3 census, Jaccard, Spearman rank, edge-count distance (tolerance 0.10).

**Key results.** FAFB/MCNS concordant (Jaccard 0.64–0.79, Spearman 0.73–0.84, count distance ≤0.21, within tolerance at 29/50 thresholds, leaving tolerance again from t=33); BANC divergent (Jaccard 0.16–0.36, count distance 0.56–0.84), cliff at t=4. Conserved-3 core 191 (t=3) → 19 (t=50); unique share 26% → 35%. From t=25 every surviving BANC edge is conserved in all three volumes. Adj-ratio axis: FAFB/MCNS Jaccard 0.48–0.86, Spearman 0.24–0.87, within tolerance at 23/101 thresholds, leaving tolerance again from r=5.1 %; conserved-3 core 211 (r=0) → 5 (r=10 %); unique share 20% → 45%.

**Caveat.** Frozen-cone t=3 (FM-shared 460 / conserved 191) is NOT the published ≥3 lane (264 / 155), which re-prunes bodyId edges. This is the alignment backend's threshold semantics.

**Outputs.** `data/clock-network-32types/threshold_sweep_1_50/` (6 tables, 8 PPT-safe figures PNG+SVG, 16-panel gridless Plotly dashboard, README, manifest).

**History.** First generation swept t=1–20 (commit `18fbd20`); extended to 1–50 the same day on the user's request — the folder was renamed `threshold_sweep_1_20` → `threshold_sweep_1_50` and the prior run manifest preserved as a sidecar. The t≤20 rows are unchanged (same frozen extracts, deterministic filter). Third pass (same day, user request): BANC's synapse curve starts at t=3; added the adj-ratio sweep group (0–10 %, 0.1 % steps); dashboard grids removed so the interactive line plots match the gridless SVG style. Fourth pass (same day, user request): data lines drawn at 0.6 alpha in the figures and the dashboard so overlapping curves blend darker. Fifth pass (same day, user request): the shared-edge census drops the conserved-3 series (pairwise sets only), and every BANC-involving synapse-axis quantity is blank at t=1–2. Sixth pass (same day, user request): per-dataset marker shapes (FAFB circle, MCNS square, BANC triangle) in the figures and the dashboard. Seventh pass (same day, user request): the versus-pair lines carry the same shape scheme (FAFB–MCNS circle, FAFB–BANC square, MCNS–BANC triangle).

**Decisions.** Reuse the backend prober/metrics (no reimplementation); import all colours (66 themes/mixer, Plotly class ramps); keep autapses as in the baseline extracts; white-background PPT-safe SVG with grouped objects per the lab spec.

**Next.** Optional: a bodyId-floor re-run sweep to contrast the frozen-cone curves with the re-pruned lane; per-type conservation heatmaps at selected thresholds.
