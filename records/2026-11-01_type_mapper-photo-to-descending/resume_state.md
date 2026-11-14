# Run state — updated 2026-11-02

**2026-11-01:** all background runs were stopped before the machine was
moved. No CorridorDeepDive processes remained.

**2026-11-02 18:5x:** the resumed 7-hop type-level runs were stopped again
after **6 h 49 m** with **no `route_paths_type.csv`** in either volume.
Only `scope_table.csv` exists in each `production/type/<safe>/`; there is no
checkpoint, so the two runs restart from scratch.

Why stopped:
- The global 50 M type-walk cap had **not** been hit — there was no completion
  signal, and no per-pair progress log.
- Stack sampling showed the main threads in Python `sorted()` over the path
  pools, with a large share of time in `gc_collect_main`; polars threads were
  idle. It was active but GC-bound, not I/O- or deadlock-bound.
- Memory/swap climbed (FAFB 2.6–7.4 GB, MCNS 3.4–5.8 GB; swap 8.3/9.2 GB
  used) with load ~12.7 on 12 cores.
- At 6.5 h the ETA was unknown; waiting had no bounded end before the cap.

Next attempt — **option 1**, the in-process DROCAT batch driver:
- build the type/body graph once per volume, then loop pair/target chunks
  through `_run_type_pruned`;
- log per pair (source, target, stop_reason, accepted, expanded_nodes);
- use a lower, explicit per-pair expansion cap (or a bounded total cap) so a
  pathological pair cannot consume the run;
- disable/freeze cyclic GC after the graph is built (the samples show GC
  dominates the per-pair sorts);
- keep the same 1 % gate, 7-hop scope, top-2000, simple revisits, and the
  32 clock labels.

The command-level restart remains the same and still starts from scratch:
```bash
python analysis/165_photo_to_descending_production.py --stage produce \
  --level type --only FAFB --threshold 0.01 --tag 2k --top-k 2000 \
  --discovery-cap 12 --extra-hops 1
python analysis/165_photo_to_descending_production.py --stage produce \
  --level type --only MCNS --threshold 0.01 --tag 2k --top-k 2000 \
  --discovery-cap 12 --extra-hops 1
```

## Current mission

Full **exact-DN-type** photo→descending pathfinding:

- 1 % type-level adjusted-ratio gate, top-2000 per
  `(photo source type, exact DN type)` pair.
- **7-hop scope** per pair, derived from the 1 % type-graph BFS:
  direct photo→DN ≤6; two-leg photo→clock→DN ≤7.
- Targets: FAFB 470 / MCNS 479 exact DN labels; sources R7, R8, R1-6,
  HBeyelet.
- DROCAT typed lane, ≥3 synapses, simple revisits, 32 clock labels as
  auxiliary mapping groups.

The 12-hop attempt hit the 50M type-walk cap after HBeyelet; 7 hops is the
BFS-derived complete type-level bound and should avoid that inflation.

## Paths

- Root: `data/processed/clock_network_32types_paths/photo_to_descending_2k_v1/`
- Scope: `scope/type/scope_common_<safe>.csv` — `max_hops=7`,
  `threshold=0.01`, `status=validation_cap`, `scope_lt=hard_7_hop_bfs`.
- Run folders: `runs/type/<safe>/produce/parameters.txt` — top-k 2000,
  type mapping, scope table.
- Output: `production/type/<safe>/route_paths_type.csv` — **absent** (runs
  were paused before completion).
- `scope_table.csv` in the output dirs is only the DROCAT-copied scope; there
  is no path table.

## Resume

```bash
cd /Users/apple/Documents/GitHub/DROCAT-Drosophila-connectome-analysis-toolkit/clock-production
python analysis/165_photo_to_descending_production.py --stage produce \
  --level type --only FAFB --threshold 0.01 --tag 2k --top-k 2000 \
  --discovery-cap 12 --extra-hops 1
python analysis/165_photo_to_descending_production.py --stage produce \
  --level type --only MCNS --threshold 0.01 --tag 2k --top-k 2000 \
  --discovery-cap 12 --extra-hops 1
```

Launch the two volumes in parallel. `produce` skips only when
`route_paths_type.csv` exists; neither does, so both restart from scratch.
After completion:

```bash
python analysis/165_photo_to_descending_production.py --stage gate \
  --level type --only FAFB,MCNS --threshold 0.01 --tag 2k --top-k 2000 \
  --discovery-cap 12 --extra-hops 1
```

Check `type_pruned_complete` / `stop_reason` before quoting counts; if the
50M walk cap still binds, implement **option 1** (in-process DROCAT batch
driver), not the 412-batch process runner.

## Renderer status

`analysis/173_photo_to_descending_type_top3.py` currently reads a pilot
folder (`pilot_dnd` / `pilot_dnpe`). For the all-type table, adapt it to read
`production/type/<safe>/route_paths_type.csv` (or add `--production-dir`),
then run top-3 exact shared per `(source, DN type)`, falling back to shared
clock backbones; BANC direct support; all relay nodes; FAFB/MCNS/BANC hover.

## Existing deliverables (unaffected)

- `data/clock-paths-32types/photo-to-descending/2k/`: family top-2000;
  exact shared top-3 **2 paths** (DNd), shared-backbone top-3 **17 backbones
  / 734 paths / 677 edges / 333 nodes / 286 BANC-supported**, families
  DNc, DNd, DNp, DN_other.
- `data/clock-paths-32types/photo-to-descending/2k_dnpe/`: DNpe033/048
  exact shared top-3, **24 paths / 31 edges / 20 nodes / 15 BANC-supported**.
- `data/clock-paths-32types/photo-to-descending/bfs_layers/`: direct vs
  two-leg DN layers; direct ≤6, two-leg ≤7; 6-hop loses 18 FAFB / 37 MCNS /
  13 BANC clock-mediated DN types.
- `data/processed/.../type_batched/`: 2/412 batch outputs, **not merged and
  not used**.

DROCAT `5727693e`, dirty (vispath label-fit files); figures are working
figures. No commit was made.
