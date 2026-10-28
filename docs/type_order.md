# `type_order.md` — the clock-type orders

Two orders are live. The **canonical 32-type order** governs the current
production in `data/clock_validated_32types/`; the **21-type plate order** still
governs the article plate, the 21-type network pages and `analysis/67`.

## Canonical 32-type order

This is the order of `clock_32types_dictionary.csv` and of every canonical
32-type figure: the two-dimensional similarity matrices, the APDN3/s-CPDN3
split pages, the 18-type archive pages, the 32 × 32 intertype pages and the
32-layer tree scenes. It runs non-DN3 → `l-CPDN3` → APDN3a–d → the 13 s-CPDN3
subtypes, with `d1, d2, d3` between `cd2` and `e1`.

| order | type32 | category | MCNS | FAFB | BANC |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | l-LNv | non-DN3 | 8 | 8 | 6 |
| 2 | s-LNv | non-DN3 | 8 | 8 | 8 |
| 3 | 5th-LNv | non-DN3 | 2 | 2 | 2 |
| 4 | LNd_CRY+_ITP+ | non-DN3 | 2 | 2 | 2 |
| 5 | LNd_CRY+ | non-DN3 | 4 | 4 | 4 |
| 6 | LNd_CRY- | non-DN3 | 6 | 6 | 6 |
| 7 | LPN | non-DN3 | 6 | 6 | 6 |
| 8 | DN1a | non-DN3 | 4 | 4 | 4 |
| 9 | DN1pA | non-DN3 | 8 | 8 | 8 |
| 10 | DN1pB | non-DN3 | 4 | 4 | 4 |
| 11 | DN1pC | non-DN3 | 4 | 4 | 4 |
| 12 | DN1pD | non-DN3 | 8 | 8 | 8 |
| 13 | DN1pE | non-DN3 | 4 | 4 | 4 |
| 14 | DN2 | non-DN3 | 4 | 3 | 3 |
| 15 | l-CPDN3 | DN3 | 2 | 2 | 2 |
| 16 | APDN3a | DN3 | 4 | 4 | 4 |
| 17 | APDN3b | DN3 | 2 | 2 | 2 |
| 18 | APDN3c | DN3 | 4 | 4 | 4 |
| 19 | APDN3d | DN3 | 2 | 2 | 2 |
| 20 | s-CPDN3a1 | DN3 | 16 | 16 | 28 |
| 21 | s-CPDN3a2 | DN3 | 9 | 10 | 3 |
| 22 | s-CPDN3ab1 | DN3 | 16 | 16 | 3 |
| 23 | s-CPDN3b1 | DN3 | 16 | 17 | 13 |
| 24 | s-CPDN3bd1 | DN3 | 9 | 8 | 3 |
| 25 | s-CPDN3c1 | DN3 | 14 | 12 | 9 |
| 26 | s-CPDN3cd1 | DN3 | 16 | 14 | 11 |
| 27 | s-CPDN3cd2 | DN3 | 10 | 12 | 8 |
| 28 | s-CPDN3d1 | DN3 | 11 | 10 | 14 |
| 29 | s-CPDN3d2 | DN3 | 10 | 10 | 7 |
| 30 | s-CPDN3d3 | DN3 | 8 | 7 | 1 |
| 31 | s-CPDN3e1 | DN3 | 10 | 12 | 7 |
| 32 | s-CPDN3e2 | DN3 | 14 | 13 | 8 |

Counts are the canonical annotation counts from
`data/clock_validated_32types/combined_32types_per-dataset.csv`. The 2026-10-28
shift renamed the d groups simultaneously (old `d3`→`d1`, old `d1`→`d2`, old
`d2`→`d3`); cells and palette colours stayed with their groups.

## 21-type plate order (historical plate/network lane)

This is the **plate order** of the article's deck: the 21 types top-to-bottom on
page 1 of `figures/type_mapper-clock_profile_plate_banc03.pptx`. The 21-type
network heatmaps in `data/clock-network/figures/` open on it (rows and columns
alike, clustering off), so a reader can move between a plate page and a matrix
without re-orienting — row *i* is the same type in both. The canonical 32-type
figures above do **not** use this order.

The order groups by cell class, not alphabetically:

1. the lateral-ventral neurons (`l-LNv`, `s-LNv`, `5th-LNv`),
2. the dorsal lateral group (`LNd_CRY+_ITP+`, `LNd_CRY+`, `LNd_CRY-`, `LPN`),
3. the dorsal neurons (`DN1a`, `DN1pA`–`E`, `DN2`),
4. the anterior dorsal neuron (`APDN3`),
5. the cryptochrome-positive dorsal/ventral set (`l-CPDN3`, `s-CPDN3A`–`E`).

| # | type | male-CNS / FAFB / BANC (plate label) |
| --- | --- | --- |
| 1 | `l-LNv` | 8 / 8 / 5 |
| 2 | `s-LNv` | 8 / 8 / 8 |
| 3 | `5th-LNv` | 2 / 2 / 2 |
| 4 | `LNd_CRY+_ITP+` | 2 / 2 / 2 |
| 5 | `LNd_CRY+` | 4 / 4 / 4 |
| 6 | `LNd_CRY-` | 6 / 6 / 6 |
| 7 | `LPN` | 6 / 6 / 7 |
| 8 | `DN1a` | 4 / 4 / 4 |
| 9 | `DN1pA` | 8 / 8 / 9 |
| 10 | `DN1pB` | 4 / 4 / 4 |
| 11 | `DN1pC` | 4 / 4 / 4 |
| 12 | `DN1pD` | 8 / 8 / 5 |
| 13 | `DN1pE` | 4 / 4 / 5 |
| 14 | `DN2` | 4 / 3 / 2 |
| 15 | `APDN3` | 12 / 12 / 7 |
| 16 | `l-CPDN3` | 2 / 2 / 2 |
| 17 | `s-CPDN3A` | 31 / 38 / 30 |
| 18 | `s-CPDN3B` | 22 / 25 / 16 |
| 19 | `s-CPDN3C` | 16 / 32 / 20 |
| 20 | `s-CPDN3D` | 25 / 37 / 39 |
| 21 | `s-CPDN3E` | 24 / 25 / 17 |

The counts are the plate's own labels (`MCNS / FAFB / BANC`), not a re-count.

**Do not reformat this table.** `analysis/67_combined_clock_21types_per_dataset.py`
parses it (the `| # | \`type\` | counts |` rows) and writes the 21-type expanded
table. A row whose label is retyped, dropped or reordered fails the run. The
canonical 32 table above is deliberately a different shape so `67` ignores it.

## Where the orders are applied

- Canonical 32: `data/clock_validated_32types/` — dictionary order for
  `{dataset}_32type_*`, the split/archive pages, the 32 × 32 intertype pages
  and the 32-layer scenes. Scripts `200`–`208`.
- 21-type plate/network lane: `analysis/66_clock_conservation_heatmap.py` holds
  the 21-type list as `TYPE_ORDER` and passes it as `custom_row_order` /
  `custom_col_order` with `init_clustered=False`. The axis names are drawn; the
  reader can still cluster or hide them.
- `analysis/67_combined_clock_21types_per_dataset.py` parses the 21-type table
  and writes `data/clock_validated_expanded/combined_clock_21types_per-dataset.csv`
  with its 21 type sections in plate order. It reads the order only, never the
  counts column.
- `analysis/131`–`139` and the 31-type network mirror use the older 31-type
  taxonomy; that lane remains historical (source archived as assignment
  metadata only).

## How to re-derive the orders

Canonical 32 — read the dictionary directly:

```python
import pandas as pd
print(pd.read_csv("data/clock_validated_32types/clock_32types_dictionary.csv")
      .type32.tolist())
```

21-type plate — page 1 of the deck is a label column plus one panel per volume.
Sorting the label shapes by their `top` position gives the order:

```python
from pptx import Presentation
s = Presentation('figures/type_mapper-clock_profile_plate_banc03.pptx').slides[0]
for sh in sorted((sh for sh in s.shapes if sh.has_text_frame
                  and 'MCNS' in sh.text_frame.text),
                 key=lambda sh: sh.top):
    print(sh.text_frame.text.split('\n')[0])
```

That prints exactly the 21 rows above, top to bottom.
