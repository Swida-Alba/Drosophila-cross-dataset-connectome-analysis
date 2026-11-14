# Photo + OCG integrated 3 % lane (2026-11-02)

**Question.** Integrate the OCG projection paths into the photo-to-clock
lane, so one page carries the compound-eye/ocellar photoreceptor sources and
the ocellar-ganglion projection sources together.

**Rule.** Exact union, not a pathfinding rerun. The photo and OCG 3 %
productions use the same 32 targets, 3 % gate, top-1000 per-pair budget and
F/M common `Lt`, and their source labels are disjoint. The combined accepted
set is therefore exactly the union of the two stored path sets; no pair is
re-cut and no cutoff changes.

Inputs:

- `data/processed/clock_network_32types_paths/photo3pct/production/`
- `data/processed/clock_network_32types_paths/ocg3pct/production/`
- photo-only record `records/2026-10-31_type_mapper-clock-paths-32types/`
- OCG-only record `records/2026-10-31_type_mapper-ocg-to-clock-32types-3pct/`

The photo-only generation (24 files, including the 100-node 5 % layout
backup) was moved to
`archive/2026-11-02_superseded/190551/data/clock-paths-32types/photo-to-clock/`
before the combined lane was written.

## Results

| volume | raw paths | source-store paths |
| --- | ---: | ---: |
| FAFB | **66,746** (7,703 photo + 59,043 OCG) | 65,707 (7,280 photo + 58,427 OCG) |
| male-CNS | **19,189** (6,393 + 12,796) | 19,063 (6,277 + 12,786) |
| BANC | **4,364** (3,501 + 863) | 4,084 (3,221 + 863) |

The source stores are the mapped/deduplicated path sets; the raw production
counts include pre-mapping duplicates and the inherited visual-intermediate
exclusions.

- FAFB+MCNS shared: **2,747 paths / 662 edges / 269 nodes**.
  This is exactly `1,854 photo + 893 OCG`; 0 photo-only, 0 OCG-only.
- BANC direct support: **310 / 662 edges** solid; 352 dashed.
- Source roles: **11 sources** (4 photo: R1-6, R8, R7, HBeyelet; 7 OCG:
  OCG01b, OCG02c, OCG01f, OCG01e, OCG02a, OCG01d, OCG01a), 32 clock targets,
  226 relays.
- Shared path source counts: R1-6 1,025; R8 468; OCG01b 270; R7 259;
  OCG02c 194; OCG01f 161; OCG01e 120; HBeyelet 102; OCG02a 84; OCG01d 47;
  OCG01a 17.
- 5 % summary: **283 paths / 167 edges / 101 nodes** (exact
  `255 photo + 28 OCG`); **93** edges BANC-supported. The 5 % sources are
  HBeyelet, OCG02c, R1-6, R7 and R8.

`OCG01c` and `OCG02b` remain absent from the shared set: FAFB has only 2
OCG01c paths and 0 OCG02b paths at 3 % (MCNS has 1,480 / 734), so no exact
F/M shared path exists. The OCG-only lane remains as the source-specific
diagnostic.

## Top-1000 cutoffs

The combined budget table has **15** pairs with an applied cutoff: the 14
OCG FAFB pairs (3.0127–3.2923 %) plus one photo FAFB pair,
**`R1-6 → s-CPDN3bd1` at 4.0276 %**. Every other pair exhausted below 1,000.
Full table: `tables/115_pair_budget.csv`.

## Files

- `data/clock-paths-32types/photo-to-clock/3pct/source_data/<ds>_{paths,edges,nodes}.csv`
- `tables/115_shared_{paths,edges,nodes,pair_budget,direct_edges,summary}.csv`
- `tables/5pct/115_shared_*`
- `figures/photo-to-clock_{3pct,5pct}_shared.html`
- Raw combined direct-finding root (ignored):
  `data/processed/clock_network_32types_paths/photo_ocg3pct/`
- `deliverable_hashes.tsv` in this record.

The pages use the current endpoint style: all 11 sources blue `#5096e6` at
0.8, clock targets on the 32 palette, relays grey; edge hue = NT, opacity =
page-gate alpha ladder, solid = BANC direct support / dashed = F/M-only.
Endpoint roles are forced through the edge-list group columns so every source
stays a source.

## NT edge colour rule (2026-11-02)

Shared-edge NT consensus now uses the third volume when BANC directly
supports the edge, as the documented rule requires: FAFB+MCNS for dashed
edges, FAFB+MCNS+BANC for solid edges, and at least two agreeing volumes.
Before the fix the BANC vote was ignored. The 662 edges now split:

- acetylcholine **318**, glutamate **198**, GABA **89**, histamine **8**,
  serotonin **3**, octopamine **1**, unknown **45**.
- Agreement: **198** edges at 3/3, **112** at 2/3, **307** at 2/2,
  **45** at 0/2.
- All 310 BANC-supported edges now have a consensus (198 at 3/3, 112 at
  2/3); the 45 unknown edges are all BANC-absent FAFB/MCNS conflicts.
- Examples resolved by BANC: `5th-LNv->DN1pA` FAFB serotonin / MCNS
  acetylcholine / BANC acetylcholine -> acetylcholine 2/3;
  `AVLP594->s-CPDN3a2` FAFB serotonin / MCNS no call / BANC serotonin ->
  serotonin 2/3.

The pre-fix combined pages/tables are archived at
`archive/2026-11-02_superseded/192113/`.

## Scripts

- `analysis/198_photo_ocg_3pct_32.py` — loads the photo and OCG production
  stores, merges them, writes the combined source stores, shared tables,
  BANC direct support and the two pages.
- `analysis/115_photo_3pct_production.py` — shared store/topology/render
  helpers (`SLUG`, `FORCE_ROLES`); no pathfinding.
- `analysis/113_photo_2pct_three_banc_support_networks.py` — BANC support
  keeps native `OCG*` labels verbatim.

## Provenance and caveats

- The path sets come from the two recorded productions: photo on DROCAT
  **`7482f314`** and OCG on **`5727693e`**. The merge/render and BANC direct
  finding ran on DROCAT **`e087fd53`** (clean). No pathfinding was rerun, so
  the counts are tied to the recorded source heads, not to `e087fd53`.
- The archived photo-only page's layout backup is not reused: the combined
  page has 269 nodes rather than 100. It opens on the generated layout.
- OCG is a central projection population, not the ocellar sensory retinula
  cells; the photo sources remain R7/R8/R1-6/HBeyelet.
- The OCG-only lane
  (`data/clock-paths-32types/ocg-to-clock/3pct/`) is retained for
  source-specific inspection; it is the subset now also present in this lane.

## Layout update (2026-11-02)

Applied `/Users/apple/Downloads/photo-to-clock-layout-cat-bak2.json` to the
combined 5 % page as **positions only**; the source file's saved
`state.colors`/`state.edgeStyles` were deliberately not imported, so the page
keeps its current NT/alpha/support styling (edge 0 stayed ACh orange).

- **The layout is baked into the HTML** as `BAKED_LAYOUT` (positions + zoom
  + pan only). With the localStorage key removed, the page opens at the
  saved coordinates with max error **0.0**, zoom **0.3154013336597543** and
  pan **(720.5938061606206, 152.3999442696256)**; no missing/extra nodes and
  no `*` ids. A browser save still wins over the baked default.
- The source file's saved `state.colors`/`state.edgeStyles` were not
  imported: the page keeps its current NT/alpha/support styling (edge 0
  stayed ACh orange; 74 ACh / 62 Glu / 7 GABA / 6 histamine / 18 unknown).
- Chrome localStorage key (empty after the bake test):
  `cytoscape_layout_photo-to-clock_5pct_shared_network#20261102192243`.
- Corrected full-state backup:
  `data/clock-paths-32types/photo-to-clock/3pct/figures/photo-to-clock_5pct_shared-layout-bak.json`
  (101 positions, 167 current edge styles; source nodes RGB 80,150,230 at
  0.8). The pre-bake page is archived at
  `archive/2026-11-02_superseded/193639/`.
- The old 100-node photo-only layout remains archived at
  `archive/2026-11-02_superseded/190551/`; this 101-node layout includes
  OCG02c and is the first layout for the combined page.
