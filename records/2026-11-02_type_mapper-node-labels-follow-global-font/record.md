# 181 — collided labels follow the global font size  (2026-11-02)

**Question.** The `86` fitter capped a collided label's font size
(`global_size * text_max_width / widest_row`, ~12.6/12.3 px at a 24 px
global size) to keep the parenthetical inside the default 80 px wrap width.
The label must follow the global Font Size control.

**Rule.** Display-only repair: replace the injected script with the current
`86.label_fit_script()`. It measures each affected label's widest row at the
node's current (global) font size and sets that node's `text-max-width` to
the row width; it writes no `font-size`. `text-wrap:'wrap'` is kept for the
label's own newline. No rerender: ids, labels, positions, edges and each
page's `LAYOUT_STORAGE_KEY` are gate-checked unchanged.

**Result.** **124** pages repaired
(modules 94, ocg-to-clock 2, photo-to-clock 2, photo-to-descending 26).
The photo-to-clock pages include the cited
`photo-to-clock/3pct/figures/photo-to-clock_5pct_shared.html`; Dm8a/Dm8b now
follow the global size (12 px at default, 24 px at a 24 px setting) and the
parenthetical stays on its own row.

**Provenance.** DROCAT `d46f785733c510b0b2a075549cf9bcff6b1291d1`,
dirty=False; script
`analysis/181_node_labels_follow_global_font.py`.

> **Completed 2026-11-02 (`182`).** A layout saved after the old fitter
> records the capped size as a per-node bypass (`nodeGeometry.fontSize`),
> and the layout restore re-applied it after this fitter. `182` makes the
> fitter remove that bypass before measuring, so the saved number cannot
> re-impose the cap. See
> `records/2026-11-02_type_mapper-clear-stale-label-font-overrides/`.
