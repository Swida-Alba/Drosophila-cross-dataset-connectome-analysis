# 01 baseline, two route scopes: BANC curated, male-CNS full-map

**Date** 2026-10-02 · **Script** `analysis/01_type_mapping_clock_baseline.py --scope FAFB-to-MCNS=full`
**Source** `cell_type == 'circadian_clock'` in `flywire_FAFB_v783` (242 neurons / 21 types, AGENTS.md §0)
**Targets** `banc_v888` · `male-cns:v1.0` · **Match mode** `exact` (never `contains`, §0)
**Provenance** DROCAT `8dcba41` on `v4.5.0`, **`drocat_dirty: false`** — quotable under §5.

## Question

The article's mapping numbers have only ever been measured on DROCAT's **curated** route scope. The
toolkit now carries a second, parallel universe — `route_scope='full'`, every dataset licensed as a
connector, decisions carrying their transitive ends (`_compute_type_mapping` docstring, re-ratified
2026-10-01). Asked: map `circadian_clock` → BANC **curated** and → male-CNS **full-map**, so the two
volumes can be compared against the mode each one is argued in.

## What changed in `01` to allow that

1. **`--scope FOLDER=SCOPE|SCOPE`** (repeatable; default `curated` everywhere). Because `route_scope`
   is a whole-run switch, mixing it across two targets means **two mapper calls**, and the script says
   so rather than pretending one outcome covers both.
2. **The scope is written into every filename**: `mapping_<src>_<tgt>_<scope>_<stamp>.csv` and the two
   HTML siblings. This is not cosmetics — see the guard below.
3. **`01` now computes the claim set itself**, on DROCAT's own adoption rule — `flow_is_claimed`
   (`src/comparison/mapping_visualization.py:73`), with each flow's pool looked up by
   `mapping_pool_key` (`src/comparison/mapping_visualization.py:59`) — and asserts the curated side
   against the published basis (§9). `run_summary.json` records `route_scope` per pair plus
   `claimed_flows`, `claim_set_target/source_bodyIds`, `pool_union_target_bodyIds`.

## Results

| direction | scope | pair rows | claimed flows | **claim set (target)** | claim set (source) | pool union | target types |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FAFB → `banc_v888` | curated | 42 | 39 | **198** ✓ published basis | 223 of 242 | 205 | 42 |
| FAFB → `male-cns:v1.0` | **full** | 51 | 51 | **230** | 211 of 242 | 230 | 44 |
| FAFB → `male-CNS` | curated, *same head, measured by probe* | 43 | 43 | 204 | 212 | 204 | 40 |

**Full-map is a strict superset on the target side**: +26 male-CNS neurons claimed, **0** dropped
(computed as a set difference, not as 230 − 204). On the **source** side it is *not* a superset —
212 → 211 of the 242 clock neurons, i.e. one FAFB clock neuron loses its adopted male-CNS claim under
full licensing. That asymmetry is worth carrying into the article: the mode adds target coverage by
rerouting, not only by widening.

Basis note (§9): this run's `pool union` is **204 curated / 230 full** — the union over the pair's own
flows — whereas `15`'s exported male-CNS table carries pool columns summing to **219**. The two are
different bases of the same query and must never be quoted as each other; the published 219 stands.

## The guard this exposed, and how it was proven

`08` and `13` deliberately read **the newest** mapping export (a pinned stamp would silently age out —
their own comment). Once `01` labels modes, a `…_full_…` file **sorts last by name** (`c` < `f`, and
digits sort before letters), so page 3's set B and page 4's set B would have been recomputed on the
full-map universe with no complaint anywhere. Three fixes:

- `08.curated_export(paths, who)` — the shared selector: keeps unlabeled (historical, curated) and
  `curated`-labeled files, drops anything containing `_full_`, **prints each drop**, and refuses if
  nothing curated remains. `13` calls it; `08`'s inline glob and `13`'s both replaced by it.
- `15` refuses outright if a pinned export name carries `_full_` — its pins are the published curated
  generation, and a mode slip there would move the claim tables.
- Demonstrated on a synthetic folder of three files (unlabeled 09-28 + `curated_20261002` +
  `full_20261002`): `sorted()[-1]` picks the **full** file, `curated_export` picks the curated one and
  logs `skipping a full-map export, which is not set B's basis: mapping_…_full_20261002_222343.csv`;
  with only a full file present it raises `no curated mapping export among 1 file(s)`.

## The finding that is not about modes at all

Comparing today's curated BANC export with the **pinned 09-28** generation `15`/`16` read: the claim
set is unchanged at **198**, and the pool-union basis is unchanged at **207** — but **4 pair rows left
and 2 arrived**:

| gone (09-28) | new (10-02) |
| --- | --- |
| `s-CPDN3A→CB1791`, `s-CPDN3D→CB1791`, `s-CPDN3A→CB3612`, `s-CPDN3D→CB3612` — all `N-to-N` | `s-CPDN3A→CB1791` and `s-CPDN3D→CB3612` — both `1-to-N` |

The two rival disclosure rows (each claiming 0 neurons, each carrying the other cluster in its pool)
are **no longer emitted**. Counting neurons mentioned by more than one FAFB clock type's pool, exactly
as `16` does: **23 → 0**. So on the current head BANC has no mapper ambiguity left, and it resolved
the way `16`'s cluster-split test predicted when it reported *0 of 42 BANC names split across two FAFB
types* — each cluster adopted once, rival pools not rival answers.

**No published number moved.** `15` and `16` were re-run after these edits and are **byte-identical**
to their committed outputs (`cmp` on `fafb_clock_to_banc_v888.csv`, `fafb_clock_to_mcns_v1_0.csv`,
`BANC_native_and_mapper.csv`), because `15` pins the 09-28 file by name. Their verification re-runs
landed on yet another head — DROCAT moved from `8dcba41` to `0e2257b` (clean) *between* my runs, the
§8 sequence-of-trees again — and reproduced the same bytes on it, which is a stronger statement than
the single-head version. Their `run_manifest.json`/`provenance.json` were restored to the committed
generation so each record's stamp stays self-consistent; only this paragraph records the re-run.
Re-baselining is therefore a deliberate decision, not a consequence — and if taken, §2.8's "23 BANC
ambiguous neurons, none of them annotated" becomes history.

## Two generations side by side, on purpose

`AGENTS.md` §3 keeps the newest only, but here the older curated BANC export is the **cited basis** of
`15`/`16` and the deck, while the newer one is today's measurement. Archiving the 09-28 file would
break a named pin, so both stay, and the mode label plus `15`'s pin make which-is-which unambiguous.
This is recorded as the exception it is, not as a tidy tree.

## Next

`_plan/plan-tmvev-family-curated-banc-full-mcns.md` — TM VEV `family` on exactly these two results,
one cell per scope. It carries a prerequisite (`06` cannot dock two same-mode cells, so its cell key
must gain `route_scope`), a cost model from the measured 09-28/09-29 ladders (**≈ 2 h 07 m** BANC
curated, **≈ 50–64 m** male-CNS full, plus a recommended **≈ 49 m** curated control on the same head),
and the gates each cell must pass before anything is quotable.
