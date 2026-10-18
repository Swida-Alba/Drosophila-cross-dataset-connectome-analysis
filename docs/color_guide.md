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

The two all-three conserved pages use one hue per hemisphere class, distinct
from the dataset themes and the transmitter palette:

| class | hex | name |
| --- | --- | --- |
| ipsilateral (L→L & R→R) | `#2F6C8E` | steel blue |
| contralateral (L→R & R→L) | `#B4553D` | terracotta |

Heatmaps run **white at 0 → class hue at the pinned domain** (ceil of the
maximum mean conserved strength to 25); networks draw the same edges in the
class hue with widths by the same mean.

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
