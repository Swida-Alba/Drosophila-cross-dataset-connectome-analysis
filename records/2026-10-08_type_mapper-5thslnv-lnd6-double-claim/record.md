# 2026-10-08 — `47`: the `5thsLNv_LNd6` double claim as an edge list and one network

**Question.** `41` drew the clean case — `SMP227`'s six neurons, each settled to one of two FAFB
letters. `5thsLNv_LNd6` is the case AGENTS §9 exists for: the mapper validly names **both**
`5th-LNv` and `LNd_CRY+_ITP+` for **all four** of its neurons, so the all-valid union says two
types per neuron and only the curation decides which one claims it. A graph drawn from
`settled_type` alone (right for `42`) would state that the mapper named one type per neuron here.
So the figure has to carry both facts at once, and it does: `type → neuron` once, and
`neuron → letter` **twice**, the claimed edge at the style file's own edge opacity and the
valid-but-not-claimed edge at 0.22 of the same base colour.

**Script.** `python analysis/47_5thslnv_lnd6_double_claim_network.py --stamp 20261008_205900` —
one render through `41`'s imported path, one headless-Chrome gate.
`python analysis/44_export_network_backups.py --view 5thsLNv` then backed it up (and the family
table now carries six views, so the whole set was re-exported: see
`records/2026-10-08_type_mapper-network-view-backups/`).

**Versions.** `flywire_FAFB_v783` (§0 re-derived) and `male-cns:v1.0`; DROCAT `5711d0d`,
**`drocat_dirty: true`** → a working figure, not a quotable one (§5).

## The four neurons and what each file says about them

| neuron | instance / side | named by (`15` union, `16`, `26`) | claimed by | the faint edge goes to |
| --- | --- | --- | --- | --- |
| `12254` | `5thsLNv_LNd6_R` | both letters | `5th-LNv` | `LNd_CRY+_ITP+` |
| `13531` | `5thsLNv_LNd6_L` | both letters | `5th-LNv` | `LNd_CRY+_ITP+` |
| `11901` | `5thsLNv_LNd6_R` | both letters | `LNd_CRY+_ITP+` | `5th-LNv` |
| `14633` | `5thsLNv_LNd6_L` | both letters | `LNd_CRY+_ITP+` | `5th-LNv` |

7 nodes / 12 edges (4 type edges + 4 claimed + 4 valid-only), every weight 1.

## Gates

1. **The four ids are the same four in four places** — `26`'s rows for the type, both pairs'
   `valid_target_body_ids` in `15`, `16`'s roster rows whose `fafb_mapped_type` names both, and
   `user_data/mcns_double_claimed_assignments.csv`.
2. **Each is double-named**: the cell is exactly the two letters, in `15`'s union and in
   `16`'s/`26`'s column. A row naming one letter is not this case and the run stops.
3. **The claims partition 2 + 2**: each pair's `claimed_body_ids` equals the ids `26` settles on
   that letter, and the two claimed sets are disjoint and cover all four.
4. **The settlement agrees four ways**: `26.settled_type` == `16.custom_annotation` == the
   curation's `assigned_fafb_type` == membership in that pair's `claimed_body_ids`; and the OTHER
   letter is in its pair's valid union but NOT in its claimed set — that is precisely the edge
   drawn faint.
5. Both letters are §0 types, re-derived from the index.
6. **It is still four claims, not eight**: `26`'s claim count re-measured at 204 after the
   derivation, and no row of this type carries a `match_annotation` token.
7. Every weight is 1 → width is schematic.
8. **The two edge classes survive into what the viewer paints**: measured exactly two painted line
   styles in a 4 faint / 8 solid split, both in the style file's own base colour, and the rendered
   edges classify as 4 `type` + 4 `claimed` + 4 `valid only`.
9. `41`'s payload and browser gates: 7 nodes at the authored positions ≤0.5 px, the two imported
   hues, 45×20 round-squares, 0 external references.

## The bug the endpoint keying caught

`41`'s bake writes the state's `edgeStyles` as `edge_0 … edge_N`. Authoring a per-edge style by
**edge-list row order** would have been wrong, and the first version of this script found that out
by refusing: the rendered payload is not in the list's order. Measured on `42`'s filed view —
`edge_0` is `103556 → s-CPDN3A` while CSV row 0 is `CB4091 → 18681`. `41`/`42` never noticed
because their styles are uniform, so a mismatched index is invisible. `47` therefore reads the
payload back, keys each edge by its endpoints, and refuses any rendered edge it cannot classify;
`41.build_state` gained an `edge_styles` parameter for exactly that, and the reason is now written
into its comment rather than left to be rediscovered.

The same gate fired twice more on its own assumptions: the `type → neuron` edges are a third class
(`edge_8` is `5thsLNv_LNd6 → 11901`, which the first version matched against no neuron and
correctly refused rather than painting), and the manifest's painted-style map is keyed by a
`(colour, opacity)` tuple, which `json.dumps` refuses — measured, not predicted.

## Reading rules

* The faint crossing edges are the mapper's **all-valid union**, not claims. Say "the mapping
  claims 2 of the 4 for each letter" and "named both for all 4" — never one number for both (§9).
* The settlement is `03`'s curation from the cited profiling run
  (`profiling_MCNS_5thsLNv_LNd6_20260924_170711`), not a mapper verdict; the run name is in the
  manifest per neuron.
* Colour is dataset side (MCNS blue / FAFB orange) as in `41`/`42`; the two edge classes share the
  style file's single base colour and differ only in opacity, because no file gives a third edge a
  claim to stand on.
* The deck pages for this population are `figures/type_mapper-validation-expansion.pptx` pages 7-8
  (see `records/2026-10-08_type_mapper-validation-expansion-pages-20261008_210400/`), which draw
  the CLAIM only — the two-way union is this figure's job, and each caption there names the other
  valid letter so the two deliverables cannot be read as disagreeing.

## Files

* `data/clock_validated_expanded/5thsLNv_LNd6_double_claim_edgelist.csv` — 12 edges / 7 nodes,
  `sha256 8a45b79877f3…`, deterministic (a second run reports `unchanged`).
* `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_network-20261008_205900.html` —
  1.98 MB, `sha256 25c7ee6c91f7…`, offline, versioned by `41.versioned_name`.
* `…-layout-bak.json` — 8,337 B, `sha256 5faf73617d79…`, restore-gated by `44`.
* working render `data/raw/network_scenes/plot-network_5thslnv-lnd6-double-claim_20261008_205900/`.
