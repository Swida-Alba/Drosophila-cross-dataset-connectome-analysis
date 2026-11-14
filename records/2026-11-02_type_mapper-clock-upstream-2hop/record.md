# 183 — 2-hop clock upstream at >1 % adjusted ratio  (2026-11-02)

**Question.** For each of the 32 clock types, which types feed it
directly (layer 1) and which feed those types (layer 2), in FAFB,
male-CNS and BANC at `connection_ratio_adj > 1 %`, and how do the
upstream neurons' transmitter proportions compare with each volume's
global NT annotation distribution?

**Method.** Direct cache scan at >=3 synapses; bodyId autapses removed
from edges and retained in the adjusted denominator; clock bodyIds
through the canonical 32-type map; non-clock types through DROCAT's
AUTO mapper into the male-CNS v1.0 namespace, with clock-like native
types dataset-scoped. The run gates the cache aggregation against
`01_baseline_network_*` (intra-clock) and `20_direct_io_edges_*`
(external input) before writing. Layer 2 is attributed per clock type
through each layer-1 `via` type; `n_neurons` counts realized bodyId
participants, and the roster populations count all members of the
qualifying types.

**NT metadata.** FAFB `nt_type`, MCNS `consensusNt`, BANC predicted
`nt_type`; confidence columns are audited but never filter a call.
BANC's verified-NT subset is carried as a sensitivity.

**Counts.**

- **FAFB**: L1 **655** edges / **276** types (249 ext / 27 clock), **1,138** neurons; L2 **13,841** routes / **2,038** types (2,006 ext / 32 clock), **19,442** neurons.
- **MCNS**: L1 **665** edges / **275** types (250 ext / 25 clock), **1,376** neurons; L2 **13,854** routes / **2,089** types (2,058 ext / 31 clock), **25,503** neurons.
- **BANC**: L1 **495** edges / **204** types (182 ext / 22 clock), **569** neurons; L2 **8,253** routes / **1,362** types (1,330 ext / 32 clock), **3,861** neurons.

**FM-shared.** layer-1 **445** routes, layer-2 **6,081** routes; BANC direct support 276 / 2,915.

**Caveat that matters.** BANC's predicted NT makes its external L1
population 36.3 % dopamine, but its 86 verified bodies carry **no**
dopamine call (ACh 45 / GABA 16 / Glut 16 / Ser 5 / Tyr 4); the
external L2 set repeats it (26.9 % predicted, **0 %** among 737
verified; `Verified NT type` is multi-valued and the sensitivity
uses its first token). The verified subset is selected and small, so the primary
table keeps the predicted call; `12_banc_verified_sensitivity.csv`
records the contradiction rather than smoothing it. Cross-volume NT
composition is not a like-for-like comparison because the three
releases use different annotation pipelines.

**Outputs.** `data/clock-upstream-2hop/` (README, manifest, 12 table
families, 3 PNG+SVG figures).

**Provenance.** DROCAT `d46f785733c510b0b2a075549cf9bcff6b1291d1`, dirty=True; script `analysis/183_clock_upstream_2hop.py`.
