# 235 — photo -> clock -> MN (photo + clock transmitters ignored)

**Question.** Add the all-excitatory photo -> clock paths to the shared-leg clock -> ACh DN -> leg-MN network, with BOTH the photoreceptor source and the clock neurons' own transmitters ignored (non-ACh clocks included).

**Method.** Core = the `195` all-clock excitatory-DN shared-leg page (its Clock/DN nodes and Clock->DN edges kept; its Photo layer replaced). The 25 leg-MN types are merged into the 5 leg families (Coxa/thorax, Femur, Tibia, Tarsus, Unassigned) with one aggregated DN->family edge per ACh DN, and all edges are recoloured to the article ACh hue `#FFA500` (photo->clock dashed, the rest solid). Photo layer = the photo-to-clock 3 % shared paths filtered to ALL clock nodes, keeping paths whose every non-clock presynaptic hop AFTER the photo source is consensus ACh. The shared table stores mapped paths; `source_data/<lab>_paths.csv` bridges mapped -> native and the photo3pct/ocg3pct production rows supply `nt_types`. Page elements and the preserved layout map are patched; the `195` source page is untouched.

**Counts.** 39 nodes / 182 edges; core 34/116 (25 clocks + 4 ACh DNs + 5 MN families); photo **5 sources / 209 paths / 66 edges** (HBeyelet, OCG02c, R1-6, R7, R8 to 5th-LNv, APDN3b, APDN3d, DN1a, DN1pA, DN1pB, DN1pC, DN1pD, DN1pE, DN2, LNd_CRY+, LNd_CRY+_ITP+, LPN, l-CPDN3, s-CPDN3a2, s-CPDN3bd1, s-CPDN3c1, s-CPDN3c2, s-CPDN3cd1, s-CPDN3d1, s-CPDN3d2, s-CPDN3d3, s-CPDN3e1, s-CPDN3e2, s-LNv). Clocks with no photo input or no MN output path removed: APDN3a, APDN3c, LNd_CRY-, s-CPDN3a1, s-CPDN3ab1, s-CPDN3b1. Preview: `data/clock-paths-32types/clock-to-MN_all-excitatory/photo-clock-MN/figures/clock-to-MN_all-excitatory_photo-clock-MN_network_preview.png`.

**Caveats.** Photoreceptor and clock transmitters are ignored, so R1-6/R7/R8/OCG02c/HBeyelet contribute and non-ACh clocks appear. Photo paths may pass clock relays; the endpoint is the target clock.

**Provenance.** DROCAT `ba000de75ca41d3d88c401ec31edaad9ad5ba807`, dirty=False.
