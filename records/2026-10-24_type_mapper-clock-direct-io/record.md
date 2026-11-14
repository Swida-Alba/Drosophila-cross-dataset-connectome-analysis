# 108 — conserved direct external inputs and outputs of the 21 clock types  (2026-10-24)

**Question.** Which non-clock types send a direct connection to, or receive
one from, each of the 21 settled clock types in FAFB, male-CNS AND BANC?

**Rule.** BodyId pairs are collapsed across ROI slices and kept at >=3
synapses. Clock bodyIds keep the custom LabelMapper's 21 settled types;
every non-clock body takes its native type through DROCAT's AUTO mapper
(`canonical_merge_key`, male-CNS v1.0); a native type that maps to a clock
label is dataset-scoped. `connection_ratio_adj` = the typed edge / the post
type's full >=3 incoming mass from ALL pres (untyped included). An edge is
kept when that ratio is >1 % in its volume; conserved = the same directed
type edge passes in all three. Outer edges only.

**Validation.** Per-volume clock-clock type edges reproduce
`01_baseline_network_<ds>_type_edges.csv` cell for cell (FAFB **208**,
MCNS **207**, BANC **144** rows, weights exact). The conserved clock-clock
set is exactly `11_conservation_classes.csv`'s **117** edges.

**Result.** Two conserved sets are recorded. With the **>1 %** gate:
**265** external directed edges (**104** inputs / **161** outputs) over
**150** partner types (68 input / 110 output); all 21 types have an input,
19 an output (DN1pA and l-LNv none above 1 %). Without the ratio gate, the
same three-volume >=3 conservation gives **771** edges (**379** inputs /
**392** outputs) over **320** partner types; all 21 types have both
directions. The **FAFB+MCNS shared** set (same directed edge in F and M, no
ratio gate) has **2,019** edges (**1,072** inputs / **947** outputs), of
which **771** are BANC-supported and **1,248** BANC-absent. Input degree at
>1 %: min/median/max **1 / 5 / 8**; output **1 / 6 / 34**. No photo source (R7, R8, R1-6, R1-R6, HBeyelet) is in either
conserved set: FAFB and MCNS carry direct HBeyelet→l-LNv and HBeyelet→s-LNv
edges, but BANC has no HBeyelet; the conserved photo input is the relayed
route in the photo-to-clock lane. Untyped presynaptic mass in the adjusted
denominators: FAFB **0**, MCNS **1,092,113**, BANC **3,605,138** synapses;
autapses are excluded from the edges but still count in the adjusted
denominators (FAFB **0**, MCNS **64**, BANC **119,504** pairs at >=3).

**Figures.** `clock_io_input_network.html` (**122** nodes / **185** edges) and
`clock_io_output_network.html` (**131** nodes / **180** edges) are the
**top-10-per-clock-type** networks (by three-volume mean synapses) selected
from the **771-edge conserved set with NO 1 % adjusted-ratio gate**; all 21
clock types have both directions and all 21 nodes are shown. Clock types use
the 21-type palette, external partners are grey, edge width = mean synapses,
and hover carries per-volume weights and adjusted ratios.
`clock_io_input_heatmap.html` (68 partner rows x 21 clock types) and
`clock_io_output_heatmap.html` (110 x 21) are the **combined** heatmaps of the
**265-edge >1 % set**: rows = partners sorted by total conserved strength,
columns = the 21 clock types in plate order, fill = three-volume mean synapses
on a shared 0–300 ramp (values above are clipped; exact values in hover and
tables).

**Shared with BANC support.** `clock_io_input_shared_FAFB_MCNS_BANC_top10_
network.html` (**146** nodes / **208** edges: **128** solid, **80** dashed)
and `clock_io_output_shared_FAFB_MCNS_BANC_top10_network.html` (**152** /
**202**: **122** solid, **80** dashed) are the top-10-per-clock-type FAFB+
MCNS shared networks. Solid = BANC carries the same directed type edge at
>=3; dashed = BANC absent. BANC support is **edge-level** here, unlike the
clock-paths lane's path-level support. All 21 clock types are present.

**Transmitters (edge colour).** Edges are coloured by the **presynaptic
type's** NT consensus with the article palette from `clock-paths/CRITERIA.md`:
ACh `#ffa500`, GABA `#0000ff`, glutamate `#008000`, serotonin `#b414b4`,
dopamine `#b41e1e`, octopamine `#800080`, histamine `#00ffff`, no-consensus
`#95a5a6`. Shared and conserved pages require **>=2 agreeing volumes**
(shared: FAFB+MCNS, plus BANC when it supports the edge; conserved: all
three); otherwise grey. Edge opacity follows the adjusted-ratio bands
(1-5 % 0.3, 5-10 % 0.6, >10 % 1.0), and every network carries the in-canvas,
exportable NT + opacity legend. In the no-gate 771-edge set: ACh 352,
glutamate 341, GABA 47, serotonin 19, unknown 12. In the 2,019-edge shared
set: glutamate 909, ACh 815, GABA 107, serotonin 39, octopamine 2, unknown
147.

**Tables.** `20_direct_io_edges_<ds>.csv` (every external edge at >=3 with its
adjusted ratio and pass flag), `20_direct_io_conserved.csv` (the **265** >1 %
edges) and `20_direct_io_conserved_no_ratio_gate.csv` (the **771** conserved
edges without the ratio gate), both with per-volume weights, ratios and
bodyId-pair counts; `20_direct_io_shared_fafb_mcns.csv` (the **2,019**
F/M shared edges with BANC weight and support); all three conserved/shared
tables carry `nt_type`, `nt_votes` and `nt_agreement`, and the per-volume
tables carry the presynaptic type's per-volume NT call (`nt_type`, `nt_n`,
`nt_agreement`, `nt_votes`); `20_clock_type_io.csv` (per-type partner lists and totals
of the >1 % set), `20_partner_io.csv` and `20_direct_io_summary.csv` (counts,
denominator masses, auto-mapper statuses).

**Caveats.** The **top-10 networks use the no-gate 771-edge set**, the
**shared networks use the 2,019-edge F/M set with edge-level BANC support**,
while the
**heatmaps and the per-type/per-partner tables use the >1 % 265-edge set** —
the two figures answer slightly different questions. The 1 % gate is applied
per volume before conservation; the denominator is the full-brain all-pres
incoming mass, not the clock-only induced sub-network. A type missing from
the >1 % output set has no partner above 1 %, not no outgoing synapses. Auto-mapper conflicts/unmapped fallbacks are recorded in
`20_direct_io_summary.csv`; BANC's untyped presynaptic mass dilutes its
shares. Direct external edges only: clock->clock edges stay in 63/64.

**Provenance.** DROCAT `495a6ac52c4bc7e946ad0b26cedd2bfa273b79a2`, dirty=False;
script `analysis/108_clock_direct_io.py`.
