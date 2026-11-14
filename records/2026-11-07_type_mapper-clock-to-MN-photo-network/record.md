# 235 — photo -> clock -> MN all-excitatory network

**Question.** Add the all-excitatory photo -> clock paths (photo source transmitter ignored) to the strict ACh clock -> ACh DN -> leg-MN network.

**Method.** Existing 15-node / 31-edge page plus the photo-to-clock 3 % shared paths filtered to the six existing strict clock nodes. The shared table stores mapped paths; `source_data/<lab>_paths.csv` bridges mapped -> native and the photo3pct/ocg3pct production rows supply `nt_types`. Test: every non-clock presynaptic hop AFTER the photo source is consensus ACh; the photoreceptor source and clock hops are ignored. Page elements and the preserved layout map are patched in place; the source page is untouched.

**Counts.** 18 nodes / 43 edges; photo **4 sources / 35 paths / 13 edges** (OCG02c, R1-6, R7, R8 to 5th-LNv, LNd_CRY+, LNd_CRY+_ITP+, LPN, l-CPDN3); existing clock->DN->MN core 14/30 after removing LNd_CRY- (6 paths, 1 clock->DN edge; no photo input). Preview: `data/clock-paths-32types/clock-to-MN_all-excitatory/photo-clock-MN/figures/clock-to-MN_all-excitatory_photo-clock-MN_network_preview.png`.

**Caveats.** Photoreceptor source transmitters are ignored, so R1-6/R7/R8/OCG02c all contribute. Photo paths may pass clock relays (DN1a, APDN3b, s-CPDN3d3); the endpoint is the target clock.

**Provenance.** DROCAT `84b5d0b2fc8f769cb9b37665cd4c5c26678c481c`, dirty=False.
