# 55 — one multi-dataset morphology suite: every volume's intra comparison (both methods) + the cross pairs in ONE folder

**Date**: 2026-10-18 17:07 → 17:43 · **Script**: `analysis/55_morphology_clock_comparison.py --stamp settled685 --method both` ·
**DROCAT**: `d563b940722359ec35322a1a01738c0529b7c489` on `v4.5.0`, **`drocat_dirty: false`** (clean worktree with shared caches) ·
**Grade**: **quotable**. Re-certified at 17:56 with `--verify-only` (no scoring); the scoring pass's manifest is preserved beside the final one as `run_manifest-settled685.json`.

## Question

The same shape question as the 2026-10-13 generation: within each volume, are
the settled clock labels' members closer to each other than to other labels
(`vector_v2` and NBLAST); across volumes, how similar is every clock neuron to
every clock neuron of another volume (vector_v2 in the target's render space,
against a seeded null)? The **folder contract** changed.

## What changed — the alignment this run exists to prove

The 2026-10-13 generation needed **seven folders**: one intra run per volume
**per method** (6) plus a separate cross run. That is the mismatch with
Connectivity ▸ Comparison, which writes every volume's intra matrices plus the
cross overview into **one** folder. The new
`MultiDatasetMorphComparer` does the same for morphology: one folder holds

- `intra_dataset/{MCNS,FAFB,BANCv888}/` — each volume's custom-group comparison
  with **both methods side by side** (`MorphologyProfileComparer(method="both")`),
  one `members.csv` with per-method status columns, one report with one card per
  level and method;
- `cross_dataset/` — the six ordered pairs, null baselines, overview and label
  means;
- a hub `report.html`, one combined `parameters.json`, and one
  `user_warning_notes.txt`.

The suite resolves the 685 bodyIds **once**, applies the total cap **once**, and
hands the same member set to both halves (`resolved_members` on the intra
comparer, `members_override` on the cross comparer). The introspected populations
are 245 / 242 / 198 neurons (42 / 21 / 44 native-type rows before the 21 custom
groups are formed); no volume was capped.

## Deliverables — all gates green (thirteen)

`data/profiling_and_comparison/morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_APDN3_DN1a_DN1pA_etc_20261018_170756/`
(261,007,509 bytes; 58 nested core files + 4 top-level files force-added).

- **Intra** — `group_level/group_similarity_{vector_v2,nblast}.csv` 21 × 21 and
  `bodyid_level/bodyid_similarity_{vector_v2,nblast}.csv` 245/242/198² for every
  volume; all members `compared` in both methods; axes in the
  `{bodyId}_{label}({native})` format; BANC's provisional-scores warning present.
- **Cross** — six ordered pairs, each with `morph_type_matrix`,
  `morph_labeltype_matrix`, `morph_bodyid_matrix` (label-axed, exact settled
  member sets), `morph_bodyid_scores` and `null_baseline.json`; `overview.csv`
  with the `label` column; `members_summary.csv` 245/242/198; **6/6**
  `derived_label_level` matrices, 441/441 label cells covered and gated equal to
  the backend's `morph_labeltype_matrix`.

## Reproduction witness vs the 2026-10-13 generation

- **vector_v2 intra matrices: byte-identical on all three volumes**, group and
  bodyId levels.
- **NBLAST**: FAFB and BANC byte-identical; MCNS differs at max |Δ| **9.7e-4**
  per-neuron and **1.5e-4** on the group matrix (the published group cells agree
  to 4 decimals). Axes and member sets are identical; this is numerical noise in
  the NBLAST scoring path, not a member/typing change.
- **Cross**: all six `morph_type_matrix.csv` and `morph_labeltype_matrix.csv`,
  `overview.csv` and `members_summary.csv` are byte-identical. Every `morph_v2`
  score is equal to machine precision (max |Δ| 2.3e-15), every `null_p95` equal
  (max |Δ| 3.9e-16), and **0** `above_baseline` flips. The bodyId CSVs' hashes
  differ only in the last float digits (max |Δ| 5.0e-16); the matrices are
  value-identical. The one-folder suite therefore publishes the same morphology
  numbers as the seven-folder generation.
- Method note unchanged: NBLAST separates the settled labels far more weakly
  than `vector_v2` (cohesive types 5/5/6 of 21 by volume against 20/12/21).

## Decisions

- The 2026-10-13 six intra folders + cross folder and their two records
  (`settled685`, `nblast685`) are superseded and archived under
  `archive/2026-10-18_superseded/175202/`.
- `--phase intra/cross` is retired: the suite writes both halves in one run;
  only `--phase both` is accepted. `--method {vector_v2,nblast,both}` selects the
  intra methods.
- `analysis/58` discovers the one suite folder (`intra_dataset/<VOL>/…` +
  `cross_dataset/<pair>/…`); the one-folder layout does not change its 57 cells.
- The article's morphology reading stays on `vector_v2`; NBLAST remains the
  coverage/caution result.
