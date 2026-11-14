# 237 — photo -> clock summary (>=2-hop 3 % + direct)  (2026-11-09)

**Question.** Add the 1-hop photo -> clock connections; the 3 % gate applies only to >=2 hops; all edges solid orange with opacity encoding hops; drop single-pair direct edges; keep the saved layout.

**Result.** 209 >=2-hop all-excitatory paths at >=3 % (67 edges); 5 direct edges at >=3 synapses shared by FAFB+MCNS (HBeyelet->l-LNv (FAFB 5p/28s, MCNS 18p/148s); HBeyelet->s-LNv (FAFB 4p/13s, MCNS 3p/16s); OCG02c->APDN3b (FAFB 8p/84s, MCNS 7p/100s); OCG02c->APDN3d (FAFB 8p/93s, MCNS 8p/135s); OCG02c->l-CPDN3 (FAFB 7p/49s, MCNS 7p/49s)); 1 pairs carry both classes (multi count in hover); 71 edges / 31 nodes drawn, all solid orange, opacity = hops, width = sum of min adjusted ratios.

**Provenance.** DROCAT `f5afdd4e01497fdf37721fd811ede4a8a48c7cf3`, dirty=False; script `analysis/237_photo_clock_all_excitatory_summary_3pct.py`.
