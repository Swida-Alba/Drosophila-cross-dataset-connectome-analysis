# 146 — 32-type one-interlayer relay lane  (2026-10-28)

**Question.** Which 32-type clock pairs connect only through one non-clock neuron — no direct synapse at any weight — and what do the conserved relay networks look like on the finer grouping?

**Method.** `77`'s Complete-Paths run (`path_mode='all'`, `max_interlayer=1`, standard ≥3, source = target = the 685 clock bodyIds) with the 32-type label map, then `79`'s page family with the 32-type order and the production 32-type palette.

**Counts.** flywire_FAFB_v783 178 pairs / 406 paths over 128 relays; male-cns:v1.0 236 pairs / 760 paths over 209 relays; banc_v888 391 pairs / 901 paths over 165 relays. Qualifying in ≥2 volumes: **174**; conserved in all three: **37**.

**Outputs.** `16_one_interlayer_{paths,pairs,summary,shared}` tables and six pages: the conserved pair network, the resolved-intermediate page, the all-conserved-paths page and one relay page per volume.
