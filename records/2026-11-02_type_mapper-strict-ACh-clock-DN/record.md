# 196 — strict ACh clock→DN paths visualized (77 paths, 6 clocks)  (2026-11-02)

**Question.** `195` reports **77 strict ACh-only typed clock→DN paths
across 6 clocks**. Visualize this part: which clocks reach which ACh DNs,
how many paths per pair, and which relays carry them?

**Method.** Take the strict ACh-only typed paths from `190`/`191` whose
target is an ACh DN (DN NT = ACh). Paths end at the DN, so MN
transmitters are irrelevant. Aggregate the 77 complete paths to their
clock→DN pairs for the summary page; keep every unique edge of the 77
paths for the relay tables. No edge intersection.

**Answer.** **77 paths / 15 clock→DN pairs / 6 clocks / 4 ACh DNs**.
Hops **4–7** (median 6; 1 path at 4, 8 at 5, 65 at 6, 3 at 7). Clock
totals: LNd_CRY+ 28, 5th-LNv 16, l-CPDN3 13, LNd_CRY+_ITP+ 11,
LNd_CRY- 6, LPN 3. DN totals: DNg100 29, DNge035 23, DNge049 22,
DNp10 3.

**Pairs (strict paths / hops min–max, median / best adj. ratio).**
LNd_CRY+→DNg100 13 / 5–6, 6 / 0.0212; LNd_CRY+→DNge049 8 / 6, 6 /
0.0167; LNd_CRY+→DNge035 7 / 5–6, 6 / 0.0227; 5th-LNv→DNge049 9 / 4–6,
6 / 0.0155; 5th-LNv→DNg100 4 / 6, 6 / 0.0212; 5th-LNv→DNge035 3 / 6, 6
/ 0.0219; l-CPDN3→DNg100 6 / 5–6, 6 / 0.0187; l-CPDN3→DNp10 3 / 6, 6 /
0.0187; l-CPDN3→DNge035 2 / 6, 6 / 0.0203; l-CPDN3→DNge049 2 / 5–6,
5.5 / 0.0166; LNd_CRY+_ITP+→DNge035 5 / 6, 6 / 0.0219;
LNd_CRY+_ITP+→DNg100 3 / 6, 6 / 0.0212; LNd_CRY+_ITP+→DNge049 3 / 7,
7 / 0.0191; LNd_CRY-→DNge035 6 / 5–6, 6 / 0.0271; LPN→DNg100 3 / 6, 6 /
0.0199.

**Relays.** The 77 complete paths contain **115 nodes / 169 unique
edges / 105 non-clock relay types** (plus the clock relays LNd_CRY+ and
LNd_CRY-). Top intermediates: SMP470 22, CB0244 21, SMP315 19,
LNd_CRY+ 17, pC1_15c 14, SMP527 11, VES077 11, AVLP717m 10, CL310 10,
DNpe028 10, SLP442 10.

**Network.** `figures/strict_ACh_clock_DN_summary_network.html`:
**10 nodes / 15 edges**, six clocks left, four ACh DNs right, crossing-
minimised order, labels outside nodes, edge width = strict path count.
Banner: **77 strict ACh-only paths · 6 clocks · 4 ACh DNs · 15 pairs ·
hops 4–7**. Hover: exact paths, hop range, best adjusted ratio, all hops
ACh. Groups: Strict E clock / ACh DN. Plain connection ratio disabled.
Preview `figures/..._preview.png` (1800×1250, right panel hidden). The
full 115-node relay graph was generated but not kept as a page: dagre
collapses it to an unreadable hairball; the complete path and relay data
are `02_strict_paths.csv`, `03_relay_usage.csv`, `06_relay_nodes.csv`,
`07_relay_edges.csv`.

**Validation.** 77 paths / 15 pairs; page edge-weight sum 77; 10 nodes /
15 edges; groups 6/4; all paths strict ACh and target an ACh DN; hop
range 4–7. Rendered in headless Chrome at 1800×1250, right panel hidden;
hover LNd_CRY+→DNg100 = 13 strict paths, 5–6 hops, best adj. ratio
0.0212. `08_summary.csv` records 77 / 6 / 4 / 15, 4–7 hops, 115 relay
nodes / 169 edges / 105 non-clock relays.

**Caveats.** Strict ACh-only paths; the 77 are the strict subset of the
top-100-per-clock-DN typed paths, not all possible routes. Paths end at
the DN, so MN transmitters are irrelevant here. Type-level,
layered-bodyId-validated paths; no bodyId witness rows; no receptor sign
or physiology.

**Provenance.** DROCAT `e087fd53ecec2d6a3945ea92f3308dbcb0db7258`,
dirty=False; script `analysis/196_strict_ACh_clock_DN_network.py`.

## Outputs

- `data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/strict-ACh-clock-DN/README.md`
- `tables/01_strict_clock_DN_edges.csv` (15)
- `tables/02_strict_paths.csv` (77)
- `tables/03_relay_usage.csv` (107)
- `tables/04_summary_nodes.csv` (10)
- `tables/05_summary_edges.csv` (15)
- `tables/06_relay_nodes.csv` (115)
- `tables/07_relay_edges.csv` (169)
- `tables/08_summary.csv` (14 metrics)
- `tables/09_hop_summary.csv` (4 hop counts)
- `figures/strict_ACh_clock_DN_summary_network.html`
- `figures/strict_ACh_clock_DN_summary_network_preview.png`
- `direct/` (197 direct conservation view: 15 nodes / 31 edges, 5 leg-MN classes)
- `manifest.json`
