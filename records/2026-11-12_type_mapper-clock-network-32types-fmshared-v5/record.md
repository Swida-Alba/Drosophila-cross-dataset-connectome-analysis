# 149 — FMshared collapsed hemisphere networks: NT hue, adj-ratio alpha, solid/dashed support  (2026-11-12)

**Question.** The user asked to update `data/clock-network-32types/FMshared_BANCsupported/clock_hemisphere_{ipsi,contra}_FMshared_all_network.html`: (1) **dashed = FM shared, solid = BANC supported**; (2) **adj. ratio drives the line alpha, transmitter the edge colour**; (3) keep only edges with **adj. ratio ≥ 1 %**, with alpha bands **1–3 % / 3–5 % / >5 %**.

**Script.** `analysis/149_clock_32types_fmshared.py --stamp v5` (full: matrices, hemi, io, relay).

**What changed.**
- `render_network` gained `edge_groups` (override the hard-coded Greens/Oranges `edge_group_legend`) and `required_needles` (gate needles); both default to the previous behaviour, so the 42-node combined, inter-hemisphere and relay pages are unchanged (Greens/Oranges, synapse-strength alpha).
- The collapsed ipsi/contra loop now filters **`ratio_adj >= 0.01`** (the stored adjusted ratio is a fraction), hues each edge by the **FAFB+MCNS NT consensus, else the MCNS label** (new `_nt_type_lookups` + `_edge_nt_resolved`, factored out of `render_transmitter`; a no-consensus edge takes MCNS's majority NT, and only an unknown MCNS call is grey `unknown`), sets **`edge_alpha`** to the adj-ratio band (**1–3 % 0.4 / 3–5 % 0.7 / >5 % 1.0**) and **`line_style`** **solid = BANC supported / dashed = FAFB+MCNS only (FM shared)**. The hover adds `Adj. ratio` and `BANC support`; the page legends are **Neurotransmitter** + **Adj. ratio (1 % floor)** + **BANC direct edge support**.
- Manifest gains `counts.hemisphere_networks` and an `encoding.hemisphere_networks` note.

**Counts.** ipsi **66** edges (44 BANC supported; bands **44 / 16 / 6**; NT glutamate 39 / ACh 27 — the 17 no-consensus edges take the MCNS ACh label, so no grey remain); contra **24** (16 BANC; bands **19 / 4 / 1**; NT glutamate 14 / ACh 10). Unchanged: the full hemisphere pair sets (140 / 43) and their heatmaps; the 42-node and inter networks; FM 264 / 155.

**Verification.** Parsed the embedded edges of both pages: `line_style` solid/dashed = **44/22** (ipsi) and **16/8** (contra) = all BANC-supported vs FM-shared; `edge_alpha` 0.4/0.7/1.0 = the band counts; NT hues present (no grey); all three legend groups on the page. Headless screenshot (`/tmp/fm_hemi_ipsi.png`) shows solid vs dashed and the three opacity steps. DROCAT **`ba000de7` clean**.

**Outputs.** `data/clock-network-32types/FMshared_BANCsupported/` (31 heatmaps + networks + `manifest.json` stamp v5). Docs: folder `README.md` + `docs/color_guide.md` updated.

**Saved layouts (2026-11-12, user request).** The user supplied browser layout backups and asked to apply their node positions; the ipsi layout is the **`ipsilateral-network-layout-3-bak.json`** pass (an earlier `-4-bak` pass the same day was superseded by it), the contra is **`contralateral-network-layout-3-bak.json`**. Normalized to `layouts/clock_hemisphere_32node_layout.json` (ipsi) and `..._contra.json` (contra) under the tracked deliverable; `149.hemi_networks` now reads those (falling back to the old `data/processed` ipsi copy) and passes the contra layout as well. Re-rendered the four hemisphere networks only (targeted `hemi_networks`; the manifest is unaffected because positions are not among its counts). Verified: each page's `PRESERVED_NODE_POSITIONS` matches its backup exactly (32/32 nodes); the contra page now has a fixed layout where it previously had none. The 42-node/inter pages re-rendered unchanged (timestamps only).

**Environment note.** A parallel session's 17:06 commit left the shared `.git/index` truncated to 24 entries; repaired with `git read-tree HEAD` (index rebuilt to match HEAD, working tree and refs untouched; the broken file is backed up as `.git/index broken-20261112-1706`). Outputs were unaffected.
