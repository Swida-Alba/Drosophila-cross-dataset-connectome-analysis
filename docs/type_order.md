# `type_order.md` — the clock-type order every figure uses

## Why this order

It is the **plate order** of the article's deck: the 21 types top-to-bottom on
page 1 of `figures/type_mapper-clock_profile_plate_banc03.pptx`. Every heatmap
in `data/clock-network/figures/` opens on it (rows and columns alike, clustering
off), so a reader can move between a plate page and a matrix without
re-orienting — row *i* is the same type in both.

The order groups by cell class, not alphabetically:

1. the lateral-ventral neurons (`l-LNv`, `s-LNv`, `5th-LNv`),
2. the dorsal lateral group (`LNd_CRY+_ITP+`, `LNd_CRY+`, `LNd_CRY-`, `LPN`),
3. the dorsal neurons (`DN1a`, `DN1pA`–`E`, `DN2`),
4. the anterior dorsal neuron (`APDN3`),
5. the cryptochrome-positive dorsal/ventral set (`l-CPDN3`, `s-CPDN3A`–`E`).

## The order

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

## Where it is applied

- `analysis/66_clock_conservation_heatmap.py` holds it as `TYPE_ORDER` and
  passes it as `custom_row_order` / `custom_col_order` with
  `init_clustered=False` — so the pages open on this order. The axis names are
  drawn (no tick bars after them, DROCAT `a90885a0`); the reader can still
  cluster or hide the names.
- `analysis/67_combined_clock_21types_per_dataset.py` **parses this file's table**
  and writes `data/clock_validated_expanded/combined_clock_21types_per-dataset.csv`
  with its 21 type sections in this order. So **the table below is machine-read**:
  a row whose label is retyped, dropped or reordered moves a published table, and
  `67` refuses (21 unique rows, exactly §0's 21 types) rather than writing a
  partial order. `67` reads the order only — never the counts column, which it
  reports against its own settled tallies instead (they differ on 12 of 21 rows).
- The reader can still cluster (the Ordering control) or restore the labels
  (Hide/Show Labels); nothing about the page forces the order.

## How to re-derive it

Page 1 of the deck is a label column plus one panel per volume. Sorting the
label shapes by their `top` position gives the order:

```python
from pptx import Presentation
s = Presentation('figures/type_mapper-clock_profile_plate_banc03.pptx').slides[0]
for sh in sorted((sh for sh in s.shapes if sh.has_text_frame
                  and 'MCNS' in sh.text_frame.text),
                 key=lambda sh: sh.top):
    print(sh.text_frame.text.split('\n')[0])
```

That prints exactly the 21 rows above, top to bottom.
