# 2026-10-04 — Tier-ladder flowcharts (BANC 213 / male-CNS 219)

**Date:** 2026-10-04
**Question:** The user hand-drew the two rosters' tier ladders as flows
(`~/Downloads/BANC_213_tiers_edgelist.csv`, `~/Downloads/MCNS_219_tiers_edgelist.csv`) and asked
to (1) move them into `data/clock_native_and_mapper/` and (2) visualize them through the vispath
network — the same renderer the TM VEV pipeline viz series uses (`ARTIFACT_INDEX.md` §2.18).

**Scripts:** `data/clock_native_and_mapper/tier_ladders_render.py` (one script, both
per-volume figures; owns the shared fit-on-load injection) and
`data/clock_native_and_mapper/tier_ladders_merged_render.py` (the merged figure).
**Datasets:** none queried — the figures visualize the *published* tables
`{BANC,MCNS}_annotation_tiers.csv` (31) and `{BANC,MCNS}_native_and_mapper.csv` (16), both
committed; DROCAT `b66e929`, clean tree, only `comparison.mapping_visualization._vispath_html`
touched. **Not a DROCAT run and not a data product** (same grade as the viz series: hand-made
node/edge tables, working figures by construction).

## What was done

1. **Moved** both edgelists from `~/Downloads/` into `data/clock_native_and_mapper/` (the
   user's instruction; the folder is tracked, so they are committable).
2. **Normalized two defects in the BANC sketch** (weights and row order untouched):
   `circaidian` → `circadian` (rows 2/6), and one unbalanced quote
   (`'DN3' 'circadian_neuron` → `'DN3' 'circadian_neuron'`, rows 4/8) that would otherwise
   split the overlap cell in two. MCNS moved byte-for-byte.
3. **Rendered** both through `_vispath_html` (dagre LR, round-square nodes, edge width =
   neuron count) into `BANC_213_tiers.html` (12 nodes / 14 edges) and `MCNS_219_tiers.html`
   (4 nodes / 3 edges). Node labels carry `name · count`; every node and edge hover states the
   rule and the count's basis (31's tier+label, 16's mapper_status).
4. **Gated every count at render time** (the script refuses to draw otherwise):
   - every edge endpoint must be a node the table defines (catches the unbalanced-quote
     relapse);
   - flow conservation on partition nodes (in == out); the one Venn cell
     (`'DN3' 'circadian_neuron'`, mode `overlap`) instead requires **every in-edge equal its
     out-flow** — both admission columns send the SAME 82 in, and summing them would
     double-count the cell;
   - each node's total must equal the published row it cites: 31's rows by exact
     `(tier, label)`, 16's `mapper_status` for the reach split, and the derived `mapped` hub
     both as population − `not_mapped` and as its in-flow sum.
5. **Verified in a real browser** (served over `http://127.0.0.1`; `file://` is not navigable
   from the automation browser — the HTMLs are self-contained, so a Finder double-click works
   too) and passed a visual acceptance round on the screenshots
   (`verify_BANC_213_tiers.png`, `verify_MCNS_219_tiers.png`).

## Key results (all re-measured, none typed)

- **BANC 213:** `'circadian_neuron'` 162 and `'DN3'` 133 overlap on 82 → cells 80 / 82 / 51
  (the 0 "neither" is implicit in the closure 80+82+51+0 = 213) → granularity 66 annotated /
  14 coarse DN1p / 127 coarse DN3 / 6 unmapped → `mapped` 207 (= 213 − 6 `not_mapped` =
  66+14+127) → bodyId-level claimed **205** (16's claimed 198 + evidence_reached 7; NOT the
  claim set alone) + type-level pooled **2**.
- **male-CNS 219:** 52 typed ⊂ 204 claims → 152 map-claimed (= 204 − 52) and 15 map-reached →
  `mapped` 219. The three tiers partition the roster exactly; no residue.
- The edgelist CSV is the **structure authority**; the script's basis table must match it
  row-for-row (same pairs, same weights) or the render refuses.

## Decisions

- **Same-node-name caveat documented in the hovers:** `bodyId-level claimed` means claimed +
  evidence_reached (205) on BANC but claims-minus-typed (152) on male-CNS — different bases
  under one name, each hover says which.
- **Fit-on-load injection.** First open of both figures drew the graph zoomed in with the
  bottom tier below the fold — measured: the vendored renderer's initial `cy.fit` runs before
  the async dagre layout places nodes, and the cytoscape canvas can measure larger than its
  container during the load animation (1753×1089 inside a 1402×902 box), so narrow graphs fit
  to an oversized canvas whose bottom sits under the control ribbon; the viewer's own Fit
  button then cannot pull it back because the canvas itself is mis-measured. The render
  injects a load handler into **its own artifact** (`cy.resize()` + `fitGraph()` + a zoom cap
  to the *visible* canvas with pan, at 800 ms and 1800 ms) — no DROCAT/vispath code edited.
  After the repair both figures open fully visible and the visual judge passed them.
- **Weights, unlike the viz series, are real quantities** (neuron counts driving edge width),
  not the uniform weight=1 the 09-28 flow-network precedent used — here every edge IS a count.

## Second deliverable, same day: the merged `MCNS<-FAFB->BANC` figure

The user supplied `data/clock_native_and_mapper/MCNS<-FAFB->BANC_map_tiers.csv` — both rosters'
tier ladders drawn BOTTOM-UP from the shared FAFB source population (242) through each mapper's
reach and `16` status split, down to the annotation tiers; BANC's chain lands on its own
admission columns, and the node names embed their counts (`name: N`). Asked to review, record +
index, and visualize similarly.

**Review (every name-count and weight measured, none trusted):** re-measured `16`'s two tables
plus the curated-name cross-tab and the §0 parquet. The MCNS chain closed exactly as drawn
(242 → 219 = 204 + 15 → 52 + 167, with 167 = 152 map-claimed + 15 map-reached). The BANC chain
had exactly one wrong weight: `bodyId-level claimed: 205 → finely annotated: 66` at 66 breaks
both ends (claimed's out-sum 66+14+126 = 206 ≠ 205; annotated's in-sum 67 ≠ out 66). The
measured cross-tab: `annotated` 66 = **65 claimed + 1 pooled** — the pooled one is the `l-LNv`
row (it carries a curated name), `CB3508` is the pooled row in the DN3 column, and the 2
DN2-typed `SLP463` rows are CLAIMED — so the sketch's pooled edges (1 → annotated, 1 → DN3)
were exactly right and only this weight moved, 66 → 65, before the first render.

Two vocabulary flags surfaced by the review, carried in the hovers rather than "corrected":
`coarse DN3: 133` here is the WHOLE `Sub Class == 'DN3'` column (31's t0 row), **not** 31's t2
tier "coarse DN3 (mapped, not unmapped)" = 127 — the name collides with 31's t2 label while
carrying the t0 count (the node is 126 claimed + 1 pooled + 6 unmapped, splitting 82/51
downstream). And `bodyId-level claimed` carries a different basis per volume (BANC 205 =
claimed 198 + evidence_reached 7; MCNS 204 = the claim set itself). `unmapped: 6` is an orphan
source **by meaning** — no mapper status reaches those neurons, nothing can flow into them —
and the FAFB source is shared, so it is not flow-conserving (207 + 219 out); both are gated
per-edge instead.

**Render:** `tier_ladders_merged_render.py` → `MCNS-FAFB-BANC_map_tiers.html` (15 nodes /
19 edges, dagre LR; groups = FAFB orange + BANC_1–4 greens + MCNS_1–3 blues — the plate's own
per-dataset hues as band parents). Gates: embedded name-counts vs re-measured truth; every
weight vs its measured cross-tab; flow (pass-through in == out == count, sinks in == count,
FAFB shared, unmapped orphan); nine cross-tab identities (annotated = claimed + pooled, DN3
column = claimed + pooled + unmapped = Class-cell + non-Class-cell, Class = annotated + coarse
DN1p + the DN3 Class-cell, the MCNS partitions); the CSV stays the structure authority, matched
row-for-row by the hover-basis table. Verified in a real browser; the visual judge passed all
three figures (the two per-volume figures re-passed after their HTML changed with the
injection update below).

**Fit-on-load v3.** The merged figure exposed a second defect in the injection: the v2 zoom
cap (unconditional) ran against a not-yet-settled layout bbox on first open and shrank the
wide layout into a corner (measured: fires at 800/1800 ms; the graph settled later). v3 caps
ONLY when that shrinks an over-zoomed fit (a wide graph keeps its own fit zoom) and hooks
`cy.on('layoutstop')` plus repeated timed fires (6 × 800 ms + one at 6 s), so the last fire
lands on the settled layout — verified by a 1 s-interval zoom timeline on a fresh load
(1.643 → 0.668 by 2 s, stable). All three HTMLs re-rendered with v3; hashes in
`run_manifest.json` are the v3 builds.

## Revision, same day: the per-volume files unified with the merged reading

The user judged the merged figure "more powerful and illustrative" and asked for the
per-dataset tier files updated accordingly. Both per-volume edgelists were rewritten to their
merged-file chains **verbatim** — same node names (`name: N`), same weights (including the
corrected 65), same `source_group`/`target_group` layer columns — so all three figures now
share one vocabulary and one direction (bottom-up from the FAFB source):
`BANC_213_tiers.html` is now **10 nodes / 13 edges** (FAFB 242 → mapped 207 → claimed 205 +
pooled 2, `unmapped: 6` orphan → finely annotated 66 / coarse DN1p 14 / coarse DN3 133 →
`"circadian_neuron"` 162 + non-`"circadian_neuron"` 51) and `MCNS_219_tiers.html` is **6 nodes
/ 6 edges** (FAFB 242 → mapped 219 → claimed 204 + pooled 15 → finely annotated 52 + not
annotated 167).

What the unification trades away, deliberately: the v1 per-volume figures drew the admission
columns as SOURCES with the t1 Venn cells (80 / 82 / 51) and 31's t2 granularity split
(66 / 14 / **127** / 6) — the A∩C/A−C/C−A story and the coarse-DN3-vs-unmapped distinction now
live in the hovers and in `31`'s published table rather than as figure nodes. The superseded
top-down edgelists are archived at
`archive/2026-10-04_superseded-tier-edgelists/data/clock_native_and_mapper/` (untracked,
mirrored path per §3); the v1 figure states survive in this record's earlier prose and the git
history never saw them (created and superseded in one session).

To make the three figures structurally incapable of drifting apart, `tier_ladders_render.py`
was rebuilt as the family's **library** — `measure()`, `parse_name()`, `tier_cross_checks()`
(11 lookups of 31's published rows against the re-measured truth), `identity_checks()` (the
nine cross-tab identities), the shared `NODES`/`BASIS`/`GROUPS` vocabulary, the gates, and the
fit-on-load injection — with the two per-volume renders as thin callers, and
`tier_ladders_merged_render.py` importing all of it (it only adds its title/legend and the
`exhaustive=True` gate: the merged CSV must draw the ENTIRE shared vocabulary). One hover edit
rode along: the FAFB node's basis is now figure-neutral (per-volume figures draw one out-edge,
the merged figure two).

**Fit-on-load v4/v5.** The re-render exposed two more defects in the injection, both measured
on live pages: (a) the template's own deferred re-fits keep firing for many seconds after load
— a merged figure still re-zoomed at 15 s, beating every finite fire sequence — fixed by a
**30 s correcting loop** (1 s interval + `layoutstop` hook), whose resize+fit+cap is
idempotent once settled (verified: zoom stable at 1.123 across a 3–26 s sample); and (b) the
Edit palette OVERLAYS the canvas' right ~270 px, so centering on the full client width put a
small graph's right column under the panel (measured on the 6-node male-CNS figure) — fixed by
measuring the visible width up to the palette's left edge. Both fixes ship in
`fit_on_load` v5; all three HTMLs re-rendered and re-verified on fresh loads, and the visual
judge passed all three.

**Label revision (v4, the user's next instruction, merged figure scoped):** remove the `:`
from every node name in the edge list, and put every number on its own line. Canonical node
names are now **colon-less** (`mapped 207`) in all three edgelists and in the library tables —
one vocabulary, so the per-volume CSVs follow mechanically (their figures' labels stay the
historical `name: N` one-liner via the library's `label_fn`, visually unchanged) — and the
merged figure labels `name\nN`: a real two-line cytoscape label (the JSON-escaped newline
survives the template's `json.dumps` embed — verified in-browser), rendering as e.g. `mapped`
over `207`. `parse_name` now splits on the last whitespace token. All gates pass unchanged
(name-count, weight, flow, tier cross-checks, identities); the merged figure was
re-verified on a fresh load and the judge passed it (per-volume visuals are unchanged by v4).
One automation-environment note recorded for the next session: the correcting loop's 1 s
timers are starved when the automation browser backgrounds the tab (the view froze mid-correct
across a 15 s window; the handler itself is idempotent and corrects instantly when invoked) —
a real foreground browser runs it normally, which is what the earlier stability sample showed.

**Saved-view revision (v5, the user's next instruction):** the user arranged the merged
graph by hand in the viewer and exported the state from a **temporary, user-side file** —
per their follow-up instruction, nothing indexes it: no repo copy, no manifest entry, no
default path in the code. The merged render instead accepts an ad-hoc `--layout <path>`:
it translates every id to the current canonical name (the `: ` → ` ` map is built from the
current NODES keys, and the render refuses any layout id that does not translate or any of
the 15 nodes lacking a position — a stale layout must not silently half-apply), and injects
an auto-apply: poll for `cy` and the template's own global `applyNetworkState` (the same
function the viewer's Import & Export path calls), `cy.resize()` once, apply, stop. The
injection **replaces** the fit-on-load loop — the loop would re-fit over the user's saved
zoom/pan every second. The applied arrangement lives **inside the rendered HTML** (it is
self-contained): BANC band left→right, MCNS band right→left, both fed from FAFB top-center,
zoom 1.437, pan, 140×60 node geometry, and the user's orange borders on both `finely
annotated` nodes. Verified on a fresh load: applied zoom/pan/positions measured EQUAL to
the export; the saved pan assumes a wide window (the record capture is 2560×1000; at 1680
the BANC chain's right end sits off-view exactly as the saved state dictates), and the
judge passed the capture. A re-render without `--layout` falls back to the auto-fit — the
arrangement then survives only in this record, the verify capture, and the current HTML.
The per-volume figures have no layouts and are unchanged.

**Reach-node rename (v6, the user's next instruction):** `mapped 207` → **`BANC mapped 207`**
and `mapped 219` → **`MCNS mapped 219`**, in all three edgelists and the library tables (one
vocabulary). The saved-layout translation gained `PREVIOUS_NAMES` aliases so the user's
pre-rename export still translates (`mapped: 207` → `BANC mapped 207`), and the merged figure
was re-baked with that layout via `--layout` — positions re-verified equal to the file
(`BANC mapped 207` @ 65,162; `MCNS mapped 219` @ −135,162; zoom 1.437). All gates pass
unchanged; the judge passed all three figures on fresh captures (per-volume labels render
`BANC mapped: 207` / `MCNS mapped: 219` via the same `label_fn`).

**Status-node renames (v8, sources only — render deferred):** the user's full discussed set
is now in the edgelists: `bodyId-level claimed` → **`bodyId routed`** and `type-level pooled`
→ **`type pooled`**, joining the v7 four (`detailed clock neurons`, `no clock annotations`,
`Class "circadian_neuron"`, `no Class`). Applied to all three edgelists and the library
tables (one vocabulary); `PREVIOUS_NAMES` gained the four aliases so the user's layout export
still translates. **Rendering was deliberately NOT run** — the user is having the DROCAT
agent fix the SVG multi-line-label export first (see
`issue-svg-export-multiline-labels.md` in this folder), so the on-disk HTMLs are one rename
behind for these two nodes and must be re-rendered — the merged one with `--layout` — once
that fix lands. Evaluation verdicts that chose the names are in the session record of
2026-10-05: `bodyId routed` covers the 7 `evidence_reached` better than "claimed" did (the
hover keeps the 198-claims caveat); `type pooled` matches the file's `pooled` column.

**Rendered (2026-10-05, closing v8):** the DROCAT agent's fix landed — commit `6020293`
(`sanitizeSvgForOffice` gains `mergeMultilineLabels`, merging the per-line `<text>` elements
into one `<text>` with `<tspan x= y=>` per line) — and all three HTMLs were re-rendered on
it, current with every rename. The issue report's acceptance check passes on the merged
figure: **15 `<text>` elements for 15 nodes (was 33), 35 `<tspan>` lines**, saved layout
re-applied (zoom 1.437 measured). Judge passed all three on fresh captures. Provenance note:
these are the figures' first renders on a **committed, clean DROCAT head** (`6020293`) — the
renderer side is now quotable, while the figures remain hand-made working figures by
construction.

**Full count audit against the data files (2026-10-05, user-requested):** every displayed
number was re-extracted from the final merged HTML itself (15 node counts + 19 edge weights)
and checked against the four data files. Against `16`'s two tables + the curated set + the
§0 parquet: **all 34 reconcile exactly** (the render's gates re-confirmed from the artifact
side). Against the validated tables — deliberate deltas, all reconciling: `BANC_validated_196`
= the 213 roster minus **17 all-claimed** revalidation failures, so the same node rules on its
196 rows read mapped **190** / routed **188** / detailed clock **65** / coarse DN3 **117** /
Class **149** / no Class **47** (−17 distributed 1 annotated + 16 DN3-side, 13 Class-side +
4 no-Class-side); `MCNS_validated_245` = the 219 roster **plus 26 route_added** rows (empty
`fafb_mapped_type` on all 26 — outside every figure node), with every 219-side figure number
**unchanged** (219 / 204 / 15 / 52 / 167). The audit found and fixed one **hover defect**: the
`unmapped 6` node claimed 27's validated 196 "excludes them" and their assignment "settles
nothing" — measured: the table **includes** them as 6 `not_mapped` rows and there the
curator's `s-CPDN3A` **does** settle them (`settled_type` s-CPDN3A ×6); the hover now states
both sides correctly (in this figure the assignment settles nothing — the 6 stay unmapped).
Hover-only change; captures unaffected. Re-rendered and hashes updated.

## Next steps

- If `31`, `16` or the FAFB index re-run and any cited count moves, the renders refuse
  loudly — re-run `tier_ladders_render.py` and/or `tier_ladders_merged_render.py`, then
  re-check the moved node's hover wording (and the merged file's one corrected weight).
- The fit-on-load v3 snippet is reusable for any future vispath figure — it lives in
  `tier_ladders_render.py` (`FIT_ON_LOAD` / `fit_on_load`, imported by the merged render);
  the lesson is recorded here and in the session memory rather than promoted into
  AGENTS §7's register.

