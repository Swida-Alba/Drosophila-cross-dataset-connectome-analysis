# 146 — 32-type one-interlayer relay lane  (2026-10-30)

**Question.** Which 32-type clock pairs connect only through one non-clock neuron — no direct synapse at any weight — and what do the conserved relay networks look like on the finer grouping?

**Method.** `77`'s Complete-Paths run (`path_mode='all'`, `max_interlayer=1`, standard ≥3, source = target = the 685 clock bodyIds) with the 32-type label map, then `79`'s page family with the 32-type order and the production 32-type palette.

**Counts.** flywire_FAFB_v783 174 pairs / 394 paths over 123 relays; male-cns:v1.0 231 pairs / 729 paths over 208 relays; banc_v888 380 pairs / 959 paths over 168 relays. Qualifying in ≥2 volumes: **165**; conserved in all three: **35**.

**Outputs.** `16_one_interlayer_{paths,pairs,summary,shared}` tables and six pages: the conserved pair network, the resolved-intermediate page, the all-conserved-paths page and one relay page per volume.

**Node colours.** Every clock node is filled from the 32-type palette at one tone: mean saturation **0.673** and mean lightness **0.521**, hue the only axis kept. Shared-hue families are spread to ≥4° between members so all 32 fills stay distinct; relay nodes stay light grey.
