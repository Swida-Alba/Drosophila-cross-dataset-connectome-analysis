# 01 re-baselined the curated basis onto today's head (and `01` stopped clobbering its own record)

**Date** 2026-10-02 · **Script** `analysis/01_type_mapping_clock_baseline.py` (default scope: `curated`
both targets) → exports stamped `20261002_234058`
**Source** `cell_type == 'circadian_clock'` in `flywire_FAFB_v783` (242 / 21, AGENTS.md §0) ·
**Match mode** `exact` · **Provenance** DROCAT `23468ad` on `v4.5.0`, `drocat_dirty: true` (see the last section)

## Why this run exists

The `--scope` run before it (`records/2026-10-02_type_mapper-baseline/`) found that today's curated
BANC mapping is not the generation the published numbers come from. The user's call: **today's is
correct — update it.** This run produces that basis for both targets on one head, and it is the run
that made `15`/`16` move (§2.1/§2.8, and the two records' same-day second passes).

## The figures, and what "re-baseline" actually changed

| pair | flows | claimed flows | claim set (target) | claim set (source) | pool union over flows | == published basis |
| --- | --- | --- | --- | --- | --- | --- |
| FAFB → `banc_v888` | 42 | 39 | **198** | 223 of 242 | 205 | yes |
| FAFB → `male-cns:v1.0` | 43 | 43 | **204** | 212 of 242 | 204 | yes |

**No published count moved.** Measured against the pinned 09-28 generation before switching anything:

- **BANC 44 → 42 pairs.** The two that went are the rival disclosure rows `s-CPDN3A→CB3612` and
  `s-CPDN3D→CB1791` (each claimed 0 neurons); nothing was added. Pool universe **207 → 207 with
  symmetric difference 0**, and **0 of the 42 surviving pairs changed** a claimed or pool count.
  Consequence: `16`'s BANC `mapper_ambiguous_neurons` **23 → 0** — BANC now has no neuron the FAFB
  clock types disagree about, which is what the cluster-split test had already concluded
  (*rival pools are not rival answers*).
- **MCNS 43 → 43 pairs, identical pools, 219 universe, 10 ambiguous, both split names intact**
  (`5thsLNv_LNd6` 2/2; `SMP227` 3 D / 2 B / 1 in all three pools). So `17`/`18`'s
  SMP227 evidence is untouched by this: their reference groups come from claim sets that did not move.

Downstream, verified: `15` re-ran with both gates `== 03` (`198`, `204`) and its MCNS output file came
out **byte-identical**; `16` re-ran with every gate passing and **both per-neuron tables are
order-independent identical** to the previous pass. The only content change in the whole chain is the
ambiguity census above.

## Two things this run caught in itself

1. **`01` overwrote a committed record.** Its record topic was fixed as `<producer>-baseline`, so the
   second run of the day wrote `run_summary.json`/`provenance.json` **over the mixed-scope run's**
   summary in the folder that record's prose describes. Fixed: the topic now carries the export stamp
   (`-baseline-<stamp>`), one folder per run — the same class of failure as `05`'s date-only
   `archive_superseded()` path, which is already in the register for clobbering a second supersede.
   The two runs are separated again, each with its own summary.
2. **`12` and `15` now read different generations, deliberately.** `12` (the route-lookalike scene)
   keeps its 09-28 pin because its `207 / 79 / 14` constants and its rendered set were certified
   there; re-pointing it would mean re-rendering to re-derive a set the pool-identity measurement
   says cannot have changed. So both generations stay on disk, each named by the script that reads it,
   and §3's newest-only rule is held aside for that reason rather than silently broken.

## Provenance

`drocat_dirty: true` at `23468ad`, so §5 grades this basis **working, not quotable**. Measured rather
than waved away: the dirty set is 5 entries — `pyproject.toml` plus a `TypeLevelRefill` feature
(`src/type_level_refill.py`, its script, its test, its doc) — and of the **48 modules this run loaded
from DROCAT, none is one of them**. The confirmation is also cheap, which is the point: `01 → 15 → 16`
takes seconds, not the hours a render chain does, so a clean-head re-run should be taken the next time
DROCAT's tree is clean — unlike the sibling session's own work, this chain has no pixels to re-render.

## Next

`_plan/plan-tmvev-family-curated-banc-full-mcns.md` now describes the run the user chose: **2 datasets
× 2 route scopes, `family` mode, current type-mapper and TM VEV behaviour, as the new reference
generation** — four cells instead of my earlier A/B/C framing, with `restrictive`/`aggressive`/
`pooling` left alone because the 09-28 matrix already carries them and this replaces only the
reference `family` cells.
