# 182 — clear saved per-node font-size overrides  (2026-11-02)

**Question.** The `181` fitter stopped writing `font-size`, but a layout saved
after the old fitter stores the capped number as a per-node style bypass
(`nodeGeometry.fontSize`). On reload the layout restores that bypass after
the fitter, so Dm8a/Dm8b stayed ~12.6/12.3 px while other labels followed
the global control.

**Rule.** Display-only repair: the injected fitter now calls
`removeStyle('font-size')` on an affected node before measuring, then widens
`text-max-width` to its widest row. It also re-runs after
`applyNetworkState` (auto-restore, Load/Import Layout), so a restored bypass
is cleared even when the layout is applied after the first fit. The saved
state may still carry the old number, but every load clears it; re-saving
the layout drops it from `nodeGeometry`. No rerender: ids, labels,
positions, edges and every `LAYOUT_STORAGE_KEY` are gate-checked unchanged.

**Result.** **124** pages repaired
(modules 94, ocg-to-clock 2, photo-to-clock 2, photo-to-descending 26).
The photo-to-clock pages include the cited
`photo-to-clock/3pct/figures/photo-to-clock_5pct_shared.html`. With a saved
12.6 px bypass restored, Dm8a now follows the global size (12 px at default,
24 px at a 24 px setting) and keeps the two-row label.

**Provenance.** DROCAT `d46f785733c510b0b2a075549cf9bcff6b1291d1`,
dirty=False; script
`analysis/182_clear_stale_label_font_overrides.py`.
