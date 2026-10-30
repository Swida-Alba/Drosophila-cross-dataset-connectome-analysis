# 151 — FMshared one-interlayer network at the 1 % path gate

**Question.** Which exact FAFB+MCNS shared one-interlayer paths clear a path-level adjusted-ratio >1 % gate in both volumes, and what network do they form with BANC direct-edge support?

**Method.** `77`'s `*_allpaths_type.csv` rows (length 3, one non-clock relay) with `min_ratio_adj > 0.01` in both FAFB and MCNS; relays mapped to the `149` type-mapper classes; exact shared path = the same `(source clock type, resolved relay class, target clock type)` in both volumes. BANC support = DROCAT direct type edge at >=3 (direction-aware). Clock-paths visual grammar: NT hue, solid = BANC supported / dashed = FM shared, opacity = mean adj ratio (1–5 % 0.3, 5–10 % 0.6, >10 % 1.0).

**Counts.** **14 shared paths / 14 pairs / 9 classes**; **28 nodes / 24 edges** (17 solid, 7 dashed); alpha bands {'>10%': 3, '5–10%': 7, '1–5%': 14}.

**Outputs.** `data/clock-network-32types/FMshared/adj1pct/clock_one_interlayer_FMshared_adj1pct_network.html`, `tables/16_adj1pct_{paths,edges}.csv`, `manifest.json`, `README.md`.

**Caveats.** The gate is path-level (`min_ratio_adj`), not an edge gate; a path's ratio is the realised minimum over its two hops. Unknown/numeric relays are not drawn (clock-paths rule). Per class path and volume the strongest native row is used; bodyId routes behind one type path are not separate paths. The gate is strict (`>1 %`). This variant is additive; the three pages in `FMshared/` keep their own gates and strength ladders.
