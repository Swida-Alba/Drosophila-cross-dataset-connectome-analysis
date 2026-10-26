# 2026-10-27 — archive exploratory s-CPDN3 regrouping figures

## Question

Archive the eight exploratory s-CPDN3 regrouping/affinity/morphology figure
folders that precede the current 31-type production.

## Method

Moved with `git mv` into
`archive/2026-10-27_superseded-s-cpdn3-regrouping/data/profiling_and_comparison/figures/`,
mirroring their original paths. Nothing was deleted.

Folders:

- `s_cpdn3_cd_affinity_comparison`
- `s_cpdn3_fafb_cd_morphology`
- `s_cpdn3_rare_partners`
- `s_cpdn3_regrouping_cd_merged`
- `s_cpdn3_regrouping_final`
- `s_cpdn3_subgroups`
- `s_cpdn3_tail_regrouping`
- `within_subtype_regrouping`

## Result

The source `data/profiling_and_comparison/figures/` no longer contains these
eight folders. All their tracked files are present under the archive root,
with the original folder names; an archive README lists the old paths and the
reason (superseded by the 31-type manual taxonomy and current 31-type /
s-CPDN3 figures).

## Gates — all green

- All eight folders moved, none deleted.
- Every move is a git rename of tracked files.
- The archive README names all eight original paths.
- The source paths are absent from `data/profiling_and_comparison/figures/`.

## Caveats

- Records and notes that cite the old `data/profiling_and_comparison/figures/
  s_cpdn3_*` or `within_subtype_regrouping` paths are historical; the files
  now live under the archive root.
