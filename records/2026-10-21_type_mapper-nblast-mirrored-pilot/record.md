# 2026-10-21 — mirrored-NBLAST pilot and a separate floor-scatter copy

## Question

Can the refined midline make NBLAST side-normalized like vector_v2, and what does the resulting clustering do to the floor scatter?

## Pilot

The high-x side of the APDN3 + s-CPDN3A-E cohort was reflected about the V2 midline (FAFB 531,828 nm; MCNS 48,263; BANC 473,443) and scored with canonical NBLAST dotprops. Same-side scores are invariant to numerical precision; cross-side means move from −0.240 to 0.807 (MCNS), −0.881 to −0.203 (FAFB) and −0.881 to −0.132 (BANC). MCNS recovers to its same-side level (0.839); FAFB/BANC do not.

## Floor copy

`floor_separation_tests_nblast_mirrored/` and `figures/floor_scatter_nblast_mirrored/` hold a separate copy with NBLAST mirrored as a fourth clustering method. The current floor folder is untouched. The y-axis remains Jaccard.

## Caveats

- FAFB/BANC mirrored cross-side NBLAST is still below same-side; the copy is a pilot, not a production method.
- Canonical NBLAST remains table-only.
