#!/usr/bin/env python
"""152 — FMshared hemisphere networks at the 1 % adjusted-ratio gate.

Question
    Which FAFB∧MCNS shared mirror pairs survive a **pair adjusted-ratio
    >= 1 %** gate in both hemispheres, and what do the ipsi and contra
    networks look like at that gate?

Method
    `149`'s FMshared hemisphere tables (`12_fm_hemisphere_{ipsi,contra}.csv`)
    hold one row per mirror-collapsed clock pair: `ratio_adj` is the mean of
    the FAFB and MCNS pair-level adjusted ratio (itself the mean over the
    two mirror directions). A pair is kept when that mean is **>= 0.01**;
    BANC support is the conserved BANC mirror pair from
    `12_hemisphere_*_banc_v888.csv` (the same class the unfiltered pages
    draw). Edge colour = support class, edge opacity = the pair's adjusted
    ratio band (`151`'s ladder): 1–5 % 0.3, 5–10 % 0.6, >10 % 1.0.

Outputs
    `data/clock-network-32types/FMshared_BANCsupported/adj1pct/hemisphere/`
      clock_hemisphere_ipsi_FMshared_adj1pct_network.html
      clock_hemisphere_contra_FMshared_adj1pct_network.html
      tables/17_adj1pct_hemisphere_{ipsi,contra}.csv
      manifest.json, README.md
    records/2026-10-31_type_mapper-clock-network-32types-fmshared-hemi-adj1pct-v1/
    (folder renamed 2026-11-11: the set now lives under
    `FMshared_BANCsupported/`; the record's own date is unchanged).

Rule
    This is a **new variant**, additive to the unfiltered per-volume pages in
    `../../` (140 ipsi / 43 contra edges). The 32-node universe stays whole
    and both pages keep `149`'s saved 32-node layout, so nodes with no
    surviving edge are drawn isolated. The gate is on the pair-level mean
    adjusted ratio, not on a path's `min_ratio_adj` (`151`'s one-interlayer
    gate).
"""
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
sys.path.insert(0, str(Path(__file__).parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _clock_network_32types_support as cs  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m149 = _load("m149", "149_clock_32types_fmshared.py")
m151 = _load("m151", "151_clock_32types_fmshared_adj1pct.py")

OUT = cs.DELIVERABLE / "FMshared_BANCsupported" / "adj1pct" / "hemisphere"
TABLES = OUT / "tables"
FM_TABLES = cs.DELIVERABLE / "FMshared_BANCsupported" / "tables"
GATE = 0.01
TYPE32 = list(cs.CLOCK_TYPES)


def log(*a):
    print(*a, flush=True)


def hemi_frame(cls):
    d = pd.read_csv(FM_TABLES / f"12_fm_hemisphere_{cls}.csv",
                    dtype={"base_pre": str, "base_post": str})
    for col in ("weight", "ratio", "ratio_adj"):
        d[col] = pd.to_numeric(d[col], errors="raise")
    d = d[d["ratio_adj"] >= GATE].copy()
    if d.empty:
        cs.fail(f"{cls}: no pair clears the adjusted-ratio >=1% gate")
    bands = [m151.adj_band(float(x)) for x in d["ratio_adj"]]
    d["edge_alpha"] = [b[0] for b in bands]
    d["adj_band"] = [b[1] for b in bands]
    return d.reset_index(drop=True)


def preserved_layout(cls):
    p = (cs.PROCESSED_RUNS / "layouts_32"
         / "clock_hemisphere_32node_layout.json")
    if not p.is_file():
        cs.fail(f"missing saved 32-node layout {p}")
    return json.loads(p.read_text(encoding="utf-8"))["nodes"]


def adj_legend():
    return [m149.support_legend()[0], m151.strength_legend()]


def render(cls, d):
    banc_w = m149._banc_hemi_weights()[cls]
    rows, labels = [], {}
    for r in d.itertuples():
        rows.append({
            "source": r.base_pre, "target": r.base_post,
            "weight": float(r.weight), "ratio": float(r.ratio),
            "ratio_adj": float(r.ratio_adj), "support": r.support,
            "banc_supported": int(r.banc_supported),
            "fafb_weight": float(r.fafb_weight),
            "mcns_weight": float(r.mcns_weight),
            "direction": r.support,
            "color": m149.CLASSES[r.support],
            "arrow_color": m149.CLASSES[r.support],
            "edge_alpha": float(r.edge_alpha), "adj_band": r.adj_band,
            "edge_group": r.support})
        lab = m149._ds_labels(r, banc_w)
        lab["Adj. ratio (F+M mean)"] = f"{100 * float(r.ratio_adj):.1f}%"
        lab["Adj. band"] = r.adj_band
        labels[(r.base_pre, r.base_post)] = lab
    df = m149._edge_frame(rows)
    page = m149.render_network(
        df, TYPE32, m149.palette32(), {t: t for t in TYPE32},
        f"clock_hemisphere_{cls}_FMshared_adj1pct",
        "Synapse strength (FAFB+MCNS mean)",
        "FMshared mirror pairs with pair adjusted ratio >=1% (FAFB+MCNS "
        "mean); green = BANC supported, orange = FAFB+MCNS only. Opacity = "
        "mean adjusted-ratio band (1–5% 0.3, 5–10% 0.6, >10% 1.0).",
        hemi=False, preserved_layout=preserved_layout(cls),
        edge_labels=labels, legend=adj_legend(),
        legend_needles=("Mean adjusted ratio",), out=OUT)
    html = (be.PROJECT / page).read_text(encoding="utf-8")
    flat = html.replace("\\u2013", "–").replace("\\u003e", ">")
    for needle in ("Mean adjusted ratio", "1–5% (30%)", "5–10% (60%)",
                   ">10% (100%)"):
        if needle not in flat:
            cs.fail(f"{page}: page lacks {needle!r}")
    return page, df, len(set(d["base_pre"]) | set(d["base_post"]))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    log(f"[152] FMshared hemisphere networks at adj >=1% — "
        f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S}")
    counts, figures, tables = {}, {}, {}
    for cls in ("ipsi", "contra"):
        d = hemi_frame(cls)
        page, df, used = render(cls, d)
        tbl = df[["source", "target", "support", "banc_supported", "weight",
                  "fafb_weight", "mcns_weight", "ratio", "ratio_adj",
                  "edge_alpha", "adj_band"]].copy()
        tpath = TABLES / f"17_adj1pct_hemisphere_{cls}.csv"
        tbl.to_csv(tpath, index=False)
        support = Counter(df["edge_group"])
        bands = Counter(df["adj_band"])
        counts[cls] = {
            "edges": len(df), "nodes_drawn": len(TYPE32),
            "nodes_with_edges": used,
            "support": dict(support), "adj_bands": dict(bands),
            "adj_range": [float(df["ratio_adj"].min()),
                          float(df["ratio_adj"].max())]}
        figures[cls] = page
        tables[cls] = str(tpath.relative_to(be.PROJECT))
        log(f"[152] {cls}: {len(df)} edges / {used} connecting nodes; "
            f"support {dict(support)}; bands {dict(bands)}")

    manifest = {
        "script": "analysis/152_clock_32types_fmshared_hemi_adj1pct.py",
        "operation": "152 — FMshared hemisphere networks at pair adj >=1%",
        "gate": {"pair_ratio_adj": GATE, "strict": False,
                 "basis": "table 12_fm_hemisphere_*: mean of FAFB and MCNS "
                          "pair-level adjusted ratio, itself averaged over "
                          "the two mirror directions"},
        "support": "conserved BANC mirror pair "
                   "(12_hemisphere_*_banc_v888.csv)",
        "alpha_bands": {label: alpha for _u, alpha, label in m151.ADJ_BINS},
        "layouts": {
            "ipsi": "data/processed/clock_network_32types/layouts_32/"
                    "clock_hemisphere_32node_layout.json (saved positions)",
            "contra": "data/processed/clock_network_32types/layouts_32/"
                      "clock_hemisphere_32node_layout.json (same saved "
                      "positions, for ipsi/contra comparison)"},
        "counts": counts,
        "figures": figures,
        "tables": tables,
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    def line(cls):
        c = counts[cls]
        return (f"**{cls}:** {c['edges']} edges / {c['nodes_drawn']} nodes "
                f"drawn ({c['nodes_with_edges']} with a surviving edge); "
                f"{c['support'].get('BANC supported', 0)} BANC supported / "
                f"{c['support'].get('FAFB+MCNS only', 0)} FAFB+MCNS only; "
                f"bands 1–5 % {c['adj_bands'].get('1–5%', 0)} / "
                f"5–10 % {c['adj_bands'].get('5–10%', 0)} / "
                f">10 % {c['adj_bands'].get('>10%', 0)}; "
                f"adj {100 * c['adj_range'][0]:.2f}–"
                f"{100 * c['adj_range'][1]:.2f} %")

    readme = f"""# `FMshared_BANCsupported/adj1pct/hemisphere` — 1 % adjusted-ratio hemisphere variants

Two new versions of the unfiltered per-volume hemisphere networks in `../../`,
built from the same FAFB∧MCNS shared mirror pairs and thresholded at the
**pair-level mean adjusted ratio >= 1 %**.

- **Gate:** `ratio_adj >= 0.01` in `12_fm_hemisphere_{{ipsi,contra}}.csv`
  (mean of FAFB and MCNS pair-level adjusted ratio; each volume's value is
  itself the mean over the two mirror directions).
- **Support / colour:** green = BANC supported (conserved BANC mirror pair),
  orange = FAFB+MCNS only.
- **Opacity:** mean adjusted-ratio band — 1–5 % 0.3, 5–10 % 0.6, >10 % 1.0.
- **Nodes:** the whole 32-type universe is drawn on both pages, keeping
  `149`'s saved 32-node layout, so types with no surviving edge appear
  isolated (and the ipsi/contra pages share node positions).

{line("ipsi")}

{line("contra")}

Hover carries each volume's pair weight and the pair's adjusted ratio. These
pages are additive to `../../clock_hemisphere_{{ipsi,contra}}_FMshared_all_network.html`
(140 / 43 edges, synapse-strength opacity), which keep their own encoding.
Tables: `tables/17_adj1pct_hemisphere_{{ipsi,contra}}.csv`.
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")

    topic = ("type_mapper-clock-network-32types-fmshared-hemi-adj1pct-v1")
    record = be.new_record(topic)
    be.write_provenance(record)
    lines = [
        "# 152 — FMshared hemisphere networks at the 1 % adjusted-ratio gate",
        "",
        "**Question.** Which FAFB∧MCNS shared mirror pairs clear a "
        "pair-level adjusted-ratio >=1 % gate, and what are the ipsi and "
        "contra networks at that gate?",
        "",
        "**Method.** `149`'s `12_fm_hemisphere_{ipsi,contra}.csv` rows "
        "(mirror-collapsed clock pairs; `ratio_adj` = mean of the FAFB and "
        "MCNS pair-level adjusted ratios) filtered at `ratio_adj >= 0.01`. "
        "BANC support = the conserved BANC mirror pair from "
        "`12_hemisphere_*_banc_v888.csv`. Colour = support class; opacity "
        "= adjusted-ratio band (1–5 % 0.3, 5–10 % 0.6, >10 % 1.0), reusing "
        "`151`'s ladder. Rendered through `149.render_network()` with "
        "`149`'s 32-type node fills and the saved 32-node layout.",
        "",
        f"**Counts.** {line('ipsi')}.",
        "",
        f"{line('contra')}.",
        "",
        "**Outputs.** "
        "`data/clock-network-32types/FMshared_BANCsupported/adj1pct/hemisphere/`: "
        "`clock_hemisphere_{ipsi,contra}_FMshared_adj1pct_network.html`, "
        "`tables/17_adj1pct_hemisphere_{ipsi,contra}.csv`, `manifest.json`, "
        "`README.md`.",
        "",
        "**Caveats.** The gate is pair-level (mean adjusted ratio), not "
        "path-level (`151` uses a path's `min_ratio_adj > 1 %`). The whole "
        "32-type universe is drawn on the saved 32-node layout, so isolated "
        "nodes remain visible; `nodes_with_edges` counts only types carrying "
        "a surviving edge. Additive: the unfiltered per-volume pages keep "
        "their 140 / 43 edges.",
    ]
    (record / "record.md").write_text("\n".join(lines) + "\n",
                                      encoding="utf-8")
    for cls, page in figures.items():
        log(f"[152] wrote {page}")
    log(f"[152] record {record.relative_to(be.PROJECT)}")
    log("[152] DONE")


if __name__ == "__main__":
    main()
