# 100 — R1-6/HBeyelet visual lane  (2026-11-14)

**Question.** Which clock types do R1-6 and HBeyelet reach,
and what is the five-page visual set when BANC lacks both?

**Rule.** Handle R1-6 and HBeyelet independently. FAFB/MCNS
use the native first layer; BANC uses the native downstream
layer-2 sources. Top-3 pages are top-3 per (source group,
target) pair only. The conserved page uses all accepted
top-1000 paths and is downstream-conserved: the suffix from
the layer-2 node is exact in all three volumes; the first
layer is optional and never BANC-supported. The shared page
uses path-level BANC support, downstream-only.

**Result.** FAFB 5,943 / MCNS 4,378 / BANC downstream 5,475; shared 1,535; **conserved 117**; missing conserved targets ['DN1a']. Five pages: FAFB top-3, MCNS top-3, BANC native downstream top-3, shared top-3 with path-level BANC support,
conserved (all top-1000).

**Shared support.** 117/1,535 shared paths have a complete BANC downstream suffix; first-layer
edges are not BANC-supported. The selected shared top-3 page
marks an edge solid only if at least one selected supported
path uses it.

**Caveats.** T1 has no accepted BANC path at the 5-hop cap;
Lai/aMe6b/aMe6c/aMe_unclear/optic/optic_lobes are excluded;
BANC sources are type-level enrollments; canonical L1/L2/L3
collapse to L5. DN1a has no conserved path.

## Correction (2026-11-14) — BANC per-volume off-by-one

**Bug.** In `analysis/100_visual_combined_network.py` `build_edges`,
the shared/conserved BANC lookup read `Bc.weights[i-1]` for combined
edge `i`. But `combine_banc` prepends the borrowed F/M first hop to
both the path and the weights of the bootstrapped BANC frame `Bc`,
so every BANC `weight/ratio/adj/NT` was shifted one hop toward the
source: the first downstream edge after the layer-2 node carried the
borrowed F/M first-hop value instead of its own BANC edge.

**Signature.** Both `aMe6a→APDN3b` and `aMe6a→aMe1` in the 32-type
conserved/shared edge tables showed `weight_BANC=495, histamine` —
exactly the borrowed MCNS `HBeyelet→aMe6a` hop — while the BANC
production (`route_connection_type.csv`) gives 77/ACh and 46/ACh.

**Fix.** Read `Bc.weights[i]` (skip `i==0`, the borrowed hop), which
is native hop `i-1`. Native views were already correct (aligned
indices); the photo lane (`99_relay_network_families.py`, used by
101/110/113/115/198) uses `weights[i]` and was verified unaffected.

**Re-emitted.** Both HBeyelet lanes rebuilt from saved productions:
32-type via `analysis/155_clock_paths_32types_r1r6.py` (conserved
165/119/60) and 21-type via `analysis/100_visual_combined_network.py`
(conserved 117/112/56). Verified: 32-type conserved `aMe6a→APDN3b`
now 77/ACh, `aMe6a→aMe1` 46/ACh; 21-type `aMe6a→APDN3` 84/ACh.
`*_paths.csv` and `*_nodes.csv` are byte-identical (selection
unchanged); native edge tables differ only in float last-digit
serialization. Figure layouts re-randomized (no baked layouts in
these lanes). DROCAT clean at `ba000de7` (v4.5.0).

**Article impact.** None. No `article-level/figure_index.md` panel
quotes either HBeyelet lane; Figure S8 (photo lane, 198) and Figure 6E
(235) use other, unaffected pipelines.
