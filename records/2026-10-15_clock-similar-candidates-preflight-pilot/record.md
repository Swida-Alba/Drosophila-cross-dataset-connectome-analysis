# 60 — preflight and the engineering pilot of the clock-candidate study ran; the protocol's cost model is now measured, and its proposed C floor is not

**Date:** 2026-10-15. **Script:** `analysis/60_clock_similar_candidates.py` (with
`analysis/_clock_candidate_support.py`, `analysis/config/clock_similar_candidates_v2.json`).
**Plan:** `todo-list/plan-2026-10-14-clock-similar-candidates.md`, document revision 4 → 4.1,
protocol `drocat_clock_candidates/v2`.
**Datasets:** `flywire_FAFB_v783`, `male-cns:v1.0`.
**Backend:** DROCAT `2b892f9d`, branch `v4.5.0`, **dirty** — see *Evidence level*.

## Question

Revision 4 of the plan specified a connectivity-prerequisite → vector_v2-qualification →
NBLAST-benchmark study but had never been executed. This pass answers the two things the plan
itself gates everything else on: does the specified chain actually run end to end on this
population, and what does it cost per unit. No candidate result is claimed and none was sought —
the pilot selects queries by seed and label, never by score.

## Method

`preflight` re-derives AGENTS.md §0 from the neuron index rather than trusting
`fafb_circadian_clock.csv`, gates both rosters against `53`'s LabelMapper in both directions,
captures the live backend (sha, branch, dirty paths, the seven §8 per-file digests, the eleven
function signatures the study calls), censuses the caches, freezes the parent rosters and the
seeded background, and publishes the counted workload.

`pilot` runs one hash-selected eligible cell per settled label — 22 FAFB, 23 male-CNS, including
both 5th-LNv cells and MCNS's four-cell `5thsLNv_LNd6` subdivision — through the whole chain at a
declared depth: profiles → the C floor `max(Q95(background), label-weighted Q25(between-label))`
→ batched production vector_v2 qualification over one fixed target universe per volume, with the
driver-side null ledger and its parity against the helper. Three passes were run
(`smoke` at 40 background, `batchcheck` at 1,200, `cohort` at the config's 5,000); the manifests
in this folder keep their own names.

## Answer — what the run measured

**The chain runs.** 5,242/5,242 FAFB and 5,245/5,245 MCNS profiles resolved; 115,302 and 120,612
connectivity pairs scored in 158 s and 178 s; 11,308 and 11,776 morphology pairs qualified with
**zero unassessable rows** and zero silently missing pairs; Gate A (a pair traceable from query
id through connectivity evidence to a finite morphology score and an actual verdict) is green on
both volumes.

**The proposed C floor measures ≈ 0 and so does not yet discriminate.** At full declared depth
`τ_C(q)` came out **median 0.0000, max 0.0090 (FAFB)** and max 0.0042 (MCNS): most background
cells share no partner with a clock cell, so their p95 cosine is 0, and a label-balanced Q25 of
between-clock-type similarity is small because many type pairs genuinely are dissimilar. The gate
reduces to "profile non-empty and cosine > 0" and passed 1,716/110,000 (1.56%) and
1,513/115,000 (1.32%) background pairs. The plan forbids tuning a floor to *increase* survivors;
raising it is open and is now the decision the cohort stage must lock first.

**Morphology is stricter on outsiders than on clock cells — the direction the design needs.**
Clock references clear their own query's null-p95 bar at 30.0% (1,590/5,302 FAFB) and 19.7%
(1,108/5,612 MCNS); C-passing candidates clear at 5.6% (335/6,006) and 4.0% (246/6,164). Per-query
null bars span 0.125–0.500 and 0.084–0.482, a 4–6× range that vindicates judging each pair
against its own query's bar rather than a pooled threshold.

**Cost model, which is what the pilot was for.** Profiles 4.4 ms/neuron cache-fed (FAFB) after a
one-time 19.8M-row index build, 62.3 ms/neuron (MCNS, whose path reads neuron CSVs); connectivity
scorer 456 µs (FAFB) and 492 µs (MCNS) per direction call; morphology **0.0254 s/pair FAFB and
0.049 s/pair MCNS batched** — MCNS pays a native→render transform per target. Fast-search
nomination costs **73.1 s/query (FAFB) and 114.8 s/query (MCNS)**, so §9.1.7's default of fast
search × 2 metrics over 487 queries is ≈ 25 hours and cannot be the primary lane; the enumerated
parent scoring that produced 346k scorer calls in 158 s can. Peak RSS ≈ 9.3 GB. The derived cohort
budget table is plan §15.8.

**Availability bounds the design.** FAFB's morphology-visible population is 2,623 vectorized ids
of 139,255 (1.9%), 0 discoverable raw skeletons, 51 CAVE files; MCNS 3,511 of 176,422 with 3,736
skeletons local. Preflight counted 4,903/5,000 and 4,911/5,000 background cells needing
acquisition, so a background-wide morphology control is not a budget this pilot licenses — the
Phase D control runs on C-passing background cells only. ~3% of the parent (166 FAFB, 232 MCNS)
has no usable partner set and is recorded as `profile_absent_or_empty`, never as a biological fail.

**Two defects the plan could not have caught by reading code** (plan §15.9): my `c_gate` conflated
"no cosine supplied" with "insufficient basis" and marked 26,400 assessable pairs unassessable —
fixed, then every branch unit-proven in both directions; and profile-key resolution scanned the
whole dict per pair, so 35% of my published per-call cost was the driver's own bookkeeping
(707 → 456 µs/call at the same depth). Both were invisible to inspection. A quantile test also
caught the config spelling a percentile where the code wanted a fraction (25 vs 0.25), which
walked the weighted quantile off the end of its own array.

**Three plan claims confirmed by doing.** The revision-4 null-ledger procedure works without any
backend change: the driver-side draw matched the helper's null n on **45/45 queries** and its bar
to <1e-9. The batching amendment (§15.1) holds the D1 safety *better* than the rule it supersedes
while costing 5.7× less, because a per-query call leaves the target store nothing to reuse
(`loaded/saved = 0`) — which is what made FAFB repay 241 skeleton fetches on every one of 22 calls.
And the metric-identity trap is real but detectable only from the data: the export never names its
sort column (400/400 rows `not_exposed`), so rank monotonicity is the evidence — rows are
descending in cosine and not in jaccard/weighted-jaccard/rank-union/rank-corr, verified 200/200.

## Deliverables

- `records/2026-10-15_clock-similar-candidates-preflight-pilot/` — `record.md`,
  `preflight_run_manifest.json`, `pilot_manifest.json` (cohort), `pilot_manifest-smoke.json`,
  `pilot_manifest-batchcheck1200.json`, `provenance*.json`.
- `data/profiling_and_comparison/clock_similar_candidates/manifests/` — `input_manifest.json`,
  `signatures.json`, `availability.json`, `workload_estimate.json`,
  `pilot_measured_costs.json`, `run_registry.json`, per-stage checkpoints.
- `…/tables/` Parquet plus `…/tables/csv/` CSV views: `queries`, `parent_roster`,
  `background_ids_*`, and `pilot_{connectivity_pairs,connectivity_gate,connectivity_reference_bars,
  vector_pairs,null_ids,null_parity,morphology_bars,qualification_batches,nominations}` per volume.
  **The committed core is the 15 CSV views under 1.5 MB** (1.4 MB total: bars, parity, null ids,
  reference bars, batch accounting, nominations, queries, background); the per-pair tables
  (`pilot_connectivity_pairs`, `pilot_connectivity_gate`, `pilot_vector_pairs`, `parent_roster`,
  21–22 MB each) stay Parquet-only on disk — their first pass wrote full CSV mirrors totalling
  105 MB, which is neither compact nor committable, so `write_frame` now gates the view by size and
  the oversized mirrors were removed after verifying each Parquet sibling. Verdict counts for those
  tables are published in `pilot_measured_costs.json` and the manifests above.
- `…/backend_runs/<run_id>/<dataset>/pilot_*` — the backend's own exports, kept with the study.
- Plan revision 4 (§14 audit record, six locked defects) and revision 4.1 (§15 measured amendment).
- Operation `60` registered in `AGENTS.md` §7 and `docs/rules/reusable-operations.md`; the
  pre-existing unregistered `57` closed in the same edit.

## Decisions

1. **Qualification granularity changed** from one call per query to sources batched against ONE
   fixed target universe per volume (plan §15.1, superseding §9.1.8's sentence). The protected
   invariant — no candidate inside any null sample, comparable bars — is held by the exclusion set
   being identical for every batch, and asserted per run as `one_null_basis_for_the_volume`.
2. **The cohort's C floor is not locked yet.** It is deliberately left as the next pass's first
   decision, with three named options and the measured reason; no floor was chosen to shape the
   survivor count.
3. **Enumerated parent scoring is the primary nomination lane**; fast search runs on a declared
   query subset and coverage is reported as that union with per-query depth (plan §15.4).
4. **`--offline` refuses the pilot** rather than promising a switch the backend does not expose
   (`qualify_visualized_pairs` reaches `fetch_source_skeletons(allow_fetch=True)`).
5. Candidate cap 5/10/20 is a published budget lever, not a scientific choice (plan §15.8).

## Evidence level

`drocat_dirty: true` — the toolkit carries uncommitted `ui/` and `src/` work of the user's, and
five of the plan's seven §8 hashes no longer match the tree. Under AGENTS.md §5 every number in
this record is a **working figure, not a quotable one**: before any of it enters the article,
DROCAT must be committed and these producers re-run against that commit. `signatures.json` records
which tree and which signatures produced this pass.

## Next steps

1. Lock the C floor (the §15.2 decision) and re-run the connectivity phase once under it.
2. Run the cohort `nominate` → `prepare` → `vector` → `calibrate` at a declared cap (10 ≈ 4.8 h of
   measured work) and publish the selection flow with its denominators.
3. Implement driver `61` for the fixed-pair NBLAST benchmark on the frozen C-passing manifest.
4. Phase D controls: pseudo-outsider label holdout, C-conditioned background selectivity,
   group-support census — the §6 Figure 3 promotion gate reads these, not the survivor count.
5. Commit DROCAT, then repeat 1–4 for quotable numbers.
