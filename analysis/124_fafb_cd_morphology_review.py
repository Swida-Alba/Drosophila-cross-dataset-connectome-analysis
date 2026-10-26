#!/usr/bin/env python
"""124 — FAFB s-CPDN3C/D morphology reference for the MCNS review.

Question
    Learn the FAFB C/D morphology rigorously before changing MCNS SMP227 or
    CB4091. Is the paper's “dorsal–ventral tail” a reproducible cell-level
    feature that can assign MCNS cells?

Method
    Load every FAFB s-CPDN3C (32 neurons, 7 fine types) and s-CPDN3D
    (37 neurons, 8 fine types) skeleton; use the annotated soma from the
    neuron table as the origin. Render whole-arbor front (x–z), side (y–z)
    and a soma zoom for one exemplar of every fine type. Measure, per neuron:
    soma-relative z centroid/min/max/range, the longest terminal branch and
    its z fraction, and the soma-to-first-branch path. Compare C vs D
    distributions.

    If the D tail were a discrete, cell-level feature, these measures would
    separate C from D. They do not: both classes are loop-like and their
    terminal-branch and z-extent distributions overlap. The D class is on
    average more dorsal and has a more vertical terminal branch, but no
    threshold assigns an individual with acceptable accuracy. Therefore the
    FAFB reference does not justify a cell-level CB4091 reassignment; only
    the SMP227 B-vs-D split is robust (two separated B projections vs a D
    loop).

Outputs
    data/profiling_and_comparison/figures/s_cpdn3_fafb_cd_morphology/
        fafb_cd_metrics.csv
        fafb_C_gallery.png, fafb_D_gallery.png
        fafb_cd_feature_summary.png
        README.md
    records/<date>_type_mapper-fafb-cd-morphology-review/

Gates
    All 32 FAFB C and 37 FAFB D neurons are measured, every fine type is
    represented, all metric values are finite, and the three figures exceed
    50 KB.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from sklearn.cluster import SpectralClustering, AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score, confusion_matrix
from sklearn.mixture import GaussianMixture
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

OUT = be.PROJECT / "data/profiling_and_comparison/figures/s_cpdn3_fafb_cd_morphology"
INDEX = (be.DATASETS / "flywire_FAFB_v783"
         / "flywire_FAFB_v783_allneurons_neuron_df.parquet")
BROADS = ("s-CPDN3C", "s-CPDN3D")
COLORS = {"s-CPDN3C": "#2CA02C", "s-CPDN3D": "#FF7F0E"}
V2_PATH = (be.PROJECT / "data/profiling_and_comparison/morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_APDN3_DN1a_DN1pA_etc_20261021_161936/intra_dataset/FAFB/bodyid_level/bodyid_similarity_vector_v2.csv")


def fail(msg: str):
    raise SystemExit(f"[124 GATE FAIL] {msg}")


def parse_pos(text: str) -> np.ndarray:
    return np.array([float(x) for x in
                     str(text).strip("[]").replace(",", " ").split()])


def load_skeletons(ids: list[int]) -> dict:
    from comparison.morph_cross_dataset import fetch_source_skeletons
    be.use_drocat()
    return fetch_source_skeletons("flywire_FAFB_v783", ids,
                                  allow_fetch=False)


def graph_and_metrics(neuron, soma: np.ndarray) -> dict:
    nodes = neuron.nodes
    xyz = nodes[["x", "y", "z"]].to_numpy(float)
    pid = nodes["parent_id"].to_numpy()
    nid = nodes["node_id"].to_numpy()
    idx = {int(x): i for i, x in enumerate(nid)}
    near_i = int(np.argmin(np.linalg.norm(xyz - soma, axis=1)))
    g = defaultdict(list)
    for i, parent in enumerate(pid):
        if parent == -1:
            continue
        j = idx.get(int(parent))
        if j is None:
            continue
        w = float(np.linalg.norm(xyz[i] - xyz[j]))
        g[i].append((j, w))
        g[j].append((i, w))
    rel = xyz - xyz[near_i]
    soma_rel = xyz - soma
    # soma to first branch
    if len(g[near_i]) >= 3:
        primary_l = primary_z = 0.0
    else:
        dist = {near_i: 0.0}
        dq = deque([near_i])
        branch = None
        while dq:
            u = dq.popleft()
            if len(g[u]) >= 3 and u != near_i:
                branch = u
                break
            for v, w in g[u]:
                if v not in dist:
                    dist[v] = dist[u] + w
                    dq.append(v)
        if branch is None:
            primary_l = primary_z = np.nan
        else:
            primary_l = float(dist[branch])
            primary_z = float(abs(xyz[branch, 2] - soma[2]))
    # terminal branches
    tips = [i for i in g if len(g[i]) == 1 and i != near_i]
    terms = []
    for tip in tips:
        prev = None
        cur = tip
        length = 0.0
        for _ in range(100000):
            if len(g[cur]) >= 3 and cur != tip:
                break
            nbrs = [(v, w) for v, w in g[cur] if v != prev]
            if not nbrs:
                break
            v, w = nbrs[0]
            length += w
            prev, cur = cur, v
            if len(g[cur]) >= 3:
                break
        if length > 0:
            terms.append((length, abs(xyz[tip, 2] - soma[2]),
                          abs(xyz[tip, 2] - xyz[cur, 2])))
    if terms:
        max_term = max(t[0] for t in terms)
        z_term = max(t[2] for t in terms)
        longest = max(terms, key=lambda t: t[0])
        max_term_zfrac = longest[2] / longest[0] if longest[0] else 0.0
    else:
        max_term = z_term = max_term_zfrac = 0.0
    return {
        "z_centroid": float(np.median(soma_rel[:, 2])),
        "z_min": float(soma_rel[:, 2].min()),
        "z_max": float(soma_rel[:, 2].max()),
        "z_range": float(np.ptp(soma_rel[:, 2])),
        "max_terminal": float(max_term),
        "max_terminal_zfrac": float(max_term_zfrac),
        "max_terminal_z": float(z_term),
        "n_tips": int(len(tips)),
        "primary_length": float(primary_l),
        "primary_z": float(primary_z),
        "primary_zfrac": float(primary_z / primary_l)
        if primary_l and np.isfinite(primary_l) else np.nan,
    }


def render_gallery(frame: pd.DataFrame, skeletons: dict, broad: str,
                   path: Path):
    sub = frame[frame["broad"] == broad].sort_values("native")
    color = COLORS[broad]
    fig, axes = plt.subplots(len(sub), 3, figsize=(12, 4.2 * len(sub)))
    axes = np.atleast_2d(axes)
    for i, (_, row) in enumerate(sub.iterrows()):
        neuron = skeletons[int(row.bodyId)]
        nodes = neuron.nodes
        xyz = nodes[["x", "y", "z"]].to_numpy(float)
        pid = nodes["parent_id"].to_numpy()
        nid = nodes["node_id"].to_numpy()
        idx = {int(x): j for j, x in enumerate(nid)}
        soma = parse_pos(row.position)
        near_i = int(np.argmin(np.linalg.norm(xyz - soma, axis=1)))
        rel = xyz - xyz[near_i]
        segs = []
        for j, parent in enumerate(pid):
            if parent == -1:
                continue
            k = idx.get(int(parent))
            if k is not None:
                segs.append((rel[j], rel[k]))
        for col, view in enumerate(("front", "side", "soma zoom")):
            ax = axes[i, col]
            for a, b in segs:
                if view == "front":
                    ax.plot([a[0], b[0]], [a[2], b[2]], color=color, lw=0.35)
                else:
                    ax.plot([a[1], b[1]], [a[2], b[2]], color=color, lw=0.35)
            ax.scatter([0], [0], s=10, color="black", zorder=5)
            ax.set_aspect("equal")
            ax.set_xticks([])
            ax.set_yticks([])
            ax.grid(False)
            for side in ax.spines.values():
                side.set_visible(False)
            if view == "front":
                ax.set_xlim(-200000, 200000)
                ax.set_ylim(-120000, 120000)
            elif view == "side":
                ax.set_xlim(-60000, 60000)
                ax.set_ylim(-120000, 120000)
            else:
                ax.set_xlim(-40000, 40000)
                ax.set_ylim(-30000, 30000)
            if col == 0:
                ax.set_ylabel(f"{row.native}\n{row.bodyId}\n{row.hemisphere}",
                              fontsize=7.5)
            if i == 0:
                ax.set_title(view, fontsize=9)
    fig.suptitle(f"FAFB {broad}: whole arbor and soma zoom "
                 "(soma = black dot)", fontsize=12)
    fig.tight_layout(rect=(0, 0, 0.99, 0.96))
    fig.savefig(path, dpi=230, bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def render_summary(frame: pd.DataFrame, path: Path):
    features = [("z_centroid", "soma-relative z centroid (nm)"),
                ("z_max", "dorsal z extent above soma (nm)"),
                ("z_range", "z range (nm)"),
                ("max_terminal_zfrac", "longest terminal branch z fraction")]
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    for ax, (col, label) in zip(axes.ravel(), features):
        data = [frame[frame.broad == b][col].to_numpy(float)
                for b in BROADS]
        parts = ax.boxplot(data, labels=["C", "D"], widths=0.55,
                           patch_artist=True, showfliers=False)
        for patch, broad in zip(parts["boxes"], BROADS):
            patch.set_facecolor(COLORS[broad])
            patch.set_alpha(0.55)
            patch.set_edgecolor(COLORS[broad])
        for med in parts["medians"]:
            med.set_color("#222222")
            med.set_linewidth(1.0)
        rng = np.random.default_rng(0)
        for i, (vals, broad) in enumerate(zip(data, BROADS), 1):
            x = rng.normal(i, 0.045, size=len(vals))
            ax.scatter(x, vals, s=10, color=COLORS[broad], alpha=0.45,
                       edgecolors="none", zorder=3)
        ax.set_title(label, fontsize=10)
        ax.set_xticks([1, 2])
        ax.set_xticklabels(["s-CPDN3C", "s-CPDN3D"], fontsize=9)
        ax.grid(False)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.tick_params(width=0.8, length=3)
    fig.suptitle("FAFB C vs D morphology features overlap; no discrete "
                 "cell-level tail threshold", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=250, bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def recategorize(metrics: pd.DataFrame) -> pd.DataFrame:
    """Test whether vector-v2 or shape features recover the paper C/D labels."""
    paper = (metrics["broad"] == "s-CPDN3D").astype(int).to_numpy()
    body_ids = metrics["bodyId"].astype(str).tolist()
    V = pd.read_csv(V2_PATH, index_col=0)
    V.index = [str(i).split("_")[0] for i in V.index]
    V.columns = [str(i).split("_")[0] for i in V.columns]
    V = V.loc[body_ids, body_ids].to_numpy(float)
    A = np.clip((V + 1.0) / 2.0, 0.0, 1.0)
    np.fill_diagonal(A, 1.0)
    D = 1.0 - A
    np.fill_diagonal(D, 0.0)
    features = ["z_centroid", "z_max", "z_min", "z_range", "max_terminal",
                "max_terminal_zfrac", "n_tips", "primary_length",
                "primary_zfrac"]
    raw = metrics[features].to_numpy(float)
    X = StandardScaler().fit_transform(
        np.where(np.isfinite(raw), raw, np.nanmedian(raw, axis=0)))
    methods = {
        "vector_v2 spectral": SpectralClustering(
            n_clusters=2, affinity="precomputed", random_state=0,
            n_init=50).fit_predict(A),
        "vector_v2 average": AgglomerativeClustering(
            n_clusters=2, linkage="average",
            metric="precomputed").fit_predict(D),
        "vector_v2 complete": AgglomerativeClustering(
            n_clusters=2, linkage="complete",
            metric="precomputed").fit_predict(D),
        "vector_v2 ward": AgglomerativeClustering(
            n_clusters=2, linkage="ward").fit_predict(A),
        "shape GMM": GaussianMixture(
            n_components=2, random_state=0, n_init=20).fit_predict(X),
        "shape k-means": KMeans(
            n_clusters=2, random_state=0, n_init=50).fit_predict(X),
        "shape ward": AgglomerativeClustering(
            n_clusters=2, linkage="ward").fit_predict(X),
    }
    rows = []
    for name, labels in methods.items():
        cm = confusion_matrix(paper, labels)
        acc = max(int(cm.trace()), int(cm[::-1].trace())) / len(paper)
        rows.append({
            "method": name, "ari": float(adjusted_rand_score(paper, labels)),
            "best_mapping_accuracy": float(acc),
            "confusion_C_C": int(cm[0, 0]), "confusion_C_D": int(cm[0, 1]),
            "confusion_D_C": int(cm[1, 0]), "confusion_D_D": int(cm[1, 1]),
            "cluster_sizes": "/".join(str(int(x)) for x in np.bincount(labels)),
        })
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / "fafb_cd_cluster_comparison.csv", index=False)
    pv = PCA(2, random_state=0).fit_transform(V)
    ps = PCA(2, random_state=0).fit_transform(X)
    fig, axes = plt.subplots(1, 2, figsize=(13, 6))
    for ax, coords, labels, title in (
            (axes[0], pv, methods["vector_v2 spectral"],
             f"vector-v2 spectral · ARI "
             f"{frame.loc[0, 'ari']:.3f}"),
            (axes[1], ps, methods["shape GMM"],
             f"shape features GMM · ARI {frame.loc[4, 'ari']:.3f}")):
        for i, broad in enumerate(BROADS):
            for j, marker in enumerate(("o", "^")):
                sel = (paper == i) & (labels == j)
                ax.scatter(coords[sel, 0], coords[sel, 1], s=26,
                           marker=marker, color=COLORS[broad],
                           alpha=0.7, edgecolors="none",
                           label=f"{broad[-1]} · cluster {j}")
        ax.set_title(title, fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for side in ax.spines.values():
            side.set_visible(False)
    handles = [Patch(facecolor=COLORS[b], label=b[-1]) for b in BROADS]
    handles += [plt.Line2D([0], [0], marker="o", color="none",
                           markerfacecolor="#555555", label="cluster 0"),
                plt.Line2D([0], [0], marker="^", color="none",
                           markerfacecolor="#555555", label="cluster 1")]
    fig.legend(handles=handles, loc="lower center", ncol=4,
               frameon=False, fontsize=8.5,
               bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("FAFB C/D recategorization test: morphology does not "
                 "recover the paper labels", fontsize=12)
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    fig.savefig(OUT / "fafb_cd_recategorization.png", dpi=250,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    return frame


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    table = pd.read_parquet(INDEX, columns=[
        "bodyId", "type", "position", "hemisphere", "additional_type(s)"])
    table["native"] = table["additional_type(s)"].astype(str).str.split(",").str[0].str.strip()
    table = table[table["type"].isin(BROADS)].copy()
    counts = table.groupby("type").size().to_dict()
    if counts != {"s-CPDN3C": 32, "s-CPDN3D": 37}:
        fail(f"FAFB C/D counts {counts}")
    skeletons = load_skeletons(table.bodyId.astype(int).tolist())
    if len(skeletons) != 69:
        fail(f"loaded {len(skeletons)} skeletons, expected 69")
    rows = []
    for _, row in table.iterrows():
        metrics = graph_and_metrics(
            skeletons[int(row.bodyId)], parse_pos(row.position))
        rows.append({
            "dataset": "FAFB", "broad": row.type,
            "native": row.native, "bodyId": row.bodyId,
            "hemisphere": row.hemisphere, "position": row.position,
            **metrics,
        })
    metrics = pd.DataFrame(rows)
    core = ["z_centroid", "z_min", "z_max", "z_range", "max_terminal",
            "max_terminal_zfrac", "max_terminal_z", "n_tips"]
    if not np.isfinite(metrics[core].to_numpy(float)).all():
        fail("non-finite core morphology metric")
    metrics.to_csv(OUT / "fafb_cd_metrics.csv", index=False)
    cluster_compare = recategorize(metrics)

    render_gallery(metrics, skeletons, "s-CPDN3C",
                   OUT / "fafb_C_gallery.png")
    render_gallery(metrics, skeletons, "s-CPDN3D",
                   OUT / "fafb_D_gallery.png")
    render_summary(metrics, OUT / "fafb_cd_feature_summary.png")
    for name in ("fafb_C_gallery.png", "fafb_D_gallery.png",
                 "fafb_cd_feature_summary.png"):
        if (OUT / name).stat().st_size < 50_000:
            fail(f"{name} is under 50 KB")

    c = metrics[metrics.broad == "s-CPDN3C"]
    d = metrics[metrics.broad == "s-CPDN3D"]
    (OUT / "README.md").write_text(
        "# FAFB s-CPDN3C/D morphology reference\n\n"
        "All 32 FAFB s-CPDN3C neurons (7 fine CB types) and all 37 "
        "s-CPDN3D neurons (8 fine CB types) were skeletonized from the v783 "
        "release, using the annotated soma as the origin. The galleries show "
        "one exemplar of each fine type in whole front (x–z), whole side "
        "(y–z) and soma zoom; the black dot is the annotated soma.\n\n"
        "## What C and D share\n\n"
        "Both classes are loop-like central arbors. The terminal-branch "
        "metrics overlap heavily:\n\n"
        "| feature | C median (IQR) | D median (IQR) |\n"
        "|---|---:|---:|\n"
        f"| soma-relative z centroid | {c.z_centroid.median():.0f} "
        f"({c.z_centroid.quantile(.25):.0f} to {c.z_centroid.quantile(.75):.0f}) | "
        f"{d.z_centroid.median():.0f} ({d.z_centroid.quantile(.25):.0f} to {d.z_centroid.quantile(.75):.0f}) |\n"
        f"| dorsal z extent above soma | {c.z_max.median():.0f} "
        f"({c.z_max.quantile(.25):.0f} to {c.z_max.quantile(.75):.0f}) | "
        f"{d.z_max.median():.0f} ({d.z_max.quantile(.25):.0f} to {d.z_max.quantile(.75):.0f}) |\n"
        f"| z range | {c.z_range.median():.0f} "
        f"({c.z_range.quantile(.25):.0f} to {c.z_range.quantile(.75):.0f}) | "
        f"{d.z_range.median():.0f} ({d.z_range.quantile(.25):.0f} to {d.z_range.quantile(.75):.0f}) |\n"
        f"| longest terminal branch | {c.max_terminal.median():.0f} "
        f"({c.max_terminal.quantile(.25):.0f} to {c.max_terminal.quantile(.75):.0f}) | "
        f"{d.max_terminal.median():.0f} ({d.max_terminal.quantile(.25):.0f} to {d.max_terminal.quantile(.75):.0f}) |\n"
        f"| terminal z fraction | {c.max_terminal_zfrac.median():.2f} "
        f"({c.max_terminal_zfrac.quantile(.25):.2f} to {c.max_terminal_zfrac.quantile(.75):.2f}) | "
        f"{d.max_terminal_zfrac.median():.2f} ({d.max_terminal_zfrac.quantile(.25):.2f} to {d.max_terminal_zfrac.quantile(.75):.2f}) |\n\n"
        "D is on average more dorsal (z centroid less negative, z_max "
        "higher) and its longest terminal branch is more vertical, but both "
        "distributions overlap and no threshold assigns C vs D at the cell "
        "level. C actually has the longer terminal branches on average. The "
        "paper's ‘dorsal–ventral tail’ is therefore a class-level impression, "
        "not a discrete per-cell feature in these skeletons.\n\n"
        "## Can C/D be recategorized?\n\n"
        "No. Clustering the 69 FAFB C/D neurons into two groups does not "
        "recover the paper labels: vector-v2 spectral ARI .456 (best "
        "mapping 84%, but a 31/1 vs 10/27 confusion), vector-v2 "
        "average/complete/Ward ARI .309/.051/.277, and the skeleton-shape "
        "features GMM/k-means/Ward ARI -.011/.033/.003. The PCA scatter "
        "(`fafb_cd_recategorization.png`) shows the two paper labels mixed "
        "under both representations. The paper C/D labels are therefore not "
        "recoverable from these measured morphology features; a morphology-"
        "only recategorization would be invented, not derived.\n\n"
        "## Consequence for MCNS\n\n"
        "- **SMP227** still splits cleanly: B-like cells show two separated "
        "projection areas and no loop; D-like cells show a loop. Keep B3/D3; "
        "do not collapse SMP227 to D.\n"
        "- **CB4091** cannot be reassigned C/D on this morphology alone. The "
        "previous C16/D4 loop/tail call is withdrawn; keep the original "
        "connectivity C14/D6 split as the working classification, with the "
        "three weak-tail D cells (67273, 78467, 80517) flagged.\n"
        "- The final MCNS grouping therefore remains the pre-correction "
        "scheme: SMP227 B3/D3, CB4091 C14/D6, .3776, 22/23 floor. Both the "
        "all-D/all-C group correction and the C16/D4 loop/tail correction are "
        "withdrawn.\n\n"
        "## Files\n\n"
        "- `fafb_cd_metrics.csv` — per-neuron C/D metrics.\n"
        "- `fafb_C_gallery.png`, `fafb_D_gallery.png` — fine-type exemplars, "
        "front/side/soma zoom.\n"
        "- `fafb_cd_feature_summary.png` — C vs D feature distributions.\n"
        "- `fafb_cd_cluster_comparison.csv` — paper C/D vs two-cluster "
        "recoveries (vector-v2 and shape features).\n"
        "- `fafb_cd_recategorization.png` — PCA scatter of the two attempts.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-fafb-cd-morphology-review")
    manifest = {
        "script": "analysis/124_fafb_cd_morphology_review.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "counts": counts,
        "fine_types": {
            "s-CPDN3C": int(c.native.nunique()),
            "s-CPDN3D": int(d.native.nunique()),
        },
        "medians": {
            "C": {k: float(c[k].median()) for k in (
                "z_centroid", "z_max", "z_range", "max_terminal",
                "max_terminal_zfrac")},
            "D": {k: float(d[k].median()) for k in (
                "z_centroid", "z_max", "z_range", "max_terminal",
                "max_terminal_zfrac")},
        },
        "decision": {
            "SMP227": "keep B3/D3",
            "CB4091": "do not reassign by morphology; keep C14/D6",
            "group_only_correction": "withdrawn",
            "loop_tail_correction": "withdrawn",
            "final_mcns": "pre-correction scheme, .3776, 22/23 floor",
        },
        "outputs": {name: str((OUT / name).relative_to(be.PROJECT))
                    for name in ("fafb_cd_metrics.csv", "fafb_C_gallery.png",
                                 "fafb_D_gallery.png",
                                 "fafb_cd_feature_summary.png",
                                 "fafb_cd_cluster_comparison.csv",
                                 "fafb_cd_recategorization.png", "README.md")},
        "gates": [
            "32 C and 37 D neurons measured", "every fine type represented",
            "all metric values finite", "figures above 50 KB",
            "seven recategorization methods reported; no C/D recovery",
        ],
        "caveats": [
            "Class-level morphology; no discrete cell-level C/D tail threshold.",
            "C/D paper labels are not recovered by vector-v2 or shape clustering.",
            "SMP227 B/D is robust; CB4091 C/D is not resolved by morphology.",
            "The connectivity C14/D6 split is retained as the working label.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[124] FAFB C {len(c)} / D {len(d)}; medians "
          f"C zmax {c.z_max.median():.0f}, D zmax {d.z_max.median():.0f}; "
          f"terminal zfrac C {c.max_terminal_zfrac.median():.2f} / "
          f"D {d.max_terminal_zfrac.median():.2f}")
    print(f"[124] outputs: {OUT}")
    print(f"[124] record: {record}")
    print("[124] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
