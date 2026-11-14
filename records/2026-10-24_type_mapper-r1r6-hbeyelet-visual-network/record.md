# 100 — R1-6/HBeyelet visual lane  (2026-10-24)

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

**Display naming (follow-up, 2026-10-24).** Shared/conserved pages now
label an auto-resolved relay `MCNS(FAFB/BANC alternatives)` (only
differing spellings, `/`-joined; an alias that is itself another node is
not listed). Clock targets, `R1-6`/`HBeyelet`, and BANC's bootstrap groups
(`L1`…`MTe40`, `cM09`) keep their settled label verbatim. Hover lists
`Names by dataset`; node tables gained `label` and `dataset_info`.
Labelled nodes: conserved 10/56, shared 28/97. Topology and counts are
unchanged.

**Label line break (109).** Shared/conserved node labels now put the
`(FAFB/BANC)` alternatives on a second line; `109` rewrote only labels and
preserved ids/positions/layout keys. See
`records/2026-10-24_type_mapper-wrap-parenthetical-node-labels/`.
