# 2026-09-28 — the nine BANC-only clock neurons, named and mapped both ways

**Asked for:** inspect the 9 neurons of A−B (BANC's own `circadian_neuron` = 162, minus the
198 FAFB's `circadian_clock` maps onto it): their BANC identities, and their identities
mapped back to FAFB with the type mapper. Output as CSV.

**Command:** `python analysis/10_banc_only_clock_neurons.py` (3.0 s; both mapper calls in
mode `exact` per §0). Deliverables: **`data/raw/type_mapping/banc_only_clock_neurons.csv`**
(9 rows × 24 columns — force-added per §3 because a published claim rests on it, and the
script writes it there directly, so the table regenerates in its published home), and
`per_type_reverse.csv` (5 rows) in this folder.

## The nine, grouped by *why* they are not in the 198 — three causes, not one

| Group | Neurons | BANC type (population, in-198) | Forward flow (FAFB → BANC) | Reverse (BANC → FAFB) | Why A−B |
| --- | --- | --- | --- | --- | --- |
| **Disclosed, never adopted** | 4 | `LMTe01` (4, **0**) | `APDN3→LMTe01` `mapped`, **disclosure** — pool n=4, all four in it | `LMTe01→APDN3` `mapped` | the *whole type* is excluded because the flow is not adopted |
| | 1 | `LTe71` (1, **0**) | `APDN3→LTe71` `mapped`, **disclosure** — pool n=1, it is in it | `LTe71→APDN3` `mapped` | same |
| | 2 | `CB3767` (2, **0**) | `s-CPDN3C→CB3767` `valid_split_evidence`, **disclosure** — pool n=2, both in it | **no flow** | same; and BANC's entire `CB3767` population is 2 |
| **Adopted flow, this bodyId absent** | 1 | `l-LNv` (6, **5**) | `l-LNv→l-LNv` `mapped`, **adopted** — pool n=5, this id **not** in it | **no flow** | its `fafb_cell_type` is **empty** while all five siblings carry `l-LNv`; only `fafb_alignment_cell_type` holds it |
| | 1 | `CB3508` (16, **15**) | `s-CPDN3D→CB3508` `valid_split_evidence`, **adopted** — pool n=15, this id **not** in it | `CB3508→s-CPDN3D` `mapped` | excluded at pool level, not by annotation (its `fafb_cell_type` = `auto:CB2568`) |

**Read this as:** six of the nine are a *type-level* consequence of `flow_is_claimed` —
their flows exist and are even `mapped`, but unadopted, so none of their neurons can enter
the claim set (§9's one-claim-set rule). Only two are genuine per-neuron exclusions, and
only the `l-LNv` one has an identified cause in the data itself: an empty
`fafb_cell_type`. That is the neuron to check against the BANC annotation source before any
caption calls the A−B set "clock neurons the mapper missed".

BANC's own curation agrees with the reverse mapper where the mapper speaks: `Sub Class` reads
`APDN3` for all five optic-lobe APDN3-adjacent neurons and `DN3` for `CB3767`/`CB3508`, and
the reverse flows propose `APDN3`/`APDN3`/`s-CPDN3D`. Regions: 6 `optic_lobe` (five rooted `ITO_midbrain_LH_L/R`, one `ITO_optic_ME_L`) and 3
`central_brain` (two `ITO_midbrain_LH_R`, one `ITO_optic_AME_R`); 8 of 9 `proofread=True` (the
unproofread one is `CB3767` `…487532610`, which also carries no `nt_type`); transmitters
glutamate ×8, blank ×1.

## Why the reverse direction is silent for `CB3767` and `l-LNv` — measured, not assumed

*   `CB3767` has **nothing in FAFB to land on**: FAFB's index holds 0 rows named `CB3767` in
    `type`, `cell_type`, `nt_type` or `super_class`, and 2 only in `additional_type(s)`. So no
    reverse flow is the correct answer, not a lookup failure. (Forward, the pair is reached
    "annotation bridge via CB3767" — a BANC-side annotation route, which does not survive
    reversal.)
*   `l-LNv` is the opposite case: FAFB holds 8 `type == l-LNv` rows (but 0 as `cell_type`),
    the **forward** direction has an adopted same-name pair `l-LNv→l-LNv` (`same name+evidence`,
    pool 5), yet the reverse query returns **0 flows even when `l-LNv` is the only type asked**,
    and `contains` mode does not change that. So the same-name route resolves in one direction
    and not the other. That is a mapper asymmetry worth a DROCAT-side look — §1 says it gets
    its own commit there, so it is recorded here, not patched here.

## Connected to this week's other findings

The `CB3767` forward flow hangs off source type `s-CPDN3C` — the same source neuron
(`…010300`) whose perfect-tie window cut is the single surviving auditor FAIL in
`records/2026-09-28_tmvev-ingest-tmvev-clock-matrix-20260928/record.md`.

## Caveats

`provenance.json` reads `drocat_dirty: true` (§5 → working result, not quotable). Counts are
claim-set counts, not pool counts: `type_in_198` uses the `08` membership export, and the
forward pool sizes here are per-flow pools, which may overlap. `why_not_in_198` is computed
from the measured cells in this script, never typed.
