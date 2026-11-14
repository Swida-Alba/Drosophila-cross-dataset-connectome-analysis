# 219 — bilateral upstream in four groups (2026-11-07)

**Question.** Of the top-10 + hub bilateral upstream types, which
feed DN1pA, which feed 5th-LNv + LNd_CRY+_ITP+, which feed
s-CPDN3d1, and which none of the three?

**Result.** DN1pA upstream 5 types / 15+19+12 cells (FAFB/MCNS/BANC); 5th-LNv + LNd_CRY+_ITP+ upstream 2 types / 13+14+6 cells (FAFB/MCNS/BANC); s-CPDN3d1 upstream 4 types / 19+12+3 cells (FAFB/MCNS/BANC); Other clock upstream 3 types / 8+9+4 cells (FAFB/MCNS/BANC).

**Method.** Groups over the 14 `15` nodes that carry an FM-shared
edge; the two hub groups are disjoint (asserted); cells from `01`
with the volume's own soma side, gated against `20`.

**Colour.** One hue per type (`24.type_color`), not one per group:
a group panel holds several types at once, so the hue has to separate
cells inside it. Measured CIE76 floors — within a group DN1pA 72.8, 5th-LNv + LNd_CRY+_ITP+ 91.0, s-CPDN3d1 68.0, Other clock 61.2;
across all 14 types 31.0. `220` renders one layer per type and
`221` composites the layer pictures with a per-pixel darker-tube pick,
so every pixel keeps one type's hue (no per-channel blending) and no
colour is assigned by renderer row order.

**Provenance.** DROCAT `84b5d0b2fc8f769cb9b37665cd4c5c26678c481c`, dirty=False;
script `analysis/219_upstream_bilateral_groups.py`. Next: `220`
renders the groups through the skeleton backend, `221` builds the deck.
