#!/usr/bin/env python
"""229 — clock types ranked by intra-clock synapses and coverage.

Question
    Which clock types send the most synapses to other clock neurons, and
    which receive the most? Two synapse rankings, plus two coverage rankings
    (how many distinct clock types each type projects to / receives from).

Method
    `01_baseline_network_<volume>_type_edges.csv` holds every directed
    type-level clock→clock edge at the lane's **>=3 synapse** floor. For each
    volume the output total of a type is the sum of `weight` over its
    outgoing edges, and the input total is the sum over its incoming edges.
    The headline includes **all** intra-clock edges, including type→same-type
    edges (those are synapses onto other cells of the same type, not bodyId
    self-loops); `*_excl_same_type` columns and ranks give the alternative
    that drops them. Ranks are competition ranks (1 = most synapses; ties
    share the best rank), within volume. The combined rank is the rank of the
    three per-volume ranks' arithmetic mean (equal weight per volume); the
    summed-synapse rank is also reported but MCNS dominates the raw sum.

Outputs
    `data/clock-network-32types/intra_clock_rank/`
      tables/21_intra_clock_rank_by_dataset.csv
      tables/21_intra_clock_output_rank.csv
      tables/21_intra_clock_input_rank.csv
      tables/21_intra_clock_output_coverage_rank.csv
      tables/21_intra_clock_input_coverage_rank.csv
      figures/intra_clock_{output,input}_rank.{png,svg}
      figures/intra_clock_{output,input}_coverage_rank.{png,svg}
      README.md, manifest.json
    records/2026-11-05_type_mapper-clock-network-32types-intra-rank-v1/

Rule
    Read-only over the 32-type lane's `01` tables; no DROCAT query. Absolute
    synapse totals, not size-normalized; the per-type neuron count and
    per-neuron values ride along so a large-type effect is visible. BANC has
    no outgoing edge for l-LNv and no incoming edge for APDN3b or s-CPDN3d3
    at the >=3 floor; those types rank last with 0.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
sys.path.insert(0, str(Path(__file__).parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _clock_network_32types_support as cs  # noqa: E402

OUT = cs.DELIVERABLE / "intra_clock_rank"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
TYPES = list(cs.CLOCK_TYPES)
VOLUMES = (("FAFB", "flywire_FAFB_v783", "FAFB_n"),
           ("MCNS", "male-cns:v1.0", "MCNS_n"),
           ("BANC", "banc_v888", "BANC_n"))
DS = {lab: ds for lab, ds, _n in VOLUMES}
DATASET_COLOR = {"FAFB": "#F07310", "MCNS": "#536CA3", "BANC": "#579128"}
MEMBERS = be.PROJECT / "data" / "clock_validated_32types" / \
    "combined_32types_per-dataset.csv"


def log(*a):
    print(*a, flush=True)


def read_edges():
    out = {}
    for lab, ds, _n in VOLUMES:
        stem = cs.SAFE[ds]
        p = cs.TABLES / f"01_baseline_network_{stem}_type_edges.csv"
        if not p.is_file():
            cs.fail(f"missing type-edge table {p}")
        d = pd.read_csv(p, dtype={"type_pre": str, "type_post": str})
        d["weight"] = pd.to_numeric(d["weight"], errors="raise")
        if not (set(d["type_pre"]) | set(d["type_post"])) <= set(TYPES):
            cs.fail(f"{lab}: edge table carries labels outside the 32-type set")
        out[lab] = d
    return out


def neuron_counts():
    d = pd.read_csv(MEMBERS, dtype=str)
    if set(d["type32"]) != set(TYPES):
        cs.fail("membership table type set differs from the 32-type universe")
    out = {}
    for lab, _ds, col in VOLUMES:
        v = pd.to_numeric(d.set_index("type32")[col], errors="raise")
        if int(v.sum()) != cs.EXPECTED_NEURONS[DS[lab]]:
            cs.fail(f"{lab}: membership counts sum to {int(v.sum())}")
        out[lab] = v.astype(int)
    return out


def per_dataset(edges, ns):
    rows = []
    by_ds = {}
    for lab, _ds, _n in VOLUMES:
        d = edges[lab]
        same = d[d["type_pre"] == d["type_post"]]
        other = d[d["type_pre"] != d["type_post"]]
        total_out = d.groupby("type_pre")["weight"].sum()
        total_in = d.groupby("type_post")["weight"].sum()
        other_out = other.groupby("type_pre")["weight"].sum()
        other_in = other.groupby("type_post")["weight"].sum()
        out_partners = other.groupby("type_pre")["type_post"].nunique()
        in_partners = other.groupby("type_post")["type_pre"].nunique()
        same_w = same.groupby("type_pre")["weight"].sum()
        t = pd.DataFrame(index=pd.Index(TYPES, name="clock_type"))
        t["n_neurons"] = ns[lab].reindex(TYPES).astype(int)
        t["output_synapses"] = total_out.reindex(TYPES).fillna(0).astype(int)
        t["output_excl_same_type"] = other_out.reindex(TYPES).fillna(0).astype(int)
        t["output_partner_types"] = out_partners.reindex(TYPES).fillna(0).astype(int)
        t["input_synapses"] = total_in.reindex(TYPES).fillna(0).astype(int)
        t["input_excl_same_type"] = other_in.reindex(TYPES).fillna(0).astype(int)
        t["input_partner_types"] = in_partners.reindex(TYPES).fillna(0).astype(int)
        t["same_type_synapses"] = same_w.reindex(TYPES).fillna(0).astype(int)
        t["output_per_neuron"] = t["output_synapses"] / t["n_neurons"]
        t["input_per_neuron"] = t["input_synapses"] / t["n_neurons"]
        t["output_rank"] = t["output_synapses"].rank(
            ascending=False, method="min").astype(int)
        t["input_rank"] = t["input_synapses"].rank(
            ascending=False, method="min").astype(int)
        t["output_rank_excl_same_type"] = t["output_excl_same_type"].rank(
            ascending=False, method="min").astype(int)
        t["input_rank_excl_same_type"] = t["input_excl_same_type"].rank(
            ascending=False, method="min").astype(int)
        if t["output_synapses"].sum() != t["input_synapses"].sum():
            cs.fail(f"{lab}: output and input totals differ")
        if t["same_type_synapses"].sum() != int(same["weight"].sum()):
            cs.fail(f"{lab}: same-type totals differ")
        t = t.reset_index()
        t.insert(0, "dataset", lab)
        rows.append(t)
        by_ds[lab] = t
        log(f"[229] {lab}: {int(t['output_synapses'].sum())} intra-clock "
            f"synapses (same-type {int(t['same_type_synapses'].sum())})")
    long = pd.concat(rows, ignore_index=True)
    long = long.sort_values(["dataset", "output_rank", "clock_type"],
                            kind="mergesort")
    return by_ds, long


def combined(by_ds, direction):
    frames = []
    for lab, _ds, _n in VOLUMES:
        t = by_ds[lab].set_index("clock_type")
        f = pd.DataFrame({
            f"{lab}_rank": t[f"{direction}_rank"],
            f"{lab}_synapses": t[f"{direction}_synapses"],
            f"{lab}_partner_types": t[f"{direction}_partner_types"]})
        frames.append(f)
    c = pd.concat(frames, axis=1).loc[TYPES]
    ranks = c[[f"{lab}_rank" for lab, _d, _n in VOLUMES]]
    c["mean_rank"] = ranks.mean(axis=1)
    c["combined_rank"] = c["mean_rank"].rank(
        ascending=True, method="min").astype(int)
    c["volumes_in_top5"] = (ranks <= 5).sum(axis=1).astype(int)
    c["volumes_in_top10"] = (ranks <= 10).sum(axis=1).astype(int)
    c["summed_synapses"] = c[[f"{lab}_synapses"
                              for lab, _d, _n in VOLUMES]].sum(axis=1)
    c["rank_summed_synapses"] = c["summed_synapses"].rank(
        ascending=False, method="min").astype(int)
    c["mean_rank_excl_same_type"] = pd.concat(
        [by_ds[lab].set_index("clock_type")[
            f"{direction}_rank_excl_same_type"] for lab, _d, _n in VOLUMES],
        axis=1).mean(axis=1)
    c = c.reset_index()
    c = c.sort_values(["combined_rank", "mean_rank", "clock_type"],
                      kind="mergesort")
    return c


def partner_lists(edges):
    out = {}
    for lab, _ds, _n in VOLUMES:
        d = edges[lab]
        d = d[d["type_pre"] != d["type_post"]]
        out[lab] = {
            "output": {t: sorted(set(g["type_post"]))
                       for t, g in d.groupby("type_pre")},
            "input": {t: sorted(set(g["type_pre"]))
                      for t, g in d.groupby("type_post")}}
    return out


def coverage(by_ds, partners, direction):
    frames = []
    for lab, _ds, _n in VOLUMES:
        t = by_ds[lab].set_index("clock_type")
        counts = t[f"{direction}_partner_types"]
        frames.append(pd.DataFrame({
            f"{lab}_coverage": counts,
            f"{lab}_coverage_rank": counts.rank(
                ascending=False, method="min").astype(int)}))
    c = pd.concat(frames, axis=1).loc[TYPES]
    cols = [f"{lab}_coverage" for lab, _d, _n in VOLUMES]
    c["mean_coverage"] = c[cols].mean(axis=1).round(2)
    c["combined_rank"] = c["mean_coverage"].rank(
        ascending=False, method="min").astype(int)
    ranks = c[[f"{lab}_coverage_rank" for lab, _d, _n in VOLUMES]]
    c["volumes_in_top5"] = (ranks <= 5).sum(axis=1).astype(int)
    c["volumes_in_top10"] = (ranks <= 10).sum(axis=1).astype(int)
    c["union_coverage"] = [
        len(set().union(*[set(partners[lab][direction].get(t, []))
                          for lab, _d, _n in VOLUMES]))
        for t in c.index]
    for lab, _d, _n in VOLUMES:
        c[f"{lab}_partners"] = [
            ";".join(partners[lab][direction].get(t, [])) for t in c.index]
    c = c.reset_index()
    c = c.sort_values(["combined_rank", "mean_coverage", "clock_type"],
                      ascending=[True, False, True], kind="mergesort")
    return c


def coverage_figure(table, direction):
    label = "output" if direction == "output" else "input"
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    fig, ax = plt.subplots(figsize=(8.6, 10.2))
    y = np.arange(len(table))
    for i, (_, r) in enumerate(table.iterrows()):
        vals = [r[f"{lab}_coverage"] for lab, _d, _n in VOLUMES]
        ax.plot([min(vals), max(vals)], [i, i], color="#d9d9d9",
                lw=1.1, solid_capstyle="round", zorder=1)
        for lab, _d, _n in VOLUMES:
            ax.scatter([r[f"{lab}_coverage"]], [i], s=46,
                       color=DATASET_COLOR[lab], edgecolors="none",
                       zorder=3)
        ax.scatter([r["mean_coverage"]], [i], s=30, marker="D",
                   facecolors="white", edgecolors="#222222",
                   linewidths=0.9, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels(table["clock_type"], fontsize=8.6)
    ax.invert_yaxis()
    ax.set_xlim(-0.6, 31.6)
    ax.set_ylim(len(table) - 0.4, -0.6)
    ax.set_xticks([0, 5, 10, 15, 20, 25, 30])
    ax.set_xlabel(f"distinct clock types covered by intra-clock {label} "
                  f"edges (max 31)", fontsize=9.5)
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(width=0.8, length=3)
    ax.set_title(
        f"Clock types ranked by intra-clock {label} coverage",
        fontsize=12.5, fontweight="bold", loc="left", pad=26)
    ax.text(0.0, 1.012,
            "distinct partner types with a direct ≥3-synapse edge; "
            "dots = per volume, diamond = mean",
            transform=ax.transAxes, fontsize=8.8, color="#444444",
            ha="left", va="bottom")
    handles = [plt.Line2D([], [], marker="o", ls="", markersize=6,
                          markerfacecolor=DATASET_COLOR[lab],
                          markeredgecolor="none", label=lab)
               for lab, _d, _n in VOLUMES]
    handles.append(plt.Line2D([], [], marker="D", ls="", markersize=5,
                              markerfacecolor="white",
                              markeredgecolor="#222222", label="mean"))
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=9,
              ncol=2, handletextpad=0.4, columnspacing=1.2,
              borderaxespad=0.4)
    fig.tight_layout()
    png = FIGURES / f"intra_clock_{label}_coverage_rank.png"
    svg = FIGURES / f"intra_clock_{label}_coverage_rank.svg"
    fig.savefig(png, dpi=300, bbox_inches="tight", transparent=True)
    fig.savefig(svg, bbox_inches="tight", transparent=True)
    plt.close(fig)
    return png, svg


def rank_figure(table, direction):
    label = "output" if direction == "output" else "input"
    mpl.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.family": "Arial",
        "axes.linewidth": 0.8,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
    })
    fig, ax = plt.subplots(figsize=(8.6, 10.2))
    y = np.arange(len(table))
    for i, (_, r) in enumerate(table.iterrows()):
        ranks = [r[f"{lab}_rank"] for lab, _d, _n in VOLUMES]
        ax.plot([min(ranks), max(ranks)], [i, i], color="#d9d9d9",
                lw=1.1, solid_capstyle="round", zorder=1)
        for lab, _d, _n in VOLUMES:
            ax.scatter([r[f"{lab}_rank"]], [i], s=46,
                       color=DATASET_COLOR[lab], edgecolors="none",
                       zorder=3)
        ax.scatter([r["mean_rank"]], [i], s=30, marker="D",
                   facecolors="white", edgecolors="#222222",
                   linewidths=0.9, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels(table["clock_type"], fontsize=8.6)
    ax.invert_yaxis()
    ax.set_xlim(0.5, 32.5)
    ax.set_ylim(len(table) - 0.4, -0.6)
    ax.set_xticks([1, 5, 10, 15, 20, 25, 30, 32])
    ax.set_xlabel(f"rank by intra-clock {label} synapses "
                  f"(1 = most; n = {len(table)} clock types)", fontsize=9.5)
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(width=0.8, length=3)
    ax.set_title(
        f"Clock types ranked by intra-clock {label} synapses",
        fontsize=12.5, fontweight="bold", loc="left", pad=26)
    ax.text(0.0, 1.012,
            "direct clock→clock edges at ≥3 synapses; rank 1 = most; "
            "dots = per volume, diamond = mean rank",
            transform=ax.transAxes, fontsize=8.8, color="#444444",
            ha="left", va="bottom")
    handles = [plt.Line2D([], [], marker="o", ls="", markersize=6,
                          markerfacecolor=DATASET_COLOR[lab],
                          markeredgecolor="none", label=lab)
               for lab, _d, _n in VOLUMES]
    handles.append(plt.Line2D([], [], marker="D", ls="", markersize=5,
                              markerfacecolor="white",
                              markeredgecolor="#222222", label="mean"))
    ax.legend(handles=handles, loc="lower left", frameon=False, fontsize=9,
              ncol=2, handletextpad=0.4, columnspacing=1.2,
              borderaxespad=0.4)
    fig.tight_layout()
    png = FIGURES / f"intra_clock_{label}_rank.png"
    svg = FIGURES / f"intra_clock_{label}_rank.svg"
    fig.savefig(png, dpi=300, bbox_inches="tight", transparent=True)
    fig.savefig(svg, bbox_inches="tight", transparent=True)
    plt.close(fig)
    return png, svg


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    log(f"[229] intra-clock synapse ranks — "
        f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S}")
    edges = read_edges()
    ns = neuron_counts()
    by_ds, long = per_dataset(edges, ns)
    out_tab = combined(by_ds, "output")
    in_tab = combined(by_ds, "input")
    partners = partner_lists(edges)
    out_cov = coverage(by_ds, partners, "output")
    in_cov = coverage(by_ds, partners, "input")
    long.to_csv(TABLES / "21_intra_clock_rank_by_dataset.csv", index=False)
    out_tab.to_csv(TABLES / "21_intra_clock_output_rank.csv", index=False)
    in_tab.to_csv(TABLES / "21_intra_clock_input_rank.csv", index=False)
    out_cov.to_csv(TABLES / "21_intra_clock_output_coverage_rank.csv",
                   index=False)
    in_cov.to_csv(TABLES / "21_intra_clock_input_coverage_rank.csv",
                  index=False)
    out_png, out_svg = rank_figure(out_tab, "output")
    in_png, in_svg = rank_figure(in_tab, "input")
    out_cov_png, out_cov_svg = coverage_figure(out_cov, "output")
    in_cov_png, in_cov_svg = coverage_figure(in_cov, "input")

    def top(tab, n=5):
        return [
            {"rank": int(r["combined_rank"]), "clock_type": r["clock_type"],
             "mean_rank": round(float(r["mean_rank"]), 2),
             "FAFB": int(r["FAFB_synapses"]),
             "MCNS": int(r["MCNS_synapses"]),
             "BANC": int(r["BANC_synapses"])}
            for _, r in tab[tab["combined_rank"] <= n].iterrows()]

    def cov_top(tab, n=5):
        return [
            {"rank": int(r["combined_rank"]), "clock_type": r["clock_type"],
             "mean_coverage": float(r["mean_coverage"]),
             "union_coverage": int(r["union_coverage"]),
             "FAFB": int(r["FAFB_coverage"]),
             "MCNS": int(r["MCNS_coverage"]),
             "BANC": int(r["BANC_coverage"])}
            for _, r in tab[tab["combined_rank"] <= n].iterrows()]

    sources = {}
    for lab, ds, _n in VOLUMES:
        p = cs.TABLES / f"01_baseline_network_{cs.SAFE[ds]}_type_edges.csv"
        sources[lab] = {"path": str(p.relative_to(be.PROJECT)),
                        "bytes": p.stat().st_size,
                        "sha256": cs.sha256(p)}
    manifest = {
        "script": "analysis/229_intra_clock_synapse_rank.py",
        "operation": "229 — clock types ranked by intra-clock synapses "
                     "and coverage",
        "source": sources,
        "membership": {"path": str(MEMBERS.relative_to(be.PROJECT)),
                       "sha256": cs.sha256(MEMBERS)},
        "floor": 3,
        "definition": {
            "output": "sum of edge weight over type_pre = clock type",
            "input": "sum of edge weight over type_post = clock type",
            "same_type": "type→same-type edges are included in the headline; "
                         "*_excl_same_type columns and ranks drop them",
            "rank": "competition rank within volume, 1 = most",
            "combined_rank": "rank of the mean of the three per-volume ranks",
            "summed_synapses": "all-volume raw sum; MCNS dominates the total",
            "coverage": "distinct other clock types with a ≥3-synapse edge; "
                        "same-type is not a partner; combined rank = rank of "
                        "the mean per-volume coverage; union_coverage = the "
                        "partner types covered in at least one volume",
        },
        "totals": {lab: {
            "intra_clock_synapses": int(by_ds[lab]["output_synapses"].sum()),
            "same_type_synapses": int(by_ds[lab]["same_type_synapses"].sum()),
            "neurons": int(by_ds[lab]["n_neurons"].sum())}
            for lab, _ds, _n in VOLUMES},
        "top5": {"output": top(out_tab), "input": top(in_tab),
                 "output_coverage": cov_top(out_cov),
                 "input_coverage": cov_top(in_cov)},
        "tables": {
            "by_dataset": str((TABLES / "21_intra_clock_rank_by_dataset.csv")
                              .relative_to(be.PROJECT)),
            "output_rank": str((TABLES / "21_intra_clock_output_rank.csv")
                               .relative_to(be.PROJECT)),
            "input_rank": str((TABLES / "21_intra_clock_input_rank.csv")
                              .relative_to(be.PROJECT)),
            "output_coverage": str(
                (TABLES / "21_intra_clock_output_coverage_rank.csv")
                .relative_to(be.PROJECT)),
            "input_coverage": str(
                (TABLES / "21_intra_clock_input_coverage_rank.csv")
                .relative_to(be.PROJECT))},
        "figures": {
            "output": {p.suffix[1:]: {"path": str(p.relative_to(be.PROJECT)),
                                      "bytes": p.stat().st_size,
                                      "sha256": cs.sha256(p)}
                       for p in (out_png, out_svg)},
            "input": {p.suffix[1:]: {"path": str(p.relative_to(be.PROJECT)),
                                     "bytes": p.stat().st_size,
                                     "sha256": cs.sha256(p)}
                      for p in (in_png, in_svg)},
            "output_coverage": {
                p.suffix[1:]: {"path": str(p.relative_to(be.PROJECT)),
                               "bytes": p.stat().st_size,
                               "sha256": cs.sha256(p)}
                for p in (out_cov_png, out_cov_svg)},
            "input_coverage": {
                p.suffix[1:]: {"path": str(p.relative_to(be.PROJECT)),
                               "bytes": p.stat().st_size,
                               "sha256": cs.sha256(p)}
                for p in (in_cov_png, in_cov_svg)}},
        "rcparams": {"svg.fonttype": "none", "pdf.fonttype": 42,
                     "font.family": "Arial"},
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    def fmt_top(tab):
        return "; ".join(f"{r['clock_type']} ({r['FAFB']}/"
                         f"{r['MCNS']}/{r['BANC']})" for r in top(tab, 5))

    def fmt_cov(tab):
        return "; ".join(f"{r['clock_type']} ({r['FAFB']}/"
                         f"{r['MCNS']}/{r['BANC']}; union "
                         f"{r['union_coverage']})" for r in cov_top(tab, 5))

    totals_text = (
        f"FAFB {int(by_ds['FAFB']['output_synapses'].sum())} "
        f"({int(by_ds['FAFB']['same_type_synapses'].sum())}), "
        f"MCNS {int(by_ds['MCNS']['output_synapses'].sum())} "
        f"({int(by_ds['MCNS']['same_type_synapses'].sum())}), "
        f"BANC {int(by_ds['BANC']['output_synapses'].sum())} "
        f"({int(by_ds['BANC']['same_type_synapses'].sum())})")

    readme = f"""# `intra_clock_rank` — clock types by intra-clock synapses and coverage

Four rankings over the 32 canonical clock types, from the direct
clock→clock type edges of [`../tables/01_baseline_network_*_type_edges.csv`](../tables/):

- **Output** = all synapses a type sends to clock neurons.
- **Input** = all synapses a type receives from clock neurons.
- **Output coverage** = number of distinct clock types it projects to.
- **Input coverage** = number of distinct clock types that project to it.

Edges are the lane's **≥3 synapse** direct network, all three volumes. The
headline includes type→same-type edges (synapses onto other cells of the same
type); the `*_excl_same_type` columns and ranks drop them. Ranks are
competition ranks within volume (1 = most); the combined rank is the rank of
the three per-volume ranks' mean. Totals are absolute, not size-normalized —
`n_neurons` and `*_per_neuron` ride along.

**Top 5 — output** (FAFB/MCNS/BANC synapses): {fmt_top(out_tab)}.

**Top 5 — input** (FAFB/MCNS/BANC synapses): {fmt_top(in_tab)}.

**Top 5 — output coverage** (FAFB/MCNS/BANC types; union over volumes):
{fmt_cov(out_cov)}.

**Top 5 — input coverage** (FAFB/MCNS/BANC types; union over volumes):
{fmt_cov(in_cov)}.

Per-volume intra-clock totals (same-type in brackets): {totals_text}.

`*_partner_types` / coverage counts distinct **other** clock types; a
same-type edge is not counted as a partner. Coverage ranks are competition
ranks on the count (ties share the best rank); the combined coverage rank is
the rank of the mean count, and `union_coverage` counts partner types covered
in at least one volume.

## Files

- `tables/21_intra_clock_rank_by_dataset.csv` — 96 rows, both directions and
  both definitions per volume.
- `tables/21_intra_clock_output_rank.csv` — 32 rows, combined output order.
- `tables/21_intra_clock_input_rank.csv` — 32 rows, combined input order.
- `tables/21_intra_clock_output_coverage_rank.csv` — 32 rows, output coverage
  order, with per-volume counts, ranks, partner lists and union coverage.
- `tables/21_intra_clock_input_coverage_rank.csv` — 32 rows, input coverage
  order, same columns.
- `figures/intra_clock_{{output,input}}_rank.{{png,svg}}` — synapse-rank dot
  plots; dots = volumes, diamond = mean rank.
- `figures/intra_clock_{{output,input}}_coverage_rank.{{png,svg}}` —
  coverage dot plots; dots = per-volume type counts, diamond = mean count.
  PPT-safe SVG (editable Arial text, transparent background).

## Caveats

BANC has no outgoing intra-clock edge for **l-LNv** and no incoming edge for
**APDN3b** or **s-CPDN3d3** at ≥3; those types rank last with 0. The summed
all-volume synapse rank is dominated by MCNS (the largest intra-clock total)
and is reported for reference only. A large type can rank high from its cell
count alone; use the per-neuron columns for the size-controlled view.
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")

    topic = "type_mapper-clock-network-32types-intra-rank-v1"
    record = be.new_record(topic)
    be.write_provenance(record)
    lines = [
        "# 229 — clock types ranked by intra-clock synapses and coverage",
        "",
        "**Question.** Which clock types project most to other clock neurons, "
        "and which receive the most clock input? Which types reach the most "
        "distinct clock types in each direction?",
        "",
        "**Method.** Read the 32-type lane's `01_baseline_network_*_type_edges.csv` "
        "(direct clock→clock type edges, ≥3 synapses) for FAFB, MCNS and BANC. "
        "Output of a type = sum of edge weights with `type_pre` = type; input = "
        "sum with `type_post` = type. Coverage = number of distinct other clock "
        "types with an edge in that direction (same-type excluded). Same-type "
        "edges are included in the synapse headline (they target other cells "
        "of the same type); `*_excl_same_type` columns/ranks drop them. "
        "Competition ranks per volume; combined rank = rank of the mean of the "
        "three per-volume ranks (coverage: rank of the mean count). No DROCAT "
        "query; per-type neuron counts from "
        "`combined_32types_per-dataset.csv`.",
        "",
        f"**Top 5 output** (FAFB/MCNS/BANC synapses): {fmt_top(out_tab)}.",
        "",
        f"**Top 5 input** (FAFB/MCNS/BANC synapses): {fmt_top(in_tab)}.",
        "",
        f"**Top 5 output coverage** (FAFB/MCNS/BANC types; union): "
        f"{fmt_cov(out_cov)}.",
        "",
        f"**Top 5 input coverage** (FAFB/MCNS/BANC types; union): "
        f"{fmt_cov(in_cov)}.",
        "",
        f"**Counts.** Intra-clock synapses (same-type in brackets): FAFB "
        f"{int(by_ds['FAFB']['output_synapses'].sum())} "
        f"({int(by_ds['FAFB']['same_type_synapses'].sum())}), MCNS "
        f"{int(by_ds['MCNS']['output_synapses'].sum())} "
        f"({int(by_ds['MCNS']['same_type_synapses'].sum())}), BANC "
        f"{int(by_ds['BANC']['output_synapses'].sum())} "
        f"({int(by_ds['BANC']['same_type_synapses'].sum())}).",
        "",
        "**Outputs.** `data/clock-network-32types/intra_clock_rank/`: five "
        "tables, four PNG + four PPT-safe SVG rank/coverage figures, "
        "`README.md`, `manifest.json`.",
        "",
        "**Caveats.** Absolute totals, not size-normalized (`n_neurons` and "
        "`*_per_neuron` are provided). BANC's l-LNv has no outgoing and "
        "APDN3b / s-CPDN3d3 no incoming intra-clock edge at ≥3, so they rank "
        "last with 0. Coverage counts distinct other types only and is tied "
        "often; the combined coverage rank uses the mean count. The naive "
        "all-volume sum favours MCNS, the largest intra-clock total; the "
        "combined rank weights volumes equally.",
    ]
    (record / "record.md").write_text("\n".join(lines) + "\n",
                                      encoding="utf-8")
    for p in (out_png, out_svg, in_png, in_svg,
              out_cov_png, out_cov_svg, in_cov_png, in_cov_svg):
        log(f"[229] wrote {p.relative_to(be.PROJECT)}")
    log(f"[229] record {record.relative_to(be.PROJECT)}")
    log("[229] DONE")


if __name__ == "__main__":
    main()
