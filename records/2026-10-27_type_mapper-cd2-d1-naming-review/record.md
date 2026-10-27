# 2026-10-27 — naming review for the three cd2/d1 subgroups

## Question

Review the individuals in the three final cd2/d1 subgroups and propose names
that follow the s-CPDN3 letter+digit convention.

## Review

| proposed | current MCNS / FAFB | MCNS native | FAFB native | n (MCNS / FAFB) |
|---|---|---|---|---:|
| `s-CPDN3cd2` | m12 / f24 | SMP218 6, SMP222 2 | s-CPDN3C 6, s-CPDN3D 2 | 8 / 8 |
| `s-CPDN3d3` | m34 / f13 | SMP223 6, CB3508 2, SMP222 2 | s-CPDN3D 8 | 10 / 8 |
| `s-CPDN3d1` | m567 / f67 | SMP219 10 | s-CPDN3D 10 | 10 / 10 |

All six groups are side-balanced (4/4, 5/5 or 4/4, 5/5, 5/5). The three groups
pair one-to-one across datasets with the connectivity scores from `174`.

## Recommendation

Use `s-CPDN3cd2`, `s-CPDN3d3`, `s-CPDN3d1`:

- group 1 keeps `cd2` (C-dominant; FAFB 6 C + 2 D; MCNS SMP218/SMP222);
- group 2 becomes `d3` (FAFB all D; MCNS SMP223/CB3508, with two SMP222
  bridging cells); `d3` is the next free D index;
- group 3 keeps `d1` (pure SMP219 / pure D).

The old cd2 is split into a C-rich `cd2` and a D-rich `d3`; d1 is unchanged.

## Alternatives

- `s-CPDN3cd3` for group 2 if the two SMP222 bridge cells argue for keeping a
  `cd` prefix.
- `cd2a` / `cd2b` / `d1a` if an explicit sub-suffix is preferred, but the
  current 12 labels do not use one.

## Status

Names are a proposal only; no canonical or working annotation was renamed.
Individual cells are in `subgroup_naming_review.csv`; summaries and bodyId
lists are in `subgroup_naming_summary.csv`.
