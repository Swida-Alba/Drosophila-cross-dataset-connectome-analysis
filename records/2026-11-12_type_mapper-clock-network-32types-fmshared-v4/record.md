# 149 — FMshared BANC-supported transmitter: no-agreement ramp from 250 + outline by presence  (2026-11-12)

**Question.** The user pointed at `data/clock-network-32types/FMshared_BANCsupported/clock_transmitter_heatmap.html` and asked for two refinements: (1) the **`no agreement` colorbar should also start from RGB 250,250,250**, like every NT bar; (2) **add a solid outline for the BANC-supported edges by edge presence** — not transmitter consistency — so the grey no-agreement cells are outlined too.

**Script.** `analysis/149_clock_32types_fmshared.py --stamp v4` (full: matrices, hemi, io, relay). Only `render_transmitter` (the main BANC-supported page) changes; the per-dataset accessory transmitter pages use `unknown`, not `no agreement`, and carry no outlines, so they are unaffected in content.

**What changed.**
- **No-agreement ramp.** `160._transmitter_scale` returns a flat grey two-stop ramp for `no agreement`; `149.render_transmitter` now overrides it locally to `[#fafafa, #4c4848]` (250,250,250 → the article no-agreement grey), so its colorbar spans 250→grey like the NT bars. The override is 149-local: the BANC-free family keeps its flat grey (the user named only the BANC-supported page).
- **Outline = presence.** The outline condition drops `and cat != "no agreement"`: every `banc_present == 1` edge gets the `#1A1A1A` width-2 outline, grey cells included. Outlined count **128 → 155** (= all BANC-supported edges). The fill label now reads "outline = BANC also carries the edge".
- Manifest `transmitter_display` updated to state the no-agreement ramp and the presence outline.

**Blocker fix (idempotency).** Re-running 149 failed `[GATE FAIL] clock_bodyid_pair_strength_average_heatmap.html: currentScale hook missing`: `apply_heatmap_settings` only reset `linear`→`sqrt` and otherwise required `sqrt`, but 150 (v3) had left that coverage page on `log10`. Generalized the reset to undo any of `linear|sqrt|log10` → `sqrt` (regex on the hook, fix the active button), so the settings pass is idempotent and the coverage scale defaults are re-applied afterwards. The helper lives in 149 and is shared by 150/160; the change is a strict robustness improvement.

**What was kept.** The FAFB+MCNS agreement identity (disagreement/unknown = grey `no agreement`); Greens/Oranges support classes on the other pages; one-decimal percentage adj-ratio on 0–20 % bars (`CELL_VALUE_DECIMALS = 1`); dashed group separators / top-down rows / 250 empty cells; coverage scale defaults (connection linear, strength-average log10).

**Counts.** Type edges **264** (155 BANC supported / 109 FM-only); transmitter consensus glutamate **177** / acetylcholine **43** / no agreement **44**; **155 outlined** (was 128). Accessory tallies unchanged.

**Provenance.** DROCAT **`ba000de7` clean** — a parallel session committed DROCAT since v3 (`c8374433` dirty), so this full re-render ties to a clean commit and the whole folder's heatmaps/networks were regenerated against it (re-render churn beyond the transmitter). The `coverage/` pages are 150's v3 product and are byte-identical (149 only re-applies their settings, now idempotently).

**Gates.** 149 manifest gates green (264 FM / 155 BANC), manifest written, DONE. In-page: `no agreement` ramp `["#fafafa","#4c4848"]`, glutamate `["#fafafa","#008000"]`, ACh `["#fafafa","#FFA500"]`, `none` `#fafafa`; `CELL_VALUE_DECIMALS=1`; range [0,20]; `cellOutlineMap` 155 entries; separators marker present; coverage connection linear ×3 + strength-average log10 restored. Headless-Chrome screenshot (`/tmp/fm_tx_v4.png`) shows the no-agreement colorbar ramping 250→grey and outlines on grey cells.

**Outputs.** `data/clock-network-32types/FMshared_BANCsupported/` (31 heatmaps + networks + `manifest.json` stamp v4). Docs: `docs/color_guide.md` (no-agreement ramp + presence outline noted as 149-local refinements), folder `README.md` (155 outlined). This record: `records/2026-11-12_type_mapper-clock-network-32types-fmshared-v4/`.

**Next.** None required. If the same no-agreement ramp is wanted on the BANC-free family, lift the override into `160._transmitter_scale`.