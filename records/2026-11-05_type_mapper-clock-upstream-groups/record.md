# 219 — bilateral upstream in four groups (2026-11-05)

**Question.** Of the top-10 + hub bilateral upstream types, which
feed DN1pA, which feed 5th-LNv + LNd_CRY+_ITP+, which feed
s-CPDN3d1, and which none of the three?

**Result.** DN1pA upstream 5 types / 15+19+12 cells (FAFB/MCNS/BANC); 5th-LNv + LNd_CRY+_ITP+ upstream 2 types / 13+14+6 cells (FAFB/MCNS/BANC); s-CPDN3d1 upstream 4 types / 19+12+3 cells (FAFB/MCNS/BANC); Other clock upstream 3 types / 8+9+4 cells (FAFB/MCNS/BANC).

**Method.** Groups over the 14 `15` nodes that carry an FM-shared
edge; the two hub groups are disjoint (asserted); cells from `01`
with the volume's own soma side, gated against `20`.

**Provenance.** DROCAT `e83097109a5976fc45406ad6981ff9b4b44a5e10`, dirty=False;
script `analysis/219_upstream_bilateral_groups.py`. Next: `220`
renders the groups through the skeleton backend, `221` builds the deck.
