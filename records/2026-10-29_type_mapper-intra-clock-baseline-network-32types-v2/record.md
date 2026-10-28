# 140 — 32-type intra-clock baseline network  (2026-10-29)

**Question.** Within each volume's own clock population, which of the 32 clock types connect directly, and how strongly, at the same synapse>=3 floor as the 21-type network.

**Grouping.** 32 = 14 non-DN3 + 4 APDN3 subtypes + 13 manual s-CPDN3 subtypes + l-CPDN3, from `data/clock_validated_32types/combined_32types_per-dataset.csv` (sha `29ea3ca30f2b…`); the grouping's own README is `data/clock_validated_32types/README.md`.

**Method.** `analysis/140_clock_32types_network.py` re-runs exactly `63`'s Connection > Network query with the 32-label LabelMapper `LabelMapper_clock_32types_FAFB-MCNS-BANC.json` (built and gated in the run) and the 32 label chips as source and target; `skip_bodyId=True`, all volumes at synapse>=3. The outputs use the 21-type file names and columns.

**Result.** flywire_FAFB_v783 337 edges / 32 labels / min 3.0; male-cns:v1.0 356 edges / 32 labels / min 3.0; banc_v888 225 edges / 32 labels / min 3.0.

**Scope.** This folder is the intra-clock direct network only. The cross-dataset conservation/transmitter, hemisphere, coverage, relay and similarity analyses have not been re-run on the 32-type split; they remain 21-type in `data/clock-network/`.
