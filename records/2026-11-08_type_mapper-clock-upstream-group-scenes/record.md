# 220 — upstream group scenes (2026-11-08)

**Question.** Render the three bilateral upstream groups, and each
type's own cells, through the visualization → skeleton backend.

**Result.** FAFB 14+4 layers / 55 cells, MCNS 14+4 layers / 54 cells, BANC 10+4 layers / 25 cells. Tube skeletons, native mesh per volume,
synapses skipped, one PNG per layer. The type scene draws one layer per type in `24.type_color` (front, bottom and left views), so the deck's pages 1-2 can composite the per-type pictures; the group scene keeps one layer per group in the group hue (front and bottom), and the all-types scene is one neutral layer in the three views.
Work renders under `data/processed/clock-upstream-group-scenes-20261108_001106/` (ignored).

**Provenance.** DROCAT `84b5d0b2fc8f769cb9b37665cd4c5c26678c481c`, dirty=False; script
`analysis/220_upstream_group_scenes.py`. Deck: `221`.
