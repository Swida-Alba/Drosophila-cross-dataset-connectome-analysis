# 2026-11-11 — the 3-main map-tiers figure regenerated on the current vispath backend (`type_mapper-rerender-network-views`)

**Asked for:** regenerate
`data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers-3main-20261111_004050.html` (249's
three-main-node reduction, a byte-surgery product on the 2026-10-05 template) "so it carries the
new features" — the current vispath network page.

**How:** the family joined `43`'s FAMILIES (`MCNS-FAFB-BANC_map_tiers-3main`, `state: None` — the
subset state is baked in the file), then
`43 --only 3main --stamp 20261111_013243`: fresh render on the current backend
(`VisualizePath.visualize_network` via `41.render_network`), the 3-node / 2-edge payload
transferred verbatim (node ids included, so the baked per-edge styles `edge_2`/`edge_3`
re-attach; node order recorded as differing — vispath first-appearance vs the source's), the
three declared groups carried (FAFB `#FF7F0E`, BANC_1 `#14532d`, MCNS_1 `#0c4a6e`), the state
re-baked minus zoom/pan and the open fit left to the backend itself.

**Backend:** DROCAT `c8374433`, **`drocat_dirty: true`** (uncommitted vispath work) — working
figure per §5; a fresh-stamp rerun after DROCAT commits is the quotable copy. The new page
carries what the old surgery product could not: the Import & Export tab, the Edge Route (Flow) /
Edge Anchor (Center) cards, per-node font controls, native PPTX export, live counts — the strip
reads **3 nodes, 2 connections** computed at runtime, so 249's baked-count restatement is no
longer needed on this template.

| Artifact | sha256 | bytes |
| --- | --- | --- |
| `data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers-3main-20261111_013243.html` | `2dc7b6ba67c4…` | 2,527,397 |
| superseded gen (surgery product) → `archive/2026-11-11_superseded/013250/data/clock_native_and_mapper/` (sha before the move) | `aa2f3fa62065…` | 1,940,870 |

Gates: the fresh render drew the same 3/2 graph before the source's arrays were written verbatim
and re-parsed (node key deltas empty — the tier payload already carried `shape`; edge deltas the
current render's `direction`/`edge_alpha`/`ratio_adj`/`refilled`); state ids set-equal 3/3;
0 external references; headless Chrome — 3 nodes at the inherited positions within 0.5 px, the
state's fills (`rgb(255,127,14)` / `rgb(31,119,180)` / `rgb(44,160,44)` @ 0.6), edges slate
@ 0.6, zoom 3.51 with the rendered box 64..1256 × 113..709 inside the 1320 × 822 canvas, 177 kB
painted. Screenshot inspected at 1500 × 1400 (180,180 B): the orange FAFB source fanning to the
blue MCNS and green BANC roster hubs on the new page chrome.

One deliberate loss, recorded: the old producer's injected BASIS legend note ("counts are
neurons; every name-count and weight re-measured from 16/31 and the FAFB index at render time")
is page chrome of `tier_ladders_merged_render.py` and does not exist in the Net-Viz template —
the same basis text remains on every edge hover, and the full note lives in the source figure
(`MCNS-FAFB-BANC_map_tiers.html`, untouched) and in `249`'s record.

**Ledger (the families `43` now serves):** SMP227 `null` (retired 2026-10-10), CB4091/SMP217
`20261007_173315`, flow network `20261110_220024`, mapping graph `20261110_221336`, map-tiers
3-main `20261111_013243`. Next: the user inspects; DROCAT commit, then fresh-stamp reruns for
the quotable set.

Archive note: the superseded surgery product sits under `archive/**/data/`, which `.gitignore`
(line 41) keeps untracked — the established convention for data-living generations (as with the
2026-10-07 validated_expanded archives). Its bytes remain recoverable from history at the old
committed path; the staged deletion + addition still pairs them as one 70 % rename.
