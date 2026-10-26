# 2026-10-26 — Fill the unmapped manual-group neurons and redraw

> **Manual-group work relocated 2026-10-26 to `workspaces/mcns_combined_isolate_20261026/manual_groups/`; paths below are historical.**

> > **FAFB cd1 superseded 2026-10-26 by `135`:** 20 CB4091 homolog targets from c1/cd2 now form FAFB cd1. BANC rows and the other group counts remain as recorded here.

> **Superseded 2026-10-26 by `134`:** the `a3` group was renamed `a2`; eight FAFB low-margin cells were reassigned and the BANC mapper transfer was rerun. Current labels, counts and scene hashes are in `records/2026-10-26_type_mapper-manual-group-a2-margin-repair/`.

## Question

Remove the explicit `unmapped` block from the FAFB/BANC manual-group heatmaps:
assign the unmapped FAFB neurons to their nearest manual group by combined
connectivity, then assign the unmapped BANC neurons through the FAFB–BANC
mapping.

## Method

**FAFB (nearest connectivity).** For each of the 31 unmapped FAFB neurons,
compute the mean combined similarity to the already mapped members of every
manual group; assign the highest-mean group. No unmapped block is a candidate.
The filled table records the winning mean, the second group, and the margin.

**BANC (mapper transfer).** For each of the 35 unmapped BANC neurons, find the
FAFB→BANC mapper row(s) containing that BANC bodyId in
`claimed_body_ids` > `valid_target_body_ids` > `pool_target_body_ids`. The
row's FAFB source type and bridge label identify the FAFB fine counterpart
neurons; their completed manual groups are counted. A unique/majority group
wins. When the FAFB counts tie, the BANC combined similarity to the BANC
members already in the candidate groups breaks the tie; all mapping
candidates are eligible and the evidence string names them. No mapper-row
fallback was needed.

## FAFB result

31 nearest assignments: **c1 11, cd2 8, d2 8, ab1 3, b1 1**. Mean margin:
min 0.0020, median 0.0343, max 0.3816; margins are recorded per neuron.

Filled blocks (169): APDN3a 4, APDN3b 2, APDN3c 4, APDN3d 2, a1 22, a3 10,
ab1 13, b1 18, c1 25, cd2 25, d1 7, d2 12, e1 12, e2 13. There is no cd1 FAFB
bodyId counterpart, so that block remains absent.

## BANC result

35 mapper transfers: **25 unique/majority + 10 connectivity tie-breaks**.
The 7 unmapped APDN3 neurons went to APDN3d through the BANC tie-break;
CB3095/CB2438 → c1; CB1449/CB3192/CB3508 → cd2; CB3764 → cd2 2 + ab1 1;
CB3449/CB3767 → d2.

Filled blocks (126): APDN3a 4, APDN3d 8, a1 28, a3 3, ab1 4, b1 13, c1 9,
cd2 33, d1 1, d2 8, e1 7, e2 8. APDN3b/APDN3c and cd1 remain absent in BANC.

## Outputs

`data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/`:

- `bodyid_combined_manual_assigned_FAFB_heatmap.html`
- `bodyid_combined_manual_assigned_BANCv888_heatmap.html`
- `FAFB_bodyid_combined_manual_assigned_ordered.csv`,
  `BANCv888_bodyid_combined_manual_assigned_ordered.csv`
- `FAFB_bodyid_combined_manual_assigned_order.csv`,
  `BANCv888_bodyid_combined_manual_assigned_order.csv`
- `manual_group_assignment_filled.csv` — original, FAFB-nearest and
  BANC-mapping assignments with evidence and margins.
- `combined_manual_assigned_README.md`

The 131 explicit-unmapped pages are preserved.

## Gates — all green

- All 169 FAFB and 126 BANC reference bodyIds are assigned; no unmapped block.
- FAFB nearest uses only mapped manual groups.
- Every unmapped BANC bodyId is in a mapper claimed/valid/pool row.
- BANC ties use connectivity only among mapping candidate groups; no
  mapper-row fallback was triggered.
- Both HTMLs contain the displayed block labels and exceed the minimum size;
  headless Chrome screenshots verified both pages and colour bars.

## Caveats

- FAFB nearest margins can be small; the two closest cases are ~0.002.
  The filled assignment table carries the margin for every neuron.
- BANC transfer is type/mapper-based, not one-to-one bodyId homology. Ten
  assignments required a BANC connectivity tie-break and are flagged as such.
- New BANC groups can appear from mapping even when no BANC fine group was
  previously mapped (notably d2 via CB3449). The explicit-unmapped 131 pages
  remain the conservative view.
- Group sizes are not expected to match the MCNS groups: FAFB/BANC fine
  populations differ and the transfer is not a 1:1 pairing.
