# 100 — R1-6/HBeyelet visual lane  (2026-11-07)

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

**Result.** FAFB 10,536 / MCNS 7,845 / BANC downstream 8,234; shared 2,836; **conserved 165**; missing conserved targets ['DN1a']. Five pages: FAFB top-3, MCNS top-3, BANC native downstream top-3, shared top-3 with path-level BANC support,
conserved (all top-1000).

**Shared support.** 165/2,836 shared paths have a complete BANC downstream suffix; first-layer
edges are not BANC-supported. The selected shared top-3 page
marks an edge solid only if at least one selected supported
path uses it.

**Caveats.** T1 has no accepted BANC path at the 5-hop cap;
Lai/aMe6b/aMe6c/aMe_unclear/optic/optic_lobes are excluded;
BANC sources are type-level enrollments; canonical L1/L2/L3
collapse to L5. DN1a has no conserved path.
