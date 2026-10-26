# 2026-10-26 — FAFB cd1 from the MCNS CB4091 homolog finding

> **Manual-group work relocated 2026-10-26 to `workspaces/mcns_combined_isolate_20261026/manual_groups/`; paths below are historical.**

## Question

The type mapper cannot resolve MCNS CB4091 in FAFB, leaving cd1 empty there.
Use homolog finding to identify the FAFB counterparts, with the observation
that c1/cd2 likely contain the actual cd1 cells.

## Run

DROCAT Find Homologs (`HomologFinder`, fast adjacency):

- query `CB4091`, source `male-cns:v1.0`, target `flywire_FAFB_v783`;
- `top_n=100`, `min_shared_partners=2`, `min_weight=3`,
  similarity `jaccard`;
- output:
  `data/type_mapping/FAFB-to-MCNS/TM VEV/MCNS_to_FAFB_CB4091_20261026_185849/`;
- 2,000 bodyId rows, 446 unique FAFB targets; the strongest target types are
  s-CPDN3C and s-CPDN3D.

## Selection

The user's observation was tested directly: 106 of the 446 targets are in the
FAFB reference population, and the strongest candidates sit in c1/cd2.
Selection was restricted to:

- FAFB reference cells currently in **c1/cd2**;
- target type **s-CPDN3C** or **s-CPDN3D**;
- top 20 unique targets by best Jaccard, then number of CB4091 sources, then
  adjacency (the MCNS CB4091 group has 20 cells).

The 20 selected cells were previously **c1 7 / cd2 13**. Their best Jaccard
ranges 0.184–0.333 and they are reached by 8–20 of the 20 CB4091 sources.
One stronger candidate currently in d2 (630586642, best Jaccard 0.214) was
excluded by the c1/cd2 restriction.

Full list and scores: `cb4091_fafb_homologs.csv`. Copies of the run's
`type_summary.csv` and `bodyid_results.csv` are committed beside it as
`cb4091_fafb_type_summary.csv` and `cb4091_fafb_bodyid_results.csv`.

## Result

FAFB filled groups (169): APDN3a 4, APDN3b 2, APDN3c 4, APDN3d 2, a1 22,
a2 10, ab1 10, b1 17, c1 21, **cd1 20**, cd2 13, d1 7, d2 12, e1 12,
e2 13.

BANC was deliberately not changed: its cd1 remains empty, and its groups are
still c1 12, cd2 31, ab1 3, a2 3, APDN3d 8, etc.

The FAFB filled heatmap was redrawn with the cd1 block. The FAFB tree scene
was regenerated with 15 groups; the tree panel shows `cd1 20` (13,999,515 B,
sha256 `66996968074b62268bbe86b36ecb892ddb3bc9df36fb18374482b19dc5070645`).
MCNS and BANC scenes were regenerated unchanged in group membership.

## Outputs

- `cb4091_fafb_homologs.csv` — 20 selected targets, scores, previous group.
- `cb4091_fafb_type_summary.csv`, `cb4091_fafb_bodyid_results.csv` — run
  evidence copies.
- `bodyid_combined_manual_assigned_FAFB_heatmap.html` and the FAFB
  assigned ordered/order CSVs — redrawn with cd1.
- `manual_group_assignment_filled.csv` — FAFB rows updated to cd1; BANC rows
  byte-identical before/after.
- `manual_groups_FAFB.html` — tree scene with cd1.
- `cb4091_fafb_homologs_README.md` — short selection note.

## Gates — all green

- 20 unique selected targets, all FAFB reference cells, all previously in
  c1/cd2, all target type s-CPDN3C/D.
- FAFB counts sum to 169; cd1 is 20.
- BANC rows are unchanged.
- FAFB heatmap and tree scene contain cd1; the tree panel was checked in a
  non-WebDriver browser.
- Homolog run and evidence copies exist; source run recorded.

## Caveats

- This is a top-20 homolog ranking, not a one-to-one bodyId pairing; the
  scores are weak-to-moderate (best Jaccard 0.18–0.33). It is evidence for
  review, not an asserted identity.
- The selected 20 are constrained to c1/cd2 and to C/D target types; one d2
  candidate with best Jaccard 0.214 was excluded by that restriction.
- BANC cd1 is still empty; only FAFB was changed in this pass.
- The previous 132/133/134 records are superseded for FAFB cd1; BANC and
  MCNS counts remain as recorded there.
