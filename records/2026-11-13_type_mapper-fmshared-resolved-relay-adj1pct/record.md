# 255 — FMshared resolved-relay routes at the 1 % edge adj-ratio gate  (2026-11-13)

**Question.** Two requests on one new page, both against
`data/clock-network-32types/FMshared_BANCsupported/clock_one_interlayer_resolved_relay_network.html`
(the original stays untouched):
1. a new version that shows **only edges with adj. ratio > 1 %**, with line
   opacity set by the adj-ratio band — **1–3 % 0.4, 3–5 % 0.7, >5 % 1.0**
   (the collapsed-hemisphere grammar this lane adopted on 2026-11-12);
2. then **prune the graph to the clock–clock connections with one intermediate
   node** — i.e. drop every hop whose partner hop failed the gate, so nothing
   dead is drawn.

**Script.** `analysis/255_fmshared_resolved_relay_adj1pct.py`. It imports
`149` and works from `149.shared_data()` → `149._hop_frame(rep_keys)` — the
strongest exact shared FAFB+MCNS one-interlayer path per clock pair, split
into its two hops. Each hop's adj. ratio is the same value the page's hover
prints as `Ratio (adj)`: the mean of FAFB's and MCNS's `connection_ratio_adj`
on that hop.

**Pruning rule (the final graph).** A connection is **clock → one relay →
clock**, so the prune is at the route level: a route is kept only when **both**
of its hops clear `ratio_adj > 0.01` (strict; no hop sits exactly at 1 %). The
edge frame is then rebuilt from the surviving routes with the same
`149._hop_frame` recipe, so every drawn edge serves at least one complete
connection and its hover values describe exactly the drawn routes. Filtering
hops singly (the first pass) left 48 edges / 50 nodes with dead half-routes —
relays whose other side had been gated — which is what this prune removes.

**Counts.** **19 of 65** routes (one per clock pair); **30 edges** (from 91);
**32 nodes** = **21 clock + 11 relay** (from 60 = 30 + 30). Support:
**22 solid** (BANC direct type edge at ≥3) / **8 dashed** (FM shared). Alpha
bands: **1–3 % 14 / 3–5 % 6 / >5 % 10**. NT hue: ACh 17 / Glut 12 /
unknown 1. Min drawn adj ratio **1.1665 %**. Every relay has in- and
out-degree ≥1 and every drawn edge sits on a kept route (gated).

**Clock types dropped overall** (present on the parent page, no surviving
two-hop route here): `5th-LNv`, `APDN3a`, `s-CPDN3a2`, `s-CPDN3ab1`,
`s-CPDN3c2`, `s-CPDN3d1`, `s-CPDN3d3`, `s-CPDN3e1`, `s-CPDN3e2`.

**Values that moved.** Three edges aggregate more than one route and lost the
gated one, so their hop-synapse mean rose; no adj ratio and no band moved:
`APDN3b→SMP202` 53.7 → 55.0, `APDN3c→SMP202` 41.2 → 46.5,
`SMP346→l-CPDN3` 20.75 → 27.5.

**Verification.** The script gates the run: page needles (`vpEdgeLegendHost`,
`Adj. ratio (1 % floor)`, the three band labels, NT and support legends),
embedded node set equal to the surviving endpoints, edge count equal to the
rebuilt frame, every edge a clock–relay hop, every embedded `ratio_adj >
0.01`, `edge_alpha ⊆ {0.4, 0.7, 1.0}`, explicit solid/dashed styles, and every
relay two-sided. Re-parsed the emitted page independently: 32 nodes (21 + 11)
/ 30 edges, alphas 14 / 6 / 10, styles 22 / 8, min adj 1.1665 %; the drawn
edge set is **set-equal** to the hops of the 19 kept routes. Headless Chrome
(CDP) opens it with no JS errors; status bar `32 nodes, 30 connections`; the
legend shows `Adj. ratio (1 % floor)`. The parent page's bytes are unchanged.

**Environment.** DROCAT `ba000de7`, branch `heads/v4.5.0`, **clean**.

**Outputs.**
- `data/clock-network-32types/FMshared_BANCsupported/clock_one_interlayer_resolved_relay_adj1pct_network.html`
- `.../clock_one_interlayer_resolved_relay_adj1pct_manifest.json` (sidecar;
  the folder's `manifest.json` stays `149`'s)
- `.../tables/16_resolved_relay_adj1pct_edges.csv` (30 rows: source, target,
  weight, ratio, ratio_adj, nt_type, adj_band, edge_alpha, edge_group,
  line_style)

**Docs.** Folder `README.md` (Files row + subsection), `ARTIFACT_INDEX.md`,
`docs/color_guide.md`, `records/README.md`.

**Reproduce.**

```bash
python analysis/255_fmshared_resolved_relay_adj1pct.py
```

**The 19 surviving routes** (hop adj. ratios, FAFB/MCNS mean):

| source | relay | target | hop 1 | hop 2 |
| --- | --- | --- | ---: | ---: |
| APDN3b | SMP202 | DN1pC | 1.80 % | 10.36 % |
| APDN3b | SMP202 | DN1pD | 1.80 % | 1.84 % |
| APDN3b | SMP202 | LPN | 1.80 % | 5.51 % |
| APDN3b | SMP202 | s-CPDN3c1 | 1.80 % | 1.17 % |
| APDN3c | SMP202 | DN1pD | 1.48 % | 1.84 % |
| APDN3c | SMP202 | DN1pE | 1.48 % | 5.44 % |
| APDN3c | SMP202 | s-CPDN3c1 | 1.48 % | 1.17 % |
| APDN3d | CL070a / CL070_a | APDN3d | 4.38 % | 5.28 % |
| DN1a | SLP368 | LNd_CRY- | 5.59 % | 3.20 % |
| DN1a | SMP529 | s-CPDN3bd1 | 1.77 % | 5.83 % |
| DN2 | CB1984 | DN1pE | 3.53 % | 1.68 % |
| LNd_CRY+ | LHPV6m1 | DN1a | 1.49 % | 2.12 % |
| LNd_CRY- | SMP346 | l-CPDN3 | 2.00 % | 1.37 % |
| l-CPDN3 | SMP529 | s-CPDN3cd1 | 5.23 % | 4.21 % |
| l-CPDN3 | cM08c / MeVC20 | l-LNv | 1.87 % | 11.95 % |
| s-CPDN3a1 | SMP517 / SMP518 | DN1pB | 3.82 % | 1.68 % |
| s-CPDN3d2 | SLP270 | APDN3c | 4.84 % | 1.95 % |
| s-LNv | CB1984 | DN1pE | 2.07 % | 1.68 % |
| s-LNv | CB2443 / SLP316 | DN1pA | 51.45 % | 8.71 % |
