# 54 — the custom lane re-run on a clean DROCAT head: the generation becomes quotable, and male-CNS's per-neuron matrices move

**Date**: 2026-10-13 13:07 → 13:32 · **Script**: `analysis/54_connectivity_clock_comparison.py --stamp settled685 --lane custom` ·
**DROCAT**: head `78ffc8e7969cf64876a323bc9d9e0c7aee48b1b3` on `v4.5.0`, **`drocat_dirty: false`** (0 dirty entries) ·
**Grade**: **quotable** — the first generation of this folder whose numbers tie to a commit (§5/§8).

## Question

Every previous pass of `54` recorded `drocat_dirty: true` with six `src/comparison/` modules
ON the read path, so §8 grades its matrices "a working figure, not a quotable one", and the
tier-0 record's own next step is "repeat this pass on a clean head together with the
custom-lane pass, so the two are certified against one commit". DROCAT committed that work;
this pass re-drives the article lane on `78ffc8e` and measures what the commits changed.

## Inputs, and what moved in DROCAT since the last pass

Same drive as every recorded pass: `datasets = [male-cns:v1.0, flywire_FAFB_v783, banc_v888]`,
`custom_mapping_file` = `53`'s `LabelMapper_clock_FAFB-MCNS-BANC.json`,
`group_partners_by_mapping=True`, `skip_bodyId_level=False`, panel defaults
(`top_k 25`, `min_synapse_threshold 3`, `direction both`). The predecessor custom pass
(`…_20261012_011618/`) ran on `22fac37` **dirty**.
`git log 8b96cfed..78ffc8e` is 11 commits and none touches `src/comparison/`,
`src/morphology_comparison.py` or `src/utils/label_utils.py` — the read path is the committed
state the 10-11/10-12 passes were already running against, minus the six files that were then
uncommitted.

## Result — all ten gates green

`intra_dataset/<ds>/results/` 21 × 21 label matrices × 3 + bodyId matrices **245 / 242 / 197²**
(label-axed axes, MCNS 213/245 and BANC 168/197 parenthesised, FAFB 0 by design) + 21 × 21
type-avg folds; `cross_dataset/all_types/` 21 labels × 3 dataset pairs; the one profile-less
member is still BANC `720575941487532610` (zero connection rows in its own v888 cache);
`report.html` hub + three per-dataset reports carry the Partner grouping chip.
Deliverable `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261013_133143/`
(673,151,826 B; results core 153 files force-added per §3 and sha-pinned here). Headline
numbers unchanged: male-CNS ↔ FAFB the most similar pair for all 21 labels (median 0.365 vs
FAFB↔BANC 0.250, MCNS↔BANC 0.237), strongest `LNd_CRY+` 0.512, weakest `DN2` 0.100.

## The determinism witness — four generations, one hash census

Compared the `results_core_files` sha256 maps of the two 2026-10-12 passes
(`…_settled685/`, `…_tier0-21anchors/`) against the two written today. **All four generations
pin exactly 153 core files and the same 153 keys**, so the census is a straight hash join:

| files | what | agreement |
| --- | --- | --- |
| **121** | every label-level matrix (45 intra + 15 cross + `mapping_summary.csv`), **all** FAFB and **all** BANC per-neuron + type-avg files, and every `similarity_*` | **byte-identical across all four** |
| **30** | male-CNS's 15 `bodyid_similarity_*` + its 15 `type_avg_bodyid_similarity_*` | identical on `tier0-10-12` ≡ `custom-10-13` ≡ `tier0-10-13`; **the 10-12 custom pass is the only outlier** |
| 2 | `parameters.json` (timestamps, `generated_at`), `README.txt` | meta |

Measured magnitude on the outlier: `bodyid_similarity_jaccard_overall` differs in
**38,202 of 60,025** cells (max |Δ| 0.1611), `rank_corr_downstream` by up to 1.567, and its
21 × 21 type-avg fold in 418/441 cells (max |Δ| 0.0690). FAFB and BANC moved in 0 cells.

## The finding this closes

`records/2026-10-12_type_mapper-connectivity-clock-comparison-tier0-21anchors/` read the same
38,202-cell gap between the *two lanes* and concluded "the lanes are one reading at the label
level but not at the per-neuron level", attributing it to top-`k` churn at the weight-3.0 tie.
Today's custom lane is **byte-identical to the tier-0 lane on all 30 male-CNS files** — same
tree, same population, different overlay — so that gap was **a property of the 10-12 morning's
uncommitted tree, not of the lane**. The tie churn is real (neuron `100133` admits `SMP346` and
`CB3361` where the 01:16 pass admitted `ATL003`, all at weight 3.0 = `min_synapse_threshold`),
but it is *reproducible* on a given commit and the two lanes now agree on where the cut falls.
Two consequences:

- The open item in that record ("any figure citing male-CNS per-neuron scores must name the
  lane") is replaced by a sharper one: it must name the **generation**, and the live generation
  is this one. Label-level figures still need neither.
- The article's male-CNS per-neuron numbers **changed** on 2026-10-13, because the previous
  live folder was produced by a tree that tied to no commit. That is exactly the case §5
  refuses to publish.

## Decisions

- `…_20261012_011618/` (outlier) and `…_20261012_164517/` (superseded tier-0 witness) are
  archived whole to `archive/2026-10-13_superseded/141553/data/profiling_and_comparison/` —
  306 of the 358 `git mv` `R100` renames in that folder, renders beside them, nothing deleted
  (§3). Both stay readable for this comparison.
- The custom lane remains the article's lane; nothing about the drive changed.
- Quotability flips for this folder: `drocat_dirty: false` at `78ffc8e`, and the tier-0 pass
  written 23 minutes later on the same head certifies the two lanes against one commit, which
  is what the 10-12 record asked for.

## Next steps

- `55` owes the same clean-head pass (done the same afternoon — see
  `records/2026-10-13_type_mapper-morphology-clock-comparison-settled685/`).
- Any figure citing male-CNS **per-neuron** connectivity must name this generation. The deck's
  plates read rendered profiles and type-level tables rather than these matrices, so nothing
  published here is known to move — re-verify against `…_133143/` at the next export instead
  of assuming it.
