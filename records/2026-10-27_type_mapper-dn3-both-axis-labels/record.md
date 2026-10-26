# 2026-10-27 — both row and column type labels on DN3 heatmaps

## Question

The six bodyId heatmaps in `data/clock_validated_31types/figures/` should show
labels on both the row and column axes.

## Method

Changed the vispath block tick labels in `153` from an empty column display to
the same type-block labels used on the rows. Rerendered the six pages. The
labels sit at each type block's center; individual bodyIds remain available in
the hover text.

## Result

| dataset | APDN3 | s-CPDN3 |
|---|---|---|
| MCNS | 5,091,570 B, `ec2251483cdc…` | 11,011,864 B, `49466ee4214b…` |
| FAFB | 5,093,202 B, `d4b6e680b0b5…` | 11,095,214 B, `0dd55c03c6e0…` |
| BANC | 5,090,714 B, `0d7a7d553764…` | 7,961,469 B, `4223f2eaa8bc…` |

The refined intra-type order is unchanged.

## Gates — all green

- Both row and column type labels are present on all six pages.
- No bodyId, membership or S value changed.
- l-CPDN3 remains excluded; no type-mean figure is current.

## Caveats

- Column labels are type-block labels, not individual bodyId labels; 114–159
  bodyIds per page would be unreadable as ticks.
- The pages retain the vispath controls and the existing block frames.
