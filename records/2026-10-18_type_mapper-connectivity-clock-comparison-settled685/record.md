# 54 — the connectivity comparison on the aligned head: 121/153 files reproduce, the 30 that move are the BANC mixed-type fold

**Date**: 2026-10-18 16:43 → 17:07 · **Script**: `analysis/54_connectivity_clock_comparison.py --stamp settled685 --lane custom` ·
**DROCAT**: `d563b940722359ec35322a1a01738c0529b7c489` on `v4.5.0`, **`drocat_dirty: false`** (run from a clean git worktree of that commit with the shared caches symlinked; the main checkout was carrying a sibling session's uncommitted `vispath` edit) ·
**Grade**: **quotable**.

## Question

The same drive as the 2026-10-13 generation: the 21 settled clock labels in
all three volumes, `group_partners_by_mapping=True`, custom groups, bodyId
level ON, K = 25 / M = 5 / minimum synapse 3 / both directions. What
reproduces on the aligned head, and what moved?

## Reproduction witness vs the 2026-10-13 generation

Hash-comparison over the 153 pinned core keys of the custom lane:

- **121 byte-identical** — every per-neuron matrix (`bodyid_similarity_*`), every
  `type_avg_bodyid_*`, every MCNS and FAFB label matrix, and the MCNS↔FAFB cross
  column.
- **32 differ** — `parameters.json`, `README.txt`, and **30 label matrices**:
  all 15 BANC intra label matrices and all 15 cross label matrices. Max |Δ|
  **0.015** on the BANC intra jaccard matrix and **0.023** on the cross jaccard;
  the MCNS↔FAFB cross column is byte-identical.
- **Cause**, read from the new `parameters.json -> partner_fold_mixed`: the 63
  commits between `78ffc8e` and `d563b94` include `5b0ce822` *"one owner keys a
  neuron"*, whose partner-collapse fold now refuses to merge a native type the
  mapper governs only **partially**. Three BANC partner types are left raw:
  `CB1215` (label `LPN`, 1/5 residual), `CB2438` (`s-CPDN3C`, 1/6), `CB2901`
  (`s-CPDN3E`, 1/9). The old fold merged them into their labels. The BANC
  individual profiles are semantically identical (same weights; only the order
  of tied partners differs), and the BANC per-neuron matrices are byte-identical.
  This is a **typing-contract change at the label level**, not a lane or cache
  artifact. The partner-resolution counts moved accordingly
  (`mapped 64,704 / unmapped 5,360 / bridged 3,272 / conflict 2,280`).
- **The two lanes on this commit**: the custom and tier-0 cores are 151/153
  byte-identical (only their own `parameters.json`/`README.txt` differ), at both
  granularities. The 30 male-CNS per-neuron files that moved between the 10-12
  tree passes are identical here.

## Deliverables — all gates green (ten)

`data/profiling_and_comparison/profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/`
(674,756,150 bytes; 153-file core force-added). All 21 intra label matrices are
21 × 21; the bodyId matrices are 245 / 242 / 197 square (BANC's missing one is
the zero-connection neuron `720575941487532610`, checked against its cache);
the cross overview is 21 labels × 3 dataset-pair columns; all 21 inter anchors
formed. `run_manifest.json` carries the 153 sha256 pins, parameters and gates;
`provenance.json` carries the clean head.

**Post-run render fix (2026-10-18):** the four `report*.html` files were made
self-contained by inlining the Plotly bundle (5.0 / 9.7 / 11.9 / 12.0 MB). The
run's own external `plotly.min.js` path blanked every card in the user's Chrome
even though headless Chrome rendered it; the inline copy removes the
external-path/cache/server-root dependency. The shared `plotly.min.js` stays on
disk (hardlinked) for the suite's standalone heatmaps and reruns. No matrix,
members or gate changed.

**Chrome file-access fix:** macOS TCC let Chrome read the hub but returned
`ERR_ACCESS_DENIED` for the linked per-dataset reports (Safari could read them).
The hub's `com.apple.macl` grant was copied to the per-dataset and suite reports,
and `open_report_in_chrome.command` serves the run folder on localhost and opens
the hub in Chrome, so every relative link is an HTTP request with no file grant
needed. The permanent alternative is granting Google Chrome access to the
Documents folder in System Settings → Privacy & Security → Files and Folders.

Headline readings that did not move (the MCNS↔FAFB column is byte-identical):
MCNS↔FAFB is the most similar pair for all 21 labels, median 0.365; strongest
`LNd_CRY+` 0.512; weakest `DN2` 0.100. The BANC type-level cells are the new
reading under the mixed-type fold and should be cited from this generation.

## Decisions

- The 2026-10-13 connectivity generation is superseded and archived under
  `archive/2026-10-18_superseded/175202/data/profiling_and_comparison/` (its
  records beside it).
- The article keeps the custom lane; the tier-0 witness was run beside it and
  then **retired at the user's request** (2026-10-18). Its folder and record are
  archived under `archive/2026-10-18_tier0-lane-retired/`; the 153-file core is
  preserved as hardlinks to this custom lane, so the witness keeps no duplicate
  bytes and the custom folder is the only live connectivity lane.
- A BANC label/cross number must name `d563b94`; the per-neuron matrices and the
  MCNS/FAFB readings are the same numbers as `78ffc8e`.
