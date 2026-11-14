# All-ACh module type × clock type path count, ratio and bottleneck heatmaps (2026-11-03)

**Question.** At native-type resolution, how many all-ACh module paths connect
each module type to each clock type, what are their path-averaged minimum
adjusted ratios, and what is the cell bottleneck (minimum path synapse count)
across those paths?

**Rule.** Source is `data/clock-paths-32types/module-summary/tables/
allACh_paths.csv` — the 1,211 boundary all-ACh paths after the ilPN exclusion,
clock-boundary truncation and the excitatory (ACh) output filter. Each
boundary path keeps the metrics of the full paths behind it:
`n_full_paths`, `mean_min_ratio_adj` (per-path minimum adjusted ratio), and
`bottleneck_min_synapses` (per-path minimum synapse count).

Input page: rows are module types (first path token, `module::type`) plus the
module-level **`ANs`** row, columns are the canonical 32 clock types. Output page: rows are the **seven
excitatory clock types**, columns are module types (last path token,
`module::type`). Module types are split at `::` and shown by bare type name
(unique within a direction); the module family is preserved in the long
table. Axis entries with no path keep zero rows/columns.

A cell's `path_avg_min_adj_ratio` is the full-path-count-weighted mean of the
per-path minimum adjusted ratios. Its `bottleneck_min_synapses` is the
**minimum over all full paths** of each path's bottleneck (the minimum edge
synapse count along that path). The paths are **not summed**. Both metrics use
all full paths behind the pair, not only the deduplicated boundary paths.

**ANs row.** The ascending lane (`211`/`212`) contributes one module-level
row, not a native type: the all-excitatory subset of the AN → clock shared
paths — **112 boundary paths from 213 all-exc full paths**, first-clock
truncated and deduplicated, over 27 clocks. The full 719-path AN lane is in
`ascending/1pct/`. AN has no exact FAFB+MCNS shared output path, so there is
no AN column on the output page.

**ilPN exclusion.** The five ilPN types were removed from `other_peptidergic`:
FAFB/MCNS call them ALPN and acetylcholine, BANC's verified NT is
acetylcholine and it has no verified neuropeptide. A path is removed only when its module-side
endpoint is an ilPN type; ilPNs remain allowed as relays in other modules'
paths. The five input types of `other_peptidergic` were ilPN, so that input
module no longer exists; the output module remains through AstA1 and CRZ01.

**EB and ExR3.** EB is absent because all 3,485 EB shared input paths fail the
all-ACh rule. `ExR3` is not in the EB module: it is a `serotonin` module type
(selector = exact serotonin NT), despite its central-complex/EB-like
morphology.

## Results

| direction | rows | columns | filled cells | unique paths | full paths | path-avg min ratio | cell bottleneck (min / max) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| input | 10 module types + `ANs` | 32 clocks | 157 | **637** | **1,643** | **0.017212** | **7 / 87 synapses** |
| output | 7 excitatory clocks | 146 module types | 290 | **686** | **2,524** | **0.018107** | **8 / 188 synapses** |

The cell bottleneck is the minimum over paths of each path's minimum synapse
count. The output rows `s-LNv` and `LNd_CRY-` are zero; the five with paths are
`5th-LNv`, `LNd_CRY+`, `LNd_CRY+_ITP+`, `LPN` and `l-CPDN3`.

## Pages and tables

`data/clock-paths-32types/module-summary/type-heatmap/`:

- `figures/{input_module_type_clock,output_clock_type_module_type}_paths_heatmap.html`
- `figures/{input_module_type_clock,output_clock_type_module_type}_avg_min_adj_ratio_heatmap.html`
- `figures/{input_module_type_clock,output_clock_type_module_type}_bottleneck_min_synapses_heatmap.html`
- `tables/{input,output}_module_type_clock_paths.csv` — long, one row per pair
  with `n_paths,n_full_paths,path_avg_min_adj_ratio,bottleneck_min_synapses`.
- `tables/input_module_type_clock_{matrix,avg_min_adj_ratio_matrix,bottleneck_min_synapses_matrix}.csv`
- `tables/output_clock_type_module_type_{matrix,avg_min_adj_ratio_matrix,bottleneck_min_synapses_matrix}.csv`
- `tables/module_type_heatmap_summary.csv` and `README.md`.

All pages open with labels visible; counts and bottleneck synapses are
integer, ratios show four decimals, zero is ignored, and the fill ramp runs
white → `#5096e6` (input) or `#b43030` (output).

## Provenance and caveats

- Script: `analysis/207_module_type_heatmap.py`; DROCAT `4be59fc5` clean.
- Scale switching is backend behaviour since DROCAT `eb683f96`
  (`fix(vispath): label scaled heatmap colour bars with original values`) and
  hardened in `4be59fc5` (`fix(vispath): harden heatmap scale and custom range
  state`): the pages auto-range the colour domain from the active matrix
  (linear / sqrt / log₁₀) so a switch never washes the matrix out, cell labels
  and colourbar tick labels always show the untransformed value with only the
  tick positions moving, the Color panel's Min/Max fields stay in metric
  units, and a custom range is stored per metric in metric units and re-placed
  on every scale switch (blank or reversed panel values are refused). The
  earlier generation reached that look through two page-level patches injected
  by `207`; they are gone, and the script now gates instead on the backend's
  own `formatColorbarValue` / `colorTicks` code being present in each page.
  This is a re-render of the same generation: every count, ratio, matrix and
  summary value is unchanged.
- Measured in a real browser on the regenerated pages: input ratio colour
  domain max 0.034772 (linear) → 0.18647 (√) → 0.014845 (log₁₀) while the
  tick labels stay `0.0 / 1.0 / 2.0 / 3.0 / 3.5 %`; input paths page ticks
  `0 / 10 / 20 / 27` with the √ top at 5.196; a custom 0–0.02 range survives a
  scale switch (√ domain max 0.14142, ticks relabelled to 2.0 %) and a
  reversed 0.05 → 0.01 is refused. Pages still open with labels visible and
  carry no Cell style panel.
- The path metrics come from `shared_min_ratio_adj` and `shared_min_weight` in
  the 1 % FAFB+MCNS shared path tables; `shared_min_weight` is
  `min(min_weight_FAFB, min_weight_MCNS)`, where each volume's `min_weight` is
  the minimum edge synapse count along that path.
- The 637 / 686 are unique boundary paths (525 + 112 AN / 686); the
  additive metrics use the 4,167 underlying full paths (1,643 input / 2,524
  output).
- Counts are accepted stored paths under the lane's top-1000 per-pair cap.
- Superseded full-shared heatmaps (114 input / 389 output types):
  `archive/2026-11-03_superseded/130829/data/clock-paths-32types/
  module-summary/type-heatmap/`.
- Superseded module-row output orientation:
  `archive/2026-11-03_superseded/132904/data/clock-paths-32types/
  module-summary/type-heatmap/`.
- Superseded summed-bottleneck generation:
  `archive/2026-11-03_superseded/140515/data/clock-paths-32types/
  module-summary/type-heatmap/`.

## 2026-11-04 update — clock→EB/FB output folded in (`226`)

The output page grows from **7 × 127** to **7 × 146** module types, **233 → 290**
filled cells, **580 → 686** unique boundary paths and **2,043 → 2,524** full
paths; the path-averaged min adj ratio becomes **0.018107** (was 0.018549) and
the cell bottleneck stays **8–188 synapses**. Only FB adds columns (its 106
all-ACh boundary paths); EB contributes no all-ACh boundary path, so it has no
heatmap column. The input page is unchanged (11 × 32, 157 cells, 637 paths,
0.017212). DROCAT `e8309710` clean.

## 2026-11-13 update — DN input folded in (`209`/`210`)

The module-summary lane carries a DN input module on its combined page (`206`)
and in its I/O share table (`208`), so the input page gains the descending
lane's all-excitatory DN → clock subset as one module-level `DNs` row. The
seven `descending_*` families are collapsed into that row, matching `206`'s
combined page and `208`'s pooled DN row; it is not a native type, like `ANs`.

The input page grows from **11 × 32** to **12 × 32** rows, **157 → 184** filled
cells, **637 → 802** unique boundary paths and **1,643 → 2,017** full paths; the
path-averaged min adj ratio becomes **0.017656** (was 0.017212) and the cell
bottleneck **6–87** synapses (was 7–87). The `DNs` row itself carries **165
boundary paths from 374 all-excitatory full paths** of the 1,473-path descending
lane, over 27 clocks, ratio **0.019608**, bottleneck **6–33** synapses. The
output page is unchanged (7 × 146, 290 cells / 686 paths / 2,524 full paths,
ratio 0.018107, 8–188). DROCAT `ba000de7` clean.

Pages were re-rendered on the current vispath build, so the output pages also
pick up later SVG/PPTX label-export changes; a line diff against the archived
pages shows only the settings storage-key timestamp and backend helper code, no
data change. Superseded pre-DN generation:
`archive/2026-11-13_module-type-heatmap-before-DN-input/`.

## 2026-11-13 update — native-type AN/DN rows, five output rows

The pooled `ANs`/`DNs` rows are replaced by `256`'s **in-path native types**.
Input grows from **12 × 32** to **62 × 27** (rows × clock columns; the five clock types with no module input are dropped), **184 → 293** filled cells,
**802 → 794** unique boundary paths (module census 525 + AN 83 + DN 186) and
**2,017 → 1,980** full paths (module 1,430 + AN 129 + DN 421); the
path-averaged min adj ratio becomes **0.017228** (was 0.017656) and the cell
bottleneck **3–112** synapses (was 6–87). The 52 in-path labels are **32 AN**
and **20 DN** native types, each a mapper canonical key (`male-cns:v1.0`)
present in both FAFB and MCNS, from the `256` production (783 labels, 6,003
shared exact paths, 550 all-ACh; group scope inherited, no new discovery).
Labels with no all-ACh path are not drawn.

The output page drops `s-LNv` and `LNd_CRY-`, which have no output connection:
**7 → 5 rows**, with the 290 cells / 686 boundary / 2,524 full paths / ratio
0.018107 / bottleneck 8–188 unchanged. `207` gates that exactly those two
excitatory clocks are the zero rows.

Both versions are kept: `type-heatmap/` (native types above) and
`type-heatmap/merged/` (the pooled `ANs`/`DNs` rows, regenerable with
`207 --variant merged`). The merged pages pool all ANs into one `ANs` row and keep the six DN
name stems — input 17 × 27, 220 cells, 794 boundary / 1,980 full paths,
ratio 0.017228, bottleneck 3–112; output 5 × 68, 184 cells, 686 boundary / 2,524 full paths,
ratio 0.018107, bottleneck 8–98 (same output row filter as the native
version; the 90 native `descending_*` types are pooled by their name with
digits stripped — 12 stems: `DNa`, `DNae`, `DNb`, `DNbe`, `DNd`, `DNde`,
`DNg`, `DNg_a`, `DNg_b`, `DNge`, `DNp`, `DNpe` — with counts summed within
a stem, a full-path-weighted ratio and a minimum bottleneck). The
pre-split snapshot of that merged generation is also archived at
`archive/2026-11-13_module-type-heatmap-before-native-types/`.

All-zero rows and columns are removed from every page and matrix, so the
input pages carry **27 clock columns** (the five clocks with no module input
are not drawn) and the output pages carry 146 module columns with no empty
axis. Zero cells (and the colourbar's low end) use **RGB 250 250 250**
(`#fafafa`) instead of white. Counts, ratios and bottlenecks are unchanged.
DROCAT `ba000de7` clean.
