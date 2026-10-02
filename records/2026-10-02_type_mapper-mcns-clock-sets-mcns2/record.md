# mcns2: page 4 re-rendered on the shared mesh alpha

**Date** 2026-10-02 · **Script** `analysis/13_mcns_native_clock_sets.py --stamp mcns2`
**Dataset** `male-cns:v1.0`

## Question

Nothing new was asked of this page: it had to be rebuilt because `05` reconstructs the deck from
one page. It now inherits `04.MESH_ALPHA` instead of its own literal, so its template outline has
the same opacity as pages 1–3.

## Result

| set | n | render |
| --- | -- | ------ |
| `M_native` | 52 | 27.5 s |
| `B_mapped` | 204 | 44.5 s |
| `B_not_native` | 152 | 30.0 s |

102.0 s. `M = 52` from the 10 curated names, `B = 204`, and the measured collapses still hold:
`M ∩ B = 52 ≡ M`, `M ∪ B = 204 ≡ B`, `M − B = 0`, `B − M = 152` — which is why the page is three
panels plus the name table in the fourth grid cell (`place(3, aspect, reserve=1)` →
58.35 × 34.0 mm, bottom 111.0 mm).
Deck after this run: 4 pages, `overflowing_shapes =
[]`.

## Next

Supersede `mcns-sets-mcns1` and its record into `archive/2026-10-02_pre-mcns2/`. The server
re-verification recorded against mcns1 (cell-for-cell, 0 differing cells, 0 clock hits in all 50
columns) still stands: the annotations did not change, only their presentation.

DROCAT `76777ad` at write time, `drocat_dirty: True` — per `AGENTS.md` §5 a dirty tree is a
working figure, not a quotable one. The chain also spanned a head move: stage 04 *started* on
`9004dda` (measured in the run log at 16:12:26) and every record was written after it reached
`76777ad`, so provenance names one tree while page 1's pixels may span two. `statvis`, which
`visualize_skeleton` imports at module level, was among the files dirty mid-chain.
