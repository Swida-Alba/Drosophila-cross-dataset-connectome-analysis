# 2026-10-08 — `48`: the four validated male-CNS types as ONE type-level list, weighted by neuron count

**Question.** "Write a simple version of the MCNS validation edge list mapping, without the
intermediate bodyIds, and use the neuron count as weight — a simple MCNS type to FAFB type. Write
the `SMP227`, `5thsLNv_LNd6`, `CB4091`, `SMP217` together in one list, one visualization." The user
also fixed the expectation for the double-claim population: it follows
`MCNS_validated_245.csv`, so **2 → `5th-LNv` and 2 → `LNd_CRY+_ITP+`** — which is what `47` and the
table already say, and gate 4 below re-measures it rather than trusting the agreement.

**Script.**

```
python analysis/48_mcns_type_level_network.py --stamp 20261008_235900
python analysis/44_export_network_backups.py            # the whole family set, now seven views
```

**Versions.** `male-cns:v1.0` and `flywire_FAFB_v783`; DROCAT `86032f3`, **`drocat_dirty: true`** →
a working figure, not a quotable one (§5). The backup run that followed landed on a clean
`acaf300`, which grades the backups but not the pixels.

## The list: 7 edges / 10 nodes / 36 neurons

| MCNS type | FAFB letter | weight | how it settled |
| --- | --- | --- | --- |
| `5thsLNv_LNd6` | `5th-LNv` | 2 | `curated` ×2 (both letters named for all four neurons) |
| `5thsLNv_LNd6` | `LNd_CRY+_ITP+` | 2 | `curated` ×2 |
| `SMP217` | `s-CPDN3A` | 6 | `curated` ×6 — `24`'s window allocation |
| `SMP227` | `s-CPDN3B` | 3 | `mapper_unique` ×2 + `curated` ×1 |
| `SMP227` | `s-CPDN3D` | 3 | `curated` ×3 |
| `CB4091` | `s-CPDN3C` | 14 | `curated` ×14 — allocation |
| `CB4091` | `s-CPDN3D` | 6 | `curated` ×6 — allocation |

Sum of weights = 36 = the distinct bodyIds in the four populations, and the basis census is
**9 `claimed` + 1 `pooled` + 26 `route_added`**. `26`'s claim count was re-measured at 204 after the
derivation, so the figure cannot be captioned "the mapping maps 36 neurons": ten of them are the
mapping's, twenty-six are `24`'s window rule to neurons no FAFB clock flow reaches at all (§9). That
split is per edge in `edge info` — one ink class, the user's choice — and the hover's unit label
reads `neuron(s)` rather than `edge(s)`, which `41.render_network` now takes as a parameter.

## What the weight changed in the family, and what the gates caught

**The renderer's "linear" is not proportional.** The user chose linear over the style file's
`log_e`, so the first cut authored `edgeWidthScale: linear` and predicted widths from
`calculateEdgeWidth` (`max(0.5, base*(0.3+2·normalised))`). **Its own gate refused**, because that is
not the function that runs on load: `updateEdgeWidths`
(vispath.py:11088-11097) applies
`width = mapData(scaled_width, minScaled, maxScaled, 0.2·edgeWidth, edgeWidth)` where for every
non-log method `minScaled`/`maxScaled` are **the data's own min and max**. Measured on this graph:
14 → 3.0 px, 6 → 1.4, 3 → 0.8, 2 → 0.6 px. So the smallest weight in the figure always paints the
floor whatever its value — the ink encodes *rank*, and adding a 1-neuron pair would move every other
edge. `log_e` is the opposite failure: its range is fixed for weights 1..10000, compressing 14:2
neurons into 1.31:0.88 px.

The figure therefore authors the width itself, per edge, as a cytoscape **style bypass** in the
baked state's `edgeGeometry` — the same field that carries the mapping graph's hand-set node widths
(50/55/75 px) through `44`'s backup — at `5 px × weight / max(weight)`:
**14 → 5.0, 6 → 2.14, 3 → 1.07, 2 → 0.71 px**, and the gate asserts both that each painted width
equals its authored one within 0.05 px *and* that the ink ratio between the smallest and largest
edge equals the count ratio (measured 7.00 against 7.00). Widths are keyed by **rendered endpoints**,
not list order, for the reason `47` recorded: vispath reorders the edges it draws.

**A size check cannot see a label — not even an edge's.** With the letters in the curated plate
order, `SMP227 → s-CPDN3D` and `CB4091 → s-CPDN3C` cross, and their midpoints are at
**exactly the same point** (y = 180 for both, from the authored positions), so the printed `14` and
`3` rendered as one glyph. Widening the row pitch did nothing, because the coincidence is structural
rather than marginal. The layout now staggers the type column by `MCNS_STAGGER_DX` = 40 px in x, and
`label_clearance_hits()` refuses any two edge-label midpoints that come within 20 px on **both**
axes — so the numbers are gated, like `46`'s node labels, rather than noticed in a screenshot. The
crossing itself stays: it is what the bipartite graph forces given the plate order, and the order is
curated data.

## Gates

1. the four subjects exist in `26` with the row counts this list claims (20/6/6/4 = 36) and no
   bodyId appears under two of them;
2. every row's `settled_type` is re-derived through `16.settled_type()` and must equal the published
   column — the census is the table's own;
3. every letter ∈ §0, re-derived from the index;
4. the three bodyId-level figures agree: `SMP227`'s 3/3 is `41.read_rows()`'s settlement and the
   same six ids; `5thsLNv_LNd6`'s 2/2 is `47.read_rows()`'s claim census; and `42`'s filed
   neuron→letter rows match `26` neuron for neuron on the 26 allocated ones;
5. the basis of each edge comes from the columns (mapper-side: non-empty `fafb_mapped_type`
   containing the letter, status `claimed`/`pooled`; allocated: empty `fafb_mapped_type`, empty
   `match_annotation`, status `route_added`), and `26`'s claims re-measured at 204;
6. each weight = the distinct bodyIds behind that pair, weights sum to 36, and they are not all 1 —
   which is what makes gate 8 load-bearing rather than decorative;
7. no label is both a male-CNS type and a FAFB letter (a node id IS the painted label);
8. painted width == authored width per edge within 0.05 px, monotone, and proportional by ratio;
9. the gap clears the widest label (measured: `LNd_CRY+_ITP+` = 62.1 px against a 330 px column
   separation), no node boxes overlap, no two edge-label midpoints collide, and the authored box
   fits the canvas above the 0.6 zoom floor (solved 1.0, browser opens at 1.40, rendered box
   395..920 × 61..761 inside 1320×822, two fills painted, 0 external references).

## The backup

`44`'s `FAMILIES` gained this view (a family is added there, never by its own producer), so the set
is **seven live views and seven layout backups**. This one is the first whose backup has to preserve
more than the arrangement: the restore gate now re-measures the **authored edge widths** too, and all
seven came back within 0.05 px — a backup that flattened the widths would have put back a figure
whose ink contradicts its data.

## Reading rules

* The ink is the neuron count, exactly proportional (5 px at 14 neurons), and the number is printed
  at each edge's midpoint. Neither survives a crop without the legend, and the hover says
  `Weight: 14 neuron(s)`.
* Type level **hides the double claims** `47` exists to show: all four `5thsLNv_LNd6` neurons are
  named by both letters, and three of `SMP227`'s by both `s-CPDN3C` and `s-CPDN3D`. This figure
  draws the settlement only.
* 10 of the 36 neurons are the mapping's (9 claims + 1 pool member, `105297`); 26 are an allocation.
  One ink class, per the user's choice, so the basis is in the hover and this record.
* A reader who changes the "Edge width scale" control will not move these edges — a bypass beats the
  stylesheet. That is deliberate: the ink is the finding, not a display setting.

## Files

* `data/clock_validated_expanded/MCNS_type_level_validated_edgelist.csv` — 7 edges / 10 nodes,
  `sha256 383d5e390331…`, deterministic (a second run reports `unchanged`).
* `data/clock_validated_expanded/MCNS_validated_type_level_network-20261008_235900.html` — 1.98 MB,
  `sha256 c639f741e6f0…`, offline, versioned by `41.versioned_name`.
* `…-layout-bak.json` — 9.3 kB, restore-gated for positions, colours, shapes and edge widths.
* working render `data/raw/network_scenes/plot-network_mcns-type-level_20261008_235900/`.
* Four earlier generations of this figure were **deleted**, not archived — none ever
  committed, each failing for a reason the next gate then caught: `234600` (the width gate refused:
  the renderer's `linear` is min-max, so the ink was rank), `235000` (the gate's own monotone check
  crashed on a wrong unpack — `TypeError: cannot unpack non-iterable int`, after the view was filed),
  `235200` and `235500` (the `14` and `3` midpoint labels printed on top of each other; the first
  was found only by looking, the second persisted after a pitch change, which is what produced the
  stagger and `label_clearance_hits`). Same rule `46` recorded for its `200333` cut: an archived copy
  would suggest a figure someone might cite.

## Superseded on 2026-10-09 by TWO figures — where the bytes above now live

The user then asked for the list to be **split** — validation (`5thsLNv_LNd6` + `SMP227`) apart from
expansion (`CB4091` + `SMP217`) — so the single generation this record documents retired, view and
backup together, to
`archive/2026-10-09_superseded/010240/data/clock_validated_expanded/`
(`MCNS_type_level_validated_edgelist.csv`, `MCNS_validated_type_level_network-20261008_235900.html`,
`…-layout-bak.json`). Each archived byte was re-hashed against `git show HEAD:` and matches the
digests cited above (`383d5e390331…`, `c639f741e6f0…`, `26ef1686e8a0…`), so a citation written here
still reaches the bytes it named — they are simply no longer the live figure.

Nothing in the **derivation** was wrong, and the split does not correct it: the seven pairs and the
36 neurons are identical and every gate above still holds in the successor. What changed is that the
basis distinction — 9 claimed + 1 pooled against 26 allocated — stopped living only in a hover and
became the file boundary. That is also why the successor had to abandon the per-figure width anchor
(`5 px × weight / max(weight)` — this record's 5.0 / 2.143 / 1.071 / 0.714 px) for an absolute
`0.35 px × weight`: once the populations are separated, a max-relative scale makes the validation
figure's 3-neuron edge as thick as the expansion figure's 14-neuron one, which is a claim the pair of
figures would then contradict. See `records/2026-10-09_type_mapper-mcns-type-level-networks/`.
