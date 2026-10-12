# 54 — the tier-0 lane re-run on DROCAT's fixed anchor builder: 21/21 anchors, and what that does and does not prove

**Date**: 2026-10-12 16:20 → 16:45 · **Script**: `analysis/54_connectivity_clock_comparison.py --lane tier0 --stamp tier0-21anchors` ·
**DROCAT**: head `8b96cfed` on `v4.5.0`, `drocat_dirty: true` — the six dirty `src/comparison/` modules are the same six on
this read path as the morning's custom-lane pass (`comparison_analyzer`, `comparison_parameters`, `data_loader`,
`html_report_generator`, `metrics`, `query_resolver`); the anchor fix itself (`5e80190`, 2026-10-12 15:39) **is** committed.
**Grade**: working figure, **not quotable** (§5/§8).

## Question

`54` abandoned the tier-0 `label_mapping_file` lane on 2026-10-10 because
`_build_anchor_profiles` tested `_looks_like_pattern` before the exact-name branch: `LNd_CRY+` and
`LNd_CRY+_ITP+` were pattern-matched, neither formed an inter-dataset anchor, and the cross overview
published **19 × 3**. DROCAT fixed that today. This pass re-measures the claim on this repo's own
population instead of trusting the commit message — the fix's own report was measured with our preset,
but our record needs the artifact.

## Before, from the archived 2026-10-10 tier-0 pass (`archive/2026-10-10_superseded/225400/…_20261010_222542/`)

Read out of its own `parameters.json`: `aggregation_level` `type`, `label_mapping_file` set,
`custom_mapping_file` null, `group_partners_by_mapping` True, `inter_anchors` **19** (the two `+` labels
absent), and `dropped_inter_anchors` **the key does not exist** — the disclosure half of the fix is what
makes this measurable at all. Its intra matrices were already 21 × 21 on all three volumes, and its
`report.html` carried the Partner-grouping chip.

## Result — all ten plus one gates green

`inter_anchors` = **21/21**, `dropped_inter_anchors` = **empty**. Intra label matrices 21 × 21 × 3;
intra bodyId matrices 245 / 242 / 197² with the `{bodyId}_{label}({native})` axes gated per member;
type-avg 21 × 21 × 3; cross overview 21 × 3; the one profile-less member is still BANC
`720575941487532610`, zero connection rows in its own cache; chip present.
Deliverable: `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261012_164517/`
(673 MB, results core 153 files / 39.2 MB force-added per §3 and sha-pinned here).

The two recovered rows reproduce the custom lane's headline numbers exactly: `LNd_CRY+` male-CNS↔FAFB
**0.512** is the maximum of the whole matrix (the 10-10 record's "strongest single cell"),
`LNd_CRY+_ITP+` 0.365, per-pair medians 0.365 / 0.237 / 0.250, weakest `DN2` male-CNS↔BANC 0.100.

## The cross-lane comparison — the actual finding

Comparing this folder against the live custom-lane generation (`…_20261012_011618/`), at the backend's
published 4-decimal precision:

- **All 60 label-level matrices agree** (45 intra `similarity_{metric}_{direction}` + 15 cross), and
  **all 63 group profiles are byte-identical** (21 labels × 3 datasets — partner sets, order and weights).
  At the label level the two lanes are one reading, which is what licenses the article to keep citing
  either.
- **The per-neuron level is not.** FAFB's 15 and BANC's 15 `bodyid_similarity_*` files are identical;
  male-CNS's 15 differ, and its 15 `type_avg_bodyid_similarity_*` folds with them — 38,202 of 60,025
  cells (64%), max |Δ| 0.247 (Jaccard) and 1.567 (rank-corr).
- **Mechanism, measured not assumed**: 193/245 male-CNS individual profiles carry a different *partner
  set* between the lanes (FAFB 0/242, BANC 0/197). It is top-`k` churn at the cut boundary, not a
  different connectivity read. Neuron `100133` (native `SMP227_R`, settled `s-CPDN3B`): the tier-0 cut
  admits partner bodyIds `23096`→`SMP346` and `27569`→`CB3361`, the custom cut admits `17910`→`ATL003`
  and `64364`→`SMP219` — all four at weight 3.0, exactly `min_synapse_threshold`, i.e. tied at the last
  slot of `top_k = 25`. Group pooling absorbs it (hence the identical group profiles and label matrices);
  the per-neuron matrices keep it.

## Decisions

- **The article's lane does not change.** The custom drive remains what the deck's matrices were built
  on; this pass verifies a fix, it does not replace numbers. Nothing here supersedes `…_20261012_011618/`,
  so both folders stay live (§3) — they answer different questions, not the same one twice.
- **`--lane` is the whole script change**, default `custom`, so every previously recorded command still
  means what it meant. The tier-0 anchor gate (`inter_anchors` == the 21 labels, `dropped_inter_anchors`
  empty) is the eleventh gate and fires only on that lane.

## Next steps

- Any figure that cites **male-CNS per-neuron** scores must name the lane — the label-level figures do
  not have to. If the article wants one lane-independent per-neuron reading, the top-`k` tie-break is a
  DROCAT-side question worth filing (this repo's read path is clean of it: `54` only observes it).
- Quotability still needs a committed DROCAT tree: repeat this pass on a clean head (§8) together with
  the custom-lane pass, so the two are certified against one commit.
