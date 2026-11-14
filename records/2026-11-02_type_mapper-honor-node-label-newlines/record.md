# 180 — honor node-label newlines  (2026-11-02)

**Question.** The collided-label fitter injected by `86` pinned
`text-wrap: 'none'`, so Dm8a/Dm8b lost the intentional
`name` newline `(synonyms)` row split and rendered as one shrunken row.

**Rule.** Display-only repair: replace that injected script with the current
`86.label_fit_script()`, which keeps `text-wrap: 'wrap'` and shrinks the font
only when a row exceeds `text-max-width`, so the parenthetical still stays on
one row. No rerender: ids, labels, positions, edges and each page's
`LAYOUT_STORAGE_KEY` are gate-checked unchanged.

**Result.** **116** pages repaired (modules 94, ocg-to-clock 2, photo-to-clock 2, photo-to-descending 18).
The two photo-to-clock pages include the cited
`photo-to-clock/3pct/figures/photo-to-clock_5pct_shared.html`.

**Provenance.** DROCAT `d46f785733c510b0b2a075549cf9bcff6b1291d1`,
dirty=False; script
`analysis/180_honor_node_label_newlines.py`.

> **Superseded 2026-11-02 (`181`).** Keeping the parenthetical inside the
> 80 px wrap width also capped every affected label's font size
> (`global_size * 80 / widest`, ~12.6/12.3 px at a 24 px global size). The
> fitter now writes no per-node `font-size`; it widens that node's
> `text-max-width` to the widest row so the label follows the global Font
> Size control. See
> `records/2026-11-02_type_mapper-node-labels-follow-global-font/`.
