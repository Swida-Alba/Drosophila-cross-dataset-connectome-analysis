# 54 — the tier-0 lane on the same clean head: 21/21 anchors again, and now byte-identical to the custom lane at the per-neuron level

**Date**: 2026-10-13 13:32 → 13:56 · **Script**: `analysis/54_connectivity_clock_comparison.py --lane tier0 --stamp tier0-21anchors` ·
**DROCAT**: head `78ffc8e7969cf64876a323bc9d9e0c7aee48b1b3` on `v4.5.0`, **`drocat_dirty: false`** ·
**Grade**: **quotable** — same commit as the custom-lane pass written 23 minutes earlier, which is the
certification `records/2026-10-12_…tier0-21anchors/` asked for in its Next steps.

## Question

Two claims, both previously measured only on dirty trees:
1. does the tier-0 `label_mapping_file` overlay still form all 21 inter-dataset anchors on this
   repo's population (the 2026-10-10 pass published 19 × 3 silently; DROCAT `5e80190` fixed the
   branch order and added the `dropped_inter_anchors` disclosure)?
2. the 10-12 pass found the lanes differ **at the per-neuron level** (38,202 of 60,025 male-CNS
   cells) while agreeing at the label level, and left it as an open item that "any figure citing
   male-CNS per-neuron scores must name the lane". Is that a property of the lane?

## Result — all eleven gates green

`inter_anchors` = **21/21**, `dropped_inter_anchors` = **empty**; intra label matrices 21 × 21 × 3;
intra bodyId matrices 245 / 242 / 197² with the `{bodyId}_{label}({native})` axes gated per member;
type-avg 21 × 21 × 3; cross overview 21 × 3; still exactly one profile-less member
(`720575941487532610`, BANC, zero connection rows); Partner grouping chip present.
Deliverable `data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261013_135537/`
(673,141,293 B — the same byte total as its 10-12 predecessor; core 153 files force-added and
sha-pinned here).

Against its own predecessor (`…_20261012_164517/`, run on `8b96cfed` **dirty**):
**151 of the 153 pinned core files byte-identical**, the two exceptions being `parameters.json`
(timestamp) and `README.txt`. `5e80190` + the report split moved no number on this lane.

## The cross-lane witness — the finding

Hash-compared against today's custom-lane folder (`…_20261013_133143/`) and against both
2026-10-12 folders, over the 153 shared core keys:

- **All 30 male-CNS per-neuron files (15 `bodyid_similarity_*` + 15 `type_avg_*`) are
  byte-identical across `tier0-10-12`, `custom-10-13` and `tier0-10-13`.** The only generation
  that differs is `custom-10-12`, and it differs by exactly the 38,202-of-60,025-cell, max-0.1611
  gap the 10-12 record measured between the lanes.
- FAFB's and BANC's per-neuron files, and every label-level matrix in all four generations, are
  byte-identical.

So the answer to question 2 is **no**: the per-neuron divergence was never a lane property. It
was the 2026-10-12 01:16 custom pass running on an uncommitted tree whose top-`k` cut fell
differently at the `min_synapse_threshold = 3.0` tie (neuron `100133`: that pass admitted
`ATL003`, every pass since admits `SMP346` + `CB3361`). The two overlays, on one commit, are one
reading at *both* granularities.

## Decisions

- **The open item closes as re-stated**: a figure citing male-CNS per-neuron connectivity names
  the *generation*, not the lane. Both 2026-10-13 folders are the same reading; `…_133143/` is
  the one the article cites (the lane the deck's matrices were built on), and this folder is the
  lane-crossing witness beside it.
- Nothing here supersedes the custom-lane pass (`54`'s default drive stays `custom`), so both
  2026-10-13 generations stay live and the two 2026-10-12 ones are archived
  (`archive/2026-10-13_superseded/141553/…`, one `git mv` rename per tracked file, §3).
- `--lane tier0` needs no change: its eleventh gate (`inter_anchors` == the 21 labels and
  `dropped_inter_anchors` empty) is what makes this re-checkable at all.

## Next steps

- The top-`k` tie-break is now the only remaining non-determinism-shaped observation on this
  read path: it is stable per commit but flips between commits, so a cross-generation witness
  like this one is the only defence. Worth a line in `docs/rules/data-caveats.md` if another
  generation moves male-CNS's per-neuron matrices again.
