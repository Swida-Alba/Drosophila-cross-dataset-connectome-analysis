#!/usr/bin/env python
"""177 — layer comparison: photo→clock, clock→DN, photo→DN (6-hop cap).

No pathfinding.  Same 1 % pruned type graph as `176`:
    direct photo→DN        : DN terminal
    photo→clock            : clocks are targets; clocks may relay
    clock→DN               : from each clock; DN terminal
    two-leg composition    : min over clock c of d(photo→c)+d(c→DN)

Outputs
    data/clock-paths-32types/photo-to-descending/bfs_layers/
      two_leg_layers.csv
      two_leg_layer_counts.csv
      two_leg_summary.csv
      README.md (appended section)
"""
from __future__ import annotations

import importlib.util
import sys
from collections import Counter, deque
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m176", Path(__file__).with_name("176_photo_to_dn_bfs_layers.py"))
m176 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m176)

SAFES = m176.SAFES
ROOT = m176.ROOT
LANE = m176.LANE
CLOCK = set(cs32.CLOCK_TYPES)


def log(*a):
    print("[177]", *a, flush=True)


def bfs(adj, sources, terminal):
    dist = {s: 0 for s in sources if s in adj}
    q = deque(sorted(dist))
    while q:
        u = q.popleft()
        if u in terminal:
            continue
        for v in adj.get(u, ()):
            if v in dist:
                continue
            dist[v] = dist[u] + 1
            if v not in terminal:
                q.append(v)
    return dist


def main():
    rows = []
    count_rows = []
    summary_rows = []
    for lab in SAFES:
        adj, nodes = m176.graph(lab)
        dn = {x for x in nodes if x.startswith("descending_")}
        groups = m176.source_groups(lab, nodes)
        sources = groups["all"]
        clocks = sorted(CLOCK & set(nodes))
        direct = bfs(adj, sources, dn)
        photo_all = bfs(adj, sources, set())
        best = {}
        for c in clocks:
            if c not in photo_all:
                continue
            d1 = photo_all[c]
            d2 = bfs(adj, [c], dn)
            for t, h in d2.items():
                if t not in dn:
                    continue
                total = d1 + h
                cur = best.get(t)
                if cur is None or (total, h, c) < (cur[0], cur[2], cur[1]):
                    best[t] = (total, c, h, d1)
        for t in sorted(dn):
            d = direct.get(t)
            b = best.get(t)
            rows.append({
                "volume": lab, "dn_type": t,
                "dn_family": t.split("::")[0],
                "direct_layer": d,
                "two_leg_layer": b[0] if b else None,
                "best_clock": b[1] if b else None,
                "photo_to_clock_layer": b[3] if b else None,
                "clock_to_dn_layer": b[2] if b else None,
            })
        direct_dn = {t: direct[t] for t in dn if t in direct}
        direct_counts = Counter(direct_dn.values())
        two_counts = Counter(v[0] for v in best.values())
        for kind, ctr in (("direct", direct_counts), ("two_leg", two_counts)):
            for layer, n in sorted(ctr.items()):
                count_rows.append({"volume": lab, "kind": kind,
                                   "layer": layer, "dn_types": n})
        frame = pd.DataFrame([r for r in rows if r["volume"] == lab])
        for fam, sub in frame.groupby("dn_family"):
            dvals = [x for x in sub.direct_layer if pd.notna(x)]
            tvals = [x for x in sub.two_leg_layer if pd.notna(x)]
            summary_rows.append({
                "volume": lab, "dn_family": fam,
                "dn_types": len(sub),
                "direct_reached": len(dvals),
                "direct_median": (sorted(dvals)[len(dvals) // 2]
                                  if dvals else None),
                "direct_max": max(dvals) if dvals else None,
                "two_leg_reached": len(tvals),
                "two_leg_median": (sorted(tvals)[len(tvals) // 2]
                                   if tvals else None),
                "two_leg_max": max(tvals) if tvals else None,
                "two_leg_le6": sum(1 for x in tvals if x <= 6),
                "two_leg_gt6": sum(1 for x in tvals if x > 6),
                "two_leg_lt_direct": sum(
                    1 for r in sub.itertuples()
                    if pd.notna(r.direct_layer) and pd.notna(r.two_leg_layer)
                    and r.two_leg_layer < r.direct_layer),
                "direct_le6_two_leg_gt6": sum(
                    1 for r in sub.itertuples()
                    if pd.notna(r.direct_layer) and r.direct_layer <= 6
                    and pd.notna(r.two_leg_layer) and r.two_leg_layer > 6),
            })
        log(f"{lab}: direct {len(direct_dn)} DN / two-leg {len(best)} DN / "
            f"clocks {len(clocks)}; direct<=6 "
            f"{sum(1 for v in direct_dn.values() if v <= 6)}; "
            f"two-leg<=6 {sum(1 for v in best.values() if v[0] <= 6)}")
    types = pd.DataFrame(rows)
    counts = pd.DataFrame(count_rows)
    summary = pd.DataFrame(summary_rows)
    types.to_csv(LANE / "two_leg_layers.csv", index=False)
    counts.to_csv(LANE / "two_leg_layer_counts.csv", index=False)
    summary.to_csv(LANE / "two_leg_summary.csv", index=False)
    lines = [
        "",
        "## photo→clock → clock→DN vs direct photo→DN (6-hop cap)",
        "",
        "Same 1 % graph; DN terminal on the direct and clock→DN legs; clocks",
        "may relay in the photo→clock leg. Two-leg layer = min over clock c",
        "of d(photo→c) + d(c→DN).",
        "",
    ]
    for lab in SAFES:
        c = counts[(counts.volume == lab)]
        d = c[c.kind == "direct"]
        t = c[c.kind == "two_leg"]
        lines.append(
            f"- **{lab}**: direct L" + ", L".join(
                f"{int(r.layer)}={int(r.dn_types)}" for r in d.itertuples())
            + "; two-leg L" + ", L".join(
                f"{int(r.layer)}={int(r.dn_types)}" for r in t.itertuples()))
    lines += [
        "",
        "The 6-hop cap keeps all direct type-level DN reach in these data,",
        "but the two-leg composition exceeds 6 for some DN types; those are",
        "the clock-including routes a 6-hop direct cap would lose.",
        "Type-level composition only; bodyId realization remains the",
        "pathfinding check.",
        "",
    ]
    with (LANE / "README.md").open("a") as fh:
        fh.write("\n".join(lines))
    log("DONE")


if __name__ == "__main__":
    main()
