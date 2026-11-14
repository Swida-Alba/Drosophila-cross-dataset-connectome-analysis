# 200 — standalone clock → MN all-excitatory package  (2026-11-02)

**Question.** Make the class-grouped, conservation-coloured strict ACh
clock→MN network a self-contained deliverable under
`data/clock-paths-32types/clock-to-MN_all-excitatory/`.

**Method.** Copy, do not move, the current `197` deliverable:
`strict-ACh-clock-DN/direct/{tables,figures}` plus the 77 strict paths from
`strict-ACh-clock-DN/tables/02_strict_paths.csv`. The copied page is
patched only for its `<title>` and its localStorage key, so it does not
collide with the source page. The script hashes every packaged file into
`manifest.json`.

**Answer.** The standalone folder contains:
- **15 nodes / 31 edges**: 6 clocks → 4 ACh DNs → 5 leg-MN classes;
- **15 dashed clock→DN edges** with no on-edge hop labels (legend summarizes 4–6 hop; one pair 7), **16 solid
  DN→class edges** aggregating direct MCNS DN→MN bodyId edges;
- 77 strict ACh paths, 61 ACh DN→MN pairs, 350 MCNS bodyId pairs, 6,601
  BANC synapses;
- **5 leg-MN classes**: Coxa/thorax 10, Femur 2, Tibia 4, Tarsus 1,
  Unassigned 8 (25 MN types total);
- **clock→DN conservation gate 15/15 PASS** (FAFB+MCNS+BANC 1% type
  graphs; shortest hops FAFB 3–4 / MCNS 4–5 / BANC 3–5); DN→class is
  MCNS+BANC (FAFB no leg MNs);
- table `10_strict_paths.csv` (77 paths) so the folder is self-contained;
- an additional **superclass × hop-layer view** (24 nodes / 42 edges; 14
  H1–H6 class-layer nodes; acyclic; no on-edge hop labels) with tables
  11–15 and its own page/preview;
- `README.md`, `manifest.json`, both pages and previews.

**Directness.** DN→MN is direct: `02_mcns_dn_leg_mn.csv` stores
`bodyId_pre` (DN) → `bodyId_post` (leg MN) edges; class nodes aggregate
those direct edges and are not a relay layer. Only clock→DN is multi-hop
(4–7 typed hops).

**Validation.** Source table row counts: 01 15, 02 31, 03 15, 04 16, 05 4,
06 25, 07 5, 08 15, 09 17; strict paths 77. All copied files hash-match
their sources after copy. Packaged primary page title is “Clock → MN
all-excitatory (direct, conservation)” and its layout key is unique. The
additional superclass view has 24 nodes / 42 edges, 14 H nodes, all 77
paths and an acyclic gate; its page is independently titled/keyed.
Headless Chrome at 1800×1250 renders the primary 15/31 network with groups
6/4/5, edge groups 15/16, and the no-label legend
`clock→DN: 4–6 hop (one pair 7 hop)`; the superclass page renders its
24/42 H1–H6 flow.

**Caveats.** This is a packaging run, not a new analysis: the canonical
data remain in `197`; the standalone copy is for distribution. The five
classes are name-based display groups, not an anatomical ontology.
Conservation is path-level reachability in the 1% type graphs (any
transmitter), not strict ACh-only conservation in FAFB/BANC. MN
transmitters are ignored.

**Provenance.** DROCAT `e087fd53ecec2d6a3945ea92f3308dbcb0db7258`,
dirty=False; source `197`; script
`analysis/200_clock_to_MN_all_excitatory_package.py`.

## Outputs

- `data/clock-paths-32types/clock-to-MN_all-excitatory/README.md`
- `manifest.json` (hashes every packaged file)
- `tables/01_network_nodes.csv` (15)
- `tables/02_network_edges.csv` (31)
- `tables/03_clock_DN_edges.csv` (15)
- `tables/04_DN_legMNclasses_edges.csv` (16)
- `tables/05_DN_summary.csv` (4)
- `tables/06_MN_summary.csv` (25)
- `tables/07_leg_MN_classes.csv` (5)
- `tables/08_conservation_gate.csv` (15, all pass)
- `tables/09_summary.csv` (17 metrics)
- `tables/10_strict_paths.csv` (77)
- `tables/11_superclass_hop_nodes.csv` (24)
- `tables/12_superclass_hop_edges.csv` (42)
- `tables/13_superclass_hop_paths.csv` (77)
- `tables/14_superclass_hop_relay_map.csv` (107)
- `tables/15_superclass_hop_summary.csv`
- `figures/clock-to-MN_all-excitatory_network.html`
- `figures/clock-to-MN_all-excitatory_network_preview.png`
- `figures/clock-to-MN_all-excitatory_superclass-hop_network.html`
- `figures/clock-to-MN_all-excitatory_superclass-hop_network_preview.png`
