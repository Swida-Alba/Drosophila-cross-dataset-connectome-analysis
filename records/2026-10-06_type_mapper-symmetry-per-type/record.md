# 2026-10-06 — `36`: per-type left/right symmetry of the page 1–3 populations

**Question.** The deck's first three plates publish three bases per volume — page 1 the adopted
claims, page 2 each volume's own roster, page 3 the published validated tables (FAFB being §0's
242 throughout). How left/right symmetric is each of the 21 types in each published population —
`symmetry = |left − right| / (left + right)`, one row per (page, type), one file per dataset,
every membership cited to the table its page drew?

**Script.** `python analysis/36_symmetry_per_type.py` (one run this stamp). Inputs and what each
cites: `03`'s profile groups (`…clock_profile_groups.json`) for page 1; `21`'s plated membership
CSVs committed with the banc213 run (`mcns219_rows`/`banc213_rows`, placed by `fafb_row`) for
page 2; the two published validated tables (placed by `settled_type`) for page 3. Side attribution
comes from each VOLUME'S OWN index — no name guessing across volumes:

- **MCNS**: `instance` suffix `_L`/`_R`, corroborated against the index's `somaSide` (`L`/`R`
  agree on every neuron where both are known; the 18 `M` neurons still carry lateral instance
  names — the suffix decides). 0 unclassified on every page.
- **BANC**: the index's `Soma side` column. The 6 `SMP217` neurons carry an EMPTY side and are
  reported as `unclassified` — they enter no denominator: `symmetry` uses left+right only (page 1
  has 5, pages 2–3 have 6 — the claims never adopted the sixth).
- **FAFB**: no side column exists, so the soma `position` x decides against a midline found as the
  largest gap in the clock population's sorted x — **531,828 nm, gap 143,608 nm**, population
  split 120/122 (both gated: width ≥ 30k nm, each side ≥ 90 neurons). Anchor, reported not gated:
  v783 annotates **two** `5th-LNv` neurons (1L + 1R) — the type's pairing is an annotation fact,
  not this script's assumption.

**Outputs.** `data/symmetry_per-type/{FAFB,MCNS,BANC}_symmetry_per_type.csv` — 63 rows each
(3 pages × 21 types), columns `page, basis, placement_source, type, left, right, unclassified,
total, symmetry`. Every (page, dataset) total gated to the published count: FAFB 242×3, MCNS
204/219/245, BANC 198/213/198.

**What the numbers say (page 3, the published bases).** Every volume is near-symmetric overall
(FAFB 120L/122R, MCNS 123L/122R, BANC 99L/93R + 6 unclassified). The standouts: **BANC
`s-CPDN3E` is strongly left-biased (10L/3R + 1 unclassified, symmetry 0.538)** — partly the
curation's doing (2 of its claimed neurons were removed today as uncorrected rejections); BANC
`s-CPDN3C` leans right (7L/12R, 0.263); FAFB `DN2` is 1L/2R (0.333). Nothing else exceeds 0.1
except scattered small-n types where one neuron moves the ratio.

**Gates that ran.** Membership totals per page; sides tile each row; index coverage of every page
bodyId; the MCNS suffix/somaSide corroboration; the FAFB midline gap. A first pass refused on a
wrong anchor assumption (v783's `5th-LNv` is 2 neurons, not 1) — fixed to report-only before
anything was written.

**Not claimed.** A symmetry figure, not a claim set: no count here moves any claim basis (§9).

## Addendum (same session): the unclassified sides assigned via `37`

`37` validated a skeleton-density side rule on BANC's 207 labeled neurons (207/207 in-sample;
split-half CV mean 0.9906) and assigned the 6 empty-`Soma side` neurons with it — discovering
en route that the BANC x axis runs OPPOSITE to the index's `Soma side` labels, which is exactly
the kind of convention assumption validating on labeled distributions catches. This script now
consumes `data/symmetry_per-type/BANC_unclassified_side_assignment.csv` (manifest
`side_attribution.BANC_assignment` carries its sha) for empty-sided neurons only. The BANC file's
`unclassified` column is 0 on every page: page 1 → 100L/98R, pages 2–3 → the six join their
density sides, and `s-CPDN3E` (page 3) settles 10L/4R, symmetry 0.4286. The FAFB caveat stands:
FAFB has no labeled sides to validate against, so its left/right naming remains axis-relative
(`36`'s x<mid=left convention) — if FAFB shares BANC's mirrored convention, the FAFB file's side
NAMES would swap while every symmetry VALUE stays identical.
