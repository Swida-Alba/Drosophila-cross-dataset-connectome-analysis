# 230 — upstream group cell audit (2026-11-05)

**Question.** The group deck plots 2 AN05B101 cells per volume while
male-CNS and BANC each label 4. Which cells are missing, and why?

**Answer.** The lane plots a cell only if it is STRICT BILATERAL —
>= 1 clock body at >= 3 synapses on an L clock neuron and >= 1 on an R
clock neuron of the SAME clock type — and its type edge clears
`connection_ratio_adj > 1 %`. The missing AN05B101 cells innervate the
clock but only on one side:

| volume | bodyId | native | soma | clock targets L / R | synapses | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| BANC | 720575941528372301 | AN05B101_b | L | 3 / 8 | 50 | plotted |
| BANC | 720575941564723456 | AN05B101 | L | 1 / 0 | 4 | unilateral |
| BANC | 720575941575575560 | AN05B101_b | R | 6 / 7 | 66 | plotted |
| BANC | 720575941580859893 | AN05B101 | R | 0 / 4 | 15 | unilateral |
| FAFB | 720575940631295506 | AN_multi_97 | L | 8 / 0 | 40 | unilateral |
| FAFB | 720575940635527092 | AN_multi_92 | L | 8 / 14 | 105 | plotted |
| FAFB | 720575940620833901 | AN_multi_92 | R | 11 / 11 | 119 | plotted |
| FAFB | 720575940636263543 | AN_multi_97 | R | 0 / 6 | 39 | unilateral |
| MCNS | 10165 | AN05B101 | L | 33 / 30 | 471 | plotted |
| MCNS | 556836 | AN05B101 | L | 11 / 0 | 89 | unilateral |
| MCNS | 10692 | AN05B101 | R | 34 / 30 | 524 | plotted |
| MCNS | 520883 | AN05B101 | R | 0 / 7 | 92 | unilateral |

Across all 14 deck types and three volumes: 178 cells, 134 plotted, 34 unilateral, 1 strict but gated out, 9 with no clock synapse at the >= 3 floor.

**Gates.** The `plotted` rows equal `25`'s membership per volume, and the per-type per-volume plotted counts equal `24`'s `cells_*`, so the census cannot disagree with the deck.

**Provenance.** DROCAT `e83097109a5976fc45406ad6981ff9b4b44a5e10`, dirty=False; script `analysis/230_upstream_group_cell_audit.py`, reading `193`'s loaders so the primitives stay `193`'s.
