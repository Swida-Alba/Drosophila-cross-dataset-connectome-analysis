> Superseded for d1/d2 labels and the s-CPDN3 name format by `2026-10-26_type_mapper-d1d2-swap-cpdn3-labels/`.

# 2026-10-26 — 31-type clock production and the two new plate pages

## Question

Build a parallel `data/clock_validated_31types/` folder from the validated
expanded tables and this session's grouping work: 31-type annotations, DN3
similarity heatmaps, tree-mode visualizations, and two page-4-style pages in
the clock profile deck — one for non-DN3 neurons, one for DN3 types.

## The 31 types

`14 non-DN3` settled types + `4 APDN3` subtypes + `12 s-CPDN3` manual
subtypes + `l-CPDN3`:

- non-DN3: l-LNv, s-LNv, 5th-LNv, LNd_CRY+_ITP+, LNd_CRY+, LNd_CRY-, LPN,
  DN1a, DN1pA, DN1pB, DN1pC, DN1pD, DN1pE, DN2.
- APDN3a–d: the subtype deck / current manual table.
- s-CPDN3-a1, -a2, -ab1, -b1, -bd1, -c1, -cd1, -cd2, -d1, -d2, -e1, -e2:
  the session's manual groups.
- l-CPDN3.

MCNS/FAFB DN3 membership comes from the manual tables; BANC adds its two
l-CPDN3 cells from the validated table and one s-CPDN3 cell absent from the
manual table (`720575941487532610`, CB3767, evidence_reached), assigned
`s-CPDN3-d2` because its FAFB CB3767 peers are in d2.

## Results

| dataset | cells | non-DN3 | DN3 | 31-type file |
|---|---:|---:|---:|---|
| MCNS | 245 | 72 | 173 | `MCNS_validated_245_31types.csv` |
| FAFB | 242 | 71 | 171 | `FAFB_validated_242_31types.csv` |
| BANC | 198 | 69 | 129 | `BANC_validated_198_31types.csv` |

DN3 matrices (17 types, S = (Jaccard + (rank_union + 1)/2 + cosine)/3):

| dataset | DN3 cells scored | reference cells | max |diff| |
|---|---:|---:|---:|
| MCNS | 173 | 171 | 2.2e-16 |
| FAFB | 171 | 169 | 2.2e-16 |
| BANC | 128 | 126 | 2.2e-16 |

BANC's 128 excludes the CB3767 cell, which has no profile; the annotation
keeps it. `l-CPDN3` is newly added from profiles: 2 per dataset.

Six heatmaps: per dataset, a bodyId page (173/171/128 cells blocked by 17
types) and a 17 × 17 type-mean page. All in `data/clock_validated_31types/figures/`.

Tree scenes: 3 DROCAT visualization>skeleton pages, 31 layers, tree legend,
tube skeletons, native mesh, synapses skipped, alpha 0.6:

| scene | neurons | groups | bytes | sha256 |
|---|---:|---:|---:|---|
| `scenes/clock_31types_MCNS.html` | 245 | 31 | 21,332,224 | `8bf8d47ea106…` |
| `scenes/clock_31types_FAFB.html` | 242 | 31 | 21,318,985 | `ce7203edac15…` |
| `scenes/clock_31types_BANC.html` | 198 | 31 | 42,190,820 | `26fe74c77620…` |

Deck: `figures/type_mapper-clock_profile_plate_banc03.pptx`, now 14 pages
(87,243,212 bytes, sha256 `c44bbaa3cf72a910…`). Two pages inserted after
page 4:

- page 5 — Non-DN3 clock neurons plated on 14 types (42 pictures)
- page 6 — DN3 clock neurons plated on 17 types (51 pictures)

Both use page 4's column widths, row-label counts and front profiles from the
31-type scenes. Preview images: `nonDN3.png`, `DN3.png` beside the deck.

## Gates — all green

- Annotations sum to 245/242/198 and each dataset carries exactly 31 types.
- DN3 matrices are symmetric with unit diagonals; the APDN3+s-CPDN3 subsets
  reproduce the existing reference matrices to 2.2e-16.
- Six DN3 heatmaps exceed the minimum and contain all 17 type labels.
- All three tree scenes contain every one of the 31 labels; the MCNS legend
  was checked in a headless Chrome screenshot.
- The deck has 14 pages; pages 5/6 carry 42/51 pictures; the original 12
  pages keep their image sets; `check_deck` reports no shared slide parts.

## Caveats

- The 12 s-CPDN3 labels are the session's manual subtypes, not the 21-type
  settled set. `bd1`, `cd1` and `cd2` span more than one broad letter.
- APDN3/BANC memberships are connectivity transfers, not native BANC
  annotations.
- BANC's CB3767 cell has no profile: 129 annotated DN3 cells, 128 scored.
- The new plate pages keep page 4's scale but spread 14/17 rows; the original
  21-row page remains denser.
- Scene HTMLs are large untracked renders; `scenes_manifest_combined.json`
  stores their hashes and every profile image hash.
