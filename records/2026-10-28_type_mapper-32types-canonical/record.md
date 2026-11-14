> **Finalized 2026-10-29 after the review reassignment, BANC 198→197 fragment exclusion and c2 rename.** The group formerly called `cd2` is now `s-CPDN3c2`, placed immediately before `cd1`; final s-CPDN3 counts are MCNS c2/cd1/d1 8/16/12, FAFB 8/14/12, BANC 12/11/12. BANC is 197 after excluding the fragment-only CB3767 `720575941487532610`; the proofread/profiled CB3767 `720575941601795369` remains. See `2026-10-28_type_mapper-final-reassignment-c2/` and the earlier a1/ab1 record.

# 2026-10-28 — d-label shift and canonical 32-type promotion

## Question

Shift the three s-CPDN3 d labels in the 32-type production, update every
derived artifact, remove the 31-type data from the active tree and treat the
32-type taxonomy as canonical.

Mapping, applied simultaneously to avoid collisions:

| group (MCNS / FAFB / BANC cells) | old label | canonical label |
|---|---|---|
| former d3 group (11 / 10 / 14) | `s-CPDN3d3` | **`s-CPDN3d1`** |
| former d1 group (10 / 10 / 7) | `s-CPDN3d1` | **`s-CPDN3d2`** |
| former d2 group (8 / 7 / 1) | `s-CPDN3d2` | **`s-CPDN3d3`** |

This is a pure relabeling: every cell stays in its group, and the palette
colour stays with the group, not with the old label. The new order becomes
`… cd1, cd2, d1, d2, d3, e1, e2`; the old 32-type order had d3 before d1/d2.

## Results

Totals are unchanged: MCNS 245, FAFB 242, BANC 198; 32 types each. DN3
matrices are still 173 / 171 / 128 cells. BANC d1/d2/d3 are **14 / 7 / 1**;
d3 (formerly d2) is the singleton. BANC's CB3767 cell has no profile and sits
in c1, so BANC DN3 is 128 of 129 annotated cells.

The `type31` parent column was dropped; the per-dataset annotations now carry
native/instance, 21-type parent, category, subtype, canonical type32 label
and assignment source only. `type32_source` values `"carried 31"` became
`"carried validated"`.

Palette after the shift (hex follows the group):

| canonical label | hex | origin |
|---|---|---|
| `s-CPDN3d1` | `#009E73` | old d3 teal |
| `s-CPDN3d2` | `#b7d367` | old d1 light green |
| `s-CPDN3d3` | `#4F7A1A` | old d2 dark olive |

## Artifacts regenerated

- Base: three annotations, dictionary, combined table, LabelMapper CSV/JSON,
  palette and `canonical_32types.json`.
- Similarity: 32-type means/counts/orders, 18-type DN3 matrices/orders/type
  means, `intra_type_refinement.csv`; mean adjacent S 0.5501 → 0.5822, 42 of
  54 blocks changed (same refinement, shifted labels).
- Figures: three 32 × 32 intertype pages, six APDN3/sCPDN3 split pages, three
  18-type archive pages, `split_manifest.json`, manifests and summaries.
- Scenes: three 32-layer tree scenes and 32 front profiles per dataset,
  rerendered with the new legend names and group-stable colours.
- Decks: 14-page plate deck (18 DN3 rows) and 4-page CPND3 sheet (17 rows),
  rebuilt from the new profiles; original 12 plate pages byte-identical.
- READMEs: canonical wording, shifted counts and the archive path.
- Histograms: unchanged — the sCPDN3 cell set is the same, and the figures
  carry no d label. `208` recomputes their reported means.

## 31-type removal

`data/clock_validated_31types/` was moved to
`archive/2026-10-28_32types-canonical/data/clock_validated_31types/` using
`git mv` (107 files, 179 MB) and then trimmed on the same day to the **six
assignment-metadata CSVs**: the three per-dataset 31-type tables, the type
dictionary, the combined per-dataset table and the LabelMapper CSV. The
other 101 files — similarity matrices and orders, HTML heatmaps, partner
histograms, scene HTMLs, the type31 palette, manifests and the folder
README — were removed as reproducible. The archive-level README lists the
six kept files and the reason for the trim.

Because the derived 31 inputs are gone, `199`/`200` cannot rebuild the
pre-shift 31 generation from the archive. `199` remains the historical
pre-shift builder and refuses to run while `canonical_32types.json` exists;
the canonical 32 folder is self-contained.

**Not regenerated here:** the 31-type downstream network/path lanes
(`data/clock-network-31types/`, the `analysis/131`–`139` figures and their
records) remain historical 31-type artifacts. They were not re-run at 32
types in this promotion and their source data is now in the archive. This is
documented in the archive README and in `data/clock_validated_32types/README.md`.

## Gates — all green

- `210`: 32 labels; simultaneous shift; memberships preserved cell-for-cell;
  no `type31`; d counts at promotion 11/10/8, 10/10/7, 14/7/1 (final after
  review: 12/10/8, 12/10/7, 12/7/1); palette follows groups.
- `200`/`201`: matrices symmetric, DN3 reference exact, all 32 intertype
  labels, 13 sCPDN3 labels, 18 archive labels, no l-CPDN3 leak.
- `202`: 32 layers, 32 labels and 32 front profiles per dataset; profiles for
  d1/d2/d3 exist under the new names.
- `203`/`204`/`205`: plate deck 14 pages with all 18 DN3 labels; CPND3 deck
  4 pages with all 17 subtype rows; original 12 plate pages byte-identical.
- `208`: 116 expected artifacts; canonical README; no `31type` filename in
  the 32 folder.
- `211`: archive holds only the six assignment CSVs; active 31 folder
  absent; deck labels, manifests, scene profile paths and palette all match
  the shift.

Re-verified 2026-10-28 after the DN3 page-2 counts change
(`2026-10-28_dn3-sheet-page2-counts/`): the same gates pass, and `211`
refreshed this folder's `run_manifest.json` deck/preview hashes. `208` now
verifies 161 artifacts — the 116 above is the promotion-time count, before
the metric-heatmap pages were added by their own lane.

## Caveats

- The shift renames groups; it does not move cells. The extra group (old d3,
  now d1) still comes from the gen-5 moves and the BANC class-preserving
  mapper.
- BANC connectivity remains reference only; APDN3 membership is
  connectivity-inferred.
- BANC d3 is a singleton; its within-type similarity diagonal is blank.
- The 31-type network/path results are not directly comparable to a 32-type
  network because no 32-type network run exists yet. The archived 31 folder
  holds assignment metadata only, so those historical lanes cannot be
  re-derived from it without regenerating the 31 similarity and figure
  layers.
- Scene HTMLs are large untracked renders; manifests carry their hashes and
  profile hashes.

## Reproduction

The canonical tables are frozen; `199`/`210` are historical and cannot rerun
from the trimmed archive. The derived rebuild path starts from the canonical
folder:

```
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/200_build_32types_similarity.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/201_build_32types_aux.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/202_clock_32types_scenes.py --dataset all --force
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/203_clock_32types_plate_pages.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/204_cpdn3_block_breakdown_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/205_cpdn3_skeleton_population_pages_32types.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/208_finalize_32types_readme.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/211_promote_32types_canonical.py
```

`206`/`207` are not required for the shift because their inputs and outputs
are type-label-free. Rebuilding the pre-shift 31 generation would require
regenerating the removed 31 derivatives and re-running `210`; the archive
alone is assignment metadata, not a rebuild kit.
