# 54 tier-0 — the lane-crossing witness on the aligned head: 21/21 anchors, 151/153 files identical to the custom lane

**Date**: 2026-10-18 16:43 → 17:06 · **Script**: `analysis/54_connectivity_clock_comparison.py --stamp tier0-21anchors --lane tier0` (the record was re-generated at 17:07 with `--skip-run` after the two lanes were separated) ·
**DROCAT**: `d563b940722359ec35322a1a01738c0529b7c489` on `v4.5.0`, **`drocat_dirty: false`** (clean worktree with shared caches) ·
**Grade**: **quotable** as the lane witness; it supersedes no article number.

## What this pass certifies

The tier-0 `label_mapping_file` overlay on the same 21 labels and three volumes,
`aggregation_level = type`, bodyId level ON, partner grouping ON. The anchor
gate that failed on 2026-10-10 is green: **`inter_anchors` = all 21 labels,
`dropped_inter_anchors` empty**.

## Witness vs the custom lane on the same commit

Over the 153 pinned core keys, **151 are byte-identical** to
`profiling_…_20261018_170625/`; the only two differences are this lane's own
`parameters.json` and `README.txt`. That includes the 30 male-CNS per-neuron
files and their type-average folds — the files that moved between the 10-12
tree passes — so the "lanes differ per-neuron" reading is not a lane property.
Against the 2026-10-13 tier-0 generation the same 121/153 reproduce, and the 30
that move are the BANC/cross label matrices caused by `5b0ce822`'s mixed-type
partner fold (see the custom record).

## Deliverables — all gates green (eleven)

`data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170631/`
(674,745,617 bytes; 153-file core force-added). All matrices are the same shapes
as the custom lane; the BANC zero-connection member is the same
`720575941487532610`. The core files are force-added as relative symlinks to
their custom-lane counterparts where identical; both manifests' sha256 pins
re-hash clean through the links. `run_manifest.json` carries the tier-0 anchor
witness and gates; `provenance.json` the clean head.

## Decisions

- The article lane stays the custom one; this folder is the lane-crossing
  witness beside it.
- The 2026-10-13 tier-0 generation is superseded and archived under
  `archive/2026-10-18_superseded/175202/`.
