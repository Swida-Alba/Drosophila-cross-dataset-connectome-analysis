# Ascending neuron (AN) ↔ clock paths at 1 % (2026-11-03)

**Question.** Can the ascending neurons be added as a module, and which typed
paths connect AN to each of the 32 clock types — AN → clock and clock → AN?

**Rule.** New module `AN`, defined by the ascending superclass in each volume:
FAFB `super_class == "ascending"` (**2,362**); MCNS `superclass` in
`{ascending_neuron, sensory_ascending, efferent_ascending,
sensory_ascending_tbc}` (**2,393**); BANC `super_class` in `{ascending,
sensory_ascending, ascending_visceral_circulatory}` (**2,371**). Both
directions run through the `103` module lane: ≥3 synapses, type-simple,
exact realized `min_ratio_adj` > 1 %, top-1000 per pair, input with clock
relays allowed, output with no relay-through-target, one common max-Lt scope
per volume. AN is collapsed to one typed node; relays keep their native type
labels. BANC is diagnostic support only.

## Production

| direction | FAFB paths | MCNS paths | BANC paths | clocks reached (F/M/B) |
| --- | ---: | ---: | ---: | --- |
| AN → clock | 5,310 | 5,681 | 2,015 | 32 / 32 / 32 |
| clock → AN | 13,399 | 645 | **0** | 31 / 29 / 0 |

- AN → clock discovery: all 32 pairs in all three volumes, shortest path 1–2
  hops, common scope 2–4 hops.
- clock → AN discovery: FAFB lacks `DN1pB` and `DN2`; MCNS lacks `l-LNv`,
  `s-CPDN3c1`, `s-CPDN3cd1`; BANC lacks `APDN3b`, `l-CPDN3`, `s-CPDN3a1`.
- BANC's clock → AN discovery hit the lane's 6-hop output cap (`capped` 29,
  `no_path` 3), so its production has no accepted path at 1 %.
- FAFB/MCNS input each have one pair at the 1,000-path cap; FAFB output has
  four capped pairs. MCNS output is far sparser (645 paths, max 65 per pair).

## Shared results

**AN → clock: 719 exact FAFB+MCNS shared paths over all 32 clock types**
(hops 1–4; 392 at 3 hops, 261 at 4, 57 at 2, 9 at 1). **213** are
all-excitatory (29.6 %) and **234** are BANC-supported. Top clocks:
`APDN3c` 113, `5th-LNv` 63, `LNd_CRY+_ITP+` 63, `LNd_CRY+` 55,
`l-CPDN3` 35.

**clock → AN: no exact FAFB+MCNS shared path.** The full paths diverge in
relay spellings (FAFB 13,399 / MCNS 645 / BANC 0). The shared unit is the
**2-hop `clock → relay` prefix**: **146 shared prefixes over 28 clock types**
(FAFB 497 / MCNS 262 prefix variants in total; hops of the full paths behind
them 5–7). Top clocks: `APDN3d` 12, `DN1pD` 11, `5th-LNv` 10, `APDN3c` 9,
`LNd_CRY+_ITP+` 8. Four clocks have no shared first hop (`l-LNv`, `DN1pC`,
`DN2`, `s-CPDN3cd1`).

## Figures

- `figures/AN_to_clock_shared_paths_network.html` — AN centre, 32 clock
  nodes, 32 edges over 719 shared paths; labels and hover (hops,
  all-excitatory, BANC support, min shared ratio).
- `figures/clock_to_AN_backbone_network.html` — 28 shared first-hop edges over
  146 prefixes; hover gives the F/M path counts behind the prefix.

## Files

`data/clock-paths-32types/ascending/1pct/`:

- `tables/AN_scope.csv` — dataset, bodyId, native type, superclass (7,126
  rows).
- `tables/input_FM_shared_paths.csv` — 719 shared paths with F/M metrics,
  shared minima, all-excitatory flag and BANC path support.
- `tables/output_FM_shared_paths.csv` — header only (no exact shared path).
- `tables/output_paths_{FAFB,MCNS,BANC}.csv` — per-volume clock → AN paths.
- `tables/output_clock_backbone_FM.csv` — 146 shared 2-hop prefixes.
- `tables/summary.csv`, `manifest.json`, `README.md`, `figures/`.

Production (ignored bulk): `data/processed/clock_network_32types_paths/
clock_net_module_paths_AN_1pct_v1/`.

Scripts: `analysis/211_ascending_to_clock_paths.py` (production, both
directions), `analysis/212_ascending_clock_shared.py` (shared tables),
`analysis/213_ascending_clock_networks.py` (figures). DROCAT `e087fd53`
clean.

## Caveats

- `AN` overlaps the census module `sensory_ascending` (its sensory subset).
  The new module is the broader ascending class. `208` now carries it as one
  `AN` row per direction (input **213 / 719 = 29.62 %**, output empty with the
  per-volume counts). The combined all-module page (`206`) now draws AN's
  all-excitatory subset only (**27 AN→clock edges / 112 boundary paths** from
  213 all-exc shared paths); the per-module `203` pages are unchanged; `207`'s
  input heatmaps add a module-level **`ANs`** row from the same 112 boundary
  paths; and `sensory_ascending` remains its own row, so the `208` all-row is
  not a disjoint partition.
- The clock → AN shared unit is the first hop, not a full path: exact path
  sharing is confounded by native relay spellings.
- BANC's clock → AN result is empty because discovery was capped at 6 hops;
  raising the cap is the next check if that direction matters for BANC.
- Counts are accepted stored paths under top-1000 per pair; caps noted above.
- `all_excitatory` is the `208`/`210` consensus-ACh rule on non-clock
  presynaptic hops (clock-presynaptic hops ignored); the AN group is
  transmitter-heterogeneous, so the flag is informative, not a filter.
