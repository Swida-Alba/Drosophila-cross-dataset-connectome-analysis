# 256 — AN / DN native-type → clock paths (2026-11-13)

**Question.** Which native AN and DN types reach each of the 32 clock types
under the module-type heatmap's all-ACh rule? The AN and descending lanes are
group-level (`AN`, seven `descending_*` families), so this needed its own
type-level production.

**Rule.** Every AN / descending-group neuron is labelled
`<group>::<mapper canonical key>` (type-mapper target `male-cns:v1.0`); only
keys present in both FAFB and MCNS are run, because the heatmap is an exact
shared lane. The group's 1 % scope bounds are inherited pair by pair
(`validation_cap`, no new discovery; source `Lt` / `max_hops` come from
`clock_net_module_paths_AN_1pct_v1` and
`clock_net_module_paths_descending_input_1pct_v1`). `CorridorDeepDive` runs
type-pruned paths at >=3 synapses, exact realized `min_ratio_adj` > 1 %,
top-1000 per pair, clock relays allowed.

**Catalog.** 783 labels over 8 groups (AN 336, DN 447) covering 6,639 labelled
neurons; every label exists in both FAFB and MCNS (`AN` 336 shared canonical
keys, DN 447). The seven `descending_*` families stay as `module_family`; a
bare key occurs in exactly one group.

**Production.**

| dataset | labels | pairs planned | pairs reached | paths | min realized ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| FAFB | 783 | 25,056 | 8,032 | 220,832 | 0.010002 |
| MCNS | 783 | 25,056 | 9,498 | 291,313 | 0.010002 |
| BANC | 706 | 22,592 | 5,618 | 54,201 | 0.010002 |

BANC is diagnostic support only and never enters the shared metrics. Its 77
labels with no BANC neuron are omitted from the source list and from its scope
table; the corridor lane refuses a scope table with unselected pairs (the
first attempt failed on exactly those 2,464 extra pairs, fixed by trimming the
scope to the selected labels).

**Shared result.** 6,003 exact FAFB+MCNS shared paths, of which **550 are
all-ACh** (every non-clock hop is FAFB+MCNS consensus acetylcholine). After
first-clock truncation and deduplication: **163 cells over 52 in-path labels**
(AN 32 labels / 83 boundary / 129 full paths; DN 20 labels / 186 boundary /
421 full paths). Labels with no all-ACh path are not written — the heatmap
shows in-path types only.

The type-level boundary total can exceed the group-level one (DN 186 vs 165):
a group-level production collapses every source neuron into one label and
deduplicates at group resolution, while the type labels keep paths distinct.

**Files.** Production:
`data/processed/clock_network_32types_paths/clock_net_module_type_paths_1pct_andn_input_v1/`
(`type_catalog.csv`, `type_catalog_neurons.csv`,
`mappings/type_input_mapping.json`, `scope/input/type_scope_*.csv`,
`runs/input/*/produce/parameters.txt`,
`production/input/*/route_paths_type.csv`, `gate_input.csv`).
Deliverable:
`data/clock-paths-32types/module-summary/an-dn-type-paths/`
(`tables/shared_type_paths.csv`, `tables/type_pair_metrics.csv`,
`tables/type_summary.csv`, `README.md`).

**Caveats.** The scope is inherited from the group, not type-specific: a type
can only reach what the group's `max_hops` allows, and every pair is a
`validation_cap`. The canonical keys come from the type mapper's
`male-cns:v1.0` target; FAFB-only and MCNS-only keys are not run. Shared paths
require identical relay-type token strings in both volumes, so the 6,003
shared paths are the exact-name subset of 220,832 + 291,313 accepted paths.

**Provenance.** DROCAT `ba000de7`, clean; interpreter
`/Users/apple/anaconda3/envs/drocat-4.5.0/bin/python`. Script
`analysis/256_an_dn_type_paths.py`.
