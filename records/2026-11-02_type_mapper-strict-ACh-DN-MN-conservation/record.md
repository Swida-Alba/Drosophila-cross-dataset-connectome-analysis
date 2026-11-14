# 197 — strict ACh clock → DN → leg-MN classes (conservation)  (2026-11-02)

**Question.** Can the 25 leg-MN types be shown as a few classes instead of
25 nodes, is DN→leg-MN direct, and can the view keep the real `hop` labels
and FAFB/MCNS/BANC conservation colours?

**Method.** Clock→DN: the 15 strict pairs / 77 paths from `196`, one
direct dashed edge per pair, width = strict paths; no on-edge hop labels
— the legend summarizes 4–6 hop (one pair 7), with per-pair values in the
table/hover. Leg MNs: the 61 ACh pairs from `195`
are grouped into five name-based classes (Coxa/thorax 10, Femur 2,
Tibia 4, Tarsus 1, Unassigned 8); the 16 DN×class edges aggregate
**direct MCNS DN→MN bodyId edges** from `02_mcns_dn_leg_mn.csv`, width =
MCNS bodyId pairs. There is no intermediate layer: class nodes are a
visual aggregation of direct edges. Conservation for clock→DN is
path-level reachability in each volume's 1% clock→DN type graph
(`clock_net_module_type_paths_1pct_capa_out_v1` → `output_nondesc`, BFS
≤8, DN targets terminal), **gated to require all three volumes**; for
DN→class it is MCNS+BANC because FAFB has no leg MNs. MN transmitters are
ignored; DN NT must be ACh.

**Answer.** **15 nodes / 31 edges**:
**6 clocks → 4 ACh DNs → 5 leg-MN classes**. **15 dashed clock→DN
edges** carry 77 strict ACh paths; **16 solid DN→class edges** carry 350
MCNS bodyId pairs and 6,601 BANC synapses. Hop range over the 15 edges is
**4–7** (median 6); the legend summarizes **4–6 hop (one pair 7)**, with
per-pair values in `03_clock_DN_edges.csv` and hover.

**Classes.** Coxa/thorax 10 types / 28 pairs / 183 MCNS bodyId pairs /
2,825 BANC; Femur 2 / 3 / 18 / 118; Tibia 4 / 12 / 96 / 2,971; Tarsus 1
/ 1 / 2 / 26; Unassigned 8 / 17 / 51 / 661. Unassigned = MNhl01/02/62,
MNml78/80/82, STTMm, ltm (names without a leg-segment token). Full
members: `07_leg_MN_classes.csv`.

**Direct DN→MN evidence.** `02_mcns_dn_leg_mn.csv` is a direct
bodyId_pre (DN) → bodyId_post (leg MN) edge table; the 61 ACh pairs are
aggregated bodyId edges with no intermediate neuron. The 16 class edges
carry `edge_evidence = direct MCNS DN->MN bodyId edge`; class hover and
per-type table expose the members. The only multi-hop leg on the page is
clock→DN (4–7 typed hops).

**Conservation gate.** All **15/15** clock→DN pairs are reachable in
**FAFB, MCNS and BANC** 1% type graphs (shortest hops FAFB 3–4, MCNS 4–5,
BANC 3–5), so their edges are teal (`FAFB+MCNS+BANC`, 3 volumes). The
build fails if any pair is missing from a volume;
`08_conservation_gate.csv` records the per-pair booleans and shortest
hops, all pass. All 61 DN→MN pairs are **MCNS+BANC** (FAFB has no leg
MN), so the 16 aggregated class edges are amber (`MCNS+BANC`, 2
volumes). These are the only two classes present. Conservation is
**connection-level** (any transmitter) in the 1% type graphs; the strict
paths are MCNS ACh-only.

**Network.** `figures/strict_ACh_clock_DN_legMNclasses_conservation_network.html`:
three layers (6 clocks / 4 ACh DNs / 5 leg-MN classes), 15 nodes / 31
edges; clock→DN dashed teal with no on-edge hop labels; legend summarizes 4–6 hop (one pair 7); DN→class solid amber;
labels outside; banner 77 / 6 / 15 / 4 / 16 / 5 / 25. Legend:
Conservation (3-volume vs 2-volume; FAFB no MN). Preview
`figures/..._preview.png` (1800×1250, right panel hidden); hover card
bottom-right.

**Validation.** Rendered in headless Chrome: 15 nodes / 31 edges; groups
6/4/5; edge groups 15/16; 15 dashed teal clock→DN edges and 16 solid
amber DN→class edges; **no on-edge hop labels**; legend line “clock→DN:
4–6 hop (one pair 7 hop)”; left edge-weight sum 77, right 350; gate 15/15
pass.
Hover: 5th-LNv→DNge049 = 9 strict paths / 4–6 hops / FAFB+MCNS+BANC /
shortest hops 4/4/4; DNge035→Coxa/thorax MNs = 9 ACh MN pairs / 71 MCNS
bodyId pairs / 1,211 BANC synapses / direct MCNS DN→MN bodyId edge /
MCNS+BANC.

**Caveats.** The classes are name-based display groups, not an anatomical
ontology; Unassigned is 8 types whose names lack a leg-segment token.
There is no intermediate layer in DN→MN; class nodes only aggregate
direct MCNS bodyId edges. Conservation is path-level reachability in the
1% type graphs (any transmitter), not strict ACh-only conservation in
FAFB/BANC. MN transmitters are ignored; FAFB cannot support a DN→MN edge
(no leg MNs). The 77 paths are the strict ACh subset of the top-100
typed paths, not every possible route. Some `hop` labels overlap where
dashed edges converge; hover gives exact values. Type-level,
layered-bodyId-validated paths; no bodyId witness rows; no receptor sign
or physiology.

**Provenance.** DROCAT `e087fd53ecec2d6a3945ea92f3308dbcb0db7258`,
dirty=False; script `analysis/197_strict_ACh_DN_MN_conservation_network.py`.

## Outputs

- `data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/strict-ACh-clock-DN/direct/README.md`
- `tables/01_network_nodes.csv` (15)
- `tables/02_network_edges.csv` (31)
- `tables/03_clock_DN_edges.csv` (15)
- `tables/04_DN_legMNclasses_edges.csv` (16)
- `tables/05_DN_summary.csv` (4)
- `tables/06_MN_summary.csv` (25)
- `tables/07_leg_MN_classes.csv` (5)
- `tables/08_conservation_gate.csv` (15, all pass)
- `tables/09_summary.csv` (17 metrics)
- `figures/strict_ACh_clock_DN_legMNclasses_conservation_network.html`
- `figures/strict_ACh_clock_DN_legMNclasses_conservation_network_preview.png`
- `manifest.json`
