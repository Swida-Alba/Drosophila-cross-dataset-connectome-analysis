# Module all-ACh summary networks (2026-11-02)

**Question.** Summarize the all-ACh module paths at 1 % as readable
module-family ↔ clock-type networks: only module nodes and clock-type nodes,
with each edge labeled by its hop count.

**Rule.** All-ACh = every edge whose presynaptic node is **not** a clock
neuron has FAFB+MCNS consensus ACh. Clock-presynaptic edges are ignored in
that call. The underlying set is the exact FAFB+MCNS shared 1 % module set
from `fm_shared_all`.

**Excitatory-output rule.** Output paths additionally consider the clock's own
transmitter: only paths whose last clock (the output source after truncation)
is an **excitatory ACh clock** are kept. The ACh clock set is `s-LNv`,
`5th-LNv`, `LNd_CRY+`, `LNd_CRY+_ITP+`, `LNd_CRY-`, `LPN` and `l-CPDN3`.
`5th-LNv` and `LNd_CRY+_ITP+` are included even where FAFB calls conflict,
because MCNS annotates both as ACh. Input paths keep every clock target.

**ilPN module exclusion (2026-11-03).** The five ilPN types were removed from
`other_peptidergic`: FAFB/MCNS call them ALPN and acetylcholine, BANC's
verified NT is acetylcholine and it has no verified neuropeptide. A path is
dropped only when its **module-side endpoint** is an ilPN type (**74** all-ACh
paths; **39** boundary paths after truncation); ilPNs remain allowed as relays
inside paths from other modules. All five input types of `other_peptidergic`
were ilPN, so that input module disappears; the output module remains through
AstA1 and CRZ01.

**Clock-boundary rule.** Clock–clock hops are removed:

- input paths stop at the **first clock** that receives the input;
- output paths start at the **last clock** that emits the output;
- truncated paths are deduplicated.

Of 8,165 all-ACh shared paths, **74** paths whose module-side endpoint is
ilPN are excluded first; the remaining **5,880** paths with more than one
clock token carry **11,488 clock–clock hops**. Truncation leaves **3,679
unique boundary paths** (525 input / 3,154 output). The excitatory-output
rule then excludes **2,468** output paths whose last clock is not ACh,
leaving **1,211 paths** (525 input / 686 output). No path in the current set
contains a clock–clock hop.

Each page has:

- one module-family node at the centre;
- the 32 clock-type nodes on a ring (isolated types included);
- one edge per module-clock pair with boundary all-ACh paths;
- edge label = full-path hops (`4 hops`, or range if mixed);
- edge width = number of all-ACh paths behind that pair;
- edge style = solid only when the edge has a 1-hop path, dashed when all
  paths are > 3 hops;
- hover = path count and hop distribution.

No relay nodes or native module-type nodes are drawn.

## Results

| direction | boundary all-ACh paths | summary edges | pages |
| --- | ---: | ---: | ---: |
| input | **525** | 31 | 2 |
| output | **686** | 45 | 12 |
| **total** | **1,211** | **76** | **14** |

Input pages: `thermo_hygro` (508 paths / 22 edges), `FB` (17 / 9). The
input `other_peptidergic` page is gone because all its types were ilPN.

Output pages: `FB` 106 / 5 edges, `DN_other` 91 / 5 edges, `dopamine` 90 / 5, `DNg` 88 / 4,
`DNge` 69 / 4, `octopamine_tyramine` 66 / 4, `DNp` 61 / 5, `DNpe` 59 / 5,
`DNd` 32 / 2, `serotonin` 21 / 4, `other_peptidergic` 2 / 1,
`secretory_Hugin` 1 / 1.

Output sources are only five ACh clock types: `LNd_CRY+` (472 paths),
`5th-LNv` (81), `LPN` (48), `LNd_CRY+_ITP+` (46) and `l-CPDN3` (39).
`s-LNv` and `LNd_CRY-` have no boundary output paths in this set.
The excluded non-ACh outputs were dominated by `APDN3c` (677), `APDN3d`
(397), `APDN3b` (216), `DN1a` (176) and `APDN3a` (158).

## Pages

`data/clock-paths-32types/module-summary/figures/`:

- `allACh_input_thermo_hygro_summary.html`
- `allACh_input_FB_summary.html`
- 12 `allACh_output_<module>_summary.html` pages.

The per-module pages bake a radial layout (module centre, clocks ring) as
`BAKED_LAYOUT` and open at 0.72 zoom. Edge labels are 12 px and shown by
default; the edge legend describes label, width, hop style and ACh. Edges that
have any path of 3 hops or fewer are solid; only edges whose every path is 4+
hops are dashed (**1 solid / 75 dashed** across the 76 summary edges: input 0/31, output 1/44).

## Tables

- `tables/allACh_paths.csv` — the 1,211 boundary all-ACh paths with `n_hops`,
  `n_full_paths`, `mean_min_ratio_adj` and `bottleneck_min_synapses`
  aggregated over the full paths behind each boundary path. The bottleneck is
  the minimum synapse count along a path; this column keeps the minimum over
  the boundary path's underlying full paths.
- `tables/allACh_edges.csv` — all 71 summary edges with hop range,
  hop distribution, path count and hop-based `line_style`.
- `tables/allACh_{direction}_{module}_{edges,nodes}.csv` — per-page tables.
- `tables/allACh_summary.csv` — total/input/output counts plus the
  pre-truncation diagnostics (8,165 paths, 74 ilPN module-side paths
  excluded, 5,880 affected, 11,488 hops, 2,056 non-excitatory outputs
  excluded).

## Combined all-module network

`figures/allACh_all_modules_summary.html` puts all modules that have at least
one boundary all-ACh path in one vispath graph: 4 input modules on the left
(FB, thermo_hygro, AN, DN), the 32 clock types in the centre, and 6 output
modules on the right. The seven `descending_*` families are merged into one
**DN** module shown as **two nodes**: the input **DNs** node (`IN::DN`) carries
the DN→clock edges from the `209`/`210` production, and the output **DNs**
node (`OUT::DN`) carries the clock→DN edges. The ascending module **AN** is
another left node: it adds its all-excitatory subset — **27 AN→clock edges /
112 boundary paths** from 213 all-exc shared paths, first-clock truncated and
deduplicated. Relays are not drawn. It has **43 nodes / 110 edges / 1,488
boundary all-ACh paths** (23 solid / 87 dashed). The input DNs node carries
**27 DN→clock edges / 165 boundary paths** (13 solid / 14 dashed under the
1-hop rule) from 374 all-excitatory
full paths; the output DNs node carries **5 clock→DN edges / 400 paths**, from
`LNd_CRY+` (321), `5th-LNv` (40), `LPN` (21), `LNd_CRY+_ITP+` (12) and
`l-CPDN3` (6). AN's clock→AN direction has no exact FAFB+MCNS shared path and
is not drawn (see `ascending/1pct/`). Edge labels are compact hops
(`4h`, `4–7h`), edge width =
all-ACh path count, edge style = solid only when the edge has a 1-hop path and
dashed only when all paths are > 3 hops, and hover carries the full hop
distribution. The combined node arrangement is
the user's exported layout (`module-summary-layout-bak.json`), baked
positions-only and extended with two generated positions (`IN::AN`, `IN::DN`;
42 positions); the page fits the saved arrangement on open.

Tables: `tables/allACh_combined_{edges,nodes,summary}.csv`. Script: `206`.

## Provenance and caveats

- Scripts: `analysis/203_module_allACh_summary.py` and
  `analysis/206_module_allACh_combined.py`.
- Lane: `data/clock-paths-32types/module-summary/` (moved on 2026-11-02 from
  `data/clock-paths-32types/modules/allACh_summary/` at the user's request).
- Combined layout: the user's exported node arrangement is stored as
  `module-summary-layout-bak.json` and baked positions-only; the saved
  positions are unchanged and two generated positions are appended (`IN::AN`,
  `IN::DN`) for the ascending module and the input DN node (42 baked positions).
- Display labels: `thermo_hygro` → **HRNs/TRNs**, `FB` → **FB**,
  `other_peptidergic` → **peptidergic**, `octopamine_tyramine` → **OANs**, `secretory_Hugin` → **Hugin**, `DN` → **DNs**, `AN` → **ANs**,
  `serotonin` → **5-HT**, `dopamine` → **DANs**. The `(in)` /
  `(out)` suffix is removed. Internal node ids and layout keys are unchanged.
- Edge style: `line_style = solid` only when the pair has a 1-hop path
  (`hops_min == 1`); `dashed` when every path is > 1 hop (`hops_min > 1`).
  Mixed ranges such as `2–7` are therefore dashed.
- Shared-path NT is FAFB+MCNS consensus; BANC is support-only in the module
  lane and does not vote on NT.
- The ilPN exclusion follows the annotations: FAFB/MCNS `ALPN` +
  acetylcholine, BANC acetylcholine with `Verified Neuropeptide = None`; see
  `analysis/203_module_allACh_summary.py` and the updated `102` seed. The
  filter applies only to the module-side endpoint; ilPNs may remain as relays
  in other modules' paths.
- The excitatory clock set comes from FAFB+MCNS type annotations; `5th-LNv`
  and `LNd_CRY+_ITP+` are deliberately kept on the MCNS ACh call.
- Counts are accepted paths under the lane's top-1000 per-pair cap, not an
  exhaustive enumeration.
- `visceral` input has no shared page (MCNS-only exception), so it is absent
  from the input pages.
- The pre-truncation 8,165-path generation (14 per-module pages + combined
  page/tables) is archived at `archive/2026-11-02_superseded/213037/`; the
  3,200-path generation before the excitatory-output filter is at
  `archive/2026-11-02_superseded/214442/`; the pre-ilPN 1,144-path generation
  is at `archive/2026-11-03_superseded/133053/data/clock-paths-32types/
  module-summary/`. The dense pre-DN overviews are at
  `archive/2026-11-02_superseded/211330/`; the unmerged combined page is at
  `archive/2026-11-02_superseded/212327/`.

## 2026-11-04 update — clock→EB/FB output folded in (`226`)

EB and FB gained their output direction through `226` (FAFB+male-CNS
pathfinding, BANC post-hoc hop support, top-1000, 1 %): 1,303 (EB) and 19,296
(FB) exact shared paths. All-ACh boundary paths rise **1,105 → 1,211**
(input 525 unchanged, output 580 → **686**; FB contributes **106** paths on 5
edges and **EB contributes none** — its 7 all-excitatory full paths do not
survive clock-boundary truncation plus the excitatory-clock filter). Summary
edges **71 → 76**, pages **13 → 14**, and the combined network becomes
**43 nodes / 110 edges / 1,488 paths** with the new `OUT::FB` node. DROCAT
`e8309710` clean.
