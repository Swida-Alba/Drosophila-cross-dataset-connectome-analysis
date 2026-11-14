# Per-module all-excitatory I/O path share (2026-11-03)

**Question.** For each module and direction, what share of its FAFB+MCNS
shared 1 % paths is all-excitatory?

**Rule.** Denominator is the module's exact FAFB+MCNS shared 1 % paths after
the module-side ilPN exclusion (ilPNs remain allowed as relays in other
modules' paths). Numerator is the number of paths whose **every non-clock
presynaptic hop after the module source** has FAFB+MCNS consensus ACh;
clock-presynaptic hops are ignored, and **on the input side the module's own
source hop is left out of the test** — a dopaminergic, octopaminergic or
serotonergic module can never have an ACh first edge, so keeping it would force
those modules to zero (2026-11-04 rule change; `203`'s all-ACh networks keep
the strict rule). Counts are full paths **before** clock-boundary truncation and the
excitatory-clock output filter. This is the same all-ACh classification used by
the module summary. The `AN` rows come from the ascending lane
(`211`/`212`), not from the module discovery; AN output has no exact shared
path and stays `empty` with its per-volume counts.

## Results

| direction | total shared | ilPN module paths removed | denominator | all-excitatory | share |
| --- | ---: | ---: | ---: | ---: | ---: |
| input | 29,468 | 298 | 29,170 | **3,789** | **12.99 %** |
| output | 115,352 | 2,711 | 112,641 | **7,761** | **6.89 %** |
| **all** | **144,820** | **3,009** | **141,811** | **11,550** | **8.14 %** |

The table has 37 module-direction rows (20 with shared paths, 17 empty).
**DN is one module row in both directions:** the seven `descending_*` families
are pooled into a single `DN` module on the input side
(**1,473 → 374 = 25.39 %**, from the `209`/`210` DN → clock production) and on
the output side (**56,621 → 4,472 = 7.90 %**, clock → DN). Shares are pooled
path proportions, not means of family shares; the 14 family rows (7 input /
7 output) are kept in
`tables/module_io_all_excitatory_proportions_descending_families.csv`.

**AN comes from the ascending lane (`211`/`212`).** Input:
**719 → 213 = 29.62 %** exact FAFB+MCNS shared AN → clock paths, per-volume
5,310 / 5,681 / 2,015. Output: no exact FAFB+MCNS shared path (the shared
unit in the ascending lane is the 2-hop clock → relay prefix, 146 prefixes),
so the row is `empty` with the per-volume counts 13,399 / 645 / 0. AN
overlaps the census `sensory_ascending` module, so the `all` row sums module
rows and is not a disjoint partition.

Highest module shares (after the input source-hop rule): input
`other_peptidergic` **33.02 %** (107/324), `FB` **31.78 %** (273/859), `AN`
**29.62 %**, `DN` **25.39 %**, `thermo_hygro` **23.50 %** (1,402/5,967),
`octopamine_tyramine` **7.86 %** (350/4,452), `EB` **7.60 %** (265/3,485),
`dopamine` **6.94 %** (804/11,577), `serotonin` **0.40 %** (1/253); output
`DN` **7.90 %**, `other_peptidergic` **7.50 %**, `octopamine_tyramine`
**7.18 %**, `dopamine` **6.22 %**, `FB` **5.66 %** (1,093/19,296),
`serotonin` **3.89 %**, `secretory_Hugin` **2.79 %**, `EB` **0.54 %**
(7/1,303). Three shared modules still have zero all-excitatory paths: input
`sensory_ascending`; output `secretory_CAPA`, `secretory_DILP`.

**What `empty` means.** `module_status = empty` means **no exact FAFB+MCNS
shared type path**, not "no paths anywhere". The per-dataset audit shows:
input `secretory_CAPA`, `secretory_Hugin` and `secretory_ITP` have no paths in
any dataset; input `secretory_CRZ`/`DH31` are FAFB+BANC-only,
`secretory_DH44`/`DILP`/`DMS`/`NSC_unknown` are FAFB-only, and `visceral` is
MCNS+BANC-only. Output `secretory_CRZ`/`DH31` are FAFB+BANC-only,
`DH44`/`DMS`/`NSC_unknown` have FAFB+MCNS paths but no exact shared type
path, and `ITP` is BANC-only. The output `AN` row is also empty: FAFB and
MCNS both have clock→AN paths (13,399 / 645) but no exact shared full path. `descending_DNc` also contributes no exact
shared path, but it is pooled inside the `DN` module rather than shown as its
own row.

**IPC and DH44.** Both are in the `secretory` family:
`secretory_DILP` (module label DILP; native `IPC;m_NSC_DILP`; 50 bodyIds,
18/16/16 FAFB/MCNS/BANC, conserved) and `secretory_DH44` (native
`DH44;m_NSC_DH44`; 18 bodyIds, 6/6/6, conserved). At 1 %, output
`secretory_DILP` has 239 shared paths but **0 all-excitatory**; input
`secretory_DILP` and both directions of `secretory_DH44` are empty. They
therefore have module membership but no all-excitatory I/O paths in this
table.

## Files

`data/clock-paths-32types/module-summary/all-excitatory-proportions/`:

- `tables/module_io_all_excitatory_proportions.csv` — 37 module-direction rows
  with status, per-volume FAFB/MCNS/BANC counts, the empty reason, total
  shared paths, ilPN module-path removal, denominator, all-excitatory count and
  share. The seven descending families appear as one pooled `DN` row per
  direction; `AN` is one row per direction; `EB` and `FB` carry both input and
  output rows (the output side from `226`).
- `tables/module_io_all_excitatory_proportions_descending_families.csv` — the
  14 descending family rows (7 input / 7 output) before pooling, for the
  per-family drill-down.
- `tables/module_io_all_excitatory_proportions_summary.csv` — input, output
  and all totals.
- `README.md`, `manifest.json`.

Script: `analysis/208_module_io_all_excitatory_proportions.py`; DROCAT
`e087fd53` clean. The DN input side comes from the `209`/`210` descending
production (`module-summary/descending-to-clock/`, see
`records/2026-11-03_type_mapper-descending-clock-paths/`), not from the module
discovery that produced the other rows; it is pooled with the clock → DN
output families into the single `DN` module row per direction. The `AN` rows
come from `data/clock-paths-32types/ascending/1pct/` (`211`/`212`; record
`2026-11-03_type_mapper-ascending-clock-paths/`). AN overlaps the census
`sensory_ascending` module, so the `all` row is a sum of module rows, not a
disjoint partition.

## Caveats

- “All-excitatory” here means the **all-ACh path rule**, not ACh-only clock
  output; the output clock source can be non-ACh in this numerator.
- Counts are pre-boundary full paths; the final 1,211-path module summary
  applies clock-boundary truncation and the excitatory-clock output filter.
- The denominator excludes module-side ilPN paths but keeps ilPN relays inside
  other modules’ paths.

**Follow-up views (225).** `figures/module_io_all_excitatory_proportions.png`
and `.svg` (two-panel input/output bars, each sorted by its own share
descending; no overall line; zero/empty distinct; input bars whose non-ACh
module-source hop is excluded are asterisked; counts) and
`figures/module_io_all_excitatory_proportions_heatmap.html`
(`207`-style module × direction heatmap). Record:
`records/2026-11-05_type_mapper-module-io-all-excitatory-views/`.

The views omit `sensory_ascending` (AN overlaps it) and merge every
`secretory_*` row into one `secretory` row (output 17/1,272 = 1.34 %, input
empty), leaving 11 heatmap rows; EB and FB now carry output rows: EB
7/1,303 = 0.54 %, FB 1,093/19,296 = 5.66 % (`226`). Record:
`records/2026-11-05_type_mapper-module-io-all-excitatory-views/`.

## 2026-11-04 updates

1. **Input source hop excluded.** A DA/OA/5-HT module can never have an ACh
   first edge, so the input numerator now judges only the hops after the
   module source (clock-presynaptic hops stay ignored). Input all-excitatory
   paths **2,017 → 3,789** (6.91 % → **12.99 %**); `dopamine` 804/11,577 =
   6.94 %, `octopamine_tyramine` 350/4,452 = 7.86 %, `EB` 265/3,485 = 7.60 %,
   `serotonin` 1/253 = 0.40 %, `other_peptidergic` 107/324 = 33.02 %. The
   output side and the `203` all-ACh networks keep the strict rule; the `AN`
   and `DN` rows keep their lanes' own all-excitatory flags (both sources are
   ACh by construction).
2. **clock→EB / clock→FB output folded in (`226`).** `EB` adds 1,303 shared
   paths / 7 all-excitatory (0.54 %) and `FB` 19,296 / 1,093 (5.66 %); both are
   `FAFB; MCNS` with `BANC_paths = 0` because BANC is not pathfound in that
   lane — its support is hop-level (`banc_complete_path`: EB 151, FB 3,952 of
   4,103 fully supported paths). Output denominator **92,042 → 112,641** and
   the rows **35 → 37**; totals **input 12.99 % / output 6.89 % / all
   8.14 %**.
3. `225`'s bar and heatmap pages were regenerated from the new table. Both
   views omit `sensory_ascending` and merge all `secretory_*` rows into one
   `secretory` row (output **17 / 1,272 = 1.34 %**, input empty), leaving
   **11 rows × 2 columns** in the heatmap; this table keeps the individual
   `secretory_*` rows. DROCAT `e8309710` clean.

## Addendum 2026-11-07 — restrictive columns and raw-path audit

Re-ran `208` at DROCAT `4af51c064a54ca1deecef7018976fb175f0eb09c` clean to add
`restrictive_all_excitatory_paths` / `restrictive_proportion` /
`restrictive_percent` and to audit every row against its raw path set. The
restrictive input test includes hop 0 (the module source) in the ACh
consensus; the restrictive output test requires the clock source in `203`'s
ACh/excitatory clock set, so non-ACh clock types fail. An empty tested hop
set is vacuously all-excitatory, which restores direct source/target paths
that the earlier `if cons` guard dropped.

**Audit 38/38 pass.** Per-row checks: `total = denominator + ilPN`,
`permissive <= denominator`, `restrictive <= permissive`, and both numerator
path sets are subsets of the denominator. The vacuous-empty fix adds **1**
input path (peptidergic 107 → 108) and **241** output paths (DN 4,472 →
4,652; peptidergic 155 → 216), plus **76** strict output paths (DN 1,023 →
1,076; peptidergic 32 → 55). Audit table:
`data/clock-paths-32types/module-summary/all-excitatory-proportions/tables/module_io_all_excitatory_audit.csv`.

**Corrected totals.** Permissive input **3,790 / 29,170 = 12.99 %**, output
**8,002 / 112,641 = 7.10 %**, all **11,792 / 141,811 = 8.32 %**. Restrictive
input **2,017 / 29,170 = 6.91 %**, output **1,948 / 112,641 = 1.73 %**, all
**3,965 / 141,811 = 2.80 %**.

**Visual input (photo+OCG 3 %).** The input table gains a `visual (3%)` row
from the 2,747 exact FAFB+MCNS shared paths of the photo-to-clock lane. The
shared table stores mapped paths; the source store bridges mapped → native
and the `photo3pct`/`ocg3pct` production rows supply `nt_types`. Permissive
**211 / 2,747 = 7.68 %**, restrictive **23 / 2,747 = 0.84 %**; input only,
separate 3 % gate, excluded from the input/all module totals.

AN 213/719, DN 374/1,473 and HRNs/TRNs 1,402/5,967 have permissive = strict:
their source-only paths all have ACh sources, so the earlier numbers were not
undercounted; the source-excluded `if cons` rule would have wrongly given AN
185 and DN 289. The output undercount was real — direct clock→module paths
were dropped and are now restored; strict output rises from 1,872 to 1,948.
`225` draws the hatched overlay with a solid 0.8 border matching the slash
grid; the heatmap keeps the permissive measure. Record:
`records/2026-11-07_type_mapper-module-io-all-excitatory-views/`.
