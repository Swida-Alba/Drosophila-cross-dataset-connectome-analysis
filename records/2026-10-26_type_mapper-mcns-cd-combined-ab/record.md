# 2026-10-26 — MCNS combined heatmap with s-CPDN3A+B, C+D and E

## Question

Remove the block boundary between s-CPDN3A and s-CPDN3B as well as the C+D
boundary, and group the combined heatmap as **APDN3, s-CPDN3A+B, s-CPDN3C+D,
s-CPDN3E**.

## Method

This page keeps the mapped combined score from 127:

```
S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3
```

and reuses the original 21-type MCNS profiling matrices. A (37) and B (23)
are merged into one 60-neuron group; C (36) and D (39) remain one 75-neuron
group; E (24) stays separate; APDN3 (12) remains the leading reference
block. Every block is ordered independently by average-linkage clustering on
1 − S. Because the 60 A+B neurons are clustered together, A and B can
interleave; no frame separates them.

APDN3, C+D and E keep the exact 127 ordering, and the matrix values are
identical to 127 after reindexing—only the A/B block boundary and the joint
A+B ordering change.

## A+B block

The 60-neuron block contains 37 A and 23 B neurons. After joint clustering
they form **4 A/B runs** (3 adjacent A/B transitions), so the former boundary
is visually and structurally gone rather than merely hidden.

## Block sizes

| block | neurons |
|---|---:|
| APDN3 | 12 |
| **s-CPDN3A+B** | **60** (A 37 + B 23) |
| **s-CPDN3C+D** | **75** (C 36 + D 39) |
| s-CPDN3E | 24 |
| total | 171 |

## Outputs

`data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/`:

- `bodyid_combined_MCNS_AB_CD_E_heatmap.html` — interactive page.
- `MCNS_bodyid_combined_AB_CD_E_ordered.csv` — reordered 171 × 171 matrix.
- `MCNS_bodyid_order_combined_AB_CD_E.csv` — axis order and group labels.
- `CD_combined_README.md` — updated to list the new grouping.

The four-block combined page (A, B, C+D, E) and the other metric pages are
unchanged.

## Gates — all green

- Blocks are APDN3 12 / A+B 60 / C+D 75 / E 24.
- The ordered values equal the 127 combined matrix after reindexing.
- APDN3, C+D and E orders match 127 exactly.
- The A+B block contains both A and B neurons and at least one A/B adjacency.
- HTML is above the reference minimum (11,955,251 bytes) and contains all
  four block labels.
- A headless Chrome screenshot shows APDN3, s-CPDN3A+B, s-CPDN3C+D and
  s-CPDN3E with no frame between A and B and the 0..1 colour bar.

## Caveats

- A/B is a display grouping; the source A and B labels remain separate.
- C+D is a display grouping; the source C and D labels remain separate.
- APDN3 is retained as a separate leading reference block.
- The metric is unchanged from 127; this page changes only the block grouping
  and the joint A+B ordering.
