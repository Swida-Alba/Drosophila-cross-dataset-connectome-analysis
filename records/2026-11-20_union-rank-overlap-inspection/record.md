# Union rank-overlap inspection — all threshold-passing edges, no top-N

Run 2026-11-20. DROCAT `8a0a56dc` (heads/v4.5.0), clean — see `provenance.json`.
Script: `analysis/316_union_rank_overlap.py`. Deliverable (inspection draft):
`data/global_module_compartments/figures/union_rank_overlap/` (+
`tables/union_rank_overlap/`).

## Question

The user rejected top-N filtering as a thresholding basis ("include all edges
pass the threshold; a top-N filtering conflicts with the thresholding"), ruling
out the top-k family (315 Family A) and RBO / top-k Jaccard. Plot instead the
rank-aware agreement metrics defined over the **union of all threshold-passing
edges**, with absent edges completed at the bottom, for inspection: Jaccard
(presence), rank_union (Spearman ∪ zero-fill), partial Spearman-footrule
similarity, partial Kendall similarity.

## What was generated

Six figures `fig1_union_{optic,central_brain,VNC,GNG-SEZ,brain_only,intra_clock}`
(PNG + PPT-safe SVG), each 2 rows (t, r) × 4 columns (Jaccard, Spearman-union,
footrule sim, Kendall sim). One long-form table
`01_union_pair_similarity.csv` (234 rows) carrying n_a/n_b/shared_edges/
union_edges plus the four metrics. Subfolder README documents definitions,
grids, caveats and status.

## Method / parameters

Union U = keys_a | keys_b at each threshold; absent weight 0 (bottom completion
is principled: absence is caused by the threshold, so an absent edge is weaker
than every passing edge in that volume). rank_union = Spearman(ua,ub) on U;
footrule_sim = 1 − Σ|rank(ua)−rank(ub)|/(|U|²//2) with average ranks;
kendall_sim = (tau_b+1)/2 on the same completed rankings (partial-ranking
distances, Fagin–Kumar–Sivakumar, bottom location). Coarse inspection grids:
modules/brain t=3,5,10,20,30,50,75,100, r=0.1,1,3,5,10,15,20 %; intra-clock
t=1,3,5,10,20,30,50 (BANC ≥3), r=0,0.1,1,3,5,10 %. Modules/brain from 286/278/292;
intra-clock from 250 extracts. VNC omits FAFB.

## Main readings

- All four metrics are threshold-sensitive (unlike RBO at p=0.9, which is
  head-only and flat).
- footrule/Kendall stay stable at sparse support where correlations collapse:
  intra-clock r=10% FAFB–MCNS rank_union ≈ 0.03 vs footrule ≈ 0.42, Kendall ≈ 0.48.
- They read higher than rank_union when overlap is sparse (tied bottom block
  agrees): optic t=3 FAFB–MCNS Jaccard 0.406, rank_union 0.251, footrule 0.452,
  Kendall 0.592.
- rank_union can be negative (optic FAFB–BANC −0.647, MCNS–BANC −0.660 at t=3):
  zero-filled unilateral mass anti-correlates. The union-Spearman axis adapts to
  show negatives (fixed a first pass that clipped at −0.2).

## Gates

SVG 8 panel groups; PPT-safe SVG; PNGs inspected (intra-clock, optic). DROCAT
clean. Hashes in `run_manifest_316.json`.

## Decisions / status

- Inspection draft only. `figures/rank_correlation/` (315) untouched; its top-k
  family conflicts with the all-passing rule and awaits keep/drop; its ∩-only 
  drops unilateral passing edges. If the union family is adopted it supersedes
  those choices.
- Coarse grid chosen to keep Kendall O(n log n) tractable on ~10^5–10^6-edge
  module unions; not the published dense sweep.

## Next steps

- User inspection: pick the adopted union metric(s) (footrule / Kendall /
  rank_union) and decide the top-k family's fate; then regenerate the adopted
  basis on the dense published grids and archive the superseded draft.