# 208 — top-10 + hub upstream symmetry (2026-11-06)

**Question.** For each individual strict bilateral upstream neuron
of the top-10 + hub types, what is contralateral/ipsilateral clock
synapse ratio?

**Result.** FAFB: n=55, median=1.10, 25 <1, 0 =1, 30 >1; MCNS: n=54, median=0.96, 28 <1, 1 =1, 25 >1; pooled: n=109, median=1.03, 53 <1, 1 =1, 55 >1.

**Merged datasets.** Pooled aggregate factor 0.936 (11,250/12,023); contra-biased: SMP538 2.03, SMP523 1.87, MeVPLo2 1.32; ipsi-biased: PRW041 0.68, SMP285 0.67, aMe12 0.29.

**Method.** Strict bilateral cells of the 14 top-10_hub types;
ipsi = same-soma-side clock synapses; contra = opposite-side;
factor = contra / ipsi; raw synapse weights, autapses removed.

**Scope naming, counts and order.** The population here is already
the bilateral-cells scope, so `17`/`19`/`20` now carry
`natives_strict` and `pre_display_strict`, and the pages label each
type with its distinct neuron count and its FAFB/MCNS split: **AN05B101(AN_multi_92/AN_multi_97)** → **AN05B101(AN_multi_92)**. A gate refuses any difference between these trimmed names and
`204`'s `13.pre_display_bilateral_cells` for the shared types. Both
pages now run strongest-first (merged top-down, per-neuron panels
left-to-right), matching the coverage pages.

**Pooled per-neuron page (added 2026-11-06 for `231`).**
`symmetry_factor_by_neuron_pooled.{png,svg}` draws all
109 bilateral cells of **both** volumes on one axis —
colour = volume, marker = soma side, black diamond = the type's
pooled median over both volumes — because the summary folder
reports one population, and the two-panel `symmetry_factor_by_type`
answers the other question (does each volume agree). Same rows of
`17`, nothing recomputed.

**The axis is the bounded share, not the ratio (the user's next ask).**
The pooled page plots `contra / (contra + ipsi)` on 0-1 with the
balanced line at 0.5: 0 is all-ipsilateral, 1 all-contralateral, and
a cell with no ipsilateral clock synapse reads 1.0 instead of the
ratio's infinity. `17` gained `contra_share`, `18` gained
`median_share` / `mean_share` — pooled median share 0.508, with 53 cells below 0.5, 1 at 0.5 and 55 above — the same partition the ratio
buckets give (`factor < 1` is exactly `share < 0.5`). The ratio stays
published in `17.symmetry_factor`, on the per-volume page and on the
merged-by-type factor page; a gate refuses any drift between the two
forms of the same number (`share = factor/(1+factor)`) and any share
outside 0-1.

**Ticks and page size (the user's next ask).** The axis now runs 0.0
to 1.0 in equal 0.1 steps (the first pass had 0.1/0.25/0.5/0.75/0.9
marks, which are not equal intervals), and the page is half as wide
as before — 5.8 in instead of 11.6 — with the type labels rotated 90
at 6 pt, the title, legend and footnote wrapped to that width so
they no longer stretch the canvas.

**Provenance.** DROCAT `0437e855dda5d341720bd3e20de7a84178f09042`,
dirty=False; script
`analysis/208_top10_hub_symmetry.py`.
