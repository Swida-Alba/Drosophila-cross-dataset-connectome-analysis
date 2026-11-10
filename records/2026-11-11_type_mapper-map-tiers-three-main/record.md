# 2026-11-11 — the map-tiers figure reduced to its three main nodes (`type_mapper-map-tiers-three-main`)

**Asked for:** "write a version of the file with only three main node (FAFB, MCNS mapped, BANC
mapped)" — `data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers.html` (the merged tier ladders,
15 nodes / 19 edges, producer `tier_ladders_merged_render.py`) reduced to the tier hubs and the
two edges that connect them.

**Script:** `analysis/249_map_tiers_three_main.py`, stamp `20261111_004050`.
**Grade:** this is byte surgery on the source's own page — no vispath render is involved — and it
was **browser-verified**: the file opens as its source does. DROCAT `c8374433`
**`drocat_dirty: true`** is recorded for completeness; no pipeline code produced this figure.

## What the version keeps

`FAFB clock neurons 242` → `MCNS mapped 219` (weight 219, tooltip: "male-CNS's whole 219 roster is
mapper-reached") and → `BANC mapped 207` (weight 207). Everything is the source's own bytes:
node/edge element data verbatim (ids included, so the state's per-edge styles re-attach), the
embedded `__SAVED_LAYOUT__` subset (positions, colours `rgb(255,127,14)` / `rgb(31,119,180)` /
`rgb(44,160,44)` @ 0.6, the 140 × 60 hub geometry, slate `rgb(100,116,139)` @ 0.6 edge styles,
toggles and every global), and the page chrome with its BASIS note. `extraNodeGroups` is trimmed
to the groups with members (`FAFB`, `MCNS_1`, `BANC_1`, order and hues as declared). Two producer
counts were baked statics and are restated: the strip reads **3 nodes, 2 connections** (the edge
count span was already live) and the BASIS legend chip reads **(3)**.

**Framing is authored, not inherited:** the source's baked pan framed the 15-node ladder, and the
old template re-applies its own pan regardless of a baked fit (measured this run), so `249`
centres the kept bounding box on the canvas at the source's own zoom 1.4369 (pan 710.37, 256.91).
Rendered box 416..904 × 289..533 of 1320 × 822 — centred, everything visible.

| Artifact | sha256 | bytes |
| --- | --- | --- |
| `data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers-3main-20261111_004050.html` | `aa2f3fa62065…` | 1,940,870 |
| source (never written; sha verified unchanged after the run) | `f8498bbfa71d…` | 1,962,741 |

Gates: the induced hub sub-graph is exactly the two FAFB → roster edges (a different shape is
refused); the file re-parses to the spliced subset element for element; the filed state carries
exactly the three ids; 0 external references; headless Chrome — 3 nodes at the inherited
positions within 0.5 px, the state's fills and geometry, both edges at the slate base. Screenshot
inspected at 1500 × 1400 (177,009 B): the orange FAFB source on top fanning to the blue MCNS and
green BANC roster hubs, the strip reading "3 nodes, 2 connections".

## What the run paid for its file (recorded because it happened twice)

`43`'s own record carries the lesson *never reuse offsets across edits*; `249` paid it twice
before the fix landed as order, not vigilance. First: the state splice reused a match computed
before the element splices and wrote past `</html>` while the old assignment survived — fixed by
re-searching on the current text. Then the count rewrite was added **after** the fresh search, and
its −2 bytes shifted the tail so the splice ate the `()` of the restore IIFE
(`;(function{var…`), which left the template's 100 ms restore loop dead and the page on its
zoom-5 grid default — three green-looking gate reruns could not see it until the probe caught the
positions. The search now runs last, and a new gate re-parses the FILED state and asserts its ids
are exactly the kept ones. The browser gate also retries: the old template restores through a
100 ms interval that can outlast one headless probe, and a drifted reading can be a race rather
than a defect — the first reading with the state applied wins, and a never-applied reading fails
the run.

## Next steps

* The user inspects
  `data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers-3main-20261111_004050.html`; the source
  file is untouched.

---

# Same hour: the family joined `43`, and the live generation is now the re-rendered one

At the user's request the surgery product was regenerated on the current vispath backend so it
carries the new page features: the family `MCNS-FAFB-BANC_map_tiers-3main` (state baked in file)
was added to `43`'s FAMILIES and
`43 --only 3main --stamp 20261111_013243` filed
`data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers-3main-20261111_013243.html`
(`2dc7b6ba67c4…`, 2,527,397 B — the current template), archiving the surgery product above
(`archive/2026-11-11_superseded/013250/data/clock_native_and_mapper/`). The surgery run above
remains the derivation of record for the figure's CONTENT (which three nodes, which two edges,
the authored arrangement); the re-rendered generation is its live form. Framing note: 249's
authored zoom/pan belonged to the old template; on the current backend the open fit frames the
figure (zoom 3.51), per `43`'s standing rule. Record:
`records/2026-11-11_type_mapper-rerender-network-views/record.md`.
