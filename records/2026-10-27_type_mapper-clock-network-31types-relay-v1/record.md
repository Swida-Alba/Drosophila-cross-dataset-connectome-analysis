# 137 — 31-type one-interlayer relay lane  (2026-10-27)

**Question.** Which 31-type clock pairs connect only through one non-clock neuron — no direct synapse at any weight — and what do the conserved relay networks look like on the finer grouping?

**Method.** `77`'s Complete-Paths run (`path_mode='all'`, `max_interlayer=1`, standard ≥3, source = target = the 685 clock bodyIds) with the 31-type label map, then `79`'s page family with the 31-type order and the production 31-type palette.

**Counts.** flywire_FAFB_v783 168 pairs / 384 paths over 123 relays; male-cns:v1.0 225 pairs / 713 paths over 205 relays; banc_v888 357 pairs / 814 paths over 161 relays. Qualifying in ≥2 volumes: **159**; conserved in all three: **38**.

**Outputs.** `16_one_interlayer_{paths,pairs,summary,shared}` tables and six pages: the conserved pair network, the resolved-intermediate page, the all-conserved-paths page and one relay page per volume.
