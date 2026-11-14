# 2026-11-02 — driver lines for the 32 clock types

## Question

For each of the 32 validated clock types, which FlyLight driver line is the
most specific available label? The found lines can be low-specificity and label
other clock or non-clock neurons, so the screen had to combine NeuronBridge
scores with a visual comparison of the line image against the type's own
skeletons.

## Inputs and datasets

- Source population: `data/clock_validated_32types/FAFB_validated_242_32types.csv`
  (242 cells, 32 types) and `MCNS_validated_245_32types.csv` (245 cells, 32
  types). FAFB bodyIds were read as strings.
- NeuronBridge `v3_10_0` (public API; no token), EM libraries
  `FlyWire_FAFB_v783_realign` and `FlyEM_Male_CNS_Brain_v0.9`, LM library
  FlyLight (Split-GAL4 Omnibus Broad / Split-GAL4 Drivers / Gen1 MCFO).
- DROCAT `d46f785` (clean) for runs 1–5 and the broad s-CPDN3 group;
  DROCAT `e087fd53` (clean) for the `187` FlyLight original validation and
  the `188`–`189` candidate/PDF pass, run after DROCAT advanced. Env
  `drocat-4.5.0`, Python 3.11.
- PPPM is empty for FAFB v783 (`id_to_lines(..., match_type='pppm')` returns
  0 rows), so the whole screen is CDS only.

## Runs

1. **EM→LM, FAFB** — `NeuronBridgeFinder.find_lines_batch(queries=242 FAFB
   bodyIds, dataset='flywire_FAFB_v783', match_type='cds', region='Brain',
   output_dir=data/processed/clock_driver_lines/em2lm)`. 445,964 rows / 4,993
   lines, 1,034.7 s. Run folder
   `NB-find-lines_FAFB_…_20261102_125400`.
2. **EM→LM, male-CNS** — the same call with the 245 male-CNS bodyIds and
   `dataset='male-cns:v0.9'`. 409,622 rows / 7,351 lines, 754.7 s. Run folder
   `NB-find-lines_MCNS_…_20261102_131115`. `male-cns:v1.0` is not hosted
   (0 rows); v0.9 is the hosted release for the v1.0 table.
3. **Rank** — line × type coverage from the per-bodyId `*_lines.csv`, aggregated
   at 30k/25k, with `other_clock`, `other_broad` (outside the target's
   `broad_type21`) and `other_broad` computed by intersecting the line's
   matched bodyIds with the full 242/245 clock rosters. 109 shortlisted
   (type, line, sample) rows.
4. **LM→EM specificity** — for each shortlisted row, fetch the CDS match table
   of the best target sample and classify every match as target type / other
   clock / non-clock against the FAFB 242 and male-CNS 245 rosters. Each table
   is 0.6–6.3 MB and ~50 s; the first attempt to score all 615 candidate
   samples was stopped after 57 samples, and the pass was narrowed to 109
   candidates / 107 samples. 139 match tables cached under
   `data/processed/clock_driver_lines/lm2em_cache/`.
5. **Visual review** — 32 recommended panels + 6 alternative panels. Panel
   layout: all FAFB cells of the type (reference) | full CDM expression with
   green = labelled target FAFB skeletons, orange = other clock ≥25k, grey =
   other clock 20–25k, blue = top non-clock ≥30k | zoom. Each panel was read and
   the verdict recorded in `clock_32types_driver_lines.csv → visual_verdict`.
   `186` adds 8 group panels for the broad s-CPDN3 screen (7 broad lines +
   `R77H08`), 45 CDM figures at this stage (84 after `187` adds 39 FlyLight
   comparison panels).

## Parameters

- Primary score cut **30,000**, sensitivity **25,000**; lower cut for the
  orange overlay is 25,000 and for `other clock` in the second column 25,000.
- Coverage denominator = FAFB n + male-CNS n for the type (e.g. 16+16 for
  s-CPDN3a1, 2+2 for 5th-LNv).
- BANC v626 is hosted, but only 107/197 of the v888 clock bodyIds resolve there;
  BANC is **not** in the precision figures (different segmentation release).
  Hemibrain/MANC matches are unclassifiable and are not counted in off-target.
- Target match = validated type in the same sample; off-target = another clock
  type in the same sample; non-clock = unlabelled FAFB/male-CNS cell in the
  same sample.

## Main result

32 types, 31 unique recommended lines (`SS36774` is shared by `LNd_CRY+` and
`LNd_CRY+_ITP+`, recommended only for `LNd_CRY+`). Classes:

| class | n |
| --- | ---: |
| specific | 7 |
| specific_subset | 5 |
| pair_specific | 1 |
| acceptable | 3 |
| clock_pure_broad | 2 |
| family | 5 |
| none | 9 |

- Cleanest lines: `s-LNv SS49963` (8/8 FAFB + 1 male-CNS, zero off-target at
  30k and 25k), `l-LNv SS00702` (11/16, 0 clock off, 1 non-clock; visually just
  the optic-lobe mesh and commissure), `DN1pA R79A11` (9/16, 0/0),
  `DN2 R49B08` (3/7, 0/0), `DN1a R23E05` (8/8, 0 clock off),
  `APDN3a SS46059` (6/8, 0 clock off), `DN1pD R46B11` (14/16, 0 clock off).
- `5th-LNv SS24263` is 4/4 but labels the known `LNd_CRY+_ITP+` partner — the
  `5thsLNv_LNd6` double claim, not an accidental off-target.
- 9 types have no specific line: `LNd_CRY+_ITP+`, `DN1pB`, `DN1pE`,
  `APDN3d`, `s-CPDN3a2`, `s-CPDN3bd1`, `s-CPDN3c1`, `s-CPDN3cd1`,
  `s-CPDN3d3`. The named line is the best available, not a specific label.
- The 13 s-CPDN3 subtypes are mostly not genetically separable by FlyLight.
  Only `a1` (`SS51274`), `ab1` (`SS32666`), `b1` (`R51B11`), `c2` (`R72C09`),
  `e1` (`R35F03`) and `e2` (`VT013947`) have usable lines; the remaining seven
  are family lines or absent. This is a biological limit of the collection, not
  a search failure — the subtypes were split on connectivity/morphology. For the
  group as a whole, `R11B03` covers **224/316 (71 %) across all 13 subtypes**;
  see the broad-line section below.

## Decisions

- **30k is the primary gate** because it is NeuronBridge's standard score
  cutoff. The 25k column is reported beside it because several shortlisted
  lines look clean only at 30k (`SS33071` 0 → 25 other-clock, `VT034259`
  3 → 39, `R51B11` 2 → 8, `SS24263` 1 → 7, `R45B03` 1 → 10). A line is called
  `specific` only when the 30k off-clock is 0 and the visual read is clean;
  the 25k count is a visible caveat, not a silent pass.
- **Best sample, not union across samples.** The LM→EM table is per sample, so
  a line's per-sample pattern is what the figure shows; a union over all
  samples would inflate both target and off-target.
- **`SS00702` over `SS00642` for l-LNv**: `SS00642` covers 12/16 vs 11/16, but
  labels 17 non-clock cells (3 FAFB + 14 male-CNS, including 12 `aMe4`) and the
  image shows the optic-lobe mesh plus central cells. `SS00702` has 0 other
  clock at both gates, 1 non-clock at 30k, and the cleanest l-LNv pattern in
  the set.
- **`SS49963` over `VT049726` for s-LNv**: both cover 9/16, but `VT049726` has
  87 non-clock matches at 30k; `SS49963` has zero at both gates.
- **`SS36774` is not recommended for `LNd_CRY+_ITP+`**: it labels only 1 of
  the 4 target cells; `SS24267` labels 3/4 but also 3 `l-CPDN3` cells. Both are
  broad dorsal lines; the ITP+ type has no specific line in this screen.
- **`SS33071` (s-CPDN3bd1) is class `none`, not `specific`**: it has 0 other
  clock at 30k but 25 at 25k and the panel is visibly broad. Same for
  `VT034259` (cd1) and the `clock_pure_broad` lines.
- **The family lines are kept explicit** (`s-CPDN3a1 SS51274`, `b1 R51B11`,
  `c2 R72C09`, `d1 VT002670`, `d2 VT039429`). They label the target well but
  also other subtypes of the same broad group; they are not a substitute for a
  subtype-specific label.

## s-CPDN3 broad lines and the Sekiguchi/Yoshii 2019 catalog

Reference: Sekiguchi M, Inoue K, Yang T, Luo D-G, Yoshii T. **A Catalog of
GAL4 Drivers for Labeling and Manipulating Circadian Clock Neurons in
*Drosophila melanogaster*.** *J Biol Rhythms* 2020;35(2):207–213,
doi:10.1177/0748730419895154 (online 2019). The paper's Table 1 lists the
classical DN3 lines (`R10G01`, `R11B03`, `R14F03`, `R28H04`, `R29G06`,
`R42F08`, `R60C08`, `R77H08`, `R93G12`, `VT027231`, `VT039429`, `VT041018`,
`VT042484`, `R53E04`, `R71C01`); its counts are anti-GFP+ cells per hemisphere
in the classical 9-group scheme.

The user asked for lines labelling the s-CPDN3 neurons **without** requiring
subtype specificity. Treating all 13 s-CPDN3 subtypes as one group (157 FAFB +
159 male-CNS = **316 cells**) and scoring the best single LM→EM sample:

| line | s-CPDN3 / 316 | coverage | subtypes | other clock | non-clock | precision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `R11B03` | **224** | **71%** | **13/13** | 25 | 35 | 0.789 |
| `VT039429` | 150 | 47% | 10/13 | 20 | 15 | 0.811 |
| `R18H03` | 140 | 44% | 11/13 | 19 | 16 | 0.800 |
| `R42G03` | 121 | 38% | 11/13 | 21 | 35 | 0.684 |
| `SS00470` | 121 | 38% | 11/13 | 50 | 140 | 0.389 |
| `R31B01` | 116 | 37% | 12/13 | **10** | **13** | **0.835** |
| `VT038829` | 98 | 31% | 8/13 | 15 | 260 | 0.263 |

**Recommendation.** `R11B03` is the broad-group line: 224/316 (71%), all 13
subtypes in one sample, 25 other clock and 35 non-clock. `VT039429` is the
cleaner partial group (47%, 10/13, 20+15). `R31B01` is the cleanest broad line
(37%, 12/13, 10+13). `R18H03` is intermediate. `SS00470` and `VT038829` cover
the group but are too dirty.

**Paper discrepancy.** The paper's DN3 counts do not transfer to the 32-type
roster. `R11B03` (paper: DN3 Many) and `VT039429` (paper: DN3 Many) are the
only two paper lines that are genuinely broad here. `R77H08` (paper: DN3
7.3 ± 2.1, no other clock group) labels only **4/316** s-CPDN3 cells (a1 only)
in our data, with 0 other clock but **71 non-clock** cells — a tiny a1 subset,
not a group line. `R93G12` 26 cells (5 subtypes), `R14F03` 25 (7), `R53E04` 5
(c1 only). `R10G01` (paper DN3 7.7) labels **0** of the 32-type s-CPDN3 at 30k
(it matches DN1pC/B/D instead); `R60C08` has no EM→LM match. The classical DN3
and the 32-type s-CPDN3 are different populations and must not be conflated.
This is the clearest example of the user's warning that low-specificity lines
can label other clock/non-clock neurons.

## FlyLight original validation

The user asked to compare the original FlyLight fluorescence with the
NeuronBridge CDM, expecting the CDM to be the noisier image. `analysis/187`
downloaded, for every finalist and every broad s-CPDN3 line with a matched
sample, the JRC2018 aligned stack plus the raw signal and multichannel MIPs
from the Janelia FlyLight S3 bucket, and rendered a 2×2 panel with the FAFB
target skeletons drawn on the aligned original (`x/0.518, y/0.518`, the same
1210×566 JRC2018 Unisex 20x frame as the CDM).

- **Availability:** 34 of 39 type/line rows have an original — 33 distinct
  line/sample images, 32 distinct lines, 99 PNGs. Missing: `APDN3a SS46059`
  (2022 sample absent from FlyLight) and broad lines `R18H03`, `R42G03`,
  `SS00470`, `VT038829` (no original matched to the selected NB sample).
  `s-CPDN3a2 SS45015` has an original but no FAFB targets (MCNS-only), so it
  has no white skeletons.
- **Positional confirmation:** in the 33 rows with FAFB targets, the white
  target skeletons sit on fluorescence in the aligned original. The CDM target
  assignments are therefore not CDM artifacts.
- **The noise hypothesis is inverted.** In broad lines (`R11B03`) and even in a
  clean line (`SS49963`, whose original signal MIP has blue background across
  the brain), the raw signal MIP carries more background puncta and diffuse
  immunostaining than the CDM; the CDM's per-slice background subtraction is
  the cleaner rendering. The original is still the stronger specificity check
  because it exposes the full expression context that the CDM can hide
  (`DN1pC SS36770`, `APDN3b IS74481`, `SS36774`) and can contradict a weak
  CDM-only call: `LPN SS35227` has 4 CDM targets but an almost blank aligned
  original (6 % of target pixels above background p95), and `s-CPDN3c1
  VT040971` is 7 %. Use the aligned original + skeletons for confirmation; the
  raw MIPs are unaligned and show only overall background.
- **`above_bg_p95` is a brightness check, not a specificity score.** It is
  high in broad lines because the whole brain is labelled (`R11B03` 0.575) and
  low in clean but compact lines (`SS49963` 0.050, where the bright hooks are a
  small fraction of the skeleton pixels). Read it with `bg_sat_mean` and the
  target count, and use the panel for the verdict.
- The broad s-CPDN3 recommendation is unchanged: `R11B03` remains the widest
  line, and the original confirms it is a genuinely broad band; `VT039429`
  remains the cleaner partial group.
- **Overall:** the CDM is visually cleaner but can overstate a weak match; the
  original is noisier but decisive. The CDM ranks the collection, the aligned
  original confirms a pick.

Representative rows (full table `flylight_validation.csv`):

| type / group | line | targets | above bg95 | original read |
| --- | --- | ---: | ---: | --- |
| `s-CPDN3d2` | `VT039429` | 10 | 0.715 | confirmed on a compact dorsal band |
| `DN1pC` | `SS36770` | 3 | 0.663 | targets confirmed; original broader than the CDM |
| `s-CPDN3` group | `R11B03` | 121 | 0.575 | band confirmed; original noisier than the CDM |
| `APDN3b` | `IS74481` | 2 | 0.558 | targets inside a broad central-complex ring |
| `s-CPDN3ab1` | `SS32666` | 5 | 0.078 | weak: diffuse green background; CDM is cleaner |
| `s-CPDN3c1` | `VT040971` | 2 | 0.067 | weak: 7 % above background p95 |
| `LPN` | `SS35227` | 4 | 0.059 | not confirmed: aligned original almost blank |

## Candidate list and PDFs (`188`–`189`)

The user asked for a candidate list with **more than one line per clock group**
and **lines that label several groups**, validated against the Yoshii/Sekiguchi
2019 catalog.

- **Paper extraction** (`188`): all **75** lines of Table 1 (63 GAL4 + 12
  split-GAL4) across the paper's nine classical groups (DN1a, DN1p, DN2, DN3,
  LNd, s-LNv, l-LNv, 5ths-LNv, LPN). Raw counts, parsed numbers, group sets and
  the previously-reported footnote are in `yoshii2019_table1.csv`.
- **Observed matrix**: the EM→LM tables at 30k give **1,735 lines** with at
  least one clock match and **281 lines spanning ≥3 classical groups**. For
  each line/group the union count is the number of cells matched in any sample;
  the page count is the single sample used on its line page. The two are kept
  separate because a line can reach more cells across samples than in one
  brain. `line_cells.csv` holds the exact cells.
- **Paper validation**: **36/75** paper lines are matched in NeuronBridge CDS:
  **10 confirmed**, **23 partial**, **1 not confirmed**, **2 paper-only** (the
  line is in the paper but has no CDS clock group), and **39 not in CDS**. The
  paper counts are anti-GFP cells per hemisphere, not cross-volume counts; they
  are shown side by side, never substituted. The classical DN3 lines are the
  clearest example: `R11B03` and `VT039429` are broad union lines (263 and 196
  s-CPDN3 cells across samples), while `R77H08` remains a small a1 subset.
- **Multiple lines per group** (examples, union counts): DN1a `SS39662` /
  `MB403C` / `SS33078` / `R23E05` (5/8 each); DN1p `LH1354` 33/56,
  `SS00470` 32/56, `R43D05` 31/56; DN2 `R64F06` / `VT047879` / `VT026990` /
  `SS00849` / `LH1354` / `R43D05` / `SS00315` / `R76G01` (6/7 each); DN3
  `R11B03` 263/316, `VT039429` 196/316, `R31B01` 232/316; LPN `SS44630` 9/12,
  `SS01052` / `LH2454` / `SS48335` / `SS10218` 7–8/12; APDN3 `SS02943` 8/24,
  `SS01038` 5/24. The candidate PDF's Table A lists the top six for every group.
- **Multi-group lines**: 40 are tabulated; the widest are `VT002670` (7 groups,
  331 cells), `R93G12` (7, 113), `R18H11` (6, 203), `SS00470` (6, 188),
  `VT025717` (6, 184), `R43D05` (6, 162), `SS45015` (6, 144) and `R44H10`
  (6, 132). These are useful for broad labelling, not for single-group
  targeting.

Two PDFs are in `data/clock_validated_32types/driver_lines/`:

- `clock_validated_32types_skeleton_flylight.pdf` — **34 pages**: cover, a
  one-page 32-type table, then one A4 page per validated type with the
  **default fluorescent image downloaded by the DROCAT FlyLight tab**
  (multichannel/signals MIP), a cyan skeleton-only reference and the metadata.
  The MIP is unaligned, so target skeletons are shown in the reference panel
  rather than drawn on it; the registered overlay remains in the `187` 2×2
  panels. **31/32 validated types and 23/26 candidate pages have a default MIP**
  (16 whole-brain 20x, 7 40x-central, rest 20x/40x variants); APDN3a and the
  three broad candidate lines without a MIP use the CDM (white target
  skeletons). `s-CPDN3a2` has no FAFB skeleton.
- `clock_driver_line_candidates.pdf` — **32 pages**: cover, Tables A (top six
  lines per group), B (multi-group lines) and C (all 75 Yoshii lines), then
  **26 line pages** with union skeletons, the default FlyLight MIP (unaligned)
  or CDM fallback, and observed-vs-paper group counts. Page-sample skeletons
  are not drawn on unaligned MIPs.
- The `SS00470` default 20x MIP (`20230113_42_A5`) was downloaded with
  `FlyLightDownloader` (2 files, 2.1 MB) into the line folder; `189` falls back
  to the CDM if that file is absent.

## Files

- `data/clock_validated_32types/driver_lines/`:
  `clock_32types_driver_lines.csv` (32 rows),
  `clock_32types_driver_line_candidates.csv` (327 evaluation rows),
  `clock_32types_driver_line_cells.csv` (571 labelled-cell rows),
  `s_cpdn3_broad_lines.csv` (7 broad lines),
  `s_cpdn3_paper_dn3_lines.csv` (15 paper DN3 lines),
  `flylight_validation.csv` (39 type/line rows; 34 with an original),
  `yoshii2019_table1.csv` (75 lines × 9 groups),
  `candidate_lines.csv` (1,735 observed lines),
  `line_group_coverage.csv` (line × group union/page counts),
  `line_cells.csv` (the exact cells),
  `candidate_pages.csv` (26 selected line pages),
  `clock_validated_32types_skeleton_flylight.pdf` (34 pages),
  `clock_driver_line_candidates.pdf` (32 pages),
  `figures/*.png` (84 panels: 37 type/alternative + 8 s-CPDN3 group +
  39 FlyLight original comparisons),
  `manifest.json`, `README.md`.
- Working data (git-ignored): `data/processed/clock_driver_lines/em2lm/`
  (two run folders), `lm2em_cache/` (139 match tables), `lm_images/`,
  `swc_fafb/` (242 reference skeletons), `flylight/` (99 original FlyLight
  images + `download_manifest.csv`, 32 line folders),
  `flylight_selection.csv`.

## Next steps

- Re-check the `none` and `clock_pure_broad` types with a second-round LM→EM
  of more low-coverage candidates; this screen deliberately scored only the
  shortlist because each sample table is ~6 MB / ~50 s.
- Validate the finalists in the FlyLight/NeuronBridge web UI on their other
  samples (the screen uses one best sample per line; the original-image check
  in `187` covers that sample only).
- If NeuronBridge adds BANC v888, add BANC to the precision figures; v626 only
  resolves 107/197 of the clock bodyIds.
- The 13 s-CPDN3 subtypes likely need intersectional or driver-combination
  strategies rather than a single FlyLight line; the current screen cannot
  resolve `a2`, `bd1`, `c1`, `cd1`, `d1`, `d2`, `d3` at subtype level.
