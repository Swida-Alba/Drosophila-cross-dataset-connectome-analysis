# 2026-09-30 — male-CNS native clock set (stamp mcns1), new deck page 4

**Question.** male-CNS carries **no clock annotation at all**, so this volume's clock population has
no `Class`-style column to compare the mapping against — the counterpart of page 3's A vs B. What
does the *conventional* clock population of male-CNS (set **M**) look like against the 204 male-CNS
bodyIds FAFB's `circadian_clock` claims?

**Script / command.** `python analysis/13_mcns_native_clock_sets.py --stamp mcns1` (new script;
it imports `08`'s `curated_ids`, `claim_map`, `gate_panels`, `render_panel`, `place`, `draw_preview`
the way `08` imports `04` and `05` — one render path, not a fork).
**Datasets.** `neuron_indexes/male-cns_v1_0/neuron_index.parquet` (176,422 × 53) for M's name
resolution; claim set B from 03's groups key `FAFB-to-MCNS`; flows from
`mapping_flywire_FAFB_v783_male-cns_v1.0_20260928_005147.csv`.
**Definition.** `user_data/mcns_native_clock_types.csv` — 10 `type` names, exact `==`.
**Parameters.** `male-cns:v1.0`, tube, `brain_mesh='native'`, outline `rgba(31,119,180,0.02)`
(#1F77B4, male-CNS's own hue from `04.BRAIN_MESH_HEX`), 1600×900 at scale 2, `neuron_alpha=0.2`.

## The sets

| Panel | n | definition kind |
| --- | --- | --- |
| **M** — 10 conventional clock type names | **52** | **curation** (male-CNS offers no annotation to read) |
| B — mapped from FAFB `circadian_clock` | 204 | mapper claim set |
| **B − M** — mapped beyond the conventional nuclei | **152** | the difference of the two |

`M_native`: 52 unique bodyIds from 52 rows — no neuron carries two of the ten names, so the set is
**closed**: the ten types' full male-CNS membership *is* the set. `status == 'Traced'` for all 52.

## The result: the inclusion runs the other way from BANC

**M ⊆ B, measured exactly**: M ∩ B = 52, M ∪ B = 204, **M − B = 0**, B − M = 152.

On BANC the mapping reaches *past* the volume's own annotation (45 neurons, and page 3 shows BANC's
`Sub Class` agreeing with it). On male-CNS the conventional clock population sits **entirely inside**
the mapping's claims, with 152 further neurons claimed beyond it. So the same query in the two
volumes gives opposite-looking evidence that points the same way: the mapping is not inventing clock
neurons in either — where the volume has a name for a cell, the mapping claims it; where the volume
has no name, the mapping's claims are still anatomically grounded (page 3's DN3 result).

M's ten names resolve one-for-one onto ten FAFB clock types, and the counts match:

| male-CNS type | n | claimed by FAFB clock type |
| --- | --- | --- |
| `l-LNv` | 8 | `l-LNv` 8 |
| `s-LNv` | 8 | `s-LNv` 8 |
| `DN1pA` | 8 | `DN1pA` 8 |
| `LNd_c` | 6 | `LNd_CRY-` 6 |
| `LNd_b` | 4 | `LNd_CRY+` 4 |
| `5thsLNv_LNd6` | 4 | `5th-LNv` 2, `LNd_CRY+_ITP+` 2 |
| `LPN_a` | 4 | `LPN` 4 |
| `DN1pB` | 4 | `DN1pB` 4 |
| `DN1a` | 4 | `DN1a` 4 |
| `LPN_b` | 2 | `LPN` 2 |

`5thsLNv_LNd6` is **one male-CNS label naming two conventional groups** (5th s-LNv and LNd6); this
volume has no separate `5th-LNv` and no `LNd6` type (both 0 rows), so the conflation cannot be
resolved here — and FAFB splits it exactly the way the label does not: `5th-LNv` claims 2 of the 4,
`LNd_CRY+_ITP+` the other 2.

## Why the page has three panels and a text block

The run proves, rather than asserts, that no fourth panel exists: `M ∩ B ≡ M`, `M ∪ B ≡ B`, and
`M − B = ∅`, all recorded in `run_manifest.json → relations_not_plated`. `08.gate_panels` would
refuse to draw any of them anyway (duplicate or empty membership). The grid's reserved fourth cell
therefore carries the name-by-name table above, drawn as a text block in both the deck and the
preview.

**Layout.** `place(3, 1.7162, reserve=1)` → 2 rows × 2 columns, panels **58.35 × 34.0 mm** (height
capped at the plate's 34 mm, since male-CNS's envelope aspect is 1.716 against BANC's 3.126),
bottom 111.0 mm of 287. Shared crop `[954, 510, 2248, 1264]` → 1294 × 754 px per panel; clip gate
clean on all three; `check_geometry` returns no overflowing shapes. The lower half of the page is
empty by construction — three panels is what the set algebra allows.

**A column that does not exist is not a measurement.** male-CNS has no `proofread` and no `region`
column, so this manifest records `status_share` (`Traced` 1.0 on all three panels) where `08`'s
records `proofread_share`. Emitting a null or a 0.0 there would read as a finding.

**Exact matching again.** A `contains` match on the clock names would have pulled in `LN-DN1` (2) and
`LN-DN2` (4) — LN-D group names, not clock DN1/DN2 — and this volume has no `DN2` or `DN3` type at
all (0 and 0), which is why M stops at DN1p. The run prints what `contains` would have added.

## Cost

27.8 s + 43.5 s + 30.2 s = **101.5 s for three panels** — male-CNS renders ~4× faster than BANC per
neuron (0.21 s/neuron vs 0.99), because the skeletons are local rather than fetched from the public
bucket.

## Provenance

`provenance.json`: **DROCAT `df2e14e0` on `v4.5.0`, `drocat_dirty: false`**, and this page rendered
*and* composed under that same head — unlike page 3, whose pixels came from the immediately preceding
clean head `e5a3856`. So page 4 is quotable on its own terms; the deck still is not, because pages
1–2 rest on the `full4`/`pop1` dirty renders (AGENTS.md §8: grade the renders, not the compose).

## Deck read-back and relations

Deck now **4 pages**: page 4 holds 3 pictures (all SHA-1-matching their panel PNGs) + 5 text shapes
(header, 3 captions, the 12-line name table). Pages 1–3 unchanged by this run — verified after the
save: page 1's 63 pictures and page 2's 3 are byte-identical to HEAD, and page 3's 14 still match
their `sets3` panel files. Order is `05 → 07 → 08 → 13`; `13` replaces only its own page and refuses
unless that page is last.

## Also corrected in this pass

`records/2026-09-29_type_mapper-mcns-native-clock-scene/record.md` claimed "no clock value in any of
the **57** index columns". Measured today: **53** columns in the index, 51 in
`datasets/male-cns_v1_0/male-cns_v1_0_allneurons_neuron_df.csv` — neither is 57. The finding stands
(re-scanned cell by cell); a dated correction line was appended to that record rather than rewriting
it. That record's scene (10 layers / 52 neurons) is **the same population as M** — what is new is a
written definition (`user_data/mcns_native_clock_types.csv`) and a comparison page, so the 52 no
longer have to be cited by folder name.

## Server re-verification, later the same day — the caveat is closed

The section above relied on a column-count and a 7-column text scan of the **local** index. That was
widened to a per-bodyId, per-column diff against the live NeuPrint server, reading only: nothing in
`datasets/` or `neuron_indexes/` was overwritten, because a refresh would move the ground under
`06`'s ingested runs' `input_fingerprint` for no annotation gain.

Route note: the REST paths `https://neuprint.janelia.org/api/datasets` and
`/api/dataset/<ds>/cypher` both answer `404 {"message":"Not Found"}` — **for every dataset, including
`hemibrain:v1.2.1`** — so a 404 there says the route is wrong, not that the dataset is gone. What
works is the installed `neuprint` client: `Client('neuprint.janelia.org', dataset='male-cns:v1.0',
token=…)` then `c.fetch_custom(cypher)` (its `format='raw'` raises `AssertionError`; the default
pandas frame is the working form). Token from `config_local.json → tokens.neuprint`.

```python
COLS = [the 50 keys the server reports for this dataset]        # c.fetch_neuron_keys()
for skip in range(0, 176422, 5000):
    c.fetch_custom(f"MATCH (n:Neuron) RETURN {sel} ORDER BY n.bodyId SKIP {skip} LIMIT 5000")
# 36 pages, 59 s total, 176,422 × 49
```

| check | result |
| --- | --- |
| bodyId sets | server 176,422 = local 176,422, **identical**, 0 either way |
| columns with 0 differing cells | 46 of 49 raw |
| `somaLocation` (141,781 raw diffs) | server returns a GeoJSON Point `{'coordinates': array([…]), 'crs': …}`, the local index stores the bare `[x,y,z]` → **0 differing cells** after numeric extraction |
| `tosomaLocation` (995 raw diffs) | same serialization gap → **0 differing cells** |
| `supertype` (34,096 raw diffs) | server `28708` vs local `28708.0` (a float dtype in the local parquet) → **0 differing cells** numerically, and the blank patterns agree exactly |
| clock / circadian / PDF text, **all 50 columns, every cell** | **0 hits** (`clock`, `circadian`, `pdf-`, `pigment dispersing`) |
| the ten M types | counts identical (8/8/4/4/6/4/2/4/8/4) and **M as a bodyId set is identical**, 52 = 52 |

So the statement in this record is now server-backed rather than local-only: **male-cns:v1.0 carries
no clock annotation, and nothing in it has moved since the 2026-08-16 fetch.** Set M stays a
curation, and `user_data/mcns_native_clock_types.csv` stays its only definition.

**The trap this closed on**, worth carrying: a naive string diff of `neuron_index.parquet` against
its NeuPrint source reports **176,872 false differences** out of 8.6 M cells — 142k of them from one
column's GeoJSON-vs-list serialization and 34k from a float dtype. Anyone re-verifying dataset
currency must normalize those two things or they will "find" a mass of changes that does not exist.
The `supertype` float is the AGENTS.md §9 id-widening family in a harmless column — it is not an id
here, so nothing downstream is affected.

BANC needed no such work: its annotation source is one object, and
`datasets/banc_v888/downloads/banc_888_meta.feather` (57,503,026 B, md5 `8c2b93a6…756ff4`) is
**byte-identical** to the bucket copy, whose `last-modified` is 2026-08-21 — two weeks before our
fetch. `compiled_data/` publishes no newer BANC release. So A = 162, C = 133, APDN3 = 12, LPN = 7
stand without re-measurement.

## Next

- If the article cites M, cite it as a curation of the ten named types, never as male-CNS's own clock
  class (§0), and quote M ⊆ B with the 52 ids from `mcns_clock_set_membership.csv`
  (`in_M_native_clock_types == True`).
- The 152 `B − M` neurons are the male-CNS analogue of BANC's 45: worth asking whether this volume's
  own lineage columns (`subclass`, `class`, `group`, `trumanHl`) ground them the way `Sub Class`
  grounds BANC's DN3 set. Not measured here.
