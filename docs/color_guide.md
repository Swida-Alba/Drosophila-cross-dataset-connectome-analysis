# `color_guide.md` — the colour language of the clock figures

The figure family has **two clock-type source palettes**: the canonical 32-type
palette used by `data/clock_validated_32types/` and the older 21-type plate /
network palette. The 32-type **network** pages use a third, derived **node-fill
palette** (class hue slots, below). The dataset theme colours and conservation
classes are common to all. Everything else (a value ramp's endpoints) is
adjustable on the page.

## Dataset theme colours

| dataset | hex | name |
| --- | --- | --- |
| FAFB (`flywire_FAFB_v783`) | `#FF7F0E` | orange |
| male-CNS (`male-cns_v1_0`) | `#1F77B4` | blue |
| BANC (`banc_v888`) | `#2CA02C` | green |

**These are the brain-mesh hues**, not a new palette: `analysis/04_export_clock_profiles.py`
defines `BRAIN_MESH_HEX` with exactly these three values, and every skeleton
render colours a volume's mesh with its own hue (`21`, `30`, `41`, `46`, `50`,
`52` import that constant). `analysis/66_clock_conservation_heatmap.py` imports
it too, so a volume is the same colour in a matrix as in every anatomical
figure. Never retype the hexes; import them.


The module-position deck `figures/type_mapper-sub-brain-modules.pptx` uses these three hues for the full dataset brain + VNC meshes at the per-volume profile alpha — 2% for FAFB and MCNS, 3% for BANC (`04` `MESH_ALPHA_ALL`), with a companion grid page at 10% — and at 5% for the base brain meshes on its four ROI-module pages, where every column (MCNS, FAFB, BANC) carries the module ROI mesh in purple #9467bd at 30% (the FAFB/BANC ROIs are male-cns meshes bridged into each native space; no VNC mesh on non-VNC pages; the VNC page omits FAFB and shows the BANC native VNC mesh in purple). No neuron skeletons.
Per-volume heatmaps use a two-point ramp from **white at 0** to that hue at 800.

## The FM shared colour (BANC-free family)

The two BANC-free FMshared folders (`data/clock-network-32types/FMshared_noBANC/`, `FMshared_noBANC_min1/`) carry one class, the FAFB∧MCNS shared set, and colour it with the mixer's **linear-RGB light mix of the two theme hues**: FAFB `#FF7F0E` + male-CNS `#1F77B4` → **`#BD7B84`** (rose) at equal weights, computed through `66._mix_hex` — never retyped. The pages use a **70 % FAFB + 30 % MCNS** bias of that light mix (`#DA7D69`, picked from a 5 %-step palette on 2026-11-11), **darkened by 20 % of its HSL lightness and raised to 65 % HSL saturation → `#D34D30`**. Heatmaps run white → `#D34D30` on the class's pinned domain; network edges, group legends and support swatches use the same colour. **Empty (zero/none) cells paint `#FAFAFA`** (250,250,250); the plot background stays default so no grey rim shows beyond the boundary cells (Plotly's background rectangle extends a few px past the axes). The transmitter page's identity rule (user, 2026-11-11): FAFB/MCNS agreement keeps the agreed label; a disagreement resolves to the **MCNS label**; an edge whose MCNS call is unknown is labelled **`unknown`**; grey (`no agreement`) only when both volumes are unknown. Its shade, cell values and colour bars show the FAFB+MCNS mean **adjusted ratio** as **one-decimal percentage numbers** — every bar spans **0–20 %** (0.2 in ratio units; 2 of 264 edges exceed 20 % and saturate). The transmitter pages use the article NT palette including the runtime overrides (dopamine `#B41E1E`, serotonin `#B414B4`).

**Per-dataset accessories.** Every FM heatmap has FAFB, MCNS and BANC accessory pages on the same rows/columns, coloured with that dataset's **own theme hue** (`66.THEME_HEX`, never retyped: FAFB `#FF7F0E`, MCNS `#1F77B4`, BANC `#2CA02C`): the class matrix, both hemisphere heatmaps, both I/O heatmaps and both transmitter pages. Values are the dataset's own weights (transmitter accessories: that dataset's majority NT and its own adj. ratio); the BANC pages carry only BANC's supported edges. The `coverage/` per-volume pages are a separate analysis and keep their darkened ramps.

**Transmitter ramps (FM family only).** Every transmitter ramps **RGB 250,250,250 (`#FAFAFA`) → its article NT colour** (user, 2026-11-11, superseding the earlier custom ACh/Glut two-point ramps): ACh `#FFA500`, Glut `#008000`, GABA `#0000FF`, dopamine `#B41E1E`, serotonin `#B414B4`, unknown `#95A5A6`; `no agreement` is flat dark grey in the BANC-free family (the BANC-supported page ramps it from 250,250,250 — see below). The shared `66` page keeps its own saved ramps — this rule lives in the FM families (`160._transmitter_scale`, reused by `149`/`150` for the BANC-supported set).

**Scale defaults.** The three connection-coverage pages open **linear**; the mean bodyId-pair-strength **average** page opens **Log₁₀**; every other FM heatmap opens on √.

## The FM shared set with BANC support (same display grammar)

`data/clock-network-32types/FMshared_BANCsupported/` (`149`/`150`) keeps the **BANC support encoding** — **Greens = BANC supported**, **Oranges = FAFB+MCNS only** on the class / hemisphere / I/O / coverage-average pages, and the transmitter page keeps the **FAFB+MCNS agreement identity** (disagreement/unknown = grey `no agreement`) plus a **dark outline on every BANC-supported edge by presence** (grey no-agreement cells included — the outline marks edge presence, not transmitter agreement). Since 2026-11-12 it shares the BANC-free **display** grammar above: 250,250,250 zero/none cells, dashed group separators, top-down rows, exact cell-edge ranges, no outer frame, the same scale defaults, the per-dataset accessory theme hues (`#FF7F0E` / `#1F77B4` / `#2CA02C`), and the transmitter's one-decimal percentage values on 0–20 % bars with 250→NT ramps. Here the `no agreement` bar also ramps **250,250,250 → grey `#4c4848`** (user, 2026-11-12). The helpers are reused from `160` (`_warm`, `_ds_ramp`, `apply_group_separators`, `apply_scale_default`, `_transmitter_scale`, `_ratio_decimals`) through a lazy load; the no-agreement ramp and the presence outline are `149`-local refinements on top of the shared grammar. The two **collapsed hemisphere network pages** use a different edge grammar (user, 2026-11-12): only pairs with **adj. ratio ≥ 1 %**, **hue = FAFB+MCNS NT consensus (else the MCNS label)**, **line opacity = adj-ratio band** (1–3 % 40 % / 3–5 % 70 % / >5 % 100 %), **solid = BANC supported / dashed = FAFB+MCNS only (FM shared)**. The **transmitter heatmaps** open on the **Adj. Ratio** metric with every cell-style colour bar pinned to **0–0.20 (20 %)**; their bars carry short vertical names (ACh, GABA, Glut, 5-HT, DA, unclear) and only the rightmost keeps tick labels when every bar shares the range. The same 90°-name, equal-height, rightmost-only-tick layout applies to every multi-colour FM heatmap (the class, hemisphere and I/O Greens+Oranges pairs). the **synapse heatmaps'** colour bars close on the next round hundred (0–100, 0–200, …). The **resolved-relay adj variant** (`clock_one_interlayer_resolved_relay_adj1pct_network.html`, `255`, user 2026-11-13) applies that same adj-ratio ladder to the resolved relay **hops** and keeps only **complete clock → one relay → clock connections** (a route survives only when both its hops clear mean adj. ratio **> 1 %**; 19 of 65 routes, 30 edges), opacity **1–3 % 40 % / 3–5 % 70 % / >5 % 100 %**, NT hue and solid/dashed BANC direct support unchanged; the legend reads **Adj. ratio (1 % floor)** in place of the strength ladder, and types/relays left without a surviving route are not drawn.

## Transmitter colours (article palette)

The clock-path networks and the direct clock I/O networks use the article
transmitter palette from `data/clock-paths/CRITERIA.md` §6. It is the
authoritative NT scheme for the article figures:

| transmitter | hex | reads as |
| --- | --- | --- |
| acetylcholine | `#FFA500` | orange |
| GABA | `#0000FF` | blue |
| glutamate | `#008000` | green |
| serotonin (5-HT) | `#B414B4` | purple |
| dopamine (DA) | `#B41E1E` | red |
| octopamine (OA) | `#800080` | purple |
| histamine | `#00FFFF` | cyan |
| no consensus | `#95A5A6` | grey |

`analysis/86_merged_conserved_network.py::apply_nt_palette()` sets the two
article overrides at runtime — dopamine `#B41E1E` (VisPath default `#FF0000`)
and serotonin `#B414B4` (VisPath default `#FFD700`); the other five already
match the backend. Use these hexes for every clock-path or clock-I/O network;
the backend defaults are only what an un-overridden page shows.

**Edge grammar.** An edge takes the **presynaptic type's** NT consensus:
the partner type for an input, the clock type for an output. Shared and
conserved pages require **>=2 agreeing volumes** (shared: FAFB+MCNS, plus BANC
when it supports the edge; conserved: all three); otherwise the edge is the
no-consensus grey. On FAFB+MCNS shared pages, BANC-supported edges are solid
and BANC-absent edges dashed; the support legend is a separate group.
The implementation follows that rule literally: a BANC-supported edge votes
with FAFB, MCNS and BANC; a BANC-absent edge votes with FAFB and MCNS only.

**Endpoint fills.** On every current clock-path page the queried endpoint type carries
a flat fill and the clock nodes keep their recorded palette: an **input**
source (module/photo type) is `#5096e6` at 0.8 fill opacity; an **output**
target (module type) is `#b43030` at 0.8 fill opacity; relays stay grey. The
32-type pages use the class-hue network fills below; the 21-type pages use
their 21-type palette. Implemented in `analysis/86_merged_conserved_network.py`
(`render_network` endpoint override + the page-side 0.8 opacity pass).

**Edge opacity is page-threshold specific** (the `pct1`, `pct3`, `pct5` file
names say which ladder applies; the 2 % visceral page uses the `pct1` ladder):

| page gate | 0.3 | 0.6 | 1.0 |
| --- | --- | --- | --- |
| `pct1` | 1–5 % | 5–10 % | >10 % |
| `pct3` | 3–5 % | 5–10 % | >10 % |
| `pct5` | 5–10 % | 10–20 % | >20 % |

The in-canvas opacity legend is built from the same ladder
(`analysis/86_merged_conserved_network.py::set_alpha_rules`).

## Canonical 32-type palette

`data/clock_validated_32types/type32_palette.csv` is the canonical type
palette. It is used by the 32-layer tree scenes; the 32-type similarity matrices
use the white→theme ramps below, not these per-type hues. The type order is
`docs/type_order.md`; counts are in
`data/clock_validated_32types/combined_32types_per-dataset.csv`.

| order | type32 | family | hex |
| ---: | --- | --- | --- |
| 1 | `l-LNv` | non-DN3 | `#1f77b4` |
| 2 | `s-LNv` | non-DN3 | `#88addd` |
| 3 | `5th-LNv` | non-DN3 | `#ff7f0e` |
| 4 | `LNd_CRY+_ITP+` | non-DN3 | `#ffb266` |
| 5 | `LNd_CRY+` | non-DN3 | `#2ca02c` |
| 6 | `LNd_CRY-` | non-DN3 | `#95de87` |
| 7 | `LPN` | non-DN3 | `#d62728` |
| 8 | `DN1a` | non-DN3 | `#ff6966` |
| 9 | `DN1pA` | non-DN3 | `#9556ce` |
| 10 | `DN1pB` | non-DN3 | `#b888dd` |
| 11 | `DN1pC` | non-DN3 | `#a74430` |
| 12 | `DN1pD` | non-DN3 | `#da8e7e` |
| 13 | `DN1pE` | non-DN3 | `#e377c2` |
| 14 | `DN2` | non-DN3 | `#f075aa` |
| 15 | `l-CPDN3` | DN3 | `#e7ba52` |
| 16 | `APDN3a` | APDN3 | `#B2182B` |
| 17 | `APDN3b` | APDN3 | `#D01C8B` |
| 18 | `APDN3c` | APDN3 | `#F46D43` |
| 19 | `APDN3d` | APDN3 | `#762A83` |
| 20 | `s-CPDN3a1` | s-CPDN3 | `#17becf` |
| 21 | `s-CPDN3a2` | s-CPDN3 | `#1F8A9E` |
| 22 | `s-CPDN3ab1` | s-CPDN3 | `#282b8a` |
| 23 | `s-CPDN3b1` | s-CPDN3 | `#373abe` |
| 24 | `s-CPDN3bd1` | s-CPDN3 | `#676ad3` |
| 25 | `s-CPDN3c1` | s-CPDN3 | `#888bdd` |
| 26 | `s-CPDN3c2` | s-CPDN3 | `#98bd37` |
| 27 | `s-CPDN3cd1` | s-CPDN3 | `#688a28` |
| 28 | `s-CPDN3d1` | s-CPDN3 | `#009E73` |
| 29 | `s-CPDN3d2` | s-CPDN3 | `#b7d367` |
| 30 | `s-CPDN3d3` | s-CPDN3 | `#4F7A1A` |
| 31 | `s-CPDN3e1` | s-CPDN3 | `#926f2b` |
| 32 | `s-CPDN3e2` | s-CPDN3 | `#bf9f37` |

The 2026-10-28 d shift renamed the groups but **kept each group's colour**:
`d1` is the old `d3` teal `#009E73`, `d2` the old `d1` `#b7D367`, and `d3` the
old `d2` `#4F7A1A`. Do not infer a colour from the old label; the CSV is the
authority. `d1` is the old extra group, `d2` the old d1 group, `d3` the old d2
group (BANC d3 is the singleton).

## 32-type network node fills (class hue slots)

The 32-type **network** pages (`analysis/145`–`149`, including `FMshared`) do
**not** fill clock nodes with the canonical `type32_palette.csv` hexes.
`analysis/_clock_network_32types_support.py::normalized_clock_colors()`
generates the fill palette; call it, never retype these hexes into a script.
The scheme (user directive, 2026-10-30):

- **Eleven hue slots** at 360/11° (32.73° apart), anchored on the
  `5th-LNv` + `LNd_CRY+_ITP+` class's production mean hue (≈29°, orange).
- **Five classes** share one slot and step **3°** between members in
  `TYPE32` order:
  1. `5th-LNv`, `LNd_CRY+_ITP+`
  2. other LNd: `LNd_CRY+`, `LNd_CRY-`
  3. DN1p: `DN1pA`–`DN1pE`
  4. s-CPDN3: the thirteen `s-CPDN3*` labels
  5. APDN3: `APDN3a`–`APDN3d`
- **Every other type is its own slot**: `l-LNv`, `s-LNv`, `LPN`, `DN1a`,
  `DN2`, `l-CPDN3`. Those single-type slots are **interleaved between the
  classes** — DN1p, s-CPDN3 and APDN3 each have a single-type neighbour on
  both sides and clear **>40°** of hue from each other.
- Flat tone: saturation **0.336** (half the 32-colour mean 0.6728),
  lightness **0.625** (1.20× the mean 0.5209). Relay/partner nodes stay
  grey `#E6E6E6`.

Current render (8-bit rounding; hue is the rendered hex's hue):

| order | type32 | class | slot | fill hex | hue |
| ---: | --- | --- | ---: | --- | ---: |
| 1 | `l-LNv` | single | 3 | `#9bc07f` | 94.2° |
| 2 | `s-LNv` | single | 5 | `#7fc0aa` | 159.7° |
| 3 | `5th-LNv` | 5th-LNv + LNd_CRY+_ITP+ | 1 | `#c09d7f` | 27.7° |
| 4 | `LNd_CRY+_ITP+` | 5th-LNv + LNd_CRY+_ITP+ | 1 | `#c0a07f` | 30.5° |
| 5 | `LNd_CRY+` | other LNd | 2 | `#bfc07f` | 60.9° |
| 6 | `LNd_CRY-` | other LNd | 2 | `#bcc07f` | 63.7° |
| 7 | `LPN` | single | 7 | `#7f8fc0` | 225.2° |
| 8 | `DN1a` | single | 9 | `#b67fc0` | 290.8° |
| 9 | `DN1pA` | DN1p | 4 | `#7fc080` | 120.9° |
| 10 | `DN1pB` | DN1p | 4 | `#7fc084` | 124.6° |
| 11 | `DN1pC` | DN1p | 4 | `#7fc087` | 127.4° |
| 12 | `DN1pD` | DN1p | 4 | `#7fc08a` | 130.2° |
| 13 | `DN1pE` | DN1p | 4 | `#7fc08d` | 132.9° |
| 14 | `DN2` | single | 10 | `#c07fa6` | 324.0° |
| 15 | `l-CPDN3` | single | 11 | `#c07f83` | 356.3° |
| 16 | `APDN3a` | APDN3 | 8 | `#8e7fc0` | 253.8° |
| 17 | `APDN3b` | APDN3 | 8 | `#917fc0` | 256.6° |
| 18 | `APDN3c` | APDN3 | 8 | `#947fc0` | 259.4° |
| 19 | `APDN3d` | APDN3 | 8 | `#977fc0` | 262.2° |
| 20 | `s-CPDN3a1` | s-CPDN3 | 6 | `#7fc0ba` | 174.5° |
| 21 | `s-CPDN3a2` | s-CPDN3 | 6 | `#7fc0bd` | 177.2° |
| 22 | `s-CPDN3ab1` | s-CPDN3 | 6 | `#7fbfc0` | 180.9° |
| 23 | `s-CPDN3b1` | s-CPDN3 | 6 | `#7fbcc0` | 183.7° |
| 24 | `s-CPDN3bd1` | s-CPDN3 | 6 | `#7fb8c0` | 187.4° |
| 25 | `s-CPDN3c1` | s-CPDN3 | 6 | `#7fb5c0` | 190.2° |
| 26 | `s-CPDN3c2` | s-CPDN3 | 6 | `#7fb2c0` | 192.9° |
| 27 | `s-CPDN3cd1` | s-CPDN3 | 6 | `#7fafc0` | 195.7° |
| 28 | `s-CPDN3d1` | s-CPDN3 | 6 | `#7facc0` | 198.5° |
| 29 | `s-CPDN3d2` | s-CPDN3 | 6 | `#7fa8c0` | 202.2° |
| 30 | `s-CPDN3d3` | s-CPDN3 | 6 | `#7fa5c0` | 204.9° |
| 31 | `s-CPDN3e1` | s-CPDN3 | 6 | `#7fa2c0` | 207.7° |
| 32 | `s-CPDN3e2` | s-CPDN3 | 6 | `#7f9fc0` | 210.5° |

Slot numbers follow `HUE_SLOTS` (classes at 1/2/4/6/8, single types filling
3/5/7/9/10/11). Target values are S **0.336** / L **0.625**; the hexes round
to S 0.340 / L 0.626, so do not test exact HSL values on the rendered hex —
regenerate through the helper and compare membership.

**Scope.** These fills appear only on clock nodes of the 32-type **network**
pages. Metric heatmaps and matrices keep their white→theme ramps and the
BANC-support Greens/Oranges classes; relay-class/partner nodes are grey.
Earlier 32-type network passes (S-only 0.673; flat S 0.673 / L 0.521; the
0.538 "normalize then −20 %" variant) are superseded and archived in
`archive/2026-10-30_superseded-node-color-normalization/`. The 21-type lane's
own page-1 and hemisphere fills are documented below and are unaffected.

## The 21-type plate/network lane

The article plate and the 21-type network pages still use the original 21
types. This list is **not** the canonical 32-type taxonomy above.

`5th-LNv`, `APDN3`, `DN1a`, `DN1pA`, `DN1pB`, `DN1pC`, `DN1pD`, `DN1pE`, `DN2`,
`LNd_CRY+`, `LNd_CRY+_ITP+`, `LNd_CRY-`, `LPN`, `l-CPDN3`, `l-LNv`,
`s-CPDN3A`, `s-CPDN3B`, `s-CPDN3C`, `s-CPDN3D`, `s-CPDN3E`, `s-LNv`.

Their order on the page (and in every 21-type matrix) is the 21-type table in
`docs/type_order.md`; their plate membership counts are `242 FAFB / 245
male-CNS / 198 BANC`.

## Conservation classes

On the conservation page the hue family says how many volumes carry the edge,
and the shade says how strong it is, on one shared **0–800 synapse** domain
where 0 is pure white:

| class | how many volumes | colormap (embedded Plotly ramp) |
| --- | --- | --- |
| `1` unique | exactly one | **Greys** (white → black) |
| `2` shared | any two | **Greens** (white → `#00441b`) |
| `3` conserved | all three | **Oranges** (white → `#7f2704`) |
| `0 none` | none | pure white `#FFFFFF` |

Each class has its own colourbar; every ramp starts at `#ffffff` (Plotly's
Oranges/Greens open on a near-white, so the first stop is pinned) and every bar's
Min/Max can be re-ranged on the page.

## The colour mixer

The mixer page names the **exact set** of carrying volumes and mixes their theme
hues as **light** (linear-RGB average, not sRGB pigment averaging):

| set | hex | reads as |
| --- | --- | --- |
| FAFB | `#FF7F0E` | orange |
| male-CNS | `#1F77B4` | blue |
| BANC | `#2CA02C` | green |
| FAFB + male-CNS | `#BD7B84` | rose |
| FAFB + BANC | `#BE9120` | golden |
| male-CNS + BANC | `#268D87` | teal |
| all three | `#9F8970` | warm taupe |
| none | `#FFFFFF` | white |

Averaged, not summed: summing three lights clips the trio to white. The values
are averaged in linear RGB so a pair keeps a hue instead of turning taupe.

## Per-volume transmitter ramps

The three `clock_network_<volume>_transmitter` pages use the volume's theme hue
as the **zero** of every ramp and the transmitter's hue as its top:
`[theme at 0, NT at 800]`. So an absent cell (0) is the volume's own colour, a
weak edge is a tint of it, and a strong edge reaches its transmitter. The
transmitter ends are the backend `NT_COLORS` hues (the VisPath defaults
listed under "Other colours"), not the article dopamine/serotonin overrides;
`unknown` (grey) also covers edges below the ≥3 floor that have no bodyId
call, and `mixed` (light grey) a tie among a type-edge's known calls.

## Hemisphere classes (`69`, 21-type network lane)

The eight hemisphere **heatmaps** — per class the all-three conserved set plus
each volume's own conserved set — use one hue per hemisphere class, distinct
from the dataset themes and the transmitter palette, and one shared domain per
class (ipsi 0–425, contra 0–200 synapses). **Exception (2026-10-30/31):** the six
per-volume pages (ipsi and contra) fill white → the **dataset theme hue** and pin the
colormap to BANC 0–100 / FAFB 0–300 / MCNS 0–400, with √ scale, values on,
0 hidden, 8 px labels and square cells; the consensus and contra pages keep
the class hue and shared domain. Because the three volume pages of a
class share that ramp, each page's row/column names carry the volume's theme
hue instead (`04.BRAIN_MESH_HEX`, imported):

| class | hex | name |
| --- | --- | --- |
| ipsilateral (L→L & R→R) | `#2F6C8E` | steel blue |
| contralateral (L→R & R→L) | `#B4553D` | terracotta |

| volume (axis names only) | hex |
| --- | --- |
| FAFB | `#FF7F0E` |
| male-CNS | `#1F77B4` |
| BANC | `#2CA02C` |

The **42-node network** groups its edges by the four directions, each with its
own hue and a footer legend:

| group | hex | name |
| --- | --- | --- |
| L-L | `#2F6C8E` | steel blue |
| R-R | `#7FB3D5` | light steel blue |
| R-L | `#B4553D` | terracotta |
| L-R | `#E8A07F` | light terracotta |

Its **nodes** are filled with the per-type colours of plate page 1 (next
section), not the structural role colours.

## Per-type colours on the 21-type plate page 1

These are the **21-type plate/network colours**, not the canonical 32-type
palette above. Page 1 of `figures/type_mapper-clock_profile_plate_banc03.pptx`
is rendered from `user_data/clock_neuron_palette.csv` (04's curated palette;
its sha1 is recorded in the render parameters). The hemisphere networks use
the same hues for `type[L]` / `type[R]`, with their saturation and lightness
set to 0.80×/1.21× the mean and the close hues re-spaced, as the third column
below describes.

| type | page-1 hex | network fill (S/L-normalized) | family |
| --- | --- | --- | --- |
| `l-LNv` | `#aec7e8` | `#94b2d8` | LNv |
| `s-LNv` | `#1f77b4` | `#94bcd8` | LNv |
| `5th-LNv` | `#ffbb78` | `#d8c094` | 5th-LNv + LNd_CRY+_ITP+ |
| `LNd_CRY+_ITP+` | `#ff7f0e` | `#d8b794` | 5th-LNv + LNd_CRY+_ITP+ |
| `LNd_CRY+` | `#ff9896` | `#d89c94` | LNd_CRY |
| `LNd_CRY-` | `#d62728` | `#d8949f` | LNd_CRY |
| `LPN` | `#9467bd` | `#b394d8` | single |
| `DN1a` | `#c5b0d5` | `#bd94d8` | single |
| `DN1pA` | `#f7b6d2` | `#d894b2` | DN1p |
| `DN1pB` | `#e377c2` | `#d894c3` | DN1p |
| `DN1pC` | `#8c564b` | `#d8ae94` | DN1p |
| `DN1pD` | `#c49c94` | `#d8a594` | DN1p |
| `DN1pE` | `#7f7f7f` | `#d89496` | DN1p |
| `DN2` | `#393b79` | `#9497d8` | single |
| `APDN3` | `#9edae5` | `#94c8d8` | CPDN3 |
| `l-CPDN3` | `#17becf` | `#94d2d8` | CPDN3 |
| `s-CPDN3A` | `#98df8a` | `#a0d894` | CPDN3 |
| `s-CPDN3B` | `#2ca02c` | `#94d894` | CPDN3 |
| `s-CPDN3C` | `#70883a` | `#c3d894` | CPDN3 |
| `s-CPDN3D` | `#dbdb8d` | `#d8d194` | CPDN3 |
| `s-CPDN3E` | `#bcbd22` | `#d5d894` | CPDN3 |

**The third column is only for the three hemisphere-network pages**
(`clock_hemisphere_conserved_all_42node_network.html` and the ipsi/contra
pages). Their fills keep each type's page-1 **hue** except the close groups;
saturation is **0.80× the 21-colour mean** and lightness **1.21× the mean**
(S 0.581016 → **0.464813**, L 0.590570 → **0.714590**; v18 sat at 1.10×,
this adds the user's further +10%). Twelve types whose page-1 hues sat
within 4° of a neighbour are re-spaced to a **≥7° rendered separation**
(8° targets absorb 8-bit rounding):

| type | page-1 hue → target |
| --- | --- |
| `LNd_CRY-` | 359.7° → 351° |
| `DN1pE` | 0.0° → 359° |
| `LNd_CRY+` | 1.1° → 7° |
| `DN1pD` | 10.0° → 15° |
| `DN1pC` | 10.2° → 23° |
| `LNd_CRY+_ITP+` | 28.1° → 31° |
| `5th-LNv` | 29.8° → 39° |
| `s-CPDN3D` | 60.0° → 54° |
| `s-CPDN3E` | 60.4° → 63° |
| `LPN` | 271.4° → 267° |
| `DN1a` | 274.1° → 276° |
| `APDN3` | 189.3° → 194° |

`l-CPDN3` keeps 185.5°. The rendered fills are **21 distinct colours** with a
minimum hue gap of **7.94°**. Every other figure keeps the raw page-1 hexes.

Heatmaps run **white at 0 → class hue at the pinned domain** (ceil of the
maximum mean conserved strength to 25); networks draw the same edges in the
class hue with widths by the same mean.

## Custom profiling-figure ramps (`73`)

The custom heatmaps in `data/profiling_and_comparison/figures/` (three
21-type type-average Jaccard pages and three APDN3 + s-CPDN3A-E bodyId
Jaccard pages) use one ramp per volume (the canonical 32-type similarity pages
reuse the same three blended tops through `M73._blend_linear`; the `73` pages
are the 21-type profiling lane):

| volume | theme (`BRAIN_MESH_HEX`) | blended top |
| --- | --- | --- |
| FAFB | `#FF7F0E` | `#F07310` |
| male-CNS | `#1F77B4` | `#536CA3` |
| BANC | `#2CA02C` | `#579128` |

Each top is **80% of the dataset theme + 20% of the Jaccard red**, blended in
**linear RGB**, not in sRGB. The protocol is `_blend_linear` in
`analysis/73_custom_figures.py`: convert each sRGB channel to linear
(`c/12.92` below 0.04045, otherwise `((c+0.055)/1.055)**2.4`), average
`0.8*theme + 0.2*red` per channel, then convert back to sRGB. The Jaccard red
is the last stop of `report_kit.REPORT_POSITIVE_COLORSCALE` (`#a50f15`),
imported rather than retyped; the theme hexes are imported from
`BRAIN_MESH_HEX` (04).

The ramp is **white at 0 → the blended top at 1**, on a fixed 0–1 domain with
`.1f` colorbar ticks; the colorbar label is “Jaccard (type-average bodyIds)”
or “Jaccard (bodyId)”. The bodyId pages show the matrix in canonical
APDN3 → E order with a reversed y-axis (APDN3 at the top), and their visible
label button toggles the six type labels.

The floor-plot **method colours** are outside the three dataset theme families,
use no red, and sit at **70% of their HSL saturation**:
jaccard `#C9A227` (muted yellow-gold), rank_union
`#9374B0` (muted purple), vector_v2 `#33A7B3` (muted cyan). NBLAST is still
scored in the tables but is omitted from the plots, so it has no plotted slot.
Their left-to-right order within a k is jaccard → rank_union → vector_v2;
definitions live in `analysis/71_floor_separation_tests.py` (`METHODS` and
`PLOT_METHODS`) and are reused by 73. The violin packs the three plotted
methods within ±0.17 of k, leaving the space between k values.

## Transmitter page custom ramps

The transmitter heatmap uses the user's saved UI colormaps rather than the
plain NT palette: **glutamate** `#8accff` → `#32d262`, **acetylcholine**
`#ffe229` → `#ff5005`, and the **no agreement** its own standalone grey bar (both endpoints `#4c4848`;
editable in the Cell style panel, with a `#1A1A1A` 2 px outline on
exactly-two-dataset agreement). The article palette above is
the palette for the clock-path and direct-I/O networks; the per-volume
transmitter pages keep their own ramps.

## Other colours you may see

- The **VisPath backend defaults** (`vispath.vispath.NT_COLORS`, imported, not
  retyped) are glutamate `#008000`, acetylcholine `#FFA500`, GABA `#0000FF`,
  dopamine `#FF0000`, serotonin `#FFD700`, octopamine `#800080`, histamine
  `#00FFFF`, unknown `#95A5A6`. They are **not** the article palette above:
  clock-path and direct-I/O pages call `apply_nt_palette()` and use dopamine
  `#B41E1E` / serotonin `#B414B4`. The transmitter heatmap described here is
  a separate conserved-in-3 page; it colours its cells by the
  **FAFB + male-CNS** majority vote (unknown/unclear dropped; an abstention lets
  the other decide), and each class is a **two-point ramp from white at 0 to its
  colour at 800**, so the shade carries synapse strength: glutamate (75) and
  acetylcholine (22), `#7F7F7F` for **disagreed** (the pair names different
  transmitters, 19), `#95A5A6` for **unknown** (1). **BANC's disagreement is the outline**: a black border on the
  23 cells whose known BANC majority differs from the pair's colour (22 dopamine
  vs acetylcholine); a BANC abstention or tie is not a disagreement.
- The default metric colormap on any page without a style field is Plotly
  `Greens` (the page's Color dropdown can change it).
