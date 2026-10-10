# 54 — the clock populations' connectivity profiles compared, within and across all three volumes, on the settled-type label map

> **Superseded same evening** (the user: "they should include the bodyId-level
> data"): the bodyId-inclusive re-run is
> `records/2026-10-11_type_mapper-connectivity-clock-comparison-settled685/`,
> its run folder `…_20261011_000409`; all 45 label-level matrices below came
> out byte-identical there, and this pass's run folder is archived at
> `archive/2026-10-11_superseded/001900/data/profiling_and_comparison/`. The
> custom-lane decision below stands and is what the second pass ran on.

**Date**: 2026-10-10 · **Script**: `analysis/54_connectivity_clock_comparison.py` ·
**DROCAT**: `5cded7d8` (`drocat_dirty: true` — working record, §5)

## Question

The user asked to drive **UI > Similarity > Connectivity > Comparison**,
inter- and intra-dataset, with the clock neurons' label mapping — i.e. the
same comparison the panel runs, headless, over the settled 685-neuron clock
population with `53`'s `LabelMapper_clock_FAFB-MCNS-BANC.json` as the
comparison vocabulary.

## Run

One `ConnectivityProfileComparer.run()` call (the Comparison panel's
multi-dataset mode): `datasets = [male-cns:v1.0, flywire_FAFB_v783,
banc_v888]` (the repo's column order), `custom_mapping_file` = the label map
(rows = the 21 settled labels, each holding that volume's own members; forces
aggregation `custom`), `group_partners_by_mapping = True` (partner keys
folded through the same map — the compared feature space is the settled
labels), `skip_bodyId_level = True` (the label level is the product; 685
neurons would square the cost), `top_k 25 / top_m 5 / min_synapse_threshold
3 / direction both` (the panel defaults), caches on, `ensure_cache_complete
= False`.

Deliverable: `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261010_225142/`
(47 MB, 875 files) — `intra_dataset/<ds>/results/similarity_{metric}_{direction}.csv`
(21 × 21 per volume, 5 metrics × 3 directions), `cross_dataset/all_types/results/…`
(21 labels × 3 dataset pairs), `profiles/{individual,aggregated}/`,
heatmaps, `report.html`. The results core (63 files: matrices, parameters,
README) is sha-pinned in `run_manifest.json`; the renders stay on disk per
the folder's gitignore rule (§3).

## Main results

- **Intra-dataset**: a 21 × 21 settled-label similarity matrix per volume
  (Jaccard / weighted Jaccard / cosine / rank-corr / rank-corr-union ×
  overall / upstream / downstream).
- **Inter-dataset**: every settled label compared between every dataset
  pair — **21 × 3**, all anchors formed. Headline (Jaccard, overall):
  male-CNS ↔ FAFB is the most similar pair for **all 21 labels** (median
  0.365), FAFB ↔ BANC and male-CNS ↔ BANC sit lower (medians 0.250, 0.237);
  the strongest single cell is `LNd_CRY+` male-CNS↔FAFB 0.512, the weakest
  `DN2` male-CNS↔BANC 0.100. Numbers live in the CSVs; this record only
  certifies their axes.
- **Partner folding measured**: partner entries folded into group labels —
  male-CNS 227, BANC 103, **FAFB 0** (FAFB's clock partner types ARE the
  label names, so its fold is identity — the same asymmetry
  `drive_profiling_label_mapper.py` campaign B measured).
- **One BANC member carries no profile**: `720575941487532610` (a settled
  `s-CPDN3C` member) has **zero connection rows** in the whole banc_v888
  cache — no upstream, no downstream. The pooled BANC `s-CPDN3C` row pools
  the remaining 34. Gated, not assumed: the run refuses if any member
  without a profile has even one connection row in its dataset's cache.

## Decisions

- **The custom-group lane, not the tier-0 overlay.** The first pass drove
  the same backend with `label_mapping_file` (tier-0 user labels,
  aggregation `type`): intra came out right (21 × 21 × 3) but the
  **inter-dataset anchors dropped to 19** — `_build_anchor_profiles`
  routes every query token containing `+` through `_looks_like_pattern`'s
  regex branch, so `LNd_CRY+` / `LNd_CRY+_ITP+` were pattern-matched, their
  licensed BANC names (`LNd_b` / `LNd_a`) are not rows, and neither formed
  an anchor spanning ≥ 2 datasets. Custom groups anchor by group name with
  no licensing, and all 21 form. The tier-0 run folder
  (`…_20261010_222542`, 19 × 3 cross overview) is archived at
  `archive/2026-10-10_superseded/225400/data/profiling_and_comparison/`
  (§3), and the gate now refuses a cross overview that is not 21 rows.
- **BodyId level skipped** (`skip_bodyId_level=True`): deliberate — the
  settled labels are the article's vocabulary; 685² pairwise connectivity
  at threshold 3 is a different question for a different ask.
- **Partner grouping ON** (`group_partners_by_mapping=True`): the
  mapping's whole point for a cross-dataset read — clock partners are named
  by settled type in every volume, and non-clock partners still canonicalize
  through the auto type mapper (`use_auto_type_mapping=True`, the default).

## Gates (all green)

Label map re-pivots to its three sources (242/245/198, 685 unique bodyIds,
member sets equal — `54.gate_label_map`, shared with `55`); the 21 labels
are §0's clock types; connection caches present for all three datasets;
`parameters.json` states this run's mapping file + partner grouping at the
custom level; intra matrices 21 × 21 on all three datasets; cross overview
rows are the 21 labels; the no-profile member is zero-connection in its own
cache; `report.html` carries the Partner-grouping chip.

## Grade

**Working record, not yet quotable**: `drocat_dirty: true` on DROCAT
`5cded7d8` (the tree the sibling banc03 deck pass shares). The matrices'
axes and populations are pinned by the label-map gates and the source-table
digests in `run_manifest.json`; per §5, repeat on a committed DROCAT before
quoting in the article.

## Next steps

- `55` drives the morphology half (Similarity > Morphology > Comparison)
  on the same population and vocabulary.
- If the article wants the tier-0 view (label rows over RAW partner
  names), re-run the archived first pass after the `+`-anchor limitation is
  fixed in DROCAT — its own record lives only in this file and the
  archived folder.
