# 224 — E→E visual/other split of the dataset rows  (2026-11-04)

**Question.** The 34-row clock-bar comparison needs an E→E visual wedge for the FAFB and MCNS dataset rows; `222` saves only the combined E→E share.

**Method.** Rebuild the `222` L2 rows, keep the E→E cells (via E, source E), split by the source type's `222`/`187` category (visual vs other), divide by the target EIO weight, and take the equal-type mean over **all** non-clock targets (including <5-body types). The clock E→E visual/other split is not recomputed here: it is the existing `196` per-clock mean used by `223`.

**Result.** FAFB: E→E visual **11.70%**, other **19.72%** (combined 31.42%, n=7,987); MCNS: E→E visual **8.78%**, other **25.20%** (combined 33.98%, n=11,706).

**Outputs.** `tables/15_ee_visual_dataset_rows.csv`; `tables/16_ee_visual_by_type_<ds>.csv` (per-target evidence).

**Caveats.** Source category is a type metadata mode; BANC has no category metadata and is excluded; anatomy, not physiology.

**Provenance.** DROCAT `4be59fc52e213e0ee053bffda71b791ee56b67ea`, dirty=False; script `analysis/224_dataset_ee_visual.py`.
