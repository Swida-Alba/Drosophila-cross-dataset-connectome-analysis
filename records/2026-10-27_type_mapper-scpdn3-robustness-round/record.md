# 2026-10-27 — robustness round: moving outliers by minimizing inter-type similarity

## Question

One more regrouping round: find outliers in generation 2 and move them by
minimizing **inter-type** similarity instead of maximizing intra-type
similarity, balancing the two so each bodyId is as robust as possible in its
assigned group.

## Method

`191_robustness_round.py` starts from `balance_max_e1e2_reverted` (gen 2) and
scores every s-CPDN3 cell:

- `intra` — mean combined S to its group, self excluded.
- `inter_max` / `inter_mean` — mean S to each other group; maximum and mean.
- `pressure = (inter_max + inter_mean) / 2`.
- `silhouette = (intra − inter_max) / max(intra, inter_max)`.

A destination qualifies only if it:

1. keeps `intra` above `max(0.15, intra − 0.03)`;
2. lowers **both** `inter_max` and `inter_mean`;
3. raises the silhouette.

The destination with the lowest pressure is chosen. The three e2→e1 cells
reverted by the user are locked and reported separately.

## Outliers and dispositions

Generation 2 has **9 negative-silhouette** cells and 8 borderline cells
(`0 < silhouette < 0.05`). The clear outliers:

| dataset | bodyId | group | silhouette | best inter-type destination | Δ silhouette | disposition |
|---|---|---|---:|---|---:|---|
| FAFB | 720575940612148210 | a1 | −0.329 | ab1 | +0.560 | **move** |
| FAFB | 720575940619354673 | e2 | −0.219 | e1 | +0.343 | locked (user revert) |
| MCNS | 64828 | e2 | −0.198 | e1 | +0.295 | locked (user revert) |
| MCNS | 36307 | cd1 | −0.180 | bd1 | +0.267 | **move** |
| FAFB | 720575940614519157 | cd1 | −0.175 | d3 | +0.245 | **move** |
| FAFB | 720575940628665360 | a2 | −0.129 | d2 | +0.007 | stay — no inter reduction |
| MCNS | 144835 | e2 | −0.087 | e1 | +0.060 | locked; no inter improvement |
| MCNS | 149587 | c1 | −0.080 | cd2 | +0.030 | stay — no inter reduction |
| FAFB | 720575940617085504 | a1 | −0.028 | d3 | −0.037 | stay — no improvement |

Several negative cells (628665360, 149587, 617085504) have a max-intra or
max-silhouette destination, but it **raises** an inter-type term, so the
inter-type criterion rejects the move. This is the intended difference from
the earlier intra-maximizing rounds.

## Selected moves (robustness_3)

| dataset | bodyId | side | old → new | intra | inter_max | inter_mean | silhouette before → after |
|---|---|---|---|---|---:|---:|---:|
| MCNS | 36307 | R | cd1 → bd1 | 0.340 → 0.415 | 0.415 → 0.379 | 0.144 → 0.141 | −0.180 → **0.180** |
| FAFB | 720575940612148210 | R | a1 → ab1 | 0.253 → 0.377 | 0.377 → 0.290 | 0.112 → 0.104 | −0.329 → **0.329** |
| FAFB | 720575940614519157 | R | cd1 → d3 | 0.345 → 0.418 | 0.418 → 0.389 | 0.158 → 0.155 | −0.175 → **0.175** |

The three moves are stable under the same criterion: a second pass finds no
qualifying move.

## Result

Counts after gen 3:

| group | a1 | a2 | ab1 | b1 | bd1 | c1 | cd1 | cd2 | d3 | d1 | d2 | e1 | e2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MCNS | 20 | 9 | 12 | 16 | 9 | 14 | 16 | 11 | 10 | 10 | 8 | 10 | 14 |
| FAFB | 19 | 9 | 13 | 17 | 8 | 12 | 14 | 12 | 10 | 10 | 8 | 12 | 13 |

| scheme | moves | count gap | max gap | MCNS L/R max/sum | FAFB L/R max/sum | negative cells |
|---|---:|---:|---:|---:|---:|---:|
| gen 2 | 0 | 10 | 2 | 1/3 | 3/13 | 9 |
| balanced_2 (no 612148210) | 2 | 10 | 2 | 1/3 | 3/11 | 8 |
| **robustness_3** | **3** | **12** | **2** | **1/3** | **3/9** | **7** |

The three moves fix the three worst outliers, but the group-mean shifts create
two weak new negatives: MCNS 56763 (cd1, −0.014) and FAFB 637807677 (ab1,
−0.037). Neither has a qualifying inter-type move in a second pass. The
remaining gen-3 negatives are 64828 and 619354673 (locked; both would move to
e1 under the criterion), 144835 (locked; no inter-type gain), 149587 (c1),
628665360 (a2) and the two new weak ones. 617085504 becomes positive after
612148210 leaves a1.

The count gap worsens 10 → 12 because moving FAFB 612148210 makes a1/ab1
asymmetric (19/13). The count-neutral `balanced_2` alternative (36307 +
614519157) keeps the gap at 10 and leaves 8 negative cells; it is documented
but not rendered.

## Files

- `robustness_round/neuron_robustness.csv` — every cell's intra/inter metrics,
  best inter-type destination and decision.
- `outliers.csv` — 17 cells with silhouette < 0.05 and their dispositions.
- `candidate_moves.csv` — the 5 cells that qualify (3 selected + 2 locked).
- `selected_moves.csv`, `moved_cell_robustness.csv`.
- `residual_outliers.csv` — gen-3 cells still below 0.05 silhouette.
- `group_counts.csv`, `group_gaps.csv`, `scheme_summary.csv`.
- `{MCNS,FAFB}_sCPDN3_robustness_annotation.csv` — gen-3 full tables.
- Heatmaps:
  `figures/cd2_d1_regrouping/sCPDN3_robustness_round_heatmap_{MCNS,FAFB}.png/svg`.
- Scenes: `scenes/{mcns,fafb}_scpdn3_robustness_round.html` (13.8 / 12.7 MB,
  untracked), manifests and previews tracked.
- `run_manifest.json` — bytes and SHA-256 for every file.

## Gates — all green

- 159 MCNS / 157 FAFB cells; 3 moves, all with lower inter_max, lower
  inter_mean, higher silhouette and the intra floor met.
- Counts match the gen-3 vectors; L/R max/sum MCNS 1/3, FAFB 3/9 (within the
  pre-existing maxima 1 and 3).
- Count gap 12, max 2.
- A second pass finds no qualifying move.
- Heatmaps and both scenes written; scene annotation hashes match the current
  tables.

## Caveats

- `612148210` has 12 MCNS linker partners; after the earlier a1→ab1 moves,
  10 stay in a1 and 2 are in ab1. The move aligns it with the two moved
  partners but splits the majority; it is also the main count-gap cost.
- `36307` is CB4091 with no FAFB linker partner; the move consolidates the
  CB4091 family with 80536/55950 in bd1.
- `614519157` is s-CPDN3D + CB3764 with no MCNS linker partner; d3 is its
  native D family and the move makes d3 10/10 across datasets.
- The locked e2 cells are not resolved: 64828 and 619354673 remain negative
  and would move to e1 by this criterion; 144835 has no inter-type gain and
  staying is consistent. The earlier e1/e2 correction stands.
- The two new negatives (56763, 637807677) are weak and have no qualifying
  inter-type move; do not move them without morphology.
- Working generation 3 only; the canonical 31-type production is unchanged.
  `d3` remains working-only. Connectivity-only evidence; no fine morphology
  was checked beyond the rendered skeletons.
