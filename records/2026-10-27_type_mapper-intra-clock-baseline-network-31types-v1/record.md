# 131 — 31-type intra-clock baseline network  (2026-10-27)

**Question.** Within each volume's own clock population, which of the 31 clock types connect directly, and how strongly, at the same synapse>=3 floor as the 21-type network.

**Grouping.** 31 = 14 non-DN3 + 4 APDN3 subtypes + 12 manual s-CPDN3 subtypes + l-CPDN3, from `data/clock_validated_31types/combined_31types_per-dataset.csv` (sha `025a91ac8884…`); the grouping's own README is `data/clock_validated_31types/README.md`.

**Method.** `analysis/131_clock_31types_network.py` re-runs exactly `63`'s Connection > Network query with the 31-label LabelMapper `LabelMapper_clock_31types_FAFB-MCNS-BANC.json` (built and gated in the run) and the 31 label chips as source and target; `skip_bodyId=True`, all volumes at synapse>=3. The outputs use the 21-type file names and columns.

**Result.** flywire_FAFB_v783 319 edges / 31 labels / min 3.0; male-cns:v1.0 339 edges / 31 labels / min 3.0; banc_v888 205 edges / 31 labels / min 3.0.

**Scope.** This folder is the intra-clock direct network only. The cross-dataset conservation/transmitter, hemisphere, coverage, relay and similarity analyses have not been re-run on the 31-type split; they remain 21-type in `data/clock-network/`.
