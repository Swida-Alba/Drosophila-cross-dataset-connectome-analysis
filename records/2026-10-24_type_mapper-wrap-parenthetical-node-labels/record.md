# 109 — wrap parenthetical path-lane labels  (2026-10-24)

**Question.** The shared/conserved clock-path networks show an auto-resolved
relay as `MCNS(FAFB/BANC)` on one line; put the parenthetical alternatives on
a second line.

**Rule.** Only embedded node `label` values containing `(` (and no newline)
are rewritten to `MCNS` newline `(FAFB/BANC)`. No rerender: ids, positions,
edges, styles and each page's `LAYOUT_STORAGE_KEY` are unchanged, so saved
layouts still load. The `m89.display_node_names` builder now emits the same
two-line form for future reruns.

**Result.** **25** pages / **533** labels now read on two lines across
`photo-to-clock`, `R1_R6_HBeyelet-to-clock` and `R7_R8-to-clock`
(shared/conserved pages only; native pages carry no parenthetical labels).

**Provenance.** DROCAT `495a6ac52c4bc7e946ad0b26cedd2bfa273b79a2`,
dirty=False; script
`analysis/109_wrap_parenthetical_node_labels.py`.
