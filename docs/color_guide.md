# `color_guide.md` — the colour language of the clock figures

Two things are fixed across the figure family and should be reused by anything
added later: the **dataset theme colours** and the **conservation classes**.
Everything else (a value ramp's endpoints) is adjustable on the page.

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

## The 21 clock types the plate shows

`5th-LNv`, `APDN3`, `DN1a`, `DN1pA`, `DN1pB`, `DN1pC`, `DN1pD`, `DN1pE`, `DN2`,
`LNd_CRY+`, `LNd_CRY+_ITP+`, `LNd_CRY-`, `LPN`, `l-CPDN3`, `l-LNv`,
`s-CPDN3A`, `s-CPDN3B`, `s-CPDN3C`, `s-CPDN3D`, `s-CPDN3E`, `s-LNv`.

Their order on the page (and in every matrix) is `docs/type_order.md`; their
membership counts are on the plate (`242 FAFB / 245 male-CNS / 198 BANC`).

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

## Hemisphere classes (`69`)

The two all-three conserved **heatmaps** use one hue per hemisphere class,
distinct from the dataset themes and the transmitter palette:

| class | hex | name |
| --- | --- | --- |
| ipsilateral (L→L & R→R) | `#2F6C8E` | steel blue |
| contralateral (L→R & R→L) | `#B4553D` | terracotta |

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

## Per-type colours on plate page 1

Page 1 of `figures/type_mapper-clock_profile_plate_banc03.pptx` is rendered from
`user_data/clock_neuron_palette.csv` (04's curated palette; its sha1 is recorded
in the render parameters). The hemisphere networks use the same hues for
`type[L]` / `type[R]`, with their saturation and lightness set to 0.80×/1.10× the mean as
the third column below describes.

| type | page-1 hex | network fill (S/L-normalized) | family |
| --- | --- | --- | --- |
| `l-LNv` | `#aec7e8` | `#7ca0cf` | LNv |
| `s-LNv` | `#1f77b4` | `#7cadcf` | LNv |
| `5th-LNv` | `#ffbb78` | `#cfa57c` | 5th-LNv + LNd_CRY+_ITP+ |
| `LNd_CRY+_ITP+` | `#ff7f0e` | `#cfa37c` | 5th-LNv + LNd_CRY+_ITP+ |
| `LNd_CRY+` | `#ff9896` | `#cf7e7c` | LNd_CRY |
| `LNd_CRY-` | `#d62728` | `#cf7c7d` | LNd_CRY |
| `LPN` | `#9467bd` | `#a87ccf` | single |
| `DN1a` | `#c5b0d5` | `#ab7ccf` | single |
| `DN1pA` | `#f7b6d2` | `#cf7ca0` | DN1p |
| `DN1pB` | `#e377c2` | `#cf7cb6` | DN1p |
| `DN1pC` | `#8c564b` | `#cf8a7c` | DN1p |
| `DN1pD` | `#c49c94` | `#cf8a7c` | DN1p |
| `DN1pE` | `#7f7f7f` | `#cf7c7c` | DN1p |
| `DN2` | `#393b79` | `#7c7fcf` | single |
| `APDN3` | `#9edae5` | `#7cc2cf` | CPDN3 |
| `l-CPDN3` | `#17becf` | `#7cc8cf` | CPDN3 |
| `s-CPDN3A` | `#98df8a` | `#8acf7c` | CPDN3 |
| `s-CPDN3B` | `#2ca02c` | `#7ccf7c` | CPDN3 |
| `s-CPDN3C` | `#70883a` | `#b6cf7c` | CPDN3 |
| `s-CPDN3D` | `#dbdb8d` | `#cfcf7c` | CPDN3 |
| `s-CPDN3E` | `#bcbd22` | `#cfcf7c` | CPDN3 |

**The third column is only for the three hemisphere-network pages**
(`clock_hemisphere_conserved_all_42node_network.html` and the ipsi/contra
pages). Their fills keep each type's page-1 **hue**; saturation is **0.80× the
21-colour mean** and lightness **1.10× the mean** (S 0.581016 → **0.464813**,
L 0.590570 → **0.649627**; the raw palette spans S 0.00–1.00, L 0.35–0.84).
Because only H survives, two pairs share a fill: **DN1pC = DN1pD `#cf8a7c`**
(their page-1 colours have the same hue) and **s-CPDN3D = s-CPDN3E `#cfcf7c`**
(0.4° apart, collapsed by rounding). The nearest remaining groups are within
2° of hue (5th-LNv / LNd_CRY+_ITP+ 1.6°, LNd_CRY+ / LNd_CRY- 1.4°,
LNd_CRY- / DN1pE 0.3°, DN1pE / LNd_CRY+ 1.1°); labels are the identifying cue.
Every other figure keeps the raw page-1 hexes.

Heatmaps run **white at 0 → class hue at the pinned domain** (ceil of the
maximum mean conserved strength to 25); networks draw the same edges in the
class hue with widths by the same mean.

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
