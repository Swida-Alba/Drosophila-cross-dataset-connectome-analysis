# 2026-09-29 — the CB4091 find-homologs run (MCNS → BANC), adopted beside the FAFB scene

**Asked for:** move `…/DROCAT_data/homologs_MCNS_to_BANC_CB4091_20260928_235945/` beside the
visualization scene, and index it. Placement chosen after I flagged that the folder is
`male-cns:v1.0 → banc_v888`, not → FAFB, and that §2 reserves `TM VEV/` for
`RunMappingValidation.py` output: the user chose adjacency over the producer rule, so §2 is
amended to admit a third filename shape rather than left silently violated.

**New path:** `data/type_mapping/FAFB-to-MCNS/TM VEV/homologs_MCNS_to_BANC_CB4091_20260928_235945/`
(35 MB, 40 files, git-ignored under `data/raw/*`; indexed by `homologs_manifest.json` with a
SHA-256 per file).

## What it is — the run's own words

A **Find Homologs** run (`profile_comparator.py`), not a TM VEV run: query `CB4091`
(`male-cns:v1.0`, 20 source bodyIds, e.g. `18681 CB4091_L`, 34 partners), target
**`banc_v888`** — every one of the 100 `type_level_results.csv` rows and all 206
`type_summary.csv` rows carries `target_dataset: banc_v888`. So **the folder name is accurate
and the description "CB4091 → FAFB" is not**: this is a MCNS → BANC finding.

| File | Rows |
| --- | --- |
| `results/homolog_results.csv` | 2000 |
| `results/bodyid_results.csv` | 2000 |
| `results/type_summary.csv` | 206 |
| `results/type_level_results.csv` | 100 |

Top candidates by jaccard: **CB1379 0.1929**, SMP286 0.1821, CB1508 0.1594, SLP389 0.1581,
CB1537 0.1574, then CB1791, LNd_c, CB3449, SMP083, SMP285. The run also carries its own two
scenes (`visualization/bodyId_level/plot-3d_BANC_CB3764_…etc50_20260929_000944`, 17.6 MB page,
and `visualization/type_level/plot-3d_BANC_CB1379_SMP286_etc3_20260929_001026`, 17.5 MB), plus
11 `profiles/` CSVs, 8 `overlaps/CB4091_vs_<T>.csv` partner comparisons,
`auto_type_mapping.json` (mapper active, loaded from the male-CNS neuron table), `README.txt`
and the tab's run guide.

## How it relates to the scene beside it — by name, not by neuron

The neighbouring `plot-3d_FAFB_…-CB4091_homolog_candidates/` (moved into the allocation pack on 2026-10-03) renders **7 FAFB types / 44
FAFB neurons** (`flywire_FAFB_v783`). Four of those type names — **CB1379, CB1508, CB1537,
CB2021** — also appear among this run's **BANC** candidate types. Same labels, different
datasets: BANC and FAFB both use CB-numbering, so a name match is not an identity match, and
`_clock_production/AGENTS.md` §9 already warns that a type name is not a claim. Cite the pair
as "the MCNS→BANC homolog finding, plus a FAFB-side look at four same-named types" — never as
one candidate list.

And the earlier finding stands: `CB4091 → flywire_FAFB_v783` in the type mapper returns
**0 flows**, so the FAFB scene is not a mapper result either way.

## Verified after the move

`os.replace` on the same volume (a rename): **40 files before = 40 after, names and byte
sizes identical**; `README.txt`, the run guide, both scene folders, 11 profile CSVs and 8
overlap CSVs all resolve inside the moved folder. Neither glob is disturbed — `06` still
resolves 8 TM VEV cells and `11` still reports 8 runs · 21 folders · 0 dead links, because
both key on `type-map-validation_*`.

## Not committed

35 MB with two 17 MB pages — every file is under §3's 100 MB cap, so it *could* be force-added
whole if this finding becomes cited evidence. Left ignored per the standing rule, with the
manifest as the index.
