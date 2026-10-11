# 55 — third pass: the LabelMapper axes landed DROCAT-side (2026-10-11)

**Date**: 2026-10-11 13:29 (runs) / 14:12 (re-gate) ·
**Script**: `analysis/55_morphology_clock_comparison.py` · **DROCAT**: `2604fec`
with 31 dirty entries all in the Cross-Dataset **Paths** lane — this read path
(`morphology_comparison.py`, `comparison/morph_cross_dataset.py`,
`utils/label_utils.py`) is the committed fixations `91febbf`/`c19276a`

## Question

The issue report's fixation plan landed; the user asked to inspect again and
re-generate. Both morphology backends now take `label_mapping_file`.

## Run

Fresh runs into new folders (`morphology_comparison_{MCNS,FAFB,BANC}_…_13552x`,
`morph_cross_…_20261011_135529`) with the same populations and method
(`vector_v2`), plus:

- **intra**: `label_mapping_file` beside `custom_mapping_file` — bodyId axes
  read `{bodyId}_{label}({native})` exactly when the settled label differs
  from the native type (**MCNS 213/245 formatted; FAFB 0 by design** — the
  landed format drops the parenthetical when label == native), and
  `members.csv` gains a `label` column, gated equal to the preset for every
  bodyId;
- **cross**: `label_mapping_file` alone — label-axed bodyId axes (gated per
  axis against the preset), the backend's own **`morph_labeltype_matrix.csv`
  per pair** (21 settled labels, written BESIDE the native
  `morph_type_matrix.csv` — never replacing it), and an `overview.csv`
  `label` column (`/`-joined for the double-claim native types, e.g.
  `5thsLNv_LNd6`).

## The label folding cross-check

The new gate compares the backend's `morph_labeltype_matrix` to this
script's `derived_label_level` means — two independently derived label
matrices (the backend folds by the preset inside its scoring pass; `55`
averages the bodyId matrix over the map's member pairs). First refused at
atol 1e-9 with max diff **4.98e-5** — exactly the half-ulp of the backend's
4-decimal publishing, not a disagreement; the gate now compares at the
published precision and passes on **all six pairs**. The two views are one
reading.

## Gates (all green, via `--verify-only` over the fresh folders)

Label-map re-pivot; intra 21 × 21 custom rows, `members.csv` compared counts
and labels equal to the map, bodyId matrices square over exactly the settled
members with per-member exact label formatting; BANC's provisional-scores
warning; cross all six ordered pairs with null baselines, `members_summary`
re-measuring 245/242/198, `morph_labeltype_matrix` == derived means,
`overview` label column, `derived_label_level` 6/6 at 441/441 cells.

## Notes

- Two checker bugs refused correct artifacts before printing a right answer
  (§7): a global formatted-axes floor (wrong for FAFB where label == native
  everywhere), and the exact-count version counting the zero-connection
  BANC member that has no matrix axis at all.
- The 10-10 generation and one refused 13:29 pass (an intra FAFB folder from
  the first draft gate) are archived whole under
  `archive/2026-10-11_superseded/144900/` — tracked cores as `git mv`
  renames, renders beside them.
- Passes 1–2 (2026-10-10) live in
  `records/2026-10-10_type_mapper-morphology-clock-comparison-settled685/`.
