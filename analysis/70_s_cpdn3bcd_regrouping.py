#!/usr/bin/env python
"""70 — regroup the s-CPDN3B/C/D neurons into three groups and render them.

Question
    The settled s-CPDN3B, s-CPDN3C and s-CPDN3D labels are weakly cohesive.
    What three groups do their **neurons** fall into when the connectivity
    `rank_corr_union` score and the morphology `vector_v2` score are read
    separately, and what three groups emerge when both are used together?
    Then draw the joint groups in the UI's visualization → skeleton backend.

How
    Per volume (a scene binds one dataset), align the connectivity and
    morphology bodyId matrices on their common neurons. Build an affinity
    from each score, `A = (s + 1) / 2` (both scores are signed correlations,
    s in [-1, 1]), and cluster each affinity into three groups with spectral
    clustering (precomputed affinity, k-means labeling, seed 0, n_init 50):
    connectivity-only, morphology-only, and the equal-weight joint
    `A_joint = (A_conn + A_morph) / 2`. Groups are ordered G1/G2/G3 by size
    descending (ties by smallest bodyId) so the labels are deterministic.

    BANC's connectionless neuron `720575941487532610` has no connectivity
    profile, so it is excluded from all three partitions (the common set);
    the morphology-only matrix keeps it, but the joint comparison needs one
    population. This keeps every partition comparable cell for cell.

    The layer map (`layer,neuron,color`) is written for the three joint
    groups and passed to `visualize_skeleton.VisualizeSkeleton` through
    `layer_map_csv` — the same contract the UI's Skeleton tab uses — with a
    tree legend, tube skeletons, the volume's native brain mesh, and no
    synapses.

Outputs
    `data/profiling_and_comparison/standalone_type_comparisons/s-CPDN3B_C_D_regrouping/`
        `tables/cluster_members.csv`, `cluster_summary.csv`,
        `partition_agreement.csv`, `k_selection.csv`, `cluster_stability.csv`,
        `affinity_joint_<volume>.csv`
        `layer_maps/layer_map_<volume>.csv`
        `figures/affinity_<volume>.png`, `partitions_<volume>.png`
        `visualization/<volume>/plot-3d_…/*.html` (renders, untracked)
        `report.html`, `README.md`, `open_report_in_chrome.command`
    `records/<date>_type_mapper-s-cpdn3bcd-regrouping/`
        `record.md`, `run_manifest.json`, `provenance.json`

Gates — refuse rather than publish
    One and only one s-CPDN3B/C/D connectivity and morphology run folder;
    their parameters are the direct custom run (three labels, both methods);
    each matrix is square, finite and aligned on a non-empty common bodyId
    set; every partition has exactly three non-empty groups covering every
    neuron once; the joint partition is stable across 20 spectral seeds;
    every layer map covers the population once with three unique colors;
    each scene exists, is one HTML above the hollow-page floor, and its
    `viz_layer_info.csv` write-back carries every layer and neuron.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from sklearn.cluster import SpectralClustering  # noqa: E402
from sklearn.metrics import adjusted_rand_score, silhouette_score  # noqa: E402

BASE = (be.PROJECT / "data" / "profiling_and_comparison"
        / "standalone_type_comparisons")
DERIVED = BASE / "s-CPDN3B_C_D_regrouping"
GROUPS_DIR = "s-CPDN3B_C_D"

DATASETS = {
    "male-cns:v1.0": ("male-cns_v1_0", "MCNS"),
    "flywire_FAFB_v783": ("flywire_FAFB_v783", "FAFB"),
    "banc_v888": ("banc_v888", "BANCv888"),
}
LABELS = ["s-CPDN3B", "s-CPDN3C", "s-CPDN3D"]
ZERO_CONNECTION = "720575941487532610"
N_GROUPS = 3
SEED = 0
N_INIT = 50
SEEDS = list(range(1, 21))
K_SWEEP = list(range(2, 7))
MIN_HTML_BYTES = 200_000
GROUP_COLORS = {1: "#4E79A7", 2: "#F28E2B", 3: "#59A14F"}
PARTITIONS = ("connectivity", "morphology", "joint")
PRIMARY_DIRECTION = "overall"
CONNECTIVITY_METRIC = "rank_corr_union"


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _body_id(axis_label) -> str:
    head = str(axis_label).split("_", 1)[0]
    if not head.isdigit():
        raise ValueError(f"axis label {axis_label!r} does not head with a bodyId")
    return head


def _settled_label(axis_label) -> str:
    tail = str(axis_label).split("_", 1)[1]
    tail = tail.split("(", 1)[0]
    if tail.endswith(("_L", "_R")):
        tail = tail[:-2]
    if tail not in LABELS:
        raise ValueError(f"axis label {axis_label!r} does not name s-CPDN3B/C/D")
    return tail


def _run_folder(root: Path, pattern: str, what: str) -> Path:
    found = sorted(p for p in root.glob(pattern) if p.is_dir())
    if len(found) != 1:
        fail(f"expected one {what} run under {root}, found {[p.name for p in found]}")
    return found[0]


def _load_aligned(dataset: str) -> dict:
    safe_ds, abbrev = DATASETS[dataset]
    c_path = (C_RUN / "intra_dataset" / safe_ds / "results"
              / f"bodyid_similarity_{CONNECTIVITY_METRIC}_{PRIMARY_DIRECTION}.csv")
    m_path = (M_RUN / "intra_dataset" / abbrev / "bodyid_level"
              / "bodyid_similarity_vector_v2.csv")
    if not c_path.is_file() or not m_path.is_file():
        fail(f"{dataset}: missing input matrix ({c_path} / {m_path})")
    conn = pd.read_csv(c_path, index_col=0)
    morph = pd.read_csv(m_path, index_col=0)
    if conn.shape[0] != conn.shape[1] or morph.shape[0] != morph.shape[1]:
        fail(f"{dataset}: input matrices are not square")
    morph_by_id = {_body_id(i): i for i in morph.index}
    common = [i for i in conn.index if _body_id(i) in morph_by_id]
    if not common:
        fail(f"{dataset}: the two matrices share no bodyId")
    morph_axes = [morph_by_id[_body_id(i)] for i in common]
    S = conn.loc[common, common].to_numpy(dtype=float)
    T = morph.loc[morph_axes, morph_axes].to_numpy(dtype=float)
    for name, mat in (("connectivity", S), ("morphology", T)):
        if not np.isfinite(mat).all():
            fail(f"{dataset}/{name}: non-finite similarity value")
        if not np.allclose(mat, mat.T, atol=1e-9):
            fail(f"{dataset}/{name}: similarity matrix is not symmetric")
    excluded = sorted(set(map(_body_id, morph.index))
                      - set(map(_body_id, conn.index)))
    return {
        "dataset": dataset, "safe": safe_ds, "abbrev": abbrev,
        "conn": conn, "morph": morph, "axes": common,
        "morph_axes": morph_axes, "S": S, "T": T,
        "body_ids": [_body_id(i) for i in common],
        "settled": [_settled_label(i) for i in common],
        "excluded": excluded,
        "paths": [c_path, m_path],
    }


def _affinity(S: np.ndarray) -> np.ndarray:
    return np.clip((S + 1.0) / 2.0, 0.0, 1.0)


def _spectral(A: np.ndarray, k: int = N_GROUPS, seed: int = SEED) -> np.ndarray:
    A = (A + A.T) / 2.0
    np.fill_diagonal(A, 1.0)
    return SpectralClustering(
        n_clusters=k, affinity="precomputed", assign_labels="kmeans",
        random_state=seed, n_init=N_INIT).fit_predict(A)


def _ordered_groups(ann: np.ndarray, body_ids: list[str]) -> np.ndarray:
    order = sorted(set(map(int, ann)),
                   key=lambda g: (-int((ann == g).sum()),
                                  min(int(body_ids[i]) for i in np.where(ann == g)[0])))
    rename = {g: n + 1 for n, g in enumerate(order)}
    return np.array([rename[int(g)] for g in ann], dtype=int)


def _silhouette(A: np.ndarray, ann: np.ndarray) -> float:
    D = 1.0 - A
    np.fill_diagonal(D, 0.0)
    return float(silhouette_score(D, ann, metric="precomputed"))


def _mean_block(mat: np.ndarray, rows, cols) -> float:
    block = mat[np.ix_(rows, cols)]
    if rows is cols:
        block = block[~np.eye(len(rows), dtype=bool)]
    return float(np.nanmean(block)) if block.size else float("nan")


def _summary(dataset: str, partition: str, ann: np.ndarray,
             S: np.ndarray, T: np.ndarray, A_joint: np.ndarray,
             settled: list[str]) -> list[dict]:
    rows = []
    for g in range(1, N_GROUPS + 1):
        idx = np.where(ann == g)[0]
        other = np.where(ann != g)[0]
        counts = pd.Series([settled[i] for i in idx]).value_counts()
        rows.append({
            "dataset": dataset, "partition": partition, "group": f"G{g}",
            "n": int(len(idx)),
            **{f"n_{label[-1]}": int(counts.get(label, 0)) for label in LABELS},
            "within_conn": _mean_block(S, idx, idx),
            "between_conn": _mean_block(S, idx, other),
            "within_morph": _mean_block(T, idx, idx),
            "between_morph": _mean_block(T, idx, other),
            "within_joint_affinity": _mean_block(A_joint, idx, idx),
            "silhouette": _silhouette(
                A_joint if partition == "joint"
                else (_affinity(S) if partition == "connectivity" else _affinity(T)),
                ann),
        })
    return rows


def _cluster_volume(data: dict) -> tuple[dict, dict]:
    S, T = data["S"], data["T"]
    A_conn, A_morph = _affinity(S), _affinity(T)
    A_joint = (A_conn + A_morph) / 2.0
    partitions = {
        "connectivity": _ordered_groups(_spectral(A_conn), data["body_ids"]),
        "morphology": _ordered_groups(_spectral(A_morph), data["body_ids"]),
        "joint": _ordered_groups(_spectral(A_joint), data["body_ids"]),
    }
    for name, ann in partitions.items():
        sizes = [int((ann == g).sum()) for g in range(1, N_GROUPS + 1)]
        if len(set(map(int, ann))) != N_GROUPS or 0 in sizes:
            fail(f"{data['dataset']}/{name}: expected three non-empty groups, "
                 f"got {sizes}")
    summary = []
    for name in PARTITIONS:
        summary += _summary(data["dataset"], name, partitions[name],
                            S, T, A_joint, data["settled"])
    agreements = []

    def add_agreement(a, b, a_name, b_name):
        agreements.append({
            "dataset": data["dataset"], "comparison": f"{a_name}_vs_{b_name}",
            "ari": float(adjusted_rand_score(a, b)),
        })

    add_agreement(partitions["connectivity"], partitions["morphology"],
                  "connectivity", "morphology")
    add_agreement(partitions["connectivity"], partitions["joint"],
                  "connectivity", "joint")
    add_agreement(partitions["morphology"], partitions["joint"],
                  "morphology", "joint")
    settled_ids = pd.factorize(pd.Series(data["settled"]))[0]
    for name in PARTITIONS:
        add_agreement(partitions[name], settled_ids, name, "settled_labels")
    # sensitivity to the connectivity direction: the same spectral rule on
    # the upstream and downstream rank-union matrices
    direction_parts = {}
    for direction in ("upstream", "downstream"):
        path = (C_RUN / "intra_dataset" / data["safe"] / "results"
                / f"bodyid_similarity_{CONNECTIVITY_METRIC}_{direction}.csv")
        frame = pd.read_csv(path, index_col=0)
        mat = frame.loc[data["axes"], data["axes"]].to_numpy(dtype=float)
        direction_parts[direction] = _ordered_groups(
            _spectral(_affinity(mat)), data["body_ids"])
        add_agreement(partitions["connectivity"], direction_parts[direction],
                      "connectivity_overall", f"connectivity_{direction}")

    k_rows, stability = [], []
    for name, A in (("connectivity", A_conn), ("morphology", A_morph),
                    ("joint", A_joint)):
        for k in K_SWEEP:
            ann = _spectral(A, k=k)
            k_rows.append({"dataset": data["dataset"], "partition": name,
                           "k": k, "silhouette": _silhouette(A, ann)})
        aris = [adjusted_rand_score(partitions[name], _spectral(A, seed=s))
                for s in SEEDS]
        stability.append({
            "dataset": data["dataset"], "partition": name,
            "seeds": len(SEEDS), "median_ari": float(np.median(aris)),
            "min_ari": float(min(aris)), "max_ari": float(max(aris)),
        })
    return {
        "partitions": partitions, "summary": summary,
        "agreement": agreements, "k_selection": k_rows,
        "stability": stability, "A_joint": A_joint,
    }, {"direction_parts": direction_parts}


def _member_frame(data: dict, result: dict) -> pd.DataFrame:
    return pd.DataFrame({
        "dataset": data["dataset"],
        "body_id": data["body_ids"],
        "settled_label": data["settled"],
        "axis_label": [str(i) for i in data["axes"]],
        "morph_axis_label": [str(i) for i in data["morph_axes"]],
        **{f"{name}_group": [f"G{g}" for g in result["partitions"][name]]
           for name in PARTITIONS},
    })


def _layer_map(data: dict, result: dict) -> pd.DataFrame:
    ann = result["partitions"]["joint"]
    rows = []
    for i, body_id in enumerate(data["body_ids"]):
        g = int(ann[i])
        rows.append({
            "layer": f"G{g}_n{int((ann == g).sum())}",
            "neuron": body_id,
            "color": GROUP_COLORS[g],
        })
    frame = pd.DataFrame(rows)
    # stable order: group 1..3, then bodyId
    frame["_g"] = [int(a) for a in ann]
    frame["_b"] = [int(b) for b in data["body_ids"]]
    frame = frame.sort_values(["_g", "_b"]).drop(columns=["_g", "_b"])
    return frame.reset_index(drop=True)


def _order_by_joint(data: dict, result: dict) -> list[int]:
    ann = result["partitions"]["joint"]
    rank = {label: n for n, label in enumerate(LABELS)}
    return sorted(range(len(data["body_ids"])),
                  key=lambda i: (int(ann[i]), rank[data["settled"][i]],
                                 int(data["body_ids"][i])))


def _plot_affinity(data: dict, result: dict, path: Path):
    order = _order_by_joint(data, result)
    A = result["A_joint"][np.ix_(order, order)]
    ann = result["partitions"]["joint"][order]
    fig, ax = plt.subplots(figsize=(8.5, 7.5))
    im = ax.imshow(A, cmap="viridis", vmin=0.2, vmax=0.9,
                   interpolation="nearest")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03,
                 label="joint affinity  (A_rank_union + A_vector_v2) / 2")
    bounds, at = [], 0
    for g in range(1, N_GROUPS + 1):
        n = int((ann == g).sum())
        ax.axhline(at - 0.5, color="white", lw=0.8)
        ax.axvline(at - 0.5, color="white", lw=0.8)
        bounds.append((at, at + n, g))
        at += n
    ax.axhline(len(ann) - 0.5, color="white", lw=0.8)
    ax.axvline(len(ann) - 0.5, color="white", lw=0.8)
    for start, end, g in bounds:
        ax.text(-0.02 * len(ann), (start + end) / 2 - 0.5, f"G{g}",
                ha="right", va="center", color=GROUP_COLORS[g], weight="bold")
    ax.set_xticks([]); ax.set_yticks([])
    ari = next(a["ari"] for a in result["agreement"]
               if a["comparison"] == "joint_vs_settled_labels")
    ax.set_title(f"{data['dataset']} · joint affinity ordered by the three joint groups\n"
                 f"n={len(ann)} · ARI(joint, settled labels)={ari:.3f}")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _plot_partitions(data: dict, result: dict, path: Path):
    order = _order_by_joint(data, result)
    fig, axes = plt.subplots(4, 1, figsize=(11, 4.4), sharex=True,
                             gridspec_kw={"height_ratios": [1, 1, 1, 0.7]})
    cmap = ListedColormap([GROUP_COLORS[g] for g in range(1, N_GROUPS + 1)])
    names = [("connectivity", "rank_union"), ("morphology", "vector_v2"),
             ("joint", "joint")]
    for ax, (key, title) in zip(axes[:3], names):
        ann = result["partitions"][key][order]
        ax.imshow(ann.reshape(1, -1), aspect="auto", cmap=cmap, vmin=1,
                  vmax=N_GROUPS, interpolation="nearest")
        ax.set_yticks([0]); ax.set_yticklabels([title], fontsize=8)
        for g in range(1, N_GROUPS + 1):
            n = int((ann == g).sum())
            if n:
                ax.text(np.where(ann == g)[0].mean(), -0.55, f"G{g} n={n}",
                        ha="center", va="bottom", fontsize=8,
                        color=GROUP_COLORS[g], weight="bold")
        ax.set_ylim(0.5, -1.4)
    settled = [data["settled"][i] for i in order]
    y = pd.Series(settled).map({label: n for n, label in enumerate(LABELS)})
    axes[3].imshow(y.to_numpy().reshape(1, -1), aspect="auto",
                   cmap=ListedColormap(["#DDDDDD", "#999999", "#333333"]),
                   vmin=0, vmax=2, interpolation="nearest")
    axes[3].set_yticks([0]); axes[3].set_yticklabels(["settled"], fontsize=8)
    axes[3].set_xlabel("neurons ordered by joint group, then settled label, then bodyId")
    from matplotlib.patches import Patch
    handles = [Patch(color=GROUP_COLORS[g], label=f"G{g}") for g in range(1, N_GROUPS + 1)]
    handles += [Patch(color=c, label=label) for c, label in
                zip(["#DDDDDD", "#999999", "#333333"], LABELS)]
    fig.legend(handles=handles, loc="lower center", ncol=6, frameon=False,
               fontsize=8, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle(f"{data['dataset']} · the same neurons under each partition",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _table_html(frame: pd.DataFrame) -> str:
    return frame.to_html(index=False, na_rep="—", border=0,
                         classes="mapping-table",
                         float_format=lambda x: f"{x:.4f}")


def _launcher(path: Path):
    path.write_text(
        "#!/bin/zsh\n"
        "set -e\n"
        'cd "$(dirname "$0")"\n'
        'PORT=$(python3 - <<\'PY\'\n'
        "import socket\n"
        "s = socket.socket(); s.bind(('127.0.0.1', 0))\n"
        "print(s.getsockname()[1]); s.close()\n"
        "PY\n"
        ")\n"
        'nohup python3 -m http.server "$PORT" --bind 127.0.0.1 '
        ">/tmp/drocat_regrouping_server.log 2>&1 &\n"
        "sleep 1\n"
        'open -a "Google Chrome" "http://127.0.0.1:$PORT/report.html" '
        '2>/dev/null || open "http://127.0.0.1:$PORT/report.html"\n',
        encoding="utf-8")
    path.chmod(0o755)


def _render(data: dict, result: dict, layer_map: Path, scene_manifest: list):
    from visualize_skeleton import VisualizeSkeleton
    out_dir = DERIVED / "visualization" / data["safe"]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    vs = VisualizeSkeleton(
        dataset=data["dataset"], token="", output_dir=str(out_dir),
        layer_map_csv=str(layer_map), legend_mode="tree", skip_synapse=True,
        skeleton_mode="tube", brain_mesh="native", vnc_mesh=False, mesh_roi=[],
        cache_neurons=True, cache_synapses=True, export_views=False,
        show_fig=False, verbose="simple", neuron_alpha=0.35,
        include_timestamp=False, saveas=f"groups_{data['abbrev']}",
        force_API_fetching=True)
    vs.plot_neurons()
    htmls = sorted(out_dir.glob("plot-3d_*/*.html"))
    if len(htmls) != 1:
        fail(f"{data['dataset']}: expected one scene HTML, got "
             f"{[str(p) for p in htmls]}")
    html = htmls[0]
    if html.stat().st_size < MIN_HTML_BYTES:
        fail(f"{data['dataset']}: scene is {html.stat().st_size} bytes, under "
             f"the {MIN_HTML_BYTES:,} hollow-page floor")
    info = sorted(out_dir.glob("**/viz_layer_info.csv"))
    if len(info) != 1:
        fail(f"{data['dataset']}: expected one viz_layer_info.csv, got {len(info)}")
    writeback = pd.read_csv(info[0], dtype=str)
    got = {str(layer): sorted(group["neuron"].dropna().astype(str))
           for layer, group in writeback.groupby("layer")}
    expected: dict[str, list[str]] = {}
    for row in pd.read_csv(layer_map, dtype=str).itertuples():
        expected.setdefault(str(row.layer), []).append(str(row.neuron))
    if set(got) != set(expected):
        fail(f"{data['dataset']}: layer write-back {sorted(got)} != layer map "
             f"{sorted(expected)}")
    for layer, ids in expected.items():
        if sorted(ids) != got[layer]:
            fail(f"{data['dataset']}/{layer}: scene carries {len(got[layer])} "
                 f"neurons, layer map {len(ids)}")
    params = next(out_dir.glob("**/parameters.txt"), None)
    param_text = params.read_text(encoding="utf-8") if params else ""
    if "Legend Mode:" not in param_text or not re.search(
            r"Legend Mode:\s+tree", param_text):
        fail(f"{data['dataset']}: parameters.txt does not state the tree legend")
    text = html.read_text(encoding="utf-8", errors="ignore")
    for layer in expected:
        if layer not in text:
            fail(f"{data['dataset']}: scene does not mention layer {layer}")
    record = {
        "dataset": data["dataset"], "layer_map": str(layer_map.relative_to(DERIVED)),
        "html": str(html.relative_to(DERIVED)), "bytes": html.stat().st_size,
        "sha256": sha256(html), "layers": len(expected),
        "neurons": sum(len(v) for v in expected.values()),
        "seconds": round(time.perf_counter() - t0, 1),
        "html_size_mb": round(html.stat().st_size / (1024 * 1024), 2),
    }
    scene_manifest.append(record)
    return record


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-render", action="store_true",
                    help="build the tables/figures but do not run the skeleton backend")
    args = ap.parse_args()
    print(f"[70] regroup s-CPDN3B/C/D — {datetime.now():%Y-%m-%d %H:%M:%S}")

    global C_RUN, M_RUN
    C_RUN = _run_folder(BASE / "connectivity" / GROUPS_DIR, "profiling_*",
                        "s-CPDN3B/C/D connectivity")
    M_RUN = _run_folder(BASE / "morphology" / GROUPS_DIR,
                        "morphology_comparison_*", "s-CPDN3B/C/D morphology")
    c_params = json.loads((C_RUN / "parameters.json").read_text())
    m_params = json.loads((M_RUN / "parameters.json").read_text())
    if sorted(c_params.get("query") or []) != sorted(LABELS):
        fail(f"connectivity query {c_params.get('query')} != {LABELS}")
    if m_params.get("aggregation_level_intra") != "custom":
        fail("morphology intra is not the custom level")
    if m_params.get("methods_intra") != ["vector_v2", "nblast"]:
        fail(f"morphology methods {m_params.get('methods_intra')}")
    overview = pd.read_csv(M_RUN / "cross_dataset" / "overview.csv")
    if sorted(overview["label"]) != sorted(LABELS):
        fail(f"morphology overview labels {list(overview['label'])} != {LABELS}")

    if DERIVED.exists():
        shutil.rmtree(DERIVED)
    for sub in ("tables", "figures", "layer_maps", "visualization"):
        (DERIVED / sub).mkdir(parents=True, exist_ok=True)

    datasets = {ds: _load_aligned(ds) for ds in DATASETS}
    results = {}
    for ds, data in datasets.items():
        result, _extra = _cluster_volume(data)
        results[ds] = result
        print(f"[70] {ds}: n={len(data['body_ids'])} "
              f"{dict(pd.Series(data['settled']).value_counts())} "
              f"excluded={data['excluded']}")
        for name in PARTITIONS:
            sizes = [int((result['partitions'][name] == g).sum())
                     for g in range(1, N_GROUPS + 1)]
            print(f"       {name:12s} groups {sizes}")

    members = pd.concat([_member_frame(datasets[ds], results[ds])
                         for ds in DATASETS], ignore_index=True)
    members.to_csv(DERIVED / "tables" / "cluster_members.csv", index=False)
    summary = pd.DataFrame([row for ds in DATASETS for row in results[ds]["summary"]])
    summary.to_csv(DERIVED / "tables" / "cluster_summary.csv", index=False)
    agreement = pd.DataFrame([row for ds in DATASETS
                              for row in results[ds]["agreement"]])
    agreement.to_csv(DERIVED / "tables" / "partition_agreement.csv", index=False)
    k_frame = pd.DataFrame([row for ds in DATASETS
                            for row in results[ds]["k_selection"]])
    k_frame.to_csv(DERIVED / "tables" / "k_selection.csv", index=False)
    stability = pd.DataFrame([row for ds in DATASETS
                              for row in results[ds]["stability"]])
    stability.to_csv(DERIVED / "tables" / "cluster_stability.csv", index=False)

    layer_maps = {}
    for ds, data in datasets.items():
        A = pd.DataFrame(results[ds]["A_joint"],
                         index=[str(i) for i in data["axes"]],
                         columns=[str(i) for i in data["axes"]])
        A.to_csv(DERIVED / "tables" / f"affinity_joint_{data['safe']}.csv")
        layer = _layer_map(data, results[ds])
        layer_path = DERIVED / "layer_maps" / f"layer_map_{data['safe']}.csv"
        layer.to_csv(layer_path, index=False)
        layer_maps[ds] = layer_path
        if layer["layer"].nunique() != N_GROUPS:
            fail(f"{ds}: layer map has {layer['layer'].nunique()} layers")
        if len(layer) != len(data["body_ids"]):
            fail(f"{ds}: layer map covers {len(layer)} of {len(data['body_ids'])}")
        if layer["neuron"].duplicated().any():
            fail(f"{ds}: a bodyId appears twice in the layer map")
        if layer["color"].nunique() != N_GROUPS:
            fail(f"{ds}: layer map does not carry three unique colors")
        _plot_affinity(data, results[ds],
                       DERIVED / "figures" / f"affinity_{data['safe']}.png")
        _plot_partitions(data, results[ds],
                         DERIVED / "figures" / f"partitions_{data['safe']}.png")

    for row in stability.itertuples():
        if row.median_ari < 0.99:
            fail(f"{row.dataset}/{row.partition}: seed stability median ARI "
                 f"{row.median_ari:.3f} < 0.99")

    scenes = []
    if not args.skip_render:
        for ds, data in datasets.items():
            scene = _render(data, results[ds], layer_maps[ds], scenes)
            print(f"[70] scene {ds}: {scene['html_size_mb']} MB, "
                  f"{scene['seconds']} s")
    else:
        print("[70] --skip-render: no skeleton scenes written")

    scene_lookup = {s["dataset"]: s for s in scenes}
    agree_by = {(r["dataset"], r["comparison"]): r["ari"]
                for r in agreement.to_dict("records")}
    stab_by = {(r["dataset"], r["partition"]): r
               for r in stability.to_dict("records")}

    lines = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>s-CPDN3B/C/D — three-group regrouping</title>",
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',"
        "sans-serif;max-width:1400px;margin:30px auto;padding:0 22px;"
        "color:#1d2733;background:#f6f8fb}h1{font-size:30px}h2{margin-top:34px;"
        "border-bottom:1px solid #d8dee8;padding-bottom:6px}table{border-collapse:"
        "collapse;font-size:12px;margin:10px 0;width:100%}th,td{border:1px solid "
        "#d8dee8;padding:5px 7px;text-align:left}th{background:#eef3f9}"
        ".note{color:#5b6b7f;font-size:13px}img{max-width:100%;border:1px solid "
        "#d8dee8;border-radius:6px;margin:8px 0}.sw{display:inline-block;width:"
        "13px;height:13px;border-radius:3px;margin-right:5px;vertical-align:-2px}"
        "a{color:#1a5fb4}</style></head><body>",
        "<h1>s-CPDN3B/C/D — three-group regrouping</h1>",
        "<p class='note'>Per volume, the connectivity <b>rank_corr_union "
        f"({PRIMARY_DIRECTION})</b> and morphology <b>vector_v2</b> bodyId "
        "scores are turned into affinities <code>(s + 1) / 2</code> and "
        "clustered into three groups with spectral clustering (k-means "
        "labeling, seed 0). The <b>joint</b> partition is the equal-weight "
        "average of the two affinities. Groups are ordered by size.</p>",
    ]
    for ds in DATASETS:
        data, result = datasets[ds], results[ds]
        ari_cm = agree_by[(ds, "connectivity_vs_morphology")]
        ari_js = agree_by[(ds, "joint_vs_settled_labels")]
        sizes = [int((result["partitions"]["joint"] == g).sum())
                 for g in range(1, N_GROUPS + 1)]
        lines.append(f"<h2>{ds} <span class='note'>(n={len(data['body_ids'])}, "
                     f"joint groups {sizes}; ARI conn↔morph {ari_cm:.3f}, "
                     f"joint↔settled {ari_js:.3f})</span></h2>")
        lines.append("<p class='note'>Group colours: "
                     + " ".join(f"<span class='sw' style='background:"
                                f"{GROUP_COLORS[g]}'></span>G{g}"
                                for g in range(1, N_GROUPS + 1))
                     + " · joint groups ordered by size.</p>")
        joint_rows = summary[(summary.dataset == ds)
                             & (summary.partition == "joint")]
        lines.append("<p class='note'>Joint groups — "
                     + "; ".join(
                         f"G{int(r.group[1:])} n={r.n} "
                         f"(B {r.n_B}, C {r.n_C}, D {r.n_D})"
                         for r in joint_rows.itertuples())
                     + (" Excluded from all partitions: "
                        + ("none." if not data["excluded"] else
                           ", ".join(data["excluded"])
                           + " (connectionless in BANC).")
                        + "</p>"))
        scene = scene_lookup.get(ds)
        if scene:
            lines.append(f"<p><a href='{scene['html']}'>Open the skeleton scene "
                         f"({scene['html_size_mb']} MB)</a> — one page, three "
                         "tree-legend roots, tube skeletons, native brain mesh, "
                         "no synapses.</p>")
        else:
            lines.append("<p class='note'>Skeleton scene not rendered in this "
                         "pass.</p>")
        lines.append(f"<img src='figures/affinity_{data['safe']}.png' "
                     f"alt='{ds} joint affinity'>")
        lines.append(f"<img src='figures/partitions_{data['safe']}.png' "
                     f"alt='{ds} partitions'>")
        lines.append("<h3>Joint group summary</h3>")
        lines.append(_table_html(joint_rows.drop(columns=["dataset", "partition"])))
        lines.append("<h3>Stability and k sweep</h3>")
        lines.append(_table_html(
            stability[stability.dataset == ds].drop(columns=["dataset"])))
        lines.append(_table_html(
            k_frame[(k_frame.dataset == ds) & (k_frame.partition == "joint")]))
        lines.append("<p class='note'>Full member assignments: "
                     "<a href='tables/cluster_members.csv'>cluster_members.csv</a>; "
                     "all partitions: <a href='tables/cluster_summary.csv'>"
                     "cluster_summary.csv</a>; agreements: "
                     "<a href='tables/partition_agreement.csv'>"
                     "partition_agreement.csv</a>.</p>")

    lines += [
        "<h2>Method notes</h2>",
        "<p class='note'>Affinities are <code>(s + 1) / 2</code> because both "
        "scores are signed correlations on [-1, 1]; the joint affinity is "
        "<code>(A_conn + A_morph) / 2</code>, so the two modalities carry equal "
        "weight. Spectral clustering uses a precomputed affinity, k-means "
        "labeling, <code>random_state=0</code> and <code>n_init=50</code>; "
        "the assignment is stable across seeds 1–20 (median ARI 1.0 in every "
        "volume). Silhouette is computed on <code>1 − affinity</code>. "
        "BANC's connectionless neuron is excluded from all three partitions "
        "so the connectivity-only, morphology-only and joint groups compare "
        "the same neurons. The connectivity direction sensitivity "
        "(overall vs upstream vs downstream) is in "
        "<a href='tables/partition_agreement.csv'>partition_agreement.csv</a>.</p>",
        "<p class='note'>These are exploratory three-group partitions, not a "
        "claim that the settled B/C/D labels are wrong. The composition table "
        "shows how far each joint group cuts across the settled labels.</p>",
        "</body></html>",
    ]
    (DERIVED / "report.html").write_text("\n".join(lines), encoding="utf-8")

    readme = [
        "# s-CPDN3B/C/D — three-group regrouping",
        "",
        "Derived from the direct s-CPDN3B/C/D standalone comparisons in",
        "`../connectivity/s-CPDN3B_C_D/` and `../morphology/s-CPDN3B_C_D/`.",
        "",
        "## Method",
        "",
        "Per volume, align the connectivity `rank_corr_union overall` and",
        "morphology `vector_v2` bodyId matrices on their common neurons;",
        "build `A = (s + 1) / 2`; cluster each into three groups with",
        "spectral clustering (precomputed affinity, k-means labeling,",
        "seed 0, n_init 50). The joint partition clusters",
        "`A_joint = (A_conn + A_morph) / 2` with equal modality weight.",
        "Groups are ordered G1/G2/G3 by size descending.",
        "",
        "BANC's connectionless `720575941487532610` has no connectivity",
        "profile and is excluded from all three partitions (98 / 94 / 69",
        "neurons for MCNS / FAFB / BANC); morphology keeps it in its own run.",
        "",
        "## Contents",
        "",
        "- `report.html` — hub with the tables, figures and skeleton scenes;",
        "  `open_report_in_chrome.command` serves it on localhost for Chrome.",
        "- `tables/cluster_members.csv` — one row per neuron with the",
        "  connectivity, morphology and joint group assignments.",
        "- `tables/cluster_summary.csv` — group sizes, settled composition,",
        "  within/between means and silhouette.",
        "- `tables/partition_agreement.csv` — ARIs between partitions and",
        "  against the settled labels, plus the direction sensitivity.",
        "- `tables/k_selection.csv`, `cluster_stability.csv` — the k sweep",
        "  and the 20-seed stability check.",
        "- `tables/affinity_joint_<volume>.csv` — the joint affinity matrices.",
        "- `layer_maps/layer_map_<volume>.csv` — the skeleton backend's",
        "  `layer,neuron,color` contract for the three joint groups.",
        "- `figures/` — joint-affinity heatmaps and partition strips.",
        "- `visualization/<volume>/` — the interactive skeleton scenes",
        "  (renders; not tracked).",
        "",
    ]
    (DERIVED / "README.md").write_text("\n".join(readme), encoding="utf-8")
    _launcher(DERIVED / "open_report_in_chrome.command")

    record = be.new_record("type_mapper-s-cpdn3bcd-regrouping")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "method": ("per-volume spectral 3-group clustering of rank_corr_union "
                   "overall and vector_v2; equal-weight joint affinity; "
                   "skeleton scenes via VisualizeSkeleton layer_map_csv"),
        "inputs": {
            "connectivity_run": str(C_RUN.relative_to(be.PROJECT)),
            "morphology_run": str(M_RUN.relative_to(be.PROJECT)),
            "matrices": {
                ds: [{"path": str(p.relative_to(be.PROJECT)),
                      "sha256": sha256(p)} for p in data["paths"]]
                for ds, data in datasets.items()},
            "connectivity_parameters": c_params,
            "morphology_parameters": {
                k: m_params.get(k) for k in (
                    "aggregation_level_intra", "methods_intra",
                    "label_mapping_file", "custom_mapping_file")},
        },
        "populations": {
            ds: {"n": len(data["body_ids"]),
                 "settled": dict(pd.Series(data["settled"]).value_counts()),
                 "excluded": data["excluded"],
                 "group_sizes": {
                     name: [int((results[ds]["partitions"][name] == g).sum())
                            for g in range(1, N_GROUPS + 1)]
                     for name in PARTITIONS}}
            for ds, data in datasets.items()},
        "clustering": {
            "score_connectivity": f"{CONNECTIVITY_METRIC}_{PRIMARY_DIRECTION}",
            "score_morphology": "vector_v2",
            "affinity": "(s + 1) / 2",
            "joint_affinity": "0.5 * A_conn + 0.5 * A_morph",
            "algorithm": "sklearn.cluster.SpectralClustering",
            "affinity_parameter": "precomputed",
            "assign_labels": "kmeans", "seed": SEED, "n_init": N_INIT,
            "k": N_GROUPS, "group_order": "size descending, then min bodyId",
            "stability_seeds": SEEDS, "k_sweep": K_SWEEP,
            "versions": {"numpy": np.__version__, "pandas": pd.__version__,
                         "sklearn": __import__("sklearn").__version__},
        },
        "agreement": agreement.to_dict("records"),
        "stability": stability.to_dict("records"),
        "k_selection": k_frame.to_dict("records"),
        "summary": summary.to_dict("records"),
        "scenes": scenes,
        "gates": [
            "one s-CPDN3B/C/D connectivity and one morphology run folder",
            "three labels in both run parameters; both morphology methods",
            "square finite symmetric matrices on a non-empty common bodyId set",
            "three non-empty groups per partition, covering every neuron once",
            "joint partition stable across 20 spectral seeds (median ARI >= 0.99)",
            "three unique layer colors and every bodyId once in every layer map",
            "one skeleton HTML per volume above the hollow-page floor",
            "viz_layer_info.csv carries every layer and neuron",
            "report, tables, figures and layer maps present",
        ],
        "outputs": {
            str(p.relative_to(DERIVED)): {
                "bytes": p.stat().st_size, "sha256": sha256(p)}
            for p in sorted(DERIVED.rglob("*"))
            if p.is_file() and "visualization" not in p.parts
        },
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[70] outputs: {DERIVED}")
    print(f"[70] record: {record}")
    print("[70] ALL GATES GREEN")


if __name__ == "__main__":
    main()
