# `color_guide.md` — the colour language of the clock figures

The figure family has **two clock-type palettes**: the canonical 32-type
palette used by `data/clock_validated_32types/` and the older 21-type plate /
network palette. The dataset theme colours and conservation classes are common
to both. Everything else (a value ramp's endpoints) is adjustable on the page.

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

Per-volume heatmaps use a two-point ramp from **white at 0** to that hue at 800.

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
| 26 | `s-CPDN3cd1` | s-CPDN3 | `#688a28` |
| 27 | `s-CPDN3cd2` | s-CPDN3 | `#98bd37` |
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
transmitter ends are the same `NT_COLORS` hues as above; `unknown` (grey) also
covers edges below the ≥3 floor that have no bodyId call, and `mixed` (light
grey) a tie among a type-edge's known calls.

## Hemisphere classes (`69`, 21-type network lane)

The eight hemisphere **heatmaps** — per class the all-three conserved set plus
each volume's own conserved set — use one hue per hemisphere class, distinct
from the dataset themes and the transmitter palette, and one shared domain per
class (ipsi 0–425, contra 0–200 synapses). Because the three volume pages of a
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
exactly-two-dataset agreement). The canonical NT
hues above remain the palette for the per-volume transmitter pages.

## Other colours you may see

- The transmitter page uses the backend's **network transmitter palette**
  (`vispath.vispath.NT_COLORS`, imported, not retyped): glutamate `#008000`,
  acetylcholine `#FFA500`, GABA `#0000FF`, dopamine `#FF0000`, serotonin
  `#FFD700`, octopamine `#800080`, histamine `#00FFFF`, unknown `#95A5A6`.
  That page shows only the **conserved-in-3** edges and colours them by the
  **FAFB + male-CNS** majority vote (unknown/unclear dropped; an abstention lets
  the other decide), and each class is a **two-point ramp from white at 0 to its
  colour at 800**, so the shade carries synapse strength: glutamate (75) and
  acetylcholine (22), `#7F7F7F` for **disagreed** (the pair names different
  transmitters, 19), `#95A5A6` for **unknown** (1). **BANC's disagreement is the outline**: a black border on the
  23 cells whose known BANC majority differs from the pair's colour (22 dopamine
  vs acetylcholine); a BANC abstention or tie is not a disagreement.
- The default metric colormap on any page without a style field is Plotly
  `Greens` (the page's Color dropdown can change it).
