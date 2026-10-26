# 2026-10-26 — unified C/D group names between MCNS and FAFB

## Question

The four-group state had matching memberships but different names:
MCNS c1/c11/cd1+cd11/cd2+cd21 versus FAFB c101/c103/c102+cd201/
cd202+cd203. Unify the names between the two datasets.

## Method

Use the MCNS names as canonical and rename the four FAFB C/D groups by the
`137` mapping:

| FAFB old | unified (= MCNS) |
|---|---|
| c101 | c1 |
| c103 | c11 |
| c102+cd201 | cd1+cd11 |
| cd202+cd203 | cd2+cd21 |

The other 12 groups already shared their names. Snapshot the merged4
assignment per bodyId to `data/unified/source_groups_merged4.csv` before
rewriting, rename the FAFB `user_group` values, rebuild the block order, and
rerender the MCNS/FAFB bodyId pages, the 171 × 169 inter-dataset matrix and
the 16 × 16 group-mean page.

Because this is intended to be a naming-only change, the gates demand exact
identity with merged4 for bodyId order, intra-dataset values, cross matrix
and group means.

## Result

Both datasets now use the same 16 labels: APDN3a-d, a1, a2, ab1, b1, c1,
c11, cd1+cd11, cd2+cd21, d1, d2, e1, e2. Block counts differ as before by
dataset: c1 16/14, c11 6/8, cd1+cd11 20/16, cd2+cd21 18/16 (MCNS/FAFB);
total 171/169.

Within-block mean S is unchanged: MCNS cd1+cd11 0.354, cd2+cd21 0.426;
FAFB cd1+cd11 0.369, cd2+cd21 0.478.

Cross matrix: 171 × 169, values and bodyId order identical to merged4,
range 0.020–0.544. C/D group means (one name per row and column):

| MCNS \ FAFB | c1 | c11 | cd1+cd11 | cd2+cd21 |
|---|---:|---:|---:|---:|
| c1 | 0.191 | 0.083 | 0.054 | 0.137 |
| c11 | 0.072 | 0.270 | 0.135 | 0.129 |
| cd1+cd11 | 0.057 | 0.117 | 0.158 | 0.087 |
| cd2+cd21 | 0.135 | 0.149 | 0.138 | 0.218 |

The cd2+cd21 row peaks at cd2+cd21 (.218); c1 peaks at c1 (.191);
c11→c11 .270 and cd1+cd11→cd1+cd11 .158.

Outputs in `workspaces/mcns_combined_isolate_20261026/manual_groups/`:

- `figures/bodyid_combined_manual_assigned_MCNS_unified_heatmap.html`
- `figures/bodyid_combined_manual_assigned_FAFB_unified_heatmap.html`
- `figures/bodyid_combined_manual_assigned_MCNS_FAFB_interdataset_unified_heatmap.html`
- `figures/bodyid_combined_manual_assigned_MCNS_FAFB_interdataset_group_mean_unified_heatmap.html`
- ordered/order CSVs per dataset and
  `figures/MCNS_FAFB_unified_heatmaps_README.md`
- `data/unified/` — matrix, group means, counts, name map, axis order and
  the merged4 snapshot.

## Gates — all green

- Both annotations cover their matrices exactly; no duplicate bodyIds.
- Both datasets have exactly the same 16 group names after the rename.
- Merged block sizes are 20/18 (MCNS) and 16/16 (FAFB).
- BodyId order and intra-dataset matrix values equal merged4 exactly.
- Cross matrix and group means equal merged4 after applying the rename.
- 20 random intra-dataset pairs per dataset and 50 six-way pair rows
  reproduce to 1e-9.
- Annotations and the MCNS grouped matrix are in rendered order.
- All four HTML pages show the unified labels; headless-Chrome screenshots
  checked the FAFB c1/c11/cd1+cd11/cd2+cd21 blocks and the identical axes on
  the group-mean page.

## Caveats

- Naming-only revision: membership, block order, values and cohesion are
  identical to merged4. The merges themselves remain user-requested and
  lower cohesion relative to the six-way split.
- The compound names `cd1+cd11` and `cd2+cd21` are retained as the unified
  vocabulary; the FAFB groups did not previously contain FAFB cd1 or cd11
  cells, so the name refers to the matched MCNS group, not FAFB native types.
- Earlier merged4/merged5/split-6 pages keep their original labels; the
  with-cd1 and BANC pages are unchanged.
- An empty shared-partner set gives rank_union 0, so a no-overlap cross pair
  scores 0.167, not 0.
