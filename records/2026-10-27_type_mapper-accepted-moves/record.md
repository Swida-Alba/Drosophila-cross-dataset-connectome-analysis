# 2026-10-27 — review decision: reject MCNS 75568, accept all FAFB

## Question

Apply the review of the 18 current moved neurons:

- **MCNS:** reject 75568; accept the other 8.
- **FAFB:** accept all 9.

## Method

`197_accept_review_moves.py` builds generation 5 (`accepted_moves`) by returning
MCNS 75568 from cd2 to d3. The other 17 moves stay. It recomputes counts/gaps,
re-renders the MCNS combined subgroup scene with 8 red moved rows, and reuses
the FAFB combined subgroup scene unchanged because all its moves are accepted.

The MCNS scene keeps the flat subgroup legend: one green entry per assigned
subgroup with `[pre]`/`[post]`/`[pre+post]` and cells shown, plus one red entry
per accepted moved cell. No native-type level.

## Result

Current moves: **17** (MCNS 8, FAFB 9). Rejected: MCNS 75568 (d3→cd2, returned
to d3). The ledger now reads **17 current / 5 reverted / 2 pre-round**, 29
events.

Counts after the reject:

| group | a1 | a2 | ab1 | b1 | bd1 | c1 | cd1 | cd2 | d3 | d1 | d2 | e1 | e2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MCNS | 20 | 9 | 12 | 16 | 9 | 14 | 16 | **10** | **11** | 10 | 8 | 10 | 14 |
| FAFB | 19 | 10 | 13 | 17 | 8 | 12 | 14 | 12 | 10 | 10 | 7 | 12 | 13 |

The count gap becomes **16** (max 2), up from 14: the revert moves MCNS cd2
from 11 to 10 (gap −2) and d3 from 10 to 11 (gap +1). L/R is unchanged in
maximum: MCNS 1/3, FAFB 3/11.

MCNS scene population layers (flat legend):

| subgroup | role | cells shown |
|---|---|---:|
| a1 | pre | 20 |
| ab1 | post | 10 |
| bd1 | post | 6 |
| c1 | pre | 14 |
| cd1 | pre | 16 |
| cd2 | post | 8 |
| d3 | post | 10 |
| moved rows | — | 8 |

d3 and cd2 are post-only now (the 75568 d3→cd2 move is no longer in the set),
so the MCNS scene has no `[pre+post]` row. Total cells 92.

FAFB is unchanged: a1 [pre] 19, ab1 [post] 10, c1 [pre] 12, cd1 [pre] 14,
cd2 [post] 8, d3 [post] 8, 9 moved rows, total 80.

## Files

- `accepted_moves/{MCNS,FAFB}_sCPDN3_accepted_annotation.csv` — gen-5 tables.
- `accepted_moves/accepted_moves.csv`, `rejected_moves.csv`.
- `accepted_moves/group_counts.csv`, `group_gaps.csv`, `combined_scenes.csv`,
  `README.md`, `run_manifest.json`.
- `scenes/mcns_moved_neurons_by_subgroup.html` + manifest + preview
  (re-rendered with 8 moves).
- `scenes/fafb_moved_neurons_by_subgroup.html` + manifest + preview
  (unchanged, all 9 accepted).
- `move_ledger/` — updated to 17 current / 5 reverted / 2 pre-round.
- Script: `197_accept_review_moves.py`.

## Gates — all green

- 75568 returned to d3; 17 accepted moves, no duplicates.
- MCNS counts cd2 10 / d3 11; FAFB unchanged; totals 159/157.
- Count gap 16, max 2; MCNS L/R max 1, FAFB max 3.
- MCNS scene has 8 moved rows and 7 subgroup rows; FAFB scene still has 9
  moved rows and 6 subgroup rows.
- Ledger 17/5/2, 29 events.

## Caveats

- The reject is a curation decision; it costs two count-gap units versus gen 4.
- The rejected 75568 individual scene from the earlier set remains on disk as a
  historical artifact but is not part of the accepted combined scene.
- The MCNS combined scene was overwritten with the 8-move version; the gen-4
  9-move scene is preserved in history/record only.
- Scene HTML files are untracked; manifests and previews are tracked.
- Working generation 5 only; canonical 31-type production is unchanged; no
  synapses.