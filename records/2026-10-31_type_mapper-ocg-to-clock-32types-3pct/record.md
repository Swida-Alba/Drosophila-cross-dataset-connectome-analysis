# OCG-to-clock 32-type 3 % lane (2026-10-31)

**Question.** Do the ocellar-ganglion projection neurons (OCG) reach the
canonical 32 clock types, and what does the FAFB+MCNS shared topology with
BANC direct-edge support look like? This is the photo-to-clock contract with
OCG01a–f / OCG02a–c as the queried input population instead of the compound-eye
and ocellar photoreceptors.

**Scope.** OCG sources are grouped at native type level:

- FAFB: `OCG01a–f`, `OCG02a–c` (9 labels, 20 neurons).
- MCNS: the same 9 labels; MCNS's native `OCG03` pair is the FlyWire OCG02a
  homologue and is folded into `OCG02a`.
- BANC: the same 9 labels plus its single `OCG08` (10 labels, 22 neurons);
  OCG08 has no F/M counterpart and stays BANC-only.

Targets are all 32 clock labels. The rule is the current photo lane: typed
COMPLETE pathfinding, ≥3 synapses, type-simple revisit policy, exactly 3 %
realized adjusted ratio, top-1000 per `(source, target)` pair, clock relays,
FAFB+MCNS common `Lt`, BANC local scope. Shared = exact mapped FAFB+MCNS path;
BANC support = direct edge finding at ≥3 synapses. The F/M path set is
independent of BANC mapping; an unmapped BANC type only loses its support
edge.

## Production

| volume | paths | source types with paths | clock targets | min realized adj |
| --- | ---: | ---: | ---: | ---: |
| FAFB | **59,043** | 8 | 32 | 3.0008 % |
| male-CNS | **12,796** | 9 | 32 | 3.0008 % |
| BANC | **863** | 4 | 32 | 3.0156 % |

The production gate passed for all three volumes: every target is one of the
32 clock labels, every source is an allowed OCG label, and no path is at or
below 3 %.

### Top-1000 cutoffs

FAFB reached the per-pair cap on **14** pairs. Their applied cutoffs are
reported explicitly (all other pairs exhausted below 1,000 accepted paths):

| source | target | accepted | applied adj ratio |
| --- | --- | ---: | ---: |
| OCG01b | DN1pA | 1,000 | 3.2923 % |
| OCG01b | s-CPDN3a1 | 1,000 | 3.0488 % |
| OCG01b | s-CPDN3cd1 | 1,000 | 3.0915 % |
| OCG01d | s-CPDN3cd1 | 1,000 | 3.0915 % |
| OCG01e | 5th-LNv | 1,000 | 3.0928 % |
| OCG01e | APDN3a | 1,000 | 3.0928 % |
| OCG01e | APDN3c | 1,000 | 3.0928 % |
| OCG01e | DN1pA | 1,000 | 3.0928 % |
| OCG01e | LNd_CRY+ | 1,000 | 3.0928 % |
| OCG01e | LNd_CRY+_ITP+ | 1,000 | 3.0928 % |
| OCG01e | LPN | 1,000 | 3.0127 % |
| OCG01e | s-CPDN3cd1 | 1,000 | 3.0508 % |
| OCG01e | s-CPDN3d1 | 1,000 | 3.0928 % |
| OCG01e | s-CPDN3d2 | 1,000 | 3.0928 % |

(Full table: `tables/115_pair_budget.csv`.)

## Shared network

- **893 shared paths / 373 edges / 189 nodes**; 7 OCG source types, all 32
  clock types reached; 150 relay nodes.
- **208 edges BANC-supported**, 165 shared edges without direct BANC support.
- Source path counts: OCG01b 270, OCG02c 194, OCG01f 161, OCG01e 120,
  OCG02a 84, OCG01d 47, OCG01a 17.
- `OCG01c` and `OCG02b` are absent from the shared set: FAFB produced only
  **2** OCG01c paths and **0** OCG02b paths at 3 % (MCNS produced 1,480 and
  734 respectively, but there is no exact F/M shared path). This is a measured
  source-coverage limitation, not a mapping residual.

## 5 % summary

**28 paths / 28 edges / 25 nodes**, of which **23 edges** have BANC direct
support. Only OCG02c survives as a source at 5 % (the page has one source
type). The 5 % view filters the stored 3 % paths; no pathfinding is rerun.

## Files

- `data/clock-paths-32types/ocg-to-clock/3pct/source_data/<ds>_{paths,edges,nodes}.csv`
- `data/clock-paths-32types/ocg-to-clock/3pct/tables/115_shared_{paths,edges,nodes,pair_budget,direct_edges,summary}.csv`
- `data/clock-paths-32types/ocg-to-clock/3pct/tables/5pct/115_shared_*`
- `data/clock-paths-32types/ocg-to-clock/3pct/figures/ocg-to-clock_{3pct,5pct}_shared.html`
- Raw production (ignored): `data/processed/clock_network_32types_paths/ocg3pct/`
- `deliverable_hashes.tsv` in this record.

The source stores contain 58,427 FAFB / 12,786 MCNS / 863 BANC paths.
Against the raw production (59,043 / 12,796 / 863), the difference is
**616 FAFB / 10 MCNS / 0 BANC**: 3 FAFB and 10 MCNS paths carry `R1-6` or
`HBeyelet` in an intermediate position and are excluded by the inherited
photo-lane rule; **613 FAFB paths collapse onto an existing canonical path at
deduplication** (0 unmatched after remapping). The shared topology uses the
filtered mapped paths.

## Scripts

- `analysis/153_clock_paths_32types_production.py --lane ocg3pct` — mapping,
  discovery, common scope, top-1000 production and gate.
- `analysis/161_ocg_3pct_32.py` — per-dataset stores, shared topology, BANC
  direct support, 3 %/5 % pages.
- `analysis/115_photo_3pct_production.py` — `SLUG`/`FORCE_ROLES` parameterized
  for this lane; the endpoint source roles are passed through vispath's edge
  endpoint-group columns so every OCG node stays a source.
- `analysis/113_photo_2pct_three_banc_support_networks.py` — BANC support keeps
  `OCG*` native labels verbatim (the auto mapper otherwise scopes BANC
  OCG01b/OCG01f locally and maps OCG02a→OCG02b).

## Provenance and caveats

- The top-1000 production ran under DROCAT **`5727693e`** (clean). Discovery
  began before the 15:41 commit while only `vispath/` files were modified;
  the pathfinding code was unchanged, and the production/gate used the clean
  commit. `provenance.json` records `drocat_dirty: false`.
- No 21-type OCG lane was produced. This lane is the 32-type canonical mirror
  of the photo lane.
- BANC's own production is sparse (4 source types; OCG02a/OCG02b/OCG08 have no
  paths). BANC still supplies direct edge support for **208/373** shared
  edges via the independent direct finder (7,274 bodyId connections; 198
  canonical / 205 visual type edges).
- The OCG source population is distinct from the ocellar sensory neurons:
  OCG are central projection neurons, not retinula photoreceptors.

## Residual-tag correction (2026-10-31, display-only)

The shared `89` display resolver now keeps residual keys terminal. BANC
`SMP540` is 1 DN1pD + 4 `SMP540*`, so the 3 % shared page carries
`BANC: SMP540*` instead of a false bare `SMP540`. `161` was re-run from source;
path/edge/node counts are unchanged (373 shared edges / 189 nodes / 208
BANC-supported; 5 % 28 paths / 28 edges / 25 nodes / 23 supported).
`deliverable_hashes.tsv` is refreshed for the re-rendered files. The display
rerun used the current DROCAT `5727693e` tree with the uncommitted vispath
label-fit files; the production provenance above is unchanged.

## Integration (2026-11-02)

These OCG paths were integrated into the article-facing
`data/clock-paths-32types/photo-to-clock/3pct/` lane as an exact union with
the photo sources (2,747 shared paths = 1,854 photo + 893 OCG). This OCG-only
lane remains as the source-specific diagnostic. Combined record:
`records/2026-11-02_type_mapper-photo-ocg-to-clock-32types-3pct/`.

## NT edge colour fix (2026-11-02)

The shared-page consensus now includes BANC's direct NT vote when BANC
supports the edge (the documented "FAFB+MCNS, plus BANC when it supports"
rule); before the fix only FAFB and MCNS voted. Counts are unchanged (893
paths / 373 edges / 208 supported), but the 373 edges now split ACh 179 /
Glut 119 / GABA 57 / serotonin 3 / octopamine 1 / unknown 14; all 208
BANC-supported edges have a consensus (130 at 3/3, 78 at 2/3), and the 14
grey edges are BANC-absent FAFB/MCNS conflicts. Pre-fix pages/tables are
archived at `archive/2026-11-02_superseded/192457/`.
