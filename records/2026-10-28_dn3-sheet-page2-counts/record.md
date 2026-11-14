# 2026-10-28 — DN3 sheet page 2: per-dataset n and L|R counts

## Question

Page 2 (skeleton) of `figures/type_mapper-cpdn3-subtype-crops_32types.pptx`
carried subtype names only, while page 1 of the plate deck
(`figures/type_mapper-clock_profile_plate_banc03_32types.pptx`) annotates every
row with its per-dataset n and every cell with its left|right count. Put the
same two annotations on page 2 of the DN3 sheet; pages 1, 3 and 4 stay as they
are.

## Inputs

- `data/clock_validated_32types/{MCNS_validated_245,FAFB_validated_242,BANC_validated_198}_32types.csv`
  — annotated cells per subtype.
- Sides, as on page 4 (`204.counts_by_side`): MCNS `neuron_index` `somaSide`,
  FAFB `neuron_index` `hemisphere`, BANC
  `data/clock_validated_expanded/BANC_validated_198_somaSide.csv` (curated in
  `75`).
- 32-type front profiles from `data/processed/clock-32types-scenes-20261028_003435/`
  (unchanged since the canonical promotion).

## Scripts

- `204_cpdn3_block_breakdown_32types.py` — rebuilt the one-page block deck.
- `205_cpdn3_skeleton_population_pages_32types.py` — now draws the page-2
  counts and re-adds pages 2–4.
- `208_finalize_32types_readme.py` — description of the sheet updated; the
  README itself is written by the parallel `216` run that owns the same file.
- `211_promote_32types_canonical.py` — refreshed the canonical
  `run_manifest.json` deck/preview hashes.

## Result

Page 2 now reads like plate page 1:

- row label: subtype name (7.5 pt) + `4 MCNS / 4 FAFB / 4 BANC` (5.5 pt), the
  per-dataset annotated n summed over that subtype;
- each skeleton cell: `L|R` (Arial 4.5 pt, `#333333`) at the picture's
  top-left (+0.15 mm, +0.1 mm) — 51 boxes.

Totals over the 17 subtypes (annotated cells, `U = 0` everywhere):

| dataset | n | L | R |
|---|---:|---:|---:|
| MCNS | 171 | 86 | 85 |
| FAFB | 169 | 84 | 85 |
| BANC | 127 | 65 | 62 |

All 51 crops and pages 1, 3, 4 are unchanged: page-1/2/3 picture hashes match
`HEAD` exactly, and page 1/3/4 text is identical. Deck 20,889,635 →
**20,891,130 B**; preview `2.png` 1,369,036 → **1,390,921 B**
(`99cd5e7a5067a181…`). `dn3_subtype_counts.csv` content is unchanged
(`07c016a7…`), since the underlying counts are the page-4 counts.

## Gates — all green

- `205`: 51 pictures per image page; page 2 has 17 two-line labels and 51
  `lr_count:<volume>:<type>` boxes; every label/n and cell/L|R round-trips
  against `dn3_subtype_counts.csv`; `L + R = n` for every row; page 3 still
  has 17 one-line type labels and zero `L|R` boxes; block page image set
  unchanged.
- `204`/`205` rerun on the canonical profiles reproduces the same crops and
  the same image bytes as the archived generation.

## Caveats

- Counts are the **annotated** cells, as on page 4. BANC s-CPDN3c1 has 9
  annotated but 8 profiled (CB3767 has no connectivity profile), so its cell
  shows the 8-cell crop and its count says 9 — the page-4 note carries the
  same statement.
- BANC d3 is the singleton, so its BANC cell reads `0|1`.
- Side sources differ per volume (MCNS somaSide, FAFB hemisphere, BANC curated
  `soma_side`); none of the 17 subtypes has an unknown side here.
- The worktree carried uncommitted sibling work (the `216` metric-heatmap
  lane) when this ran, so `provenance.json` reports `drocat_dirty: true`.
  That lane's commit `a8514b9` also carries this run's `208` paragraph and the
  regenerated `data/clock_validated_32types/README.md`, because its `208`
  rerun wrote the same file. The deck, previews, figure tables/manifests and
  this record are committed separately.

## Reproduction

```
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/204_cpdn3_block_breakdown_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/205_cpdn3_skeleton_population_pages_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/208_finalize_32types_readme.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/211_promote_32types_canonical.py
```
