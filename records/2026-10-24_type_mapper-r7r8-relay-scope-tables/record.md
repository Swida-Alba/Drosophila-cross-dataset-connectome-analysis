# 98 — relay-inclusive scope tables  (2026-10-24)

**Question.** What common max Lt/Lt+1 scope should the clock-relay top-1000 production use?

**Inputs.** The three `clock_net_r7r8_relay_lt1_v1/discover/<ds>/scope_table.csv` runs (`--allow-clock-relays`, type-simple, discovery cap 7, the exact 1 % gate).

**Result.** 42 pairs; common Lt {2: 3, 3: 15, 4: 19, 5: 5}; bounds {3: 3, 4: 15, 5: 19, 6: 5}; statuses {'exhausted': 42}.

**Rule.** `Lt = max(Lt_FAFB, Lt_MCNS, Lt_BANC)`, including intra-clock hops; production bound **Lt + 1**, no hard cap; per-volume `Lt_i` retained. Revisit policy `simple`.
