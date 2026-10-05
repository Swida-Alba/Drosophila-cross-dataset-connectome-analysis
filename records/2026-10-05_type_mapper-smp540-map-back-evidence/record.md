# 2026-10-05 — `33`: the map-back evidence for BANC SMP540 → FAFB DN1pD

**Question.** `32` added `SMP540` (`720575941461367507`) to BANC's verified population on the
curator's eye verification plus one witness cell. What does the assembled evidence say — per
instrument, with the counter-evidence carried beside the support, and nothing recomputed that the
runs already measured?

**Script.** `python analysis/33_smp540_map_back_evidence.py --stamp 20261005_194943`. Three earlier
passes (two dry, one real with a cosmetic lookup bug in the counter-reading text) are archived at
`archive/2026-10-05_superseded-smp540-scratch/{20261005_194757,20261005_194838,20261005_194859}`.
Output: `data/processed/type_mapper-smp540-map-back-20261005_194943/` — 9 files (per-cell TM VEV
rows, backward branch rows, window evidence, connectivity affinity + LOO, morphology, homologs
context, index columns, summary.json).

## What the instruments said

| instrument | reading |
| --- | --- |
| TM VEV, all **6** BANC cells | `pool_category` EMPTY in every cell (the structural why holds everywhere); `gap_fill` `high`; **backward top-1 = DN1pD on every branch of every cell** (unanimous) |
| union window (`24`'s rule, SERIES rebound to the 21) | window call **DN1pD in all 6 cells** — the top-3 rank_union hits are three distinct FAFB DN1pD neurons — but **never strong** (best rank_union −0.3393): the window ranks DN1pD first *among the clock letters* without ranking it above chance |
| connectivity (new, BANC-side) | the probe's partner-type profile (2,557 partners / 4,001 synapses) vs each clock type's pooled claims over `15`'s 198 claimed neurons: **DN1pD rank 1 of 21 at cosine 0.9996**. Calibration: leave-one-out over the claimed DN1pD five answers its own type at mean rank **1.6** (3× DN1pD top-1, 2× s-CPDN3C top-1) — a real but imperfect instrument, n stated |
| morphology + index (extracted, not votes) | `morph_v2_similarity` 0.6128 vs pool ref 0.8737 (bar kind `native`) in every cell; CB4091 homolog scores weak (`rank_union` ≈ −0.67, `incomplete`) — **SMP540 is not CB4091-like** by that instrument; BANC index `fafb_match` = `auto:SMP537` (agrees via `15`'s DN1pD→SMP537 pair); `fafb_nblast_match` = `720575940616330011` = **FAFB `SMP540`, a NON-clock type — the homonym counter-reading**, recorded in the curation and here |

**Adopt: `ready`** — by `25`'s rule read on these instruments: backward top-1 unanimous AND every
window call AND connectivity rank-1 all equal the claimed type. The window's weakness and the
nblast homonym stay in `counter_evidence` (4 entries) — `ready` means the assembled instruments
agree, not that every reading is strong.

**Why the connectivity metric is trustworthy enough to vote.** It is one filtered pass over
`banc_v888_synapse_table.parquet` (per-neuron lookups, sound per AGENTS §9; 3.7 s), cosine over
partner-TYPE-count vectors — and the LOO shows it is not self-fulfilling: two of five claimed DN1pD
neurons are answered s-CPDN3C first. The probe's near-perfect cosine (0.9996) is the signal; the
LOO mean rank 1.6 is what "rank 1 of 21" is worth on this instrument.

**Notes.** Two discovery bugs fixed before the published pass: the full-map root has no `TM VEV`
segment (two globs now, direction decided by `parameters.json`, never the folder name), and the
counter-reading lookup had to read the FAFB index (the NBLAST match is a FAFB id, not a BANC one).
No claim set moved: BANC stays 198 in `15`/`16`, 182 in the 197 validated basis.

**Next.** `34` packs this folder + the DN1pD branch scene into `data/processed/SMP540_map_back_FAFB/`;
`35` publishes the validated table on the 197 base.
