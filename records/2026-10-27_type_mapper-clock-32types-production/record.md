> **Superseded for d labels, palette ownership and canonical status by `2026-10-28_type_mapper-32types-canonical/`.** The 2026-10-28 shift renamed old d3→d1, old d1→d2, old d2→d3 and archived the 31-type folder.

# 2026-10-27 — 32-type clock production (parallel mirror)

## Question

Build a complete parallel of `data/clock_validated_31types/` as
`data/clock_validated_32types/`, mirroring every file generation to the
32-type working taxonomy: annotations, similarity matrices and heatmaps,
tree-mode scenes, both plate decks, the DN3 subtype sheet, partner-count
histograms, manifests and READMEs.

## The 32 types

`14 non-DN3` + `4 APDN3` + `13 s-CPDN3` + `l-CPDN3`. The new type is
`s-CPDN3d3`, created by the accepted gen-5 regrouping:

- MCNS/FAFB: the 17 accepted gen-5 moves (MCNS 8, FAFB 9); MCNS 75568 was
  rejected and stays in d3. Five cells were reverted during review and two
  c1 moves predate the round.
- BANC: the class-preserving type-32 mapper (17 changes: CB3508 14 d3,
  CB3767 2 c1, CB2568 1 cd2; validated non-DN3 classes kept). BANC
  connectivity is **reference only**.

The 31-type tables remain canonical and unchanged. This folder is a working
parallel for review.

## Results

| dataset | cells | non-DN3 | DN3 | 32-type file |
|---|---:|---:|---:|---|
| MCNS | 245 | 72 | 173 | `MCNS_validated_245_32types.csv` |
| FAFB | 242 | 71 | 171 | `FAFB_validated_242_32types.csv` |
| BANC | 198 | 69 | 129 | `BANC_validated_198_32types.csv` |

DN3 matrices (18 types including d3, S = (Jaccard + (rank_union + 1)/2 +
cosine)/3):

| dataset | DN3 cells scored | reference max |diff| | sCPDN3 cells / types |
|---|---:|---:|---:|
| MCNS | 173 | 0.0 | 159 / 13 |
| FAFB | 171 | 0.0 | 157 / 13 |
| BANC | 128 | 0.0 | 114 / 13 |

BANC's 128 excludes CB3767 (annotated d1, no profile); d3 has 14 cells and
d1 has 7 scored of 8 annotated. All 32 types are present in every dataset.

Figure and scene artifacts:

- Three 32 × 32 intertype pages (245/242/197 profiled cells), no per-cell
  dashed frames, controls hidden.
- Six split pages: APDN3 pages copied from 31 (12 cells, 4 types each);
  sCPDN3 pages rendered with 13 types and d3.
- Three 18-type DN3 archive pages under `figures/archive_pre_split/`.
- Within-type refinement: 54 blocks, mean adjacent S 0.5501 → 0.5822;
  42 blocks changed.
- Three 32-layer tree scenes: MCNS 21,333,456 B, FAFB 21,319,040 B, BANC
  42,190,879 B; 32 groups and 32 front profiles each.

Decks and histograms:

- `figures/type_mapper-clock_profile_plate_banc03_32types.pptx`: 14 pages,
  87,691,991 B. Pages 5/6 are non-DN3 (14 rows, 42 images) and DN3 (18 rows,
  54 images). The original 12 pages keep their images.
- `figures/type_mapper-cpdn3-subtype-crops_32types.pptx`: 4 pages
  (block-wide, skeleton, population, counts), 17 subtype rows × 3 volumes,
  51 images per image page, 20,889,636 B.
- Type-count and bodyId partner histograms, both scopes; per-dataset means
  match the 31 values for the same cells (the sCPDN3 membership is unchanged
  by the d3 carve-out; the partner vocabulary is the existing profile
  vocabulary).
- `s-CPDN3d3` uses `#009E73` in `type32_palette.csv`; the working scene
  colour `#2CA02C` collided with `LNd_CRY+` and was replaced.

## Mirror inventory (31 → 32)

| generation | 31-type artifact | 32-type artifact |
|---|---|---|
| annotations (`199`) | three tables, dictionary, combined, LabelMapper, palette | same, with `type32` and d3 |
| similarity (`200`/`201`) | allclock matrices, 32-type means/counts/orders, DN3 matrices/orders, summary | same; allclock matrices are type-agnostic copies |
| figures (`200`/`201`) | six split pages, three intertype pages, archives, manifests | same; archive is 18-type, intertype is 32 × 32 |
| scenes (`202`) | three 31-layer tree scenes + profiles | three 32-layer tree scenes + profiles |
| plate pages (`203`) | 14-page deck, pages 5/6 (14/17 rows) | 14-page deck, pages 5/6 (14/18 rows) |
| DN3 sheet (`204`/`205`) | four pages, 16 rows | four pages, 17 rows |
| histograms (`206`/`207`) | type-count and bodyId variants | same names and bins; d3-aware cell selection |

## Gates — all green

- Annotations: 245/242/198 rows; exactly 32 types per dataset; combined table
  sums to the same totals.
- Similarity: 32 × 32 matrices symmetric with unit diagonals; the DN3 subsets
  reproduce the 18-type matrices exactly; every profiled cell is present.
- Figures: all 32 intertype labels, all 13 sCPDN3 labels, all 18 archive
  labels; no l-CPDN3 leak into split pages; PNG/SVG and HTML sizes above the
  generation thresholds.
- Scenes: every dataset has 32 layers, 32 labels and 32 front profiles.
- Decks: plate deck 14 pages with 42/54 pictures; CPND3 deck 4 pages with 51
  pictures per image page and 17 count rows.
- Histograms: every bin set sums to n; the per-dataset means match the
  script outputs.
- `208` verifies 115 expected artifacts and rejects any `31type` filename in
  the 32 folder.

## Caveats

- The 32-type taxonomy is a working parallel, not the canonical production.
  The canonical 31-type folder is untouched.
- BANC type32 is mapper-derived; its connectivity profiles are reference
  only. APDN3 membership is connectivity-inferred, not native.
- CB3767 has no profile: 129 annotated DN3 cells, 128 scored. BANC
  sCPDN3d2 is a singleton.
- The 32 intertype pages have no per-cell frames, but the split/archive pages
  keep the existing dashed block outlines, matching the 31 pages.
- Scene HTMLs are large untracked renders; `scenes_manifest.json` and
  `scenes_manifest_combined.json` carry their hashes and profile images.
- The clock-production repo had unrelated uncommitted work when this record
  was written; `provenance.json` therefore reports `drocat_dirty: true`. The
  commit for this production is path-scoped.

## Reproduction

```
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/199_build_32types_tables.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/200_build_32types_similarity.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/201_build_32types_aux.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/202_clock_32types_scenes.py --dataset all --force
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/203_clock_32types_plate_pages.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/204_cpdn3_block_breakdown_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/205_cpdn3_skeleton_population_pages_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/206_clock_partner_count_histograms_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/207_clock_partner_type_count_histograms_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/208_finalize_32types_readme.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/209_write_32types_record.py
```