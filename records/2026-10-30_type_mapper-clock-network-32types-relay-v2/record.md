# 146 — 32-type one-interlayer relay lane  (2026-10-30)

**Question.** Which 32-type clock pairs connect only through one non-clock neuron — no direct synapse at any weight — and what do the conserved relay networks look like on the finer grouping?

**Method.** `77`'s Complete-Paths run (`path_mode='all'`, `max_interlayer=1`, standard ≥3, source = target = the 685 clock bodyIds) with the 32-type label map, then `79`'s page family with the 32-type order and the production 32-type palette.

**Counts.** flywire_FAFB_v783 174 pairs / 394 paths over 123 relays; male-cns:v1.0 231 pairs / 729 paths over 208 relays; banc_v888 380 pairs / 959 paths over 168 relays. Qualifying in ≥2 volumes: **165**; conserved in all three: **35**.

**Renderer.** Re-rendered on DROCAT `7482f314` (clean): the shaft now ends at the arrowhead base, so a translucent arrowhead no longer double-composites with its own line; overlapping translucent arrows still blend. The Office SVG export merges a straight single-colour shaft and head into one path. Page data, counts and values are unchanged.

**Outputs.** `16_one_interlayer_{paths,pairs,summary,shared}` tables and six pages: the conserved pair network, the resolved-intermediate page, the all-conserved-paths page and one relay page per volume.

**Node colours.** Clock nodes use eleven class hue slots evenly spaced around the wheel (360/11°), single-type slots interleaved so DN1p, s-CPDN3 and APDN3 clear >40°; members of a class are 3° apart. Saturation is half the palette mean (0.336) and lightness 1.20× its mean (0.625); relay nodes stay light grey.

**Edge opacity.** Strength bands 1–20 / 21–50 / 51–100 / >100 synapses render at 10 / 40 / 70 / 100 % line opacity.
**Node hover.** Every one-interlayer relay node carries its per-dataset names in the hover box (`Names by dataset`: FAFB / MCNS / BANC; a dataset with no resolved equivalent is omitted); class nodes also report how many volumes route through them.

**Node labels.** A resolved relay class reads `MCNS(FAFB)` when the two names differ and plain `MCNS` when they agree; BANC's spelling and any multi-name sets stay in the hover.
