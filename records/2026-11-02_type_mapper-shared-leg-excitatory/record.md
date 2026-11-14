# 195 — excitatory-output shared-leg network (ACh DN → leg MN)  (2026-11-02)

**Question.** `194` leaves a shared block of 10 DNs and 32 leg MNs, six
DNs GABAergic. What remains when only excitatory descending output is
kept, and what does the **photo → clock → ACh DN → leg-MN** network look
like?

**Method.** Under Glut=I (E=ACh; I=Glut/GABA/Hist; M=DA/Ser/Oct/Tyr;
U=unknown), keep a BANC-supported DN→MN pair only when the **DN
(premotor) transmitter** is ACh. **MN transmitters are ignored**: no MN NT
annotation is read, and the 25 MNs are kept regardless of their own
transmitter. Photo/clock transmitter remains annotation only (Rule 1);
the page keeps the connectivity feeding the ACh DNs. A strict all-hop
ACh-only check is reported separately.

**Answer.** **4 ACh DNs — DNg100, DNge035, DNge049, DNp10 — and 25 shared
leg MNs**, with **61 BANC-supported pairs**. All **31** clocks with typed
output reach all 4 ACh DNs. The block carries **12,328** typed clock→DN
paths, **350** MCNS bodyId pairs, **6,601 BANC synapses**, **6,173 MCNS
synapses**. **20/25 MNs** receive from ≥2 ACh DNs; **3** from all 4
(Ti extensor, Tergotr., Sternotrochanter); **5** have one ACh-DN input
(MNml78/Sternal adductor←DNg100; Ta levator/ltm/ltm2-femur←DNp10).
Page: **71 nodes / 454 edges** (11 photo sources, 31 clocks, 4 ACh DNs,
25 MNs; 269 photo→clock, 124 clock→DN, 61 DN→MN).

**MN transmitter ignored.** The DN→MN edge sign is the DN NT. If the MN's
own transmitter were used as a filter, some of the 61 pairs could be
reclassified; that is not this page. `08_summary.csv` records
`MN_NT_used_in_E_filter = none (DN NT only)`.

**Strict all-hop check.** Strict ACh-only across every hop is **empty**
for the shared photo lane: **4** strict photo paths (OCG02c→APDN3b /
APDN3d / DN1a) and **6** clocks with strict ACh clock→DN paths to ACh DNs
(**77** paths / 15 pairs), but no intersection. The zero is caused by the
clock→DN leg, **not** by MN transmitters. Strict core: 5th-LNv 16,
LNd_CRY+ 28, LNd_CRY+_ITP+ 11, LNd_CRY- 6, LPN 3, l-CPDN3 13 strict
paths; its photo leg has 0 strict and 59 E-compatible paths.

**E DN summary (MNs / BANC synapses / typed paths / strict paths).**
DNg100 19 / 1,885 / 3,100 / 29; DNge035 19 / 2,336 / 3,100 / 23;
DNge049 12 / 1,004 / 3,100 / 22; DNp10 11 / 1,376 / 3,028 / 3.

**Strongest E DN→MN edges (BANC synapses).** DNp10→ltm1-tibia 783;
DNge035→Ti extensor 554; DNge049→Ti extensor 320; DNg100→Ti extensor
300; DNge035→Sternotrochanter 270; DNg100→Sternal anterior rotator 248;
DNg100→Tergopleural/Pleural promotor 243; DNp10→Ti extensor 243.
Per-MN totals: Ti extensor 1,417; ltm1-tibia 819; Sternal posterior
rotator 504; Ti flexor 463; Sternotrochanter 433.

**Network.** `figures/shared_leg_excitatory_output_network.html`:
four pinned layers, photo→clock grey, clock→DN purple, DN→MN green;
width = photo paths / typed paths / MCNS bodyId pairs; style = median hop
band (solid ≤5, dashed 6–7, dotted ≥8). Clock→MN total = typed hops + 1
BANC edge = **3–9**. Groups: Photo / Clock / Excitatory DN / Shared leg
MN; the three edge groups are selectable. l-LNv is excluded (27 photo
paths, no typed clock→DN path; 2,720 of 2,747 photo paths remain). Plain
connection ratio is disabled; adjusted ratio is carried on photo/clock
edges only. Preview: `figures/..._preview.png` (1800×1250, right panel
hidden).

**Validation.** E block = 4 DNs / 25 MNs / 61 pairs; MNs 5/7/10/3 by
1/2/3/4 ACh-DN inputs; photo edges 269 / 2,720 paths; clock→DN edges 124
/ 12,328 typed paths; DN→MN 61 / 350 bodyId pairs / 6,601 BANC synapses.
Page embedded 71 nodes / 454 edges. Rendered in headless Chrome:
groups 11/31/4/25; edge groups 269/124/61; all 31 clock colors; hover
R1-6→LPN 55 paths (14 aMe12 / 41 non, 6–7 hops), LPN→DNg100 100 typed
paths (3 strict ACh, 5–6 hops, ACh), DNge035→Ti extensor 12 MCNS
bodyId pairs / 554 BANC synapses (ACh). Ratio option disabled; the `<50`
filter behaves as in `194`.

**Caveats.** Type-level composition, not a bodyId path. Clock→DN is MCNS;
BANC support is the DN→MN edge. Upstream photo/clock paths are not
E-filtered (Rule 1); this is an ACh-**output** network, not a strict
all-ACh path set. MN NT is ignored by design. Top-100 per clock-DN pair
caps typed paths; the 10,544 typed paths to non-shared DNs are excluded.
l-LNv has no typed output. DN NT is the MCNS consensus majority; no
receptor sign or physiology is modeled.

**Provenance.** DROCAT `e087fd53ecec2d6a3945ea92f3308dbcb0db7258`,
dirty=False; script `analysis/195_shared_leg_excitatory_network.py`.

## Outputs

- `data/clock-paths-32types/aMe12-masking/shared-leg-excitatory-network/README.md`
- `tables/01_excitatory_DN_summary.csv` (4)
- `tables/02_excitatory_MN_summary.csv` (25)
- `tables/03_excitatory_DN_MN_edges.csv` (61)
- `tables/04_photo_clock_edges.csv` (269)
- `tables/05_clock_DN_edges.csv` (124)
- `tables/06_network_nodes.csv` (71)
- `tables/07_network_edges.csv` (454)
- `tables/08_summary.csv` (28 metrics)
- `tables/09_by_clock.csv` (32)
- `tables/10_strict_ACh_subset.csv` (6)
- `tables/11_strict_all_hop_check.csv` (8)
- `figures/shared_leg_excitatory_output_network.html`
- `figures/shared_leg_excitatory_output_network_preview.png`
- `strict-ACh-clock-DN/` (196 visualization: 6→4 summary, 77 paths; 197 `direct/`: 15 nodes / 31 edges, 5 leg-MN classes)
- `manifest.json`
