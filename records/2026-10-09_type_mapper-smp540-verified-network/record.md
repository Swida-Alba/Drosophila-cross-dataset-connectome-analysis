# 2026-10-09 — `51`: BANC's one verified addition (`SMP540` → `DN1pD`) as an edge list and a network

> **Superseded as a description on 2026-10-10.** The script, the edge list and the view were
> renamed to `51_smp540_smp217_verified_network.py`, `SMP540_SMP217_validated_edgelist.csv` and
> `BANC_validated_SMP540_SMP217_network-<stamp>.html`; the generation named here retired to
> `archive/2026-10-10_superseded/132457/`; the list gained BANC's `SMP217 → s-CPDN3A` as a
> second route; and the weights became neuron counts whose ink is authored from them. Read
> `records/2026-10-10_type_mapper-smp540-smp217-verified-network/` for the live figure, and this
> file for what was measured on 2026-10-09 — which stands as history, and as the source of the
> `record_discrepancies` the new pass carries forward.

**Script:** `analysis/51_smp540_verified_network.py` (`python analysis/51_smp540_verified_network.py`).
**Datasets:** `banc_v888` (the row, the index), `flywire_FAFB_v783` (§0's letter check),
`male-cns:v1.0` untouched. **DROCAT:** `2fa5f7d`, **`drocat_dirty: true`** — see Grade below.
**Nothing was rendered through DROCAT's profile pipeline**; the only toolkit call is
`visualize_network()`, which draws a graph from the list this script derives.

## Question

`data/clock_validated_expanded/BANC_validated_198.csv` carries exactly one row the mapping never
reached — `720575941461367507`, BANC's own `SMP540`, `mapper_status = verified_added`,
`fafb_mapped_type` empty, `settled_type = DN1pD`. The user asked for it as an edge list "like the MCNS
version" (`42`'s `CB4091_SMP217_validated_edgelist.csv`) and visualized. `46` draws the 22 neurons the
curator **rejected**; this draws the one the curator **accepted past the mapper**, which is the other
half of the same curation and had no figure.

## The figure's shape, and the node it deliberately lacks

Two edges, three nodes, `42`'s eight columns:

```
SMP540 → 720575941461367507 → DN1pD          weights 1, 1
BANC   → BANC                 → FAFB
```

**There is no `mapped FAFB type` node.** `32` measured all 42 FAFB→BANC clock pairs and all 77 curated
dispositions and found this neuron in none of them; the witness cell saw it with an EMPTY
`pool_category` (§9's near-miss class). A left-hand hop would therefore name ink the figure does not
draw — the exact defect `46`'s gate 12 refuses — so the absence is stated in the hover in words
(`NOT a claim: fafb_mapped_type empty and BANC claims stay 182`) rather than papered over with a role
node. It is the mirror of `42`, which draws the male-CNS neurons no flow reaches either.

## What the hover carries, and where each number was read

| claim in the list | read from | value |
| --- | --- | --- |
| grade | `33`'s `evidence_manifest.json` → `summary.adopt` (key path, never prose) | `ready` |
| why that grade | `summary.adopt_reason` | backward top-1 unanimous AND every window call AND connectivity rank-1 all equal the claimed type |
| backward top-1 | `tmvev_cells.csv`, re-counted | `DN1pD` in **6/6** cells |
| evidence strength | same | high **4/6**, medium **2/6** (`restrictive_20260928_044254` and `pooling_20260928_100810`) |
| morphology | same | `native` **4/6**, blank in the same two cells |
| gap fill | same | `fill_level high` 6/6, `dedup_category` `candidates` 6/6 |
| window | `summary.instruments.tmvev_window` | best rank_union **−0.3393**, `strong` = no in all 6 — the window is never strong |
| connectivity | `summary.instruments.connectivity` | rank 1, cosine 0.9996, LOO mean own-rank 1.6 (n=5, the only calibration possible at n=1) |
| identity | BANC's own index | `type`/`instance` `SMP540`; `Class`/`Sub Class` **empty in the index too**, so `35`'s empty cells are the volume's state, not a dropped value; `Soma side` `right` |
| the homonym | index `fafb_nblast_match` | `720575940616330011`, a FAFB neuron typed `SMP540` (non-clock) |

The letter is gated **five ways**: `35`'s `settled_type`, `35`'s `custom_annotation`, the curation
file's `claimed_fafb_type`, `34`'s pack `claimed_fafb_type`, and the figure's own `DN1pD` — plus
`DN1pD` re-derived from §0's index. `35`'s claim count is re-measured at **182** after the derivation,
so a figure about an addition cannot silently move a claim.

## Three contradictions in the chain's own prose, recorded rather than repeated

The manifest publishes `record_discrepancies` with both readings, and the figure quotes the measured
one:

1. `user_data/banc_verified_additions.csv`'s note (TRACKED, the curator's own words) and `34`'s pack
   README both say `fafb_match = auto:SMP537`. The index says `fafb_match` =
   `720575940616330011` — the same id as `fafb_nblast_match` — and `auto:SMP537` is the value of a
   different column, `hemibrain_cell_type`.
2. "morph … in every cell": morph is `native` in 4 of 6 cells and blank in two.
3. "evidence high": high in 4 of 6, medium in the same two. **"Unanimous top-1" survives** (the LETTER
   is `DN1pD` in all six); "every cell high" does not.

Fixing the prose is a separate act (the user's decision of 2026-10-09: the figure reads bytes). The
curation file is tracked, so its note is a real citation target for the fix.

## Layout, gates, and what the browser measured

Three nodes on one row, the 18-digit id in the middle. The pitch is **measured, not copied**:
`measure_label_px` returns `SMP540` 30.7 px, the bodyId **80.1 px**, `DN1pD` 26.2 px at the style
file's own `fontSize` 8, so the node pitch is the widest adjacent pair plus 22 px of air = **102 px**.
Authored zoom 1.0; the viewer's own Fit re-solves it to **4.78** for a 249 px box, and both numbers are
published (authored in `authored_layout`, measured in `browser_gate`) rather than one silently
standing for the other.

Gates that ran: the one-`verified_added`-row census; set-equality with the curation and `32`'s
population; the index row unique and its `Class`/`Sub Class` empty as published; the five-way letter
agreement; `fafb_mapped_type`/`match_annotation` empty and claims re-measured at 182; the per-cell
census 6/4/4/6 of 6; weights all 1; `41`'s payload gate (3 nodes, colours, shape, 0 external refs);
`41`'s browser gate (positions ≤0.5 px, nothing hidden, the rendered box inside the canvas, fills
`rgb(44,160,44)`@0.6 ×2 and `rgb(255,127,14)`@0.6 ×1); and the endpoint-for-endpoint arrow comparison
against the filed list — the check `46` grew because every other gate in this family is
direction-blind. `44` then exported the layout backup and its restore gate put all 3 nodes back from
the exported state alone.

Looked at the output: the filed view screenshotted through headless Chrome reads
`SMP540 → 720575941461367507 → DN1pD` with the legend `BANC (2) FAFB (1) · 3 nodes, 2 connections`,
and the middle label overhangs its own box by ~8 px each side at the fit zoom — the known property of
this renderer (a node's id IS its label), which is why direction is proven in the payload, not by eye.

## Deliverables

| file | bytes | sha256 | tracked? |
| --- | --- | --- | --- |
| `data/clock_validated_expanded/SMP540_validated_edgelist.csv` | 1,037 | `6e9b091932aa` | yes (force-added folder) |
| `data/clock_validated_expanded/BANC_validated_SMP540_network-20261009_203313.html` | 1,975,977 | `b4d40f872826` | yes |
| `…-20261009_203313-layout-bak.json` | 4,505 | — | yes |
| `data/raw/network_scenes/plot-network_smp540-verified_20261009_203313/` | — | — | no (§3) |

No prior generation of this family existed, so nothing retired; `44`'s family table gained the entry
and the manifest `44`'s single-view run replaced is preserved there as
`backup_manifest-20261009_111337-seven-views.json`, re-hashed byte-identical to
`git show HEAD:` — the date-keyed rule, applied the sixth time in one day.

## Grade

`drocat_dirty: true` — a sibling session has `src/coana.py`, `ui/config.py` and three `ui/tabs/`
files modified plus untracked `src/route_plan.py` work, at `2fa5f7d`. None of it is on this path
(`41.render_network` imports `vispath_pkg`, and the gates read filed bytes), but §5 grades the tree
rather than the file list, so **these are a working figure, not a quotable one**, until DROCAT commits
and `51` is re-run — which costs one command and changes no claim.

## Next

The prose fix in `user_data/banc_verified_additions.csv`'s note and `34`'s pack README (three
readings above), as its own act. And if the user wants SMP540's crop reviewed alongside the other
52 neurons, that is `52`'s gallery, which draws it under `block-dorsal` as the settled `DN1pD` letter
requires.
