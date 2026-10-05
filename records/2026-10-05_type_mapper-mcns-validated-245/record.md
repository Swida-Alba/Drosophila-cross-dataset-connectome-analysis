# 2026-10-05 — `26` republished with `16`'s tenth column: male-CNS gains none of it

**Question.** `16` split the two acts of a BANC revalidation into `custom_annotation` (a type) and
`match_annotation` (a token). `26`'s contract is "`16`'s columns verbatim + the derived `settled_type`",
so what does the male-CNS side of the pair look like now?

**Script.** `python analysis/26_mcns_validated_245.py`. Output
`data/clock_validated_expanded/MCNS_validated_245.csv`, **245 × 10**, `9084fe22cd9b…`; the previous
file at `archive/2026-10-05_superseded/170327/data/clock_validated_expanded/`.

**The shape, and why `26` rather than `23` carries the new column.** `23`'s route table stays at its
eight columns — a disposition token is a BANC act (`22`/`27`), and male-CNS has no revalidation to
record. `26` therefore *supplies* `match_annotation` itself, empty, between `custom_annotation` and
`settled_type`, and three gates make that honest rather than decorative:

- `16`'s live header must equal the expected **nine** and `23`'s must equal those nine minus
  `match_annotation` — a rename on either side refuses the run instead of republishing a new shape;
- any non-empty `match_annotation` in `16`'s male-CNS roster refuses ("that column is BANC's
  revalidation of a mapping, and there is no such act in this roster" — `29` refuses it too);
- `settled_type(annotation, mapped, match)` is called with all three, so the derivation path is
  literally the one `16`/`27` use, and the `human_retyped` basis cannot appear here by accident.

**What did not move, because nothing here wrote it:** 245 rows, `claimed 204 / pooled 15 /
route_added 26`, `fafb_mapped_type` empty on all 26 route rows, `settled_type` filled 245/245 with
basis `curated 34 / mapper_unique 211`, and the same 5 multi-valued cells settling away from their own
first token. Both `24` run readings re-traced to their own bytes
(`runs/AtoE/allocation.csv 7d72d218ee64…`, `runs/AtoD/allocation.csv a95f3a7ccfa5…`), identical
letters; `16`'s MCNS roster re-verified unchanged after the write.

**DROCAT `6020293`, dirty at this run's read** (a sibling's DROCAT edits); no DROCAT module is
imported on this path, so the manifest's input digests are the reproducibility contract, as with `27`.
