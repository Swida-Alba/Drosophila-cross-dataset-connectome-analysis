# Global dataset comparison — whole-volume ≥3 type graphs and two sweeps

**Date.** 2026-11-16  **Stamp.** v1

**Question.** Across the complete FAFB, male-CNS and BANC releases — no region
filter — what is each volume's directed type graph at ≥3 synapses, which type
nodes and type edges are unique / shared by two / conserved in all three after
strict type-name mapping, and how do those results move across the requested
synapse and connection-ratio sweeps?

**Scripts.** `analysis/261_complete_mcns_connections.py`,
`analysis/262_global_dataset_type_graph.py`,
`analysis/263_global_dataset_alignment.py`, and
`analysis/264_global_dataset_user_selection_figure.py` (figure only), and
`analysis/265_fafb_mcns_brain_only.py` (brain-only FAFB–MCNS pair),
`analysis/267_proportion_figure.py` (proportion figure),
`analysis/268_fafb_banc_brain_only.py` (brain-only FAFB–BANC pair).

**Datasets.** `flywire_FAFB_v783` (139,255 neurons, brain), `male-cns:v1.0`
(176,422; brain + VNC), `banc_v888` (188,508; brain + VNC). DROCAT
`ba000de7`, clean.

## Method

- **MCNS completion (261).** The pair cache is pair-complete but weight-inflated:
  83,835 pairs carry a blank-ROI fetch row plus the ROI row and were summed
  twice (verified against NeuPrint: `31799->12538` is 59, not 118). The
  DROCAT backend's ROI-aware incoming lane (`FindNeuronConnection` with
  `simple_fetch=False`, `_fetch_incoming_connections_online` /
  `_save_incoming_cache`) completed the 14,307 missing posts, then all 176,422.
  Completed table: 25,862,574 pairs / **125,024,863** synapses / 29,746,299 ROI
  rows, zero duplicates, zero mismatch against the corrected pair table. The
  main cache's 126,320,080 is kept only as a diagnostic.
- **Base graph (262).** BodyId pairs at ≥3, index-internal. BodyId autapses are
  excluded (the DROCAT network default that makes 63 reproducible); autapses
  are censused separately. Unknown endpoints (`""`, `Unknown`, `None`, `nan`,
  `untyped`) are dropped and censused. Type weights are sums of re-pruned
  bodyId pairs.
- **Orphans.** `in0 & out0` on the non-self graph: no presynaptic and no
  postsynaptic partner other than itself. `self_loop_only` neurons are counted
  as partner-less; `orphan_no_edges` is the stricter zero-edge count.
- **Strict mapper (263).** `comparison.type_resolver.canonical_merge_key` to
  `male-cns:v1.0`. Only `mapped`/`native` merge; `conflict`, `unmapped`,
  `evidence_only`, splits and claims stay `<dataset>::<type>`.
- **Sweeps.** Synapse `t = 3…100` step 1 (98 points), re-pruned at every `t`.
  Ratio `r = 0.1…20.0 %` step 0.1 % (200 points), filtering the fixed ≥3
  canonical graph by `connection_ratio_adj` (canonical typed post-type
  incoming denominator at ≥3). `r = 0` is not in the grid.

## Key results

### Volume scope (base ≥3)

| volume | typed / total | unknown | autapse edges | graph pairs | graph synapses | type edges | type-edge synapses | orphans (no partner) | typed orphans |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| FAFB | 139,255 / 139,255 | 0 | 0 | 19,773,733 | 76,944,499 | 860,735 | 60,318,795 | 463 | 463 |
| MCNS | 164,506 / 176,422 | 11,916 | 122 | 25,862,452 | 125,024,322 | 1,500,086 | 102,854,262 | 2,569 | 239 |
| BANC | 118,748 / 188,508 | 69,760 | 110,133 | 3,528,783 | 27,963,405 | 815,956 | 23,622,806 | 29,169 | 2,635 |

BANC's typed→typed graph is 23,622,806 / 47,514,903 = **49.7%** of release
synapses. 5,052,393 edges / 18,316,183 synapses (58.9% / 39.6% of the
index-plus-outside graph) touch an endpoint outside the 188,508-neuron index.
BANC has 5,448 self-loop-only neurons (23,721 zero-edge); the partner-less count
is 29,169. Unknown edges are 2.50% / 2.00% (edges/synapses) in MCNS and
21.14% / 15.52% of the index graph in BANC.

### Base conservation and similarity

| mode | union | unique | shared-2 | conserved-3 |
|---|---:|---:|---:|---:|
| mapped | 2,434,324 | 1,845,866 | 515,575 | 72,883 |
| native exact-name | 2,503,119 | 1,934,135 | 464,310 | 104,674 |

Mapped pairwise base: FAFB–MCNS shared 413,020, Jaccard 0.2164, rank 0.7552,
count distance 0.4526; FAFB–BANC 81,562 / 0.0539 / 0.6067 / 0.0570 (within
0.10); MCNS–BANC 239,642 / 0.1178 / 0.6171 / 0.4838. Strict mapped coverage:
FAFB 71.6% of edges / 81.1% of synapses; BANC 48.3% / 49.9%; MCNS native 100%.
The triple canonical vocabulary is 3,486 labels; there are 1,044 collision keys
(2,650 member rows) and 1,464 BANC conflict types.

### Sweep endpoints

| axis | point | union | unique | shared-2 | conserved-3 |
|---|---:|---:|---:|---:|---:|
| synapse | t=3 | 2,434,324 | 1,845,866 | 515,575 | 72,883 |
| synapse | t=100 | 25,396 | 17,553 | 7,200 | 643 |
| ratio | 0.1% | 1,793,367 | 1,367,478 | 369,224 | 56,665 |
| ratio | 20.0% | 8,020 | 6,656 | 1,112 | 252 |

Type edges at t=100: FAFB 9,565 / MCNS 20,388 / BANC 4,256. At r=20%:
2,849 / 2,942 / 3,845. Both union curves are monotone non-increasing; classes
partition the union at every point.

## FAFB–MCNS brain-only pair

Because FAFB has no VNC, `265` drops MCNS ROI slices outside the brain (VNC
neuromeres, leg/thoracic neuropils and nerves, cervical connective, ovary,
`NotPrimary`): 23,939,311 / 29,746,299 ROI rows and 98,289,113 / 125,024,863
synapses (78.6%) remain. The pair has 411,683 shared canonical edges, Jaccard
0.2831, rank 0.7561 and count distance 0.2139 (full-MCNS pair: 413,020 /
0.2164 / 0.7552 / 0.4526). At t=100 it has 6,479 shared / Jaccard 0.3884; at
r=20% 1,128 shared / Jaccard 0.2450 / distance 0.0121 (within tolerance). The
full-volume tables remain brain+VNC for BANC comparability; only this pair is
brain-only.

## FAFB–BANC brain-only pair

`268` restricts BANC to brain neuropils (`VNC_*` and `neck_*` dropped): 7,912,209
/ 10,196,509 rows and 35,665,497 / 47,514,993 synapses (75.1%) remain; 84 brain
ROIs vs 28 VNC + 2 neck. The pair has 80,696 shared canonical edges, Jaccard
0.0650, rank 0.6160 and count distance 0.3897 (full-BANC pair: 81,562 / 0.0539
/ 0.6067 / 0.0570). At t=100: 649 shared / Jaccard 0.0581; at r=20%: 408
shared / Jaccard 0.0699 / distance 0.1618. Full-volume tables remain unchanged.

## Proportions

Untyped neurons: 0.00 / 6.75 / 37.01% (FAFB / MCNS / BANC). Orphan rates:
0.33 / 1.46 / 15.47%; typed-only 0.33 / 0.15 / 2.22%; unknown-only
0 / 19.55 / 38.04%. Unknown endpoints carry 0 / 2.50 / 21.14% of index edges
and 0 / 2.00 / 15.52% of index weight; BANC's outside-index objects carry
58.88% of edges / 39.58% of weight. Figure `fig2_proportions` and table
`26_proportion_census.csv`.

## Figure

`data/global_dataset_comparison/figures/fig1_user_selection.{png,svg}` mirrors
250's `fig10_user_selection` grammar as six panels in two rows. Row 1 is the
synapse-count axis: edges per typed type (log y), pairwise Jaccard, bilateral
edge share. Row 2 is the connection-ratio axis: the same three metrics vs r.
The FAFB–MCNS and FAFB–BANC curves use their brain-only scopes; panels 1 and 4
carry only y ticks 0.1, 1, 10, 100; the Jaccard panels (2 and 5) are capped at
0.5; the two bilateral-share panels (3 and 6) use y ticks 0–1 in 0.2 steps.
Axes are 1.8 x 1.2 in, Arial editable SVG, dataset lines 0.4 alpha and pair
lines 0.6, 2.5 pt markers; the SVG carries six `panel_N` groups, each with a
`frame` and `tick-labels` group.

## Gates

- MCNS completion: all posts complete, no duplicate rows, post sums match the
  corrected pair table.
- 63 parity: the 21-label clock restriction reproduces the published
  `01_baseline_network_*` tables exactly — FAFB 208 / MCNS 207 / BANC 144
  edges, weight difference 0.
- Grids exactly 98 and 200 points; t=3 equals the base mapped row; node and
  orphan tables reconcile; no mapped target is missing from the MCNS index; no
  namespaced key spans two volumes.
- `verification.json` holds the full gate object.

## Outputs

- `data/global_dataset_comparison/` — README, manifest.json, tables/01–31,
  `mapping_native_types.csv`.
- `data/processed/global_dataset_comparison/` — MCNS completed ROI table,
  base pair tables, per-neuron max tables, autapse tables, anchor type graphs,
  canonical base tables.
- This record — `record.md`, `verification.json`, `provenance.json`,
  `run_manifest_261.json`, `run_manifest_262.json`, `run_manifest_263.json`,
  `run_manifest_264.json`, `run_manifest_265.json`,
  `run_manifest_267.json`, `run_manifest_268.json`.
- Figures — `figures/fig1_user_selection.{png,svg}`,
  `figures/fig2_proportions.{png,svg}`.

## Caveats

1. BANC is a typed subgraph, not the whole release; quote the 49.7% typed and
   39.6% outside-index shares with any BANC total.
2. Strict mapper coverage is 3,486 triple labels; the native exact-name control
   is reported beside every mapped base result.
3. Orphans are partner-less; BANC's 29,169 includes 5,448 self-loop-only and
   26,534 unknown neurons.
4. The ratio denominator is the canonical typed graph at ≥3; an all-pres
   sensitivity can be rebuilt from `mapping_native_types.csv` and the base
   tables without a new graph run.
5. FAFB is brain-only; MCNS/BANC include VNC. The full-volume tables are
   brain-vs-CNS; the dedicated FAFB–MCNS pair is brain-only. No region view
   was built.
6. Region view deferred; only MCNS ROI completion and the ROI-name audit are
   retained as preparation.

## Next

The region view (optic lobe, EB, FB, central brain, VNC; edge-located /
population / cross-region graphs) is deferred. The completed MCNS ROI table and
the base pair tables are the inputs for that lane.
