# 2026-10-26 — merged four-group bodyId heatmaps and MCNS×FAFB matrix

## Question

After the five-group merge (cd1+cd11, c102+cd201), merge MCNS **cd2 + cd21**
and FAFB **cd202 + cd203**, then rerun the MCNS/FAFB bodyId heatmaps and the
inter-dataset matrix.

## Method

1. Read the current five-group annotations and snapshot the per-bodyId
   assignment to `manual_groups/data/merged4/source_groups_merged5.csv`
   before rewriting anything.
2. Merge `cd2/cd21 → cd2+cd21` and `cd202/cd203 → cd202+cd203` in memory.
3. Order each of the 16 paired blocks by average linkage on 1 − S in both
   intra-dataset matrices. Render the MCNS (171) and FAFB (169) bodyId pages.
4. Recompute all 171 × 169 cross pairs from the original profiles with
   `ProfileComparator.combined_score(direction='both')` and
   S = (Jaccard + (rank_union + 1)/2 + cosine)/3. Row order follows the MCNS
   page, column order the FAFB page. Render the bodyId matrix and the 16 × 16
   group-mean page.
5. Rewrite both annotation CSVs and the MCNS grouped-matrix copy in the
   rendered order after every gate passed. Canonical matrices stay in source
   order.

## Result

Merges: MCNS cd2 10 + cd21 8 = **cd2+cd21 18**; FAFB cd202 6 + cd203 10 =
**cd202+cd203 16**. MCNS 16 blocks / 171 cells; FAFB 16 blocks / 169 cells.
The other merges remain cd1+cd11 (20) and c102+cd201 (16).

Within-block mean S: MCNS cd2+cd21 **0.426**, FAFB cd202+cd203 **0.478**.
Five-group parents: MCNS cd2 0.582 (n=10) and cd21 0.566 (n=8); FAFB cd202
0.791 (n=6) and cd203 0.572 (n=10). The merge lowers cohesion, most sharply
where cd202 (the tightest FAFB C/D block) is joined to cd203.

Cross matrix: 171 × 169, range 0.020–0.544. C/D group means:

| MCNS \ FAFB | c101 | c103 | c102+cd201 | cd202+cd203 |
|---|---:|---:|---:|---:|
| c1 | 0.191 | 0.083 | 0.054 | 0.137 |
| c11 | 0.072 | 0.270 | 0.135 | 0.129 |
| cd1+cd11 | 0.057 | 0.117 | 0.158 | 0.087 |
| cd2+cd21 | 0.135 | 0.149 | 0.138 | 0.218 |

The merged cd2+cd21 row peaks at the merged cd202+cd203 block; c1 peaks at
c101; the other mapped pairs also peak on their own blocks.

Outputs in `workspaces/mcns_combined_isolate_20261026/manual_groups/`:

- `figures/bodyid_combined_manual_assigned_MCNS_merged4_heatmap.html`
- `figures/bodyid_combined_manual_assigned_FAFB_merged4_heatmap.html`
- `figures/bodyid_combined_manual_assigned_MCNS_FAFB_interdataset_merged4_heatmap.html`
- `figures/bodyid_combined_manual_assigned_MCNS_FAFB_interdataset_group_mean_merged4_heatmap.html`
- ordered/order CSVs per dataset and
  `figures/MCNS_FAFB_merged4_heatmaps_README.md`
- `data/merged4/` — bodyId matrix, group means, counts, merge table, axis
  order and the five-group snapshot.

## Gates — all green

- 171 MCNS and 169 FAFB annotations cover their matrices exactly; no
  duplicate bodyIds.
- Merged blocks are 18 MCNS / 16 FAFB cells; all 16 paired blocks are
  non-empty.
- Every bodyId and annotation column is preserved through the merge/reorder.
- 20 random intra-dataset pairs per dataset reproduce the canonical matrix
  to 1e-9.
- 50 random rows of the six-way `cd_cell_pair_scores.csv` reproduce to 1e-9.
- Cross matrix is finite and inside [0, 1].
- Both annotation CSVs and the MCNS grouped matrix are in rendered order,
  verified against the emitted order tables.
- All four HTML pages exceed the minimum and show every displayed label;
  headless-Chrome screenshots checked the MCNS/FAFB block labels, the paired
  frames on the cross page and both axes of the group-mean page.

## Caveats

- The merges are user-requested, not connectivity-derived. Within-block
  cohesion falls further at each merge; the six-way split remains the most
  cohesive partition.
- An empty shared-partner set gives rank_union 0, so a no-overlap cross pair
  scores 0.167, not 0.
- Scripts `136`/`138`/`139`, the merged5 pages and the split-6 page expect
  earlier labels and are historical; the with-cd1 and BANC pages keep their
  previous grouping.
- The current four-group labels are compound (`cd2+cd21`,
  `cd202+cd203`); renaming them only changes the label, not membership.
