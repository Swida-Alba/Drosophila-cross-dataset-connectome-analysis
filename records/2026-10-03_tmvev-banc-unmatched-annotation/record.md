# 2026-10-03 — 17 hand codes on the BANC curated cell's `unmatched` pool targets

**Question.** The 2026-10-03 family/curated `flywire_FAFB_v783 → banc_v888` cell leaves 77 of its 198
pool targets with `pool_categories.csv → category == 'unmatched'`. `unmatched` says only "no pool
member was inside the top-`rank_top_k` window" — it does not say why. The curator looked at the
neurons and graded 17 of them by morphology, so the question becomes: what is the shape of the
`unmatched` set, and does the export's own evidence support the codes?

**What was annotated.** Written by hand onto a **copy** of that run's `pool_categories.csv` saved as
`validation/pool_categories_annotation.csv` inside the run folder — all 21 export columns unchanged,
the code inserted as column 2, so the raw export itself stayed byte-identical (§3). The versioned
extract of the human part is **`user_data/tmvev_banc_unmatched_annotations.csv`** (17 rows, 20 columns:
the branch pair it failed on, the code and its meaning, BANC's own `type`/`Class`, its
`Cable length (nm)`, the `size` the export published, and a flag when that size is unusable).

**The definitions, as the curator gave them on 2026-10-03.** `f` = **fragments only**;
`s` = **wrong soma location**; `x` = **wrong typing**; and an empty cell is not an absence of
judgement — **the other 60 unmatched neurons fit the morphology of the branch.** That last clause is
the finding of this record, and it inverts the reading I had: `unmatched` is not a statement that the
neuron looks wrong, because **the majority of the 77 (60 of 77) look right** and fail only the
ranking window. `unmatched` must therefore never be paraphrased as "not this cell type"; it says
"no pool member was inside the top-`rank_top_k` of this source's whole opposite-universe ranking",
and for 60 of these neurons the arbor itself is not in question.

| code | definition (curator's words) | n | BANC cable length |
| --- | --- | --- | --- |
| `f` | fragments only | 9 | 68–295 nm, median 102 |
| `s` | wrong soma location | 4 | 114–1,046 nm, median 884 |
| `x` | wrong typing | 4 | 714–1,140 nm, median 971 |
| — | fits the morphology of the branch | 60 | 259–1,815 nm, median 647 |

The cable length is a second, independent axis and it separates `f` cleanly from the rest — the
fragments are the only group under 300 nm. **`s` cannot be checked from these artefacts at all:**
BANC's index has no soma coordinate and the scene export carries only `Soma side`, so the branch-side
comparison I attempted resolves for exactly one of the four `s` rows (its branches have <2 verified
members to build a majority from). No soma-position claim is made here; the code stands on the
curator's reading of the render.


So length **supports** `f` without being its definition: the nine fragments are the only group under
300 nm, and the 60 neurons the curator called morphologically sound run 259–1,815 nm. The one
boundary case is `CB2438` `720575941492682471` at 113.5 nm — short enough to read as a fragment, coded
`s` because its soma sits in the wrong place. That is exactly why the codes are not interchangeable
with a length threshold: `s` is a claim about **where the soma is**, which cable length cannot see,
and the record does not turn it into a test the codes pass.

**A defect this surfaced in the export, not in the curation.** `pool_categories.csv → size` is
**0 for 26 rows and negative for 2** — 28 of 198, i.e. 14 % of the cell's pool — while every one of
those 28 has a real cable length in BANC's own index (median 1,040 nm, 26 with `connection_count > 0`).
Worst case: `720575941414650516` (APDN3, `borderline`) publishes **−2,209,877,760**, and
`720575941453998919` (the `f` fragment on `s-CPDN3D→CB3765`) publishes **−48,303,872**; the positive
rows run up to 5.5 × 10¹⁰, so the negatives are not a simple width overflow and the cause is
unresolved here. It matters because `size` is what the scene's spatial-caliber gate divides by
(`size_ratio` vs `target_min_size_ratio`, `size_filtered`): a 0 or negative size makes that ratio
meaningless, so any `unmatched`/noise standing that rested on the size term for those 28 rows is not
trustworthy. **The scenes give no independent read of this, and I first thought they did:**
`*_neuron_info.csv → size_nm`/`length_nm` is blank for **528 of the 770** drawn neurons, and the 242
that carry values are exactly the FAFB **source** side — target neurons are not size-stamped in the
scene export at all, so blank-for-the-28 is blank-for-every-target and proves nothing. The only
corroboration is BANC's own index (`Cable length (nm)`, median 1,040 nm for the same 28), which is
what this record rests on. Flagged for the DROCAT side; **not fixed here (§1).**

**What does not change.** Nothing. The 77 are pool members, so they are inside the published
**198** claim basis; a code on an `unmatched` target does not adopt or reject a flow, does not move
`03`'s claim set, and does not touch `15`/`16` or any deck page. Two of the 17 also appear as a
`sibling` leaf in another branch, which is why an annotation is keyed to `(branch, neuron)` and not
to the neuron alone.

**Verification performed.** 17 codes in the run copy == 17 in the versioned extract (the join is by
`bodyId + branch + code`, and `analysis/22` refuses if they ever diverge); all 17 resolve in
`neuron_indexes/banc_v888`; all 17 are already drawn in the cell's own scenes under `unmatched`;
`user_data/README.md` re-censused after the insert (13 rows × 5 pipes, no invisible characters) — the
first edit had merged the neighbouring `banc_clock_type_set.csv` row into mine and was repaired.

**The export is provably untouched.** Re-hashing the staged cell against
`records/2026-10-03_tmvev-grid2x2-staged/staging_manifest.json` after the annotation appeared:
**all 28 recorded core files match their stored SHA-1, 0 mismatches**. The only additions since
staging are `pool_categories_annotation.csv` (this hand file), my `_scope.txt` /
`_scenes_not_here.txt`, and two Finder `.DS_Store`. So §3's "raw is written once by an export
script" is honoured by *addition*, not by editing an export in place — which is also why
`scripts/verify_tmvev_run_exports.py` still reports **0 FAIL** on that cell: its schema registry
checks the files it knows, and a new sibling file is not one of them.

**Next steps.** `analysis/22_tmvev_unmatched_annotation_scene.py` renders the 17 as labelled scenes
(one layer per neuron, branch and code in the label; plus a by-branch grouping) — record follows in
`records/2026-10-03_type_mapper-tmvev-unmatched-annotation-scene-*/`. The remaining 60 `unmatched`
targets are unannotated; whether to finish them, or to treat the `size` defect as the priority, is
the curator's call.

---

## Amended 2026-10-05 — the curator re-coded the boundary case: `720575941492682471` is `f`, not `s`

Everything above is the 2026-10-03 reading and stays as it was written, including its table
(`f` 9 / `s` 4 / `x` 4). The curator has since moved that one neuron — the row this record itself
flagged as the boundary — from `s` (wrong soma location) to `f` (fragments only), in both copies of
the codes. The census is now **`f` 10 / `s` 3 / `x` 4** over the same 77 rows, and the same 17
neurons stay coded, so nothing keyed on *17* moved.

| code | definition (curator's words) | n (2026-10-05) | BANC cable length |
| --- | --- | --- | --- |
| `f` | fragments only | 10 | 68–295 nm, median 104 |
| `s` | wrong soma location | 3 | 834–1,046 nm, median 935 |
| `x` | wrong typing | 4 | 714–1,140 nm, median 971 |
| — | fits the morphology of the branch | 60 | 259–1,815 nm, median 647 |

**What the paragraph about that neuron was really measuring.** It stood as the single case where the
two axes disagreed: 113.5 nm of cable, which reads as a fragment, coded `s`, which is a claim about
*where the soma sits* — and this record showed that claim cannot be checked from these artefacts.
Measured again, the disagreement ran deeper than length: the row carries **no ranking columns at
all**, like every other `f` row (10 of 10), while all 3 `s` and all 4 `x` rows carry theirs; and its
branch, `s-CPDN3C → CB2438`, holds **1** verified member, so the soma-side majority that a wrong-soma
verdict would need was never available there. The re-code moves the letter to the side the export
can witness. The conclusion this record drew is unchanged and is the reason the move is safe to take
on the curator's reading alone: **`s` is not checkable from these artefacts**, so no measurement here
overrules it either way — the 3 remaining `s` rows still leave exactly 1 sitting on a branch with ≥2
verified members.

Files this revision re-derived: `16`'s roster (1 cell), `27`'s manifest (table byte-identical),
`29`'s coverage note (now counted from `16`'s token map rather than restated), and `22`'s `annot5`
deck (caption + hue, pixels reused). See `records/2026-10-05_native-and-mapper-clock-tables/`.
