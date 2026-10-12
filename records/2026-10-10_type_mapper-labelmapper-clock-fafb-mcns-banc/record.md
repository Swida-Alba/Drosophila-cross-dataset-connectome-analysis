# 53 — the settled-type label map filed as the toolkit's named deliverable pair, and one more validation round against its sources

**Date**: 2026-10-10 · **Script**: `analysis/53_labelmapper_clock_export.py` · **DROCAT**: `d02369e` (`drocat_dirty: true` — see grade)

## Question

The 685-neuron clock label map has existed only as the driver-generated
`clock_settled_type_label_map.json` (written by DROCAT-side
`local_data/drive_clock_label_mapper.py` on 2026-10-08). The user asked for the
mapping to be filed in `data/clock_validated_expanded/` as BOTH formats DROCAT's
`LabelMapper` loads, named `LabelMapper_clock_FAFB-MCNS-BANC.{csv,json}`,
citing the three published source tables in the files themselves — and for one
more validation round of the mapping against those sources.

## Sources (cited, and sha-pinned in `export_manifest.json`)

| Source | Rows | Label column | sha256 |
| --- | --- | --- | --- |
| `data/clock_native/fafb_circadian_clock.csv` (§0 axiom set) | 242 | `type` (identity) | `8bd9fe55c58a…` |
| `data/clock_validated_expanded/MCNS_validated_245.csv` (`26`) | 245 | `settled_type` | `9084fe22cd9b…` — matches its ARTIFACT_INDEX row |
| `data/clock_validated_expanded/BANC_validated_198.csv` (`35`) | 198 | `settled_type` | `b54416237de9…` — matches its ARTIFACT_INDEX row |

## What was written

- **`LabelMapper_clock_FAFB-MCNS-BANC.json`** (38,497 B, `f075745f2ab8…`) —
  `drocat_custom_groups/v1`, raw dataset keys (`male-cns:v1.0` with the colon),
  bodyIds as STRINGS (§9), `source_mapping` and `target_mapping` identical,
  `groups_meta.sources` naming the three tables by repo-relative path and
  `groups_meta.sibling_generation` pointing at the driver JSON.
- **`LabelMapper_clock_FAFB-MCNS-BANC.csv`** (10,101 B, `8503d25c0a79…`) — the
  legacy `std_label` grammar the loader documents: 21 rows, one per §0 label in
  §0 order, members semicolon-joined in source-row order, sanitized dataset
  columns (`flywire_FAFB_v783, male_cns_v1_0, banc_v888`;
  `_unsanitize_dataset_name` restores `male-cns:v1.0` exactly and round-trips
  the other two). Both files were written from ONE pivot of the three sources —
  neither is a conversion of the other.

### Two generations in this folder (14:00:32 and 14:45:27)

The digests above are the **delivered** ones, from the 14:45:27 re-run. The
first generation (14:00:32) wrote the CSV with `csv.writer`'s default CRLF
terminator — 10,123 B, `24b61e1267dd…` — and `.gitattributes`'s `*.csv text`
then normalized it at commit, so HEAD's blob (`8503d25c0a79…`) was a file no
run had written. Fixed at both layers (`53` now passes `lineterminator="\n"`
like every neighbour CSV in the folder, and `data/clock_validated_expanded/**`
joined the `-text` group so a digest-pinned export keeps its exact bytes), and
`53` was re-executed: all eleven gates green again, CSV `8503d25c0a79…` at
10,101 B — the 22-byte delta is the 22 CR bytes — and JSON `f075745f2ab8…`,
moved only by `groups_meta.updated_at`, the one field the manifest declares
non-deterministic. The 14:00:32 manifest is preserved beside this folder's as
`export_manifest-unknown-stamp.json` (the sidecar helper gained a `written_at`
fallback in the same pass; the file keeps the name the helper gave it at the
time). Commit `688114e`.

## Validation round (all gates green, first run 13:58)

1. **Source gates (refuse rather than write)**: 242/245/198 exact; zero
   duplicate bodyIds per source and **685 unique across sources** (datasets
   disjoint at the row level); zero blank labels; every label inside §0's 21
   clock types; all 21 present in every source.
2. **Format gates**: `LabelMapper.verify_json_format` and
   `verify_csv_format` both valid, 0 errors.
3. **Round trip**: both files load through DROCAT's real `LabelMapper`
   (JSON via `overall_mapping_json`; CSV via the same `_load_from_csv` the
   constructor uses for CSV mapping files) and **685/685 bodyIds resolve to
   their source label on BOTH mappers** via `get_label(dataset, bodyId)`.
4. **Member sets**: pivot == JSON mapper == CSV mapper on all 63
   (label × dataset) cells.
5. **Reverse maps**: no bodyId resolves in any non-home dataset (disjointness
   re-proven through the loaded mappers, not just the pivot).
6. **Equivalence with the driver generation**: `clock_settled_type_label_map.json`
   labels and per-(label, dataset) member sets reproduced exactly — the new
   pair is the same mapping under a deliverable name, so the DROCAT drivers
   (`drive_clock_crosspaths_*`, `drive_clock_network_backend`) may switch to it
   without any number moving.
7. **Spot lookups** (both mappers): FAFB `720575940619074049` → `5th-LNv`;
   MCNS `109477` → `s-CPDN3A`; BANC `720575941478478145` → `DN1pD`.

## Decisions

- The CSV carries only `source`-role data by column grammar, and the loader
  call loads it into BOTH roles — the same convention the JSON pair follows
  (`target_mapping` identical to `source_mapping`), matching how every clock
  driver consumes the map.
- The deliverable pair is generated by `53` from the sources, NOT copied from
  the driver JSON: the driver stays DROCAT-side glue, while this repo's
  published artifact is script-reproducible from this repo's own tables
  (§3: everything reproducible by a script in `analysis/`).
- `clock_settled_type_label_map.json` stays where it is: it is the generation
  the DROCAT-side drivers currently cite, and the equivalence gate above is
  what licenses that citation to continue. Switching the drivers to the named
  pair is a one-line change left for a later round.

## Grade

**Working record, not yet quotable**: provenance records `drocat_dirty: true`
(DROCAT `d02369e` with the display-compatibility + minratio-rename stack
uncommitted). The mapping content itself is pinned by the three source digests
above and by the equivalence to the 2026-10-08 driver generation, so the
*content* claim does not move with a DROCAT commit — but per §5 the run should
be repeated on a committed DROCAT before the record is quoted in the article.

## Next steps

- Switch the DROCAT-side clock drivers to cite
  `LabelMapper_clock_FAFB-MCNS-BANC.json` (or note the equivalence in their
  headers) whenever the toolkit stack is committed.
- If a fourth dataset joins the clock map, `53` extends by one `SOURCES` entry;
  the CSV gains a column and every gate re-runs unchanged.
