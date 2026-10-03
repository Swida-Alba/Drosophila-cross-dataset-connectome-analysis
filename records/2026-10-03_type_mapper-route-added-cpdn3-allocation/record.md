# Allocating the 26 route-added male-CNS neurons to a FAFB s-CPDN3 letter

**Date** 2026-10-03 · **Script** `analysis/24_route_added_cpdn3_allocation.py`
**Runs** `--stamp cpdn3_AtoE` (candidate letters A–E) and `--stamp cpdn3_AtoD --letters A,B,C,D`
(the question as asked) — both reusing the profiled boards via `--skip-conn` / `--skip-morph`
**Datasets** probes + reference blocks `male-cns:v1.0`; FAFB targets `flywire_FAFB_v783`; mode `exact`
**Outputs** `data/processed/type_mapper-cpdn3-allocation-cpdn3_{AtoE,AtoD}/allocation.csv` (+ the
calibration, precision, coherence, TM VEV evidence and CB*-detail tables beside each)

## Result — superseded by section 9, read that first

**Section 9 is the current answer.** The table below is the calibrated internal frame only; the user's
evidence rule — the `family` cell's **union window of top-3 by rank_union and top-3 by jaccard**, with
`rank_union > 0` as the strong threshold — puts `CB4091` on **C 14 / D 6**, not D 15 / B 5. Both frames
are published side by side in the pack; neither is averaged into the other.

| | allocated | how firm |
| --- | --- | --- |
| **`SMP217` × 6** | **`s-CPDN3A` — all six** | unanimous 5/5 independent instruments in both readings (3 unanimous even with E in the set); pooled-likelihood margin **109–144** |
| **`CB4091` × 20** | **`s-CPDN3D` 15**, `s-CPDN3B` 5 | margins 8–89; grades majority 10 / supported 8 / weak 2. **Zero C**, against the user's "mostly C/D" — the D half of that reading is right and the C half is an artifact of the frame (see §4) |

Both candidate-set readings give the identical census. The 26 are **not** `CB*`: no instrument
sustains a non-clock letter, and the two neurons whose TM VEV top-1 was a FAFB `CB*` come out `B`
with a `weak`/`supported` grade and their CB* recorded as counter-evidence.

## 1. The premise about where the 26 came from is confirmed, and it refines `23`

`23` states `route_added` = "no FAFB clock pair's pool mentions the neuron". True at the **type-pair**
level. At the **bodyId** level the **FAFB→MCNS** `family` cells reach all 26 — source
`flywire_FAFB_v783` query `circadian_clock`, target `male-cns:v1.0`, so a `CB4091`/`SMP217` name in
their `target_*` columns is a **male-CNS** neuron being scanned backward — and that is how they entered
the population, exactly as the user said:

- `expansion/target_matches.csv` — a row for every one of the 26, each with a FAFB `primary_source_type`.
- `gap_fill/gap_fill_dedup.csv` — **candidates 9 / relatives 17**. The 9 candidates are the six
  SMP217 + `36307`/`58554`/`80517`; the 17 relatives are the rest of CB4091.
- `expansion/relatives.csv` — the branches that pulled them in: `s-CPDN3B→CB3252`, `s-CPDN3D→CB3508`,
  `s-CPDN3D→SMP223` for CB4091; `s-CPDN3A→SMP216` for SMP217.
- `gap_fill/gap_fill_levels.csv` — `high` 8 (all six SMP217 + `58554`, `80517`), `medium` 1
  (`36307`), `advice` 17.
- `validation/examinees.csv` — the six SMP217 appear as `ahead_target_type` of `s-CPDN3A→SMP228`
  invaders at `ahead_rank=1` (jaccard up to 0.4314) with `counts_toward_restrictive_fill=True`;
  the CB4091 examinee rows are `in_query_family=False` and count toward nothing.

So `route_added` should be read as "unclaimed by an adopted flow", not "unseen by the validator".
`23`'s record needs that refinement.

## 2. The board

Reference groups are the male-CNS neurons `15` claims for each letter, **five of each lent out as
controls and removed from their own group**; the 26 probes are single-member groups. 0 of the 26 sits
inside any reference block (asserted), so every probe is genuinely out-of-group.

| | A | B | C | D | E | total |
| --- | --- | --- | --- | --- | --- | --- |
| claimed male-CNS | 31 | 22 | 16 | 25 | 24 | 118 |
| in the group | 26 | 17 | 11 | 20 | 19 | 93 |
| as controls | 5 | 5 | 5 | 5 | 5 | 25 |
| FAFB's own neurons | 38 | 25 | 32 | 37 | 25 | 157 |

Board = 144 male-CNS neurons. The 26 are enumerated only by `23`'s 245 table — `16`'s 219 cannot
contain an unclaimed neuron and `15`'s pair file names neither type in any column, so `17`/`18`'s own
input tables could not have supplied them.

## 3. Calibration — and precision, which is the statistic that actually governs

`17`'s machinery on a five-letter board, 75 control reads per letter per view:

| connectivity view | A | B | C | D | E |
| --- | --- | --- | --- | --- | --- |
| resolution (right-answer rate for a known X) `group` | 0.80 | 0.96 | 0.97 | **0.47** | 0.95 |
| resolution `pair_mean` | 0.97 | 1.00 | 0.99 | **0.57** | 1.00 |
| **precision** (of reads answering X, how many were truly X) `group` | 0.92 | 0.83 | **0.66** | 0.80 | 0.91 |
| **precision** `pair_mean` | 0.97 | 0.94 | **0.69** | **0.94** | 0.97 |

Two readings of the same table, and they point in opposite directions for the two letters at issue:

- **A known s-CPDN3D neuron is answered C ~44 % of the time** (`group`) / ~41 % (`pair_mean`). That is
  `18`'s SMP227 finding — "a plurality for C says almost nothing, the hard comparison is D-against-C" —
  reproduced on a wider board. It means *resolution* for D looks bad.
- **But when the instrument answers D it is right 0.80–0.94 of the time, and when it answers C only
  0.66–0.69.** Precision is the statistic that decides how a call may be read, and it says: **a D here
  is strong evidence; a C here is the instrument's leak bucket.**

Morphology, same control design (chance 0.20 for five letters):

| instrument | correct/25 | resolution | where controls land | precision A/B/C/D/E | votes? |
| --- | --- | --- | --- | --- | --- |
| `MCNS morph_vector_v2` | 20 | 0.80 | A5 B7 C8 **D0** E5 | 0.73 / 0.58 / 0.52 / **0.20** / 0.73 | yes — **D-blind**, as `18` found |
| `MCNS morph_nblast` | 6 | 0.24 | **C16** D8 A0 B1 E0 | — | **excluded**: 0.24 against a 0.20 floor with 64 % of reads landing C is a coin toss, not a meter |
| `MCNS->FAFB morph_v2` | 13 | 0.52 | A2 B5 C2 D9 E7 | 0.56 / 0.33 / 0.56 / **0.22** / 0.58 | yes, but its own C and D precision are both ≤ 0.56 |

## 4. The frame split — TM VEV says C, the male-CNS-internal statistics say D

Per-instrument argmax census over the 26 probes (`AtoE/allocation.csv`):

| instrument | A | B | C | D | non-clock |
| --- | --- | --- | --- | --- | --- |
| `tmvev` primary FAFB source type | 6 | **0** | **13** | 6 | 1 blank |
| `tmvev` backward top-1 | 6 | 0 | 12 | 6 | 2 (CB1798, CB2021) |
| `MCNS->FAFB morph_v2` (vs FAFB's own A–E) | 6 | 0 | **12** | 8 | 0 |
| connectivity `group` (vs the claimed MCNS blocks) | 12 | 2 | **0** | 12 | 0 |
| connectivity `pair_mean` | 6 | 6 | **0** | 14 | 0 |
| `MCNS morph_vector_v2` | 7 | 11 | 5 | 0 | 0 |
| **pooled likelihood** | 6 | 5 | **0** | 15 | 0 |

This is not noise, it is **two reference frames disagreeing systematically**:

- Anything measured **against FAFB's own annotated s-CPDN3 neurons** — TM VEV's cross-dataset
  max-similarity pick, and the cross-dataset morphology — answers **C** (12–13 of 20).
- Anything measured **inside male-CNS against the blocks the mapper claims** answers **D** (12–14) and
  **never once says C** (0 of 26).

The tie-breaker is precision, and it is asymmetric in exactly this direction: the internal frame's C
answers are 0.66–0.69 precise (that is its leak bucket, fed by the 44 % D→C confusion — the confusion
runs D→C, so a C-preferring frame is the one with the documented failure mode), while its D answers
are 0.80–0.94 precise. The FAFB-facing reads are the ones whose C is unqualified: TM VEV's
`primary_source_type` is a max over a branch pool, and §9 plus the register's I-3 entry say a top-of-window
max is a ranking, not a verdict — the same run's own `pool_category` for all 26 is empty.

**So the recorded answer is D, with the C disagreement stated as the counter-evidence rather than
resolved away.** A reader who weights the FAFB-annotated frame higher would read these as C; the data
for that reading is in `tmvev_evidence.csv` and in the `argmax_votes` column of every row. Three
FAFB→MCNS `family` cells — 09-28 (`8bd99e6`), 10-03 `curated` (`5c6b4fe`), 10-03 `full` — give the
identical C-heavy census, so the disagreement is with the frame, not with a stale run.

## 5. The two CB* neurons the user asked about

| | `68760 CB4091_R` | `71417 CB4091_R` |
| --- | --- | --- |
| TM VEV backward top-1 | FAFB **CB1798** | FAFB **CB2021** |
| `backward_top1_in_branch` | **False** | **False** |
| fill level | `advice` | `advice` |
| out-map rows from any clock source | **0** | 7 (`s-CPDN3C`, `s-CPDN3D`; best clock jaccard 0.1724) |
| relative branches | CB3252 / CB3508 / SMP223 | CB3252 / CB3508 / SMP223 |
| internal connectivity calls | group A, pair_mean **B**, v2 **B**, cross C | group A, pair_mean **B**, v2 **B**, cross C |
| pooled call, margin | **B**, 17.3 (grade supported 2/4) | **B**, 10.3 (grade supported 2/5) |
| recorded as | `non_clock_top_matches = CB1798` | `CB2021` |

**The visual premise checks out exactly.** The rendered scene
(`plot-3d_FAFB_CB1537_CB1789_etc5_20260928_223502-CB4091_homolog_candidates`) holds FAFB types
`CB1379, CB1508, CB1537, CB1749, CB1789, CB1798, CB2021` — it *does* contain both top-1 types the user
looked at, so their judgement covers the right neurons. And neither is a clock neuron: FAFB `CB1798`
is **2 neurons**, `CB2021` **7 neurons**, both with empty `cell_type` and 0 of the 242. A top-1 that is
`in_branch=False`, `advice`-level, and drawn against pools of 2 and 7 is §9's positional-window leak,
not a homology — the independent instruments agree with the eye, and land these two on B (weakly)
rather than on the CB* or on C. The same CB*-flavoured pull appears in the adopted Find Homologs run
(`homologs_MCNS_to_BANC_CB4091_…`, whose target dataset is **banc_v888**): its top BANC types are
`CB1379 0.1929`, `SMP286 0.1821`, `CB1508 0.1594` — CB-named, non-clock, and in a third volume.

## 6. Allocation, bodyId by bodyId (`AtoE`; `AtoD` differs only in grades)

| bodyId | instance | allocated | grade | margin | bodyId | instance | allocated | grade | margin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 18681 | `_L` | **D** | supported 2/5 | 37.8 | 71417 | `_R` | **B** | supported 2/5 | 10.3 |
| 36307 | `_R` | **D** | supported 2/5 | 34.2 | 78467 | `_L` | **D** | majority 4/5 | 55.5 |
| 41310 | `_R` | **D** | weak 1/5 | 22.1 | 79028 | `_L` | **B** | majority 3/5 | 9.5 |
| 47043 | `_R` | **B** | supported 2/5 | 15.3 | 80517 | `_R` | **D** | majority 3/5 | 68.3 |
| 55950 | `_R` | **D** | majority 3/5 | 89.3 | 80536 | `_L` | **D** | majority 3/5 | 86.5 |
| 56763 | `_L` | **D** | weak 1/5 | 8.0 | 81097 | `_R` | **D** | supported 2/5 | 49.0 |
| 58554 | `_L` | **D** | majority 4/5 | 77.9 | 82806 | `_R` | **D** | supported 2/5 | 22.2 |
| 67273 | `_R` | **D** | majority 3/5 | 38.9 | 99620 | `_L` | **D** | majority 3/5 | 28.3 |
| 68760 | `_R` | **B** | supported 2/4 | 17.3 | 551584 | `_L` | **D** | supported 2/5 | 21.9 |
| 69368 | `_L` | **B** | majority 3/5 | 43.4 | 580843 | `_L` | **D** | majority 3/5 | 18.0 |
| 32796 | `_R` | **A** | unanimous 5/5 | 116.7 | 55787 | `_R` | **A** | majority 4/5 | 113.6 |
| 39416 | `_R` | **A** | unanimous 5/5 | 113.9 | 103556 | `_L` | **A** | majority 4/5 | 109.1 |
| 79077 | `_L` | **A** | unanimous 5/5 | 112.5 | 99524 | `_L` | **A** | majority 4/5 | 116.8 |

The six SMP217 are the firm result and they are corroborated from four independent directions: every
instrument in every frame, TM VEV's highest fill grade (`high`, `native` bar, jaccard 0.255–0.431,
`primary_in_branch=True` on all six), the highest internal coherence on the board (**0.377** vs every
reference group's own 0.128–0.171), and the *separate* BANC-side decision the curator already made
(`user_data/banc_mapped_type_annotations.csv`: BANC's six `SMP217` → `s-CPDN3A`).

The 20 CB4091 are also a real block: their internal mean similarity **0.201** exceeds every reference
group's own internal (0.128–0.171), so they are one population — the open question is the letter, not
whether they belong to the s-CPDN3 series.

## 7. A self-correction, because it moved 13 neurons

**The first aggregation in this run was wrong and it said `C 7 · D 6 · 7 unassigned`.** It counted each
instrument's argmax equally and let TM VEV contribute **three** columns
(`primary_source_type`, `backward_top1_source_type`, `best_clock_source`) — three views of *one*
backward scan. So a single instrument held three votes, the intra-MCNS connectivity views were
out-numbered 3-2, and the least precise letter in the whole table won by counting. The tell was
`logbf_for`: every one of those seven C rows had logBF **0.34–0.79** while the D hypothesis beside them
carried **12–49** — a metric that grades well for both hypotheses is a broken checker, not a tie.

The fix is `pooled_likelihood` (§3's formula summed over views, which is what discounts a C plurality
against the measured D→C rate) and TM VEV counted **once**. It moved 13 neurons from C to D and made
zero C calls. A second, smaller fix in the same pass: the grade was counting the pooled statistic as
one of its own independent votes — a self-reference that would have shown `3/6` where the honest
number is `2/5`.

What would have caught it earlier: printing precision before aggregation. That table is now written
into every run folder (`letter_precision.csv`), because it is the one statistic a reader needs before
trusting any call here.

## 8. What this does not do

**No claim set moved.** `15`/`16`/`23` were read, not rewritten (manifest hashes: `…_245.csv ec059cbb…`,
`fafb_clock_to_mcns_v1_0.csv 1d3af4e5…`), B stays **204**, and the 26 stay `route_added`. Nothing here
writes a curated file: adopting an allocation means a `user_data/` table with per-neuron `basis` and
`counter_evidence`, then `03 → 15 → 16 → 23` and deck pages 3–4 — a separate decision, and §9's rule
(only adopted-flow pools may back "the mapping maps something") is untouched by a proposal.

Grading: DROCAT `c50233e` **dirty** (`provenance.json`) — a sibling session mid-edit. `24` calls
DROCAT's comparers rather than restating them, so §5 withholds a quotable grade until a clean head;
every number above is reproducible from the two output folders and the two reused run folders
(`data/raw/profiling/profiling_MCNS_ref_s-CPDN3A_etc_20261003_200019`, and the morphology pair cache
`data/processed/type_mapper-cpdn3-allocation-cpdn3_26b/morph_pairs_long.csv`). The TM VEV corroboration
carries its own grades (`8bd99e6` dirty, `5c6b4fe`, `4117338`-era full cell).

## 9. Re-inspection on the rule the claim was made from — the window, and rank_union > 0

**Asked for:** "use the top-3 connectivity of Jaccard and rank_union as evidence, and rank_union > 0 is
strong… my assertion that they are mostly s-CPDN3C/D are from the connectivity data, the homolog
backward tab of `…/full-map TM VEV/type-map-validation_FAFB_to_MCNS_family_curated_20261003_012612/report.html`."

That tab is **`Homolog · backward — 518 target bodyIds`**, and its per-neuron hover list is the file
`expansion/target_matches.csv → backward_topN_union`. The run's own glossary defines it precisely:

> **union window** — the hover list is the UNION of the top-3 hits by rank_union and the top-3 by
> jaccard (deduped, listed in chain order), so a hit that is rank-1 on one metric while invisible on
> the other still shows.
> **primary match** — the published chain-best hit of the per-bodyId scan (**Jaccard first, rank_union
> as the tie-break**, bodyId last).

That second line is the thing I had wrong in reading: `primary_source_type` is a **jaccard-first** pick,
so it is a different statistic from the window. Parsing the window is `24.window_evidence()`, and the
window is what the claim was made on.

| | window rule (C/D by top-3 ∪ top-3) | strong = a window `rank_union > 0` | internal frame | frames agree |
| --- | --- | --- | --- | --- |
| `SMP217` × 6 | **`s-CPDN3A` 6** | **5 of 6** (best +0.2281, +0.2011, +0.0950, +0.0904, +0.0695; `99524` −0.0936) | `s-CPDN3A` 6 | **6/6** |
| `CB4091` × 20 | **`s-CPDN3C` 14, `s-CPDN3D` 6, nothing else** | **1 of 20** — `80536` at +0.0492 | D 15, B 5 | 6/20 |

**The assertion holds.** Every one of the 26 lands on the s-CPDN3 series under its own evidence rule,
and `CB4091` splits C/D exactly as said (C-leaning 14:6). SMP217 → A is stronger than anything else on
the board: 5 of 6 strong, and all its window hits are `s-CPDN3A` **and** in-branch (`ib` on every row).

**And the threshold carries the real news: rank-ordering, not rank agreement.** 19 of 20 `CB4091` rows
have **no positive `rank_union` anywhere in their window** (best values −0.04 to −0.57; e.g. `18681`
top-3 = `s-CPDN3C −0.35, s-CPDN3D −0.41, s-CPDN3C −0.51`). `rank_union` is the signed Spearman over the
partner-type **union**, so ≤ 0 says the two profiles do not positively rank-agree at all however well
they overlap on jaccard. So the C/D assignment is a *jaccard* result; the letter is C or D, and this
evidence does not say how C or D — which is precisely where the internal frame's D 15 / B 5 is allowed
to stand beside it rather than being reconciled away.

**The two `CB*` rows resolve differently under the window.** `68760`'s window is
jaccard-top-3 `CB1798 0.152 / s-CPDN3C 0.143 / CB1508 0.140` + rank_union-top-3 three non-clock names,
so with non-clock types excluded its clock majority is **`s-CPDN3C`** (weak: max ru −0.17). `71417`'s
rank_union top-3 is `CB2021` ×3 and its jaccard top-3 is `CB2021 / s-CPDN3C / CB2021`, so it is also
**C** (weak, −0.18). That is *weaker* evidence than §5 implied: `68760` has **0** clock rows in its
out-map, and `71417` has 7 — the C in both windows comes from a single jaccard row apiece, so my §5
"the internal instruments land them on B" is the honest counter-reading, not a resolved call.

**Cross-generation:** parsing the window for all three `family` cells (09-28 `8bd99e6`, 10-03 curated
`5c6b4fe`, 10-03 full) gives the **same clock-letter set for 26/26** — so the rule is stable across
nine days of validator work and across the route scope, exactly as the `primary_source_type` census was.

**Repacked:** `fafb_type_by_window_rule` + `window_strength` + both top-3 lists + `window_all_hits`
(each hit with its `ru`/`j` and an `ib` flag) + `window_non_clock_hits` + `fafb_type_by_internal_frame`
+ `frames_agree` are now columns of the pack CSV; `adopt` became rule-driven — **ready 12** (6 SMP217;
6 CB4091 where the window is strong or both frames name the same letter with a firm grade),
**hold 14**. `25` also dropped `morph_MCNS_to_FAFB_null_p95`: `18`'s `by_type()` never writes that
column (the p95 map is applied in its `main()`), so the pack was carrying a column empty on all 26
rows. The null information that does exist is `above_null_share`.

## 10. Decisions this raises for the user

1. **`SMP217` → `s-CPDN3A` is ready to adopt** if you want it: unanimous, `high` fill, in-branch, and
   matching your BANC-side decision.
2. **`CB4091` should not be adopted as a single letter yet.** The two frames split C-vs-D for 15 of
   20 neurons and the internal frame's D precision (0.94) is the only number that favours one side.
   The 5 `B` calls (incl. both CB* neurons) rest largely on the D-blind `vector_v2` and are weak.
3. **What would settle it:** a `restrictive`-mode read of the same 26 (the candidates-only tier, where
   branch pools are narrower), and an arbor inspection like `12`'s for the 5 `B` neurons — the same
   evidence class `16`'s second pass called "the weakest: no arbor inspection exists for these three".
