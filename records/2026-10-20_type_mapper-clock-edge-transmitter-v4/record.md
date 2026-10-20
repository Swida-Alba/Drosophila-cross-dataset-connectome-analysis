# 65 — bodyId-level transmitter conservation  (2026-10-20)

**Question.** For the FAFB∧MCNS conserved clock connections, is the presynaptic transmitter consistent at bodyId level (100% rule) in each volume, and do the volumes agree? Does BANC agree too?
**Script.** `analysis/65_clock_edge_transmitter.py`.
**Backend.** Connection > Network at `skip_bodyId=False`, `nt_type_pre` per bodyId edge, canonicalised by the LIVE `_NT_NORMALIZATION_MAP`; labels keyed from `53`'s mapper.
**Conserved set.** `64`'s `02_conserved_fafb_mcns.csv` (synapse>=3).

**Main results.**
- within-type transmitter inconsistencies (any dataset): **61**
- conserved FAFB∧MCNS edges scored: **174** — agreeing 114, heterogeneous 38, disagreeing 22
- BANC status on those: absent 57, disagreeing 55, agreeing 42, heterogeneous 20

**Deliverables.** `07_nt_per_type_edge_<ds>.csv`, `08_nt_within_type_inconsistencies.csv`, `09_nt_conservation_fafb_mcns.csv`, `10_nt_conservation_summary.csv`.
**Why not the type-level value.** the type-edge `nt_type` is DROCAT's `aggregate_function='first'` over members; the 100% bodyId rule reports the disagreement it hides.
