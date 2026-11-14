# clock → EB / clock → FB output lane at 1 % (2026-11-04)

**Question.** EB and FB are **input-only** modules in the module lane (`103`'s
`INPUT_MODULES` carries them, `OUTPUT_MODULES` does not), so no clock→EB or
clock→FB path had ever been searched. Does the output direction find anything,
and how much survives as exact FAFB+MCNS shared paths?

**Rule.** The lane's own criteria, unchanged: ≥3 synapses per edge,
type-simple revisit, exact realized `min_ratio_adj` > 1 %, **top-1000 per type
pair** (the module lane's convention — see the audit below), no
relay-through-target, common max-Lt scope with pad 1, 6-hop output discovery
cap, and `--no-full-scope` (DROCAT defaults the additive synapse≥1 round on;
every published module run skipped it). Membership is `102`'s census kept rows
through `103`'s `load_groups()`, identical to the input side: EB 278/282/196
and FB 414/416/413 bodyIds (FAFB / male-CNS / BANC).

**Volumes: FAFB + male-CNS pathfinding only; BANC post-hoc.** BANC is not
pathfound. Its contribution is direct edge support over the shared paths: every
hop of every F∩M shared path is looked up in BANC's ≥3-synapse type edges, and
the shared table records `banc_complete_path` (all hops present) plus
`min_ratio_adj_BANC` (the weakest hop's BANC adjusted ratio). This also means
the lane's **corridor** is `max(Lt_FAFB, Lt_MCNS)` rather than the max over
three volumes. Measured effect of that choice: the same FAFB group run yields
20,905 paths at the F/M corridor and 42,129 with the corridor two hops longer
(the earlier three-volume-scope attempt gave 39,965); the user chose the F/M
corridor, so the denominators here are the shorter-corridor ones.

## Results

| stage | FAFB | male-CNS |
| --- | ---: | ---: |
| group-level accepted paths (EB / FB) | 20,905 (7,651 / 13,254) | 24,577 (8,047 / 16,530) |
| type-level accepted paths (EB / FB) | 1,459,309 (41,109 / 1,418,200) | 3,187,636 (46,486 / 3,141,150) |

Shared (exact F∩M) and BANC support:

| module | shared paths | complete BANC hop support | page edges / nodes |
| --- | ---: | ---: | --- |
| EB | 1,303 | 151 | 349 / 208 |
| FB | 19,296 | 3,952 | 1,623 / 657 |

BANC supports **2,434 of 3,990** distinct hop pairs; **4,103** shared paths
have every hop supported.

**clock → EB is relay-only** — measured before the run on the connections
cache (ROI slices summed, ≥3 synapses per bodyId pair): clock→FB direct exists
in all three volumes (FAFB 22 pairs / 103 synapses; male-CNS 42 / 202; BANC
11 / 59), clock→EB is **0** in every volume. The lane still finds EB paths, all
through at least one relay.

## Fold into the module summary lane

`226` writes `fm_shared_all/tables/1pct/output/{EB,FB}/{shared_paths,edges,nodes}.csv`
and the 1 % page through `164`'s own builder (narrowed to this lane's root,
1 % only), merges the two rows into `module_network_summary.csv`, then the
chain re-runs `203` → `206` → `207` → `208` and `225`:

- `203`: **1,211** all-ACh boundary paths (input 525 / output 686; was 1,105),
  **14** per-module pages (was 13) — the new one is
  `allACh_output_FB_summary.html` (5 edges / 106 paths). **EB has no page**: its
  7 all-excitatory full paths do not survive clock-boundary truncation plus the
  excitatory-clock output filter, so it contributes no boundary all-ACh path.
- `206`: **110 edges / 1,488 paths / 43 nodes** (was 105 / 42), with the new
  `OUT::FB` node placed below the saved right-hand column.
- `207`: output page **7 × 146, 290 cells, 686 paths** (was 7 × 127 / 233 / 580);
  input unchanged.
- `208`: **37 rows** (was 35); output denominator 112,641 (+20,599), output
  all-excitatory 7,761 (6.89 %).

## Decisions and caveats

1. **Top-k is 1000, not 2000.** A 2000 pilot of this lane found 61–67 % more
   FAFB/male-CNS paths (EB/FB are wide target groups: 63–121 native target
   types), but every published module type-level run uses 1000 and the
   convention wins; the 2k pilot was deleted. The lane's parameters were
   audited against all eleven module roots: identical on every knob except this
   one, and identical to `photo_to_descending_2k_v1` in the 2000 setting.
2. **`--no-full-scope` was silently ignored** by DROCAT: the CLI turned the
   flag's `False` back into `None`, which `route_plan` reads as "requested".
   Fixed DROCAT-side in **`e8309710`** (`full_scope=args.full_scope`) and
   verified both ways; the lane's discovery and production provenance now
   record `full: skipped_not_requested` and no `route_full_*` table exists.
3. **`164`'s parser crashed on this lane's tables.** A clock→module output run
   writes `intra_clock_edges` (and `length`/`clock_sequence`) blank, which
   pandas reads as NaN, and `int(NaN or 0)` raises. Made the parser NaN-safe;
   no published output could have contained NaN before, because it aborted.
4. **EB is downstream-only in all-ACh terms.** The lane finds 1,303 shared EB
   paths and BANC supports 151 of them, but none becomes an all-ACh boundary
   path (clock presynaptic ⇒ the first hop is a clock and is ignored, and the
   terminal hop into EB is not ACh-consensus). EB therefore enters `208`'s
   denominator and the 208 heatmap denominator but has no network page.

## Files

- `analysis/226_module_ebfb_output.py` (production + fold).
- `data/processed/clock_network_32types_paths/clock_net_module_paths_ebfb_output_1pct_v1/`
  and `…_type_paths_ebfb_output_1pct_v1/` (git-ignored bulk: discovery, scope,
  production).
- `data/clock-paths-32types/ebfb-output/1pct/` (README,
  `tables/ebfb_output_per_volume.csv`).
- `data/clock-paths-32types/modules/fm_shared_all/tables/1pct/output/{EB,FB}/`
  and `figures/1pct/output/clock-to-{EB,FB}_1pct_shared.html`.
- `records/README.md` row and the `203`/`206`/`207`/`208`/`225` records updated
  beside this one.

**Provenance.** DROCAT `e8309710` clean; mapper snapshot
`male-cns_v1_0_allneurons_neuron_df.csv`.
