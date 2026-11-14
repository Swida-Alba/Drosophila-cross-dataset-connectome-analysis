# 194 — shared DN/leg-MN block and four-layer summary network  (2026-11-02)

**Question.** `192` composes photo→clock with MCNS clock→DN→leg-MN
chains. Which DNs and MNs are shared by every clock type with typed
output, how strongly do clocks converge on them, and what does the
**photo → (N hops) → clock type → (n hops) → shared leg MN** structure
look like as one vispath network?

**Method.** Intersect the BANC-supported clock→DN→MN chain sets over the
31 clocks that carry typed clock→DN paths; require a DN/MN in every set.
Aggregate `192`'s FM-shared photo→clock paths, `190`/`191`'s typed
clock→DN paths, and the 198 BANC DN→MN pairs onto four page layers.
`194_shared_leg_network.py` renders the page with pinned positions and
gates the embedded node/edge counts.

**Answer.** The shared block is **10 DNs × 32 leg MNs, 198 BANC-supported
(DN, MN) pairs**. Every one of the 31 clocks reaches **all 10 DNs and all
32 MNs**. The block carries **30,928** typed clock→DN paths, **1,295**
MCNS DN→MN bodyId pairs and **41,642 BANC synapses**. **29 / 32** MNs
receive from ≥2 DNs; **3** receive from all 10 (Ti extensor, Tergotr.,
Sternotrochanter); **3** have one DN input (MNhl60←DNg93, MNml78←DNg100,
Ta depressor MN←DNg74_b). DN NT: **6 GABA / 4 ACh**.

**Shared across photo groups.** aMe12 paths reach **30** clocks,
non-aMe12 paths **32**, and the **30** shared clocks carry the full 10/32
block. No downstream DN/MN is private to aMe12 or non-aMe12.
**l-LNv** has 27 photo paths but no typed clock→DN path; it is drawn as
input-only and is the only clock outside the intersection.

**Shared DNs (MNs / BANC synapses / typed clock→DN paths).**
DNg74_b 28 / 5,521 / 3,100; DNg93 27 / 6,101 / 3,100;
DNg105 22 / 10,790 / 3,100; DNg74_a 21 / 2,171 / 3,100;
DNg108 20 / 3,276 / 3,100; DNge079 19 / 7,182 / 3,100;
DNge035 19 / 2,336 / 3,100; DNg100 19 / 1,885 / 3,100;
DNge049 12 / 1,004 / 3,100; DNp10 11 / 1,376 / 3,028.
Hops: 2–8 per clock→DN edge, median 6 (DNge049 median 7).

**Strongest leg-MN edges (BANC synapses).** Tr flexor 6,410; Ti extensor
5,914; Ti flexor 5,295; Sternotrochanter 3,241; Sternal posterior rotator
3,199; Sternal anterior rotator 2,674; ltm1-tibia 2,202; Acc. ti flexor
2,116; Pleural remotor/abductor 2,066; Tergopleural/Pleural promotor
1,627.

**Network.** `figures/shared_leg_photo_clock_DN_MN_summary_network.html`
— **85 nodes / 785 edges** in four pinned layers:
11 photo sources → 32 clocks → 10 shared DNs → 32 shared leg MNs.
Edges: **277** photo→clock (2,747 paths; 1–9 hops), **310** clock→DN
(30,928; 2–8 hops), **198** DN→MN (BANC). Colors: grey / purple / green.
Width = connection count (photo paths / typed paths / MCNS bodyId
pairs). Line style = median hop band (solid ≤5, dashed 6–7, dotted ≥8).
Clock→MN total = typed hops + 1 BANC edge = **3–9**. Groups control
exposes Photo / Clock / Shared DN / Shared leg MN nodes and the three edge
groups. Adjusted ratio is carried on photo→clock and clock→DN only; the
plain connection-ratio option is disabled and DN→MN edges are
weight-only. Preview: `figures/..._preview.png` (1800×1250).

**Validation.** Shared-set intersection = the full chain DN/MN sets; all
31 clocks have identical sets. Photo edge sums = 2,747 paths; clock→DN
edge sums = 30,928 typed paths; DN→MN = 198 pairs. Embedded page = 85
nodes / 785 edges. Rendered in headless Chrome: group counts 11/32/10/32;
edge color groups 277/310/198; all 32 clock colors; hover checks on
R1-6→DN1pC (82 paths, 15 aMe12 / 67 non), DN1pC→DNg74_b (100 typed
paths), DNg105→Ti extensor MN (12 MCNS bodyId pairs / 1,531 BANC
synapses, GABA); the `<50` edge filter hides 469 edges and clears to 0.
The per-clock rows sum to **6,138** BANC chains and the photo edges to
**2,747** paths, matching `192`; the typed shared-DN subset is `190`'s
**30,928** paths.

**Caveats.** Type-level composition, not a bodyId path. Clock→DN is
MCNS; BANC support is the DN→MN edge. Top-100 per clock-DN pair caps the
typed paths. Another **10,544** typed paths target DNp25 / DNp48 /
DNpe033 / DNpe048, which have no BANC-supported leg MN here and are
excluded. l-LNv's absence from the block is a lane-detection result, not
evidence of no output. DN NT is the MCNS consensus majority; Glut=I is
annotation, not a filter; no receptor sign or physiology is modeled.

**Provenance.** DROCAT `e087fd53ecec2d6a3945ea92f3308dbcb0db7258`,
dirty=False; script `analysis/194_shared_leg_network.py`.

## Outputs

- `data/clock-paths-32types/aMe12-masking/shared-leg-network/README.md`
- `tables/01_shared_DN_summary.csv` (10)
- `tables/02_shared_MN_summary.csv` (32)
- `tables/03_shared_DN_MN_edges.csv` (198)
- `tables/04_photo_clock_edges.csv` (277)
- `tables/05_clock_DN_edges.csv` (310)
- `tables/06_network_nodes.csv` (85)
- `tables/07_network_edges.csv` (785)
- `tables/08_summary.csv` (25 metrics)
- `tables/09_shared_by_clock.csv` (32)
- `figures/shared_leg_photo_clock_DN_MN_summary_network.html`
- `figures/shared_leg_photo_clock_DN_MN_summary_network_preview.png`
- `manifest.json`
