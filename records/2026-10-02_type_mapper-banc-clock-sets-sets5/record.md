# sets5: page 3 gains the A−C / C−A row — 12 panels

**Date** 2026-10-02 · **Script** `analysis/08_banc_clock_sets_vs_mapped.py --stamp sets5`
**Dataset** `banc_v888` for A/C/D; `data/processed/type_mapper-clock_profile_groups.json` for B

## Question

Add the third row the article was missing: plate **A − C** and **C − A** beside **A ∩ C**, so the
page closes on the partition `A ∪ C = (A−C) ⊔ (A∩C) ⊔ (C−A)` = 80 + 82 + 51 = **213** rather than
asserting it in prose.

## Census before any rendering

`gate_panels` reported no empty and no duplicate panel across the 12; `relations_not_plated`
re-asserted **B − (A ∪ C) = 0** (B ⊆ A ∪ C) and `A ∪ B ∪ C = A ∪ C = 213`. Membership export
`banc_clock_set_membership.csv` is 213 rows (one per neuron in A∪B∪C∪D = A∪C);
`banc_native_annotations.csv` carries the same 213 with BANC's own three columns, and its
Sub Class partition is DN3 133, DN1p 27, *(no Sub Class)* 18, APDN3 12, LNd 12, LPN 7, DN1a 4 —
**51 of the 213 have no `Class` value at all**, which is exactly the neurons only the lineage
label reaches. The exact-match census: `DN3` 133 against `APDN3` 12 (so `contains` on DN3 would
have made C 145), and set D's LPN names resolve to the same 7 neurons as `Sub Class == 'LPN'`.

## Panels

| set | n | render |
| --- | -- | ------ |
| `A_native` | 162 | 175.4 s |
| `B_mapped` | 198 | 193.6 s |
| `C_DN3` | 133 | 83.9 s |
| `D_curated` | 64 | 113.9 s |
| `A_or_C` | 213 | 204.3 s |
| `A_and_B` | 153 | 173.8 s |
| `A_and_C` | 82 | 55.4 s |
| `AC_not_B` | 15 | 19.1 s |
| `A_minus_C` | 80 | 130.3 s |
| `C_minus_A` | 51 | 33.4 s |
| `B_only` | 45 | 31.0 s |
| `A_only` | 9 | 16.9 s |

1231.0 s for 1205 neuron-draws = **1.02 s per neuron**.

## Layout

`place(12, 3.1256)` → 6 rows × 2, panel **90.0 × 28.79 mm**,
bottom 255.76 of 287.0 mm, `overflows = False`.
12 panels cost nothing in scale against 10: at two columns the width/aspect term binds until the
7th row, so both give 90.00 × 28.79 mm. All 12 share one crop box
`[709, 604, 2550, 1193]` and every panel passed the clip gate
(`panel_gate = {"empty": [], "duplicates": []}`). Captions go through DejaVuSans.ttf with
`unicode_operators = True`, so the page draws ∪ ∩ − rather than substitutes.

Deck after this run: 3 pages on 3 distinct slide parts (`slide1–3.xml`), and
`overflowing_shapes = []`.

## Decisions

- The A/C partition is plated in all three parts instead of the page claiming it in a caption.
- `B − (A ∪ C)` stays unplated because it is empty; the caption states the inclusion, and
  `relations_not_plated()` stops the run if that ever stops being true.

## Next

Supersede `banc-sets-sets4` and its record into `archive/2026-10-02_pre-sets5/`.

DROCAT `76777ad` at write time, `drocat_dirty: True` — per `AGENTS.md` §5 a dirty tree is a
working figure, not a quotable one. The chain also spanned a head move: stage 04 *started* on
`9004dda` (measured in the run log at 16:12:26) and every record was written after it reached
`76777ad`, so provenance names one tree while page 1's pixels may span two. `statvis`, which
`visualize_skeleton` imports at module level, was among the files dirty mid-chain.
