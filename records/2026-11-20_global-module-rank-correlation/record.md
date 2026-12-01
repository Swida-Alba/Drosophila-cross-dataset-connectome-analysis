# Global-module comparators — a rank-correlation thresholding basis

Run 2026-11-20. DROCAT `8a0a56dc` (heads/v4.5.0), clean — see `provenance.json`.
Script: `analysis/315_rank_correlation_basis.py`. Deliverable:
`data/global_module_compartments/figures/rank_correlation/` (+
`tables/rank_correlation/`). This extends the 2026-11-16 global-module lane
(`records/2026-11-16_global-module-compartments/`); it does not modify any
published figure.

## Question

The lane's six sweep comparators (optic, central_brain, VNC, GNG/SEZ, brain-only
pan, enriched intra-clock) threshold inter-type edges on two bases: t (synapse
count) and r (share of the target type's total ≥3 input). Add (1) a third
thresholding basis — a top-k incoming rank cut — and (2) a Spearman
rank-correlation view of cross-volume agreement on the existing t/r sweeps, as
new figures in a subfolder. The user chose both constructions and all six
comparators.

## What was generated

Two families × six comparators = 12 figures (PNG + PPT-safe SVG), 24 files:

- **`fig1_topprop_*`** — third basis, **global top-proportion** (revised twice
  same day: absolute top-k → per-target 1%-step proportion → global geometric).
  Keep the top p% of ALL the comparator's inter-type connections (global rank
  within the module/brain/clock ≥3 base; weight desc, ties source then target
  key asc; keep ceil(p%·n_total), ≥1). Sweep p = 100%·0.95ⁿ down to **0.1%** on a
  **log, reversed axis** (keep-all left → whole-dataset head right). Panels:
  edges/type E(p)/n (log y), Jaccard of edges(p), symmetry score(p). Global (not
  per-target) because a per-target proportion saturates at ~1 input/target below
  ~1% and cannot probe a 0.1% head; log resolves 100→0.1. Superseded generations
  archived: per-target manifest at
  `archive/2026-11-20_topprop-pertarget-superseded-by-global-geometric/`, absolute
  top-k (figures+tables+manifest) at
  `archive/2026-11-20_topk-absolute-superseded-by-topprop/`; nothing deleted.
- **`fig1_rankcorr_*`** — the existing t/r sweeps with the third column swapped
  symmetry → Spearman ρ (`comparison.threshold_alignment.rank_similarity` of
  shared inter-type edge weights), so ρ sits beside Jaccard. Panels
  [E/n, Jaccard, ρ] × [t, r]. ρ undefined (gap) below 3 shared edges.

Tables `01_topprop_sweep`, `02_topprop_pair_similarity`, `03_rankcorr_sweep`,
`04_rankcorr_pair_similarity` (long form, `comparator` column; `shared_edges`
carries ρ's support). Subfolder README documents definitions, grids, gates and
caveats.

## Data / parameters

Datasets `flywire_FAFB_v783`, `male-cns_v1_0`, `banc_v888`. Modules reuse
286/278 (289's pipeline: t re-prunes bodyId edges; r and k use the ≥3 type-edge
base; canonical keys = strict mapper + clock-32). Brain-only reuses 292's loader
(VNC bodyIds removed). Intra-clock Family B reads 250's published tables 01/03/
04/06; Family A ranks the 250 extracts (FAFB/MCNS floor-1, BANC ≥3) with side
presence from `15_bodyid_pair_edges` (296). Grids: t 3…100 / r 0.1…20 %
(modules/brain), t 1…50 / r 0…10 % (clock); k as above. VNC omits FAFB.

## Main results (FAFB–MCNS)

- Global geometric sweep (136 points, 100·0.95ⁿ → 0.1%, log reversed axis):
  Jaccard rises as p tightens (optic F–M 0.406 @100% → 0.682 @≈3% → 0.641 @0.1%);
  ρ peaks mid-head then falls at the extreme head (optic 0.840 → 0.889 → 0.698).
  Intra-clock @0.1% keeps 1 edge → Jaccard 1.0, ρ undefined (gap).
- E/n linear in p on log-log (global proportion): optic FAFB 86.95 @100%
  (51,998 edges) → 0.087 @0.1% (52 edges). @100% Jaccard/ρ = the t=3 values.
- Synapse basis t=3: ρ 0.840 optic / 0.738 central / 0.805 GNG/SEZ / 0.756
  brain-only / 0.794 intra-clock, each above its Jaccard (0.406 / 0.257 / 0.283
  / 0.278 / 0.722): shared edges also rank their weights similarly.
- ρ(t) becomes noisy/gapped at high t as shared edges collapse (optic 30,191 at
  t=3 → 266 at t=100); `shared_edges` is the support to read beside ρ.

## Gates (all green)

top-proportion edge counts monotone in p; p=100 keeps exactly the base set (≥3
intra-module type edges for modules/brain, full extract for intra-clock);
intra-clock Family B E(t) equals 250's survival table; SVG panel groups 3
(topprop) / 6 (rankcorr); PPT-safe SVG (real Arial text; no raster/pattern/mask/
filter or paint-server url(#) fills). Rendered PNGs inspected for all six
comparators (VNC two-volume, intra-clock BANC-from-3 confirmed).

**Gate correction (revision):** an initial "p=1 edges ≤ n_types" gate was wrong —
at p=1 a target with >100 inputs keeps ceil(1%·n_in) ≥ 2 edges, so p=1 is not
one-per-target (optic FAFB E/n at p=1 = 1.37). Replaced with the p=100-equals-base
gate above; the first proportion run aborted on the bad gate before drawing, so
no partial figures were left behind.

## Decisions

- **Global** top-proportion (not per-target, not absolute top-k), geometric
  100·0.95ⁿ → 0.1% on a log reversed axis (user revisions: "change the top-k by
  proportion … top-100% -> top-1%, 1% step", then "use a log x axis … 5% less of
  the last … finally reach a 0.1% of the whole dataset top connections"). Global
  because a per-target proportion saturates at ~1 input/target below ~1% and
  cannot probe a 0.1% head; log resolves the three orders of magnitude; reversed
  so tightening reads left-to-right like t/r.
- Family B keeps the 2×3 grammar and E/n + Jaccard columns, swapping only the
  third column to ρ, so it is a panel-by-panel companion to the published
  comparators with ρ beside Jaccard.
- New figures live in `figures/rank_correlation/` with tables in
  `tables/rank_correlation/`; no published figure or table was touched.

## Next steps

- If the article cites a rank basis, quote ρ with its `shared_edges` support and
  the BANC coverage caveat (lane table 10).
- An outgoing top-k variant or a ρ-cutoff-on-per-type-profiles basis can be added
  later if wanted; neither is in this run.