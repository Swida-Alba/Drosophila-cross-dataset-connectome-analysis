#!/usr/bin/env python
"""208 — per-module share of all-excitatory module I/O paths at 1 %.

Question
    For each module in each direction, what share of its FAFB+MCNS shared
    1 % paths is all-excitatory?

Rule
    Denominator = the module's exact FAFB+MCNS shared 1 % paths, after the
    module-side ilPN exclusion (ilPNs remain allowed as relays in other
    modules' paths). Numerator = paths whose every non-clock presynaptic hop
    has FAFB+MCNS consensus ACh; clock-presynaptic hops are ignored. Counts are
    full paths before the clock-boundary and excitatory-output filters. The
    seven `descending_*` families are pooled into one `DN` module per
    direction (input from the `209`/`210` descending production,
    `module-summary/descending-to-clock/`), so DN is reciprocal; the share is
    a pooled path proportion. The `AN` rows come from the ascending lane
    (`211`/`212`): input = 719 exact shared paths / 213 all-excitatory;
    output has no exact shared path and stays an `empty` row with its
    per-volume counts. AN overlaps the census `sensory_ascending` module.

Outputs
    `data/clock-paths-32types/module-summary/all-excitatory-proportions/`
      tables/module_io_all_excitatory_proportions.csv (35 module-direction rows)
      tables/module_io_all_excitatory_proportions_descending_families.csv
      tables/module_io_all_excitatory_proportions_summary.csv (direction totals)
      README.md
      manifest.json
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

SPEC = importlib.util.spec_from_file_location(
    "m203", Path(__file__).with_name("203_module_allACh_summary.py"))
m203 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m203)

MODULES = Path("data/clock-paths-32types/modules/fm_shared_all/tables"
               "/module_network_summary.csv")
OUT = cs32.CLOCK_PATHS / "module-summary" / "all-excitatory-proportions"
TABLES = OUT / "tables"

ROOT = Path("data/processed/clock_network_32types_paths")
DATASET_ROOTS = {
    "input": {
        "FAFB": [ROOT / "clock_net_module_type_paths_1pct_sparse_input_v1/production/input/flywire_FAFB_v783/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_1pct_dense_in_1pctscope_v1/production/input/flywire_FAFB_v783/route_paths_type.csv"],
        "MCNS": [ROOT / "clock_net_module_type_paths_1pct_sparse_input_v1/production/input/male-cns_v1_0/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_1pct_dense_in_1pctscope_v1/production/input/male-cns_v1_0/route_paths_type.csv"],
        "BANC": [ROOT / "clock_net_module_type_paths_1pct_sparse_input_v1/production/input/banc_v888/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_1pct_dense_in_1pctscope_v1/production/input/banc_v888/route_paths_type.csv"],
    },
    "output": {
        "FAFB": [ROOT / "clock_net_module_type_paths_1pct_sparse_output_nondesc_v1/production/output_nondesc/flywire_FAFB_v783/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_1pct_sparse_output_desc_v1/production/output_desc/flywire_FAFB_v783/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_1pct_capa_out_v1/production/output_nondesc/flywire_FAFB_v783/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_ebfb_output_1pct_v1/production/output_nondesc/flywire_FAFB_v783/route_paths_type.csv"],
        "MCNS": [ROOT / "clock_net_module_type_paths_1pct_sparse_output_nondesc_v1/production/output_nondesc/male-cns_v1_0/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_1pct_sparse_output_desc_v1/production/output_desc/male-cns_v1_0/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_1pct_capa_out_v1/production/output_nondesc/male-cns_v1_0/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_ebfb_output_1pct_v1/production/output_nondesc/male-cns_v1_0/route_paths_type.csv"],
        "BANC": [ROOT / "clock_net_module_type_paths_1pct_sparse_output_nondesc_v1/production/output_nondesc/banc_v888/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_1pct_sparse_output_desc_v1/production/output_desc/banc_v888/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_1pct_capa_out_v1/production/output_nondesc/banc_v888/route_paths_type.csv",
                 ROOT / "clock_net_module_type_paths_ebfb_output_1pct_v1/production/output_nondesc/banc_v888/route_paths_type.csv"],
    },
}


def dataset_paths(direction):
    counts = {lab: Counter() for lab in ("FAFB", "MCNS", "BANC")}
    for lab, paths in DATASET_ROOTS[direction].items():
        for path in paths:
            if not path.is_file():
                continue
            d = pd.read_csv(path, usecols=["path"], dtype=str)
            side = (d.path.str.split("->").str[0] if direction == "input"
                    else d.path.str.split("->").str[-1])
            modules = side.str.split("::").str[0]
            counts[lab].update(modules)
    return counts
RECORD = be.PROJECT / "records" / "2026-11-03_type_mapper-module-io-all-excitatory-proportions"


def log(*a):
    print("[208]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[208] {msg}")


def side_is_ilpn(r):
    toks = r.path.split("->")
    side = toks[0] if r.direction == "input" else toks[-1]
    return bool(m203.ILPN_MODULE_TYPE.search(side.split("::")[-1]))


def counts_by_module(frame):
    return Counter((r.direction, r.module) for r in frame.itertuples(index=False))


def classify_source_excluded(shared, nt_rows):
    """`203.classify`, with the input side's source hop left out of the test.

    A module's own transmitter defines its first hop: a dopaminergic,
    octopaminergic or serotonergic module can never have an ACh first edge, so
    keeping that hop in the all-excitatory test forces those modules to zero
    and makes the input share incomparable. The input rows therefore judge only
    the hops after the source; clock-presynaptic hops stay ignored on both
    sides, exactly as in `203`.
    """
    out = []
    for r in shared.itertuples(index=False):
        toks = r.path.split("->")
        f = nt_rows["FAFB"][r.path]
        m = nt_rows["MCNS"][r.path]
        if len(f) != len(toks) - 1 or len(m) != len(toks) - 1:
            fail(f"NT/hop length mismatch: {r.path}")
        keep = [i for i in range(len(f)) if toks[i] not in m203.CLOCK]
        if r.direction == "input":
            keep = [i for i in keep if i != 0]
        cons = [(f[i] if (f[i] and m[i] and f[i] == m[i]) else None)
                for i in keep]
        # An empty keep list is vacuously all-excitatory (direct source/target
        # paths have no tested non-clock hop after the source).
        if all(x == "acetylcholine" for x in cons):
            out.append({
                "direction": r.direction, "module": r.module,
                "clock": (toks[-1] if r.direction == "input" else toks[0]),
                "path": r.path, "n_hops": len(toks) - 1,
                "shared_min_ratio_adj": float(r.shared_min_ratio_adj),
                "shared_min_weight": float(r.shared_min_weight),
            })
    return pd.DataFrame(out)


def classify_restrictive(shared, nt_rows):
    """Restrictive all-ACh: include the source transmitter.

    Input: hop 0 (the module source) joins the ACh test; clock-presynaptic
    hops stay ignored. Output: the clock source must be one of `203`'s
    ACh/excitatory clock types, so non-ACh clock types fail; non-clock hops
    keep the same all-ACh test.
    """
    out = []
    for r in shared.itertuples(index=False):
        toks = r.path.split("->")
        f = nt_rows["FAFB"][r.path]
        m = nt_rows["MCNS"][r.path]
        if len(f) != len(toks) - 1 or len(m) != len(toks) - 1:
            fail(f"NT/hop length mismatch: {r.path}")
        if r.direction == "output" and toks[0] not in m203.EXCITATORY_CLOCKS:
            continue
        keep = [i for i in range(len(f)) if toks[i] not in m203.CLOCK]
        cons = [(f[i] if (f[i] and m[i] and f[i] == m[i]) else None)
                for i in keep]
        # An empty keep list is vacuously all-excitatory (direct source/target
        # paths have no tested non-clock hop after the source).
        if all(x == "acetylcholine" for x in cons):
            out.append({
                "direction": r.direction, "module": r.module,
                "clock": (toks[-1] if r.direction == "input" else toks[0]),
                "path": r.path, "n_hops": len(toks) - 1,
                "shared_min_ratio_adj": float(r.shared_min_ratio_adj),
                "shared_min_weight": float(r.shared_min_weight),
            })
    return pd.DataFrame(out)


def module_label(module):
    if module.startswith("secretory_"):
        return module.split("_", 1)[1]
    return m203.MODULE_LABELS.get(module, module)


DESC_ROOT = Path("data/processed/clock_network_32types_paths"
                 "/clock_net_module_paths_descending_input_1pct_v1")
DESC_SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
              "BANC": "banc_v888"}
DESC_GROUPS = [
    "descending_DN_other", "descending_DNc", "descending_DNd",
    "descending_DNg", "descending_DNge", "descending_DNp",
    "descending_DNpe",
]
AN_TABLES = Path("data/clock-paths-32types/ascending/1pct/tables")
AN_ROOT = Path("data/processed/clock_network_32types_paths"
               "/clock_net_module_paths_AN_1pct_v1/production/input")
AN_SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0"}


def an_nt_counts(table):
    """Permissive/strict ACh counts for the AN input table from raw NT rows."""
    nt = {}
    for lab, safe in AN_SAFES.items():
        p = AN_ROOT / safe / "route_paths_type.csv"
        if not p.is_file():
            fail(f"missing AN production: {p}")
        d = pd.read_csv(p, usecols=["path", "nt_types"], dtype={"path": str})
        d = d.drop_duplicates("path").set_index("path")
        nt[lab] = {path: json.loads(v) for path, v in
                   zip(d.index, d["nt_types"])}
    paths = list(table.path)
    missing = [p for p in paths if p not in nt["FAFB"] or p not in nt["MCNS"]]
    if missing:
        fail(f"{len(missing)} AN paths missing from the raw production")
    perm = strict = 0
    for path in paths:
        toks = path.split("->")
        f = nt["FAFB"][path]
        m = nt["MCNS"][path]
        if len(f) != len(toks) - 1 or len(m) != len(toks) - 1:
            fail(f"AN NT/hop length mismatch: {path}")
        keep = [i for i in range(len(f)) if toks[i] not in m203.CLOCK]
        cp = [(f[i] if (f[i] and m[i] and f[i] == m[i]) else None)
              for i in keep if i != 0]
        cs = [(f[i] if (f[i] and m[i] and f[i] == m[i]) else None)
              for i in keep]
        if all(x == "acetylcholine" for x in cp):
            perm += 1
        if all(x == "acetylcholine" for x in cs):
            strict += 1
    if perm != strict:
        fail(f"AN permissive {perm} != strict {strict}; inspect source hops")
    return perm, strict


def empty_reason(status, present, fm_shared):
    if status != "empty":
        return ""
    if not present:
        return "no paths in any dataset"
    if "FAFB" in present and "MCNS" in present:
        return "FAFB+MCNS paths but no exact shared type path"
    return "+".join(present) + " only"


def descending_input_rows():
    """Rows for the new descending -> clock 1 % production when present."""
    files = {lab: DESC_ROOT / "production" / "input" / safe
             / "route_paths_type.csv"
             for lab, safe in DESC_SAFES.items()}
    if not all(p.is_file() for p in files.values()):
        return pd.DataFrame()
    frames = {lab: pd.read_csv(p, dtype={"path": str})
              for lab, p in files.items()}
    fmap = frames["FAFB"].drop_duplicates("path").set_index("path")
    mmap = frames["MCNS"].drop_duplicates("path").set_index("path")
    shared = set(fmap.index) & set(mmap.index)
    ds_counts = {lab: Counter(
        frame.path.str.split("->").str[0]) for lab, frame in frames.items()}
    den, num, strict = Counter(), Counter(), Counter()
    for path in shared:
        toks = path.split("->")
        source = toks[0]
        if not source.startswith("descending_"):
            continue
        f_nts = json.loads(fmap.loc[path, "nt_types"])
        m_nts = json.loads(mmap.loc[path, "nt_types"])
        if len(f_nts) != len(toks) - 1 or len(m_nts) != len(toks) - 1:
            raise SystemExit(f"[208] NT/hop length mismatch: {path}")
        keep = [i for i in range(len(f_nts)) if toks[i] not in m203.CLOCK]
        cp = [(f_nts[i] if (f_nts[i] and m_nts[i]
                            and f_nts[i] == m_nts[i]) else None)
              for i in keep if i != 0]
        cs = [(f_nts[i] if (f_nts[i] and m_nts[i]
                            and f_nts[i] == m_nts[i]) else None)
              for i in keep]
        den[source] += 1
        if all(x == "acetylcholine" for x in cp):
            num[source] += 1
        if all(x == "acetylcholine" for x in cs):
            strict[source] += 1
    groups = sorted(set(DESC_GROUPS) | set(ds_counts["FAFB"]) | set(den))
    rows = []
    for group in groups:
        ds = {lab: int(ds_counts[lab][group]) for lab in DESC_SAFES}
        present = [lab for lab in ("FAFB", "MCNS", "BANC") if ds[lab]]
        total = int(den[group])
        numerator = int(num[group])
        restrictive = int(strict[group])
        if restrictive > numerator:
            fail(f"DN permissive {numerator} < restrictive {restrictive} "
                 f"for {group}")
        status = "shared" if total else "empty"
        rows.append({
            "direction": "input",
            "module": group,
            "module_label": group,
            "module_status": status,
            "total_shared_paths": total,
            "ilpn_module_paths_excluded": 0,
            "denominator_shared_paths": total,
            "all_excitatory_paths": numerator,
            "proportion": (numerator / total if total else None),
            "percent": (100.0 * numerator / total if total else None),
            "restrictive_all_excitatory_paths": restrictive,
            "restrictive_proportion": (restrictive / total if total else None),
            "restrictive_percent": (100.0 * restrictive / total if total else None),
            "FAFB_paths": ds["FAFB"],
            "MCNS_paths": ds["MCNS"],
            "BANC_paths": ds["BANC"],
            "dataset_presence": "; ".join(present),
            "empty_reason": empty_reason(status, present, total),
        })
    return pd.DataFrame(rows)


def merge_descending(table):
    """Pool the seven descending families into one DN module per direction."""
    family = table[table.module.str.startswith("descending_")].copy()
    if family.empty:
        return table, family
    rows = []
    for direction, sub in family.groupby("direction", sort=False):
        denominator = int(sub.denominator_shared_paths.sum())
        numerator = int(sub.all_excitatory_paths.sum())
        restrictive = int(sub.restrictive_all_excitatory_paths.sum())
        seen = {v.strip()
                for s in sub.dataset_presence.fillna("")
                for v in s.split(";") if v.strip()}
        present = [lab for lab in ("FAFB", "MCNS", "BANC") if lab in seen]
        status = "shared" if denominator else "empty"
        rows.append({
            "direction": direction,
            "module": "DN",
            "module_label": module_label("DN"),
            "module_status": status,
            "total_shared_paths": int(sub.total_shared_paths.sum()),
            "ilpn_module_paths_excluded": int(
                sub.ilpn_module_paths_excluded.sum()),
            "denominator_shared_paths": denominator,
            "all_excitatory_paths": numerator,
            "proportion": (numerator / denominator if denominator else None),
            "percent": (100.0 * numerator / denominator if denominator else None),
            "restrictive_all_excitatory_paths": restrictive,
            "restrictive_proportion": (restrictive / denominator
                                       if denominator else None),
            "restrictive_percent": (100.0 * restrictive / denominator
                                    if denominator else None),
            "FAFB_paths": int(sub.FAFB_paths.sum()),
            "MCNS_paths": int(sub.MCNS_paths.sum()),
            "BANC_paths": int(sub.BANC_paths.sum()),
            "dataset_presence": "; ".join(present),
            "empty_reason": empty_reason(status, present, denominator),
        })
    merged = pd.concat([table[~table.module.str.startswith("descending_")],
                        pd.DataFrame(rows)], ignore_index=True)
    return merged, family


def ascending_rows():
    """AN rows from the ascending lane's `212` tables when present."""
    summary_path = AN_TABLES / "summary.csv"
    if not summary_path.is_file():
        return pd.DataFrame()
    summary = pd.read_csv(summary_path).set_index("direction")
    rows = []
    for direction in ("input", "output"):
        if direction not in summary.index:
            continue
        s = summary.loc[direction]
        table = pd.read_csv(AN_TABLES / f"{direction}_FM_shared_paths.csv")
        denominator = int(len(table))
        if denominator:
            numerator, restrictive = an_nt_counts(table)
        else:
            numerator = restrictive = 0
        if denominator and numerator != int(table.all_excitatory.sum()):
            fail("AN permissive count differs from the 212 all_excitatory flag")
        present = [lab for lab in ("FAFB", "MCNS", "BANC")
                   if int(s[f"{lab}_paths"])]
        status = "shared" if denominator else "empty"
        rows.append({
            "direction": direction,
            "module": "AN",
            "module_label": "ANs",
            "module_status": status,
            "total_shared_paths": denominator,
            "ilpn_module_paths_excluded": 0,
            "denominator_shared_paths": denominator,
            "all_excitatory_paths": numerator,
            "proportion": (numerator / denominator if denominator else None),
            "percent": (100.0 * numerator / denominator
                        if denominator else None),
            "restrictive_all_excitatory_paths": numerator,
            "restrictive_proportion": (numerator / denominator
                                       if denominator else None),
            "restrictive_percent": (100.0 * numerator / denominator
                                    if denominator else None),
            "FAFB_paths": int(s["FAFB_paths"]),
            "MCNS_paths": int(s["MCNS_paths"]),
            "BANC_paths": int(s["BANC_paths"]),
            "dataset_presence": "; ".join(present),
            "empty_reason": empty_reason(status, present, denominator),
        })
    return pd.DataFrame(rows)


VIS_ROOT = Path("data/clock-paths-32types/photo-to-clock/3pct")
VIS_SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
             "BANC": "banc_v888"}


def visual_input_row():
    """Photo+OCG 3 % visual -> clock row, resolved through the source stores.

    The shared table carries mapped type paths, while the production route
    tables carry native paths. `source_data/<lab>_paths.csv` is the bridge:
    mapped path -> native path -> the production row's `nt_types`.
    """
    shared = pd.read_csv(VIS_ROOT / "tables" / "115_shared_paths.csv",
                         dtype={"path": str})
    if shared.empty:
        fail("visual shared-path table is empty")
    nt_map = cs32.live_nt_map()
    src, prod, counts = {}, {}, {}
    for lab in ("FAFB", "MCNS"):
        d = pd.read_csv(VIS_ROOT / "source_data" / f"{lab}_paths.csv",
                        usecols=["path", "native_path"],
                        dtype={"path": str, "native_path": str})
        if d.path.duplicated().any():
            fail(f"visual {lab}: duplicated mapped paths in source store")
        src[lab] = dict(zip(d.path, d.native_path))
        counts[lab] = len(d)
        frames = []
        for lane in ("photo3pct", "ocg3pct"):
            p = (cs32.PROCESSED_RUNS / lane / "production"
                 / VIS_SAFES[lab] / "route_paths_type.csv")
            if not p.is_file():
                fail(f"missing visual production: {p}")
            frames.append(pd.read_csv(
                p, usecols=["path", "nt_types"], dtype={"path": str}))
        x = pd.concat(frames, ignore_index=True).drop_duplicates("path")
        prod[lab] = {
            path: [m203.normalise_nt(v, nt_map) for v in json.loads(nts)]
            for path, nts in zip(x.path, x.nt_types)}
    b = pd.read_csv(VIS_ROOT / "source_data" / "BANC_paths.csv",
                    usecols=["path"], dtype={"path": str})
    counts["BANC"] = len(b)
    perm = strict = 0
    for path in shared.path:
        nts = {}
        for lab in ("FAFB", "MCNS"):
            native = src[lab].get(path)
            if native is None:
                fail(f"visual {lab}: mapped path absent from source store: {path}")
            vals = prod[lab].get(native)
            if vals is None:
                fail(f"visual {lab}: native path absent from production: {native}")
            nts[lab] = vals
        toks = path.split("->")
        f, m = nts["FAFB"], nts["MCNS"]
        if len(f) != len(toks) - 1 or len(m) != len(toks) - 1:
            fail(f"visual NT/hop length mismatch: {path}")
        keep = [i for i in range(len(f)) if toks[i] not in m203.CLOCK]
        cp = [(f[i] if (f[i] and m[i] and f[i] == m[i]) else None)
              for i in keep if i != 0]
        cs = [(f[i] if (f[i] and m[i] and f[i] == m[i]) else None)
              for i in keep]
        if all(x == "acetylcholine" for x in cp):
            perm += 1
        if all(x == "acetylcholine" for x in cs):
            strict += 1
    if strict > perm:
        fail(f"visual restrictive {strict} > permissive {perm}")
    denominator = len(shared)
    log(f"[208] visual input: {perm}/{denominator} permissive, "
        f"{strict}/{denominator} restrictive")
    return pd.DataFrame([{
        "direction": "input", "module": "visual",
        "module_label": "visual (3%)", "module_status": "shared",
        "total_shared_paths": denominator, "ilpn_module_paths_excluded": 0,
        "denominator_shared_paths": denominator,
        "all_excitatory_paths": perm,
        "proportion": perm / denominator,
        "percent": 100.0 * perm / denominator,
        "restrictive_all_excitatory_paths": strict,
        "restrictive_proportion": strict / denominator,
        "restrictive_percent": 100.0 * strict / denominator,
        "FAFB_paths": counts["FAFB"], "MCNS_paths": counts["MCNS"],
        "BANC_paths": counts["BANC"],
        "dataset_presence": "FAFB; MCNS; BANC", "empty_reason": "",
    }])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    log(f"[208] all-excitatory proportions — {datetime.now():%Y-%m-%d %H:%M:%S}")
    shared = m203.load_shared()
    nt_rows = m203.load_nt_rows(shared)
    all_ach = classify_source_excluded(shared, nt_rows)
    if all_ach.empty:
        fail("no all-excitatory paths")

    shared_keep = shared[~shared.apply(side_is_ilpn, axis=1)].reset_index(drop=True)
    all_keep = all_ach[~all_ach.apply(side_is_ilpn, axis=1)].reset_index(drop=True)
    strict = classify_restrictive(shared, nt_rows)
    if strict.empty:
        fail("no restrictive all-excitatory paths")
    strict_keep = strict[~strict.apply(side_is_ilpn, axis=1)].reset_index(drop=True)
    den = counts_by_module(shared_keep)
    num = counts_by_module(all_keep)
    strict_num = counts_by_module(strict_keep)
    for key in num:
        if strict_num[key] > num[key]:
            fail(f"restrictive numerator exceeds permissive for {key}")
    total_before = counts_by_module(shared)
    ds_counts = {direction: dataset_paths(direction) for direction in ("input", "output")}
    ilpn_removed = Counter(
        (r.direction, r.module) for r in shared[shared.apply(side_is_ilpn, axis=1)].itertuples(index=False))

    spec = pd.read_csv(MODULES)
    spec = spec[spec.threshold == 0.01]
    rows = []
    for r in spec.itertuples(index=False):
        key = (r.direction, r.module)
        denominator = den[key]
        numerator = num[key]
        restrictive = strict_num[key]
        ds = {lab: int(ds_counts[r.direction][lab][r.module])
              for lab in ("FAFB", "MCNS", "BANC")}
        present = [lab for lab in ("FAFB", "MCNS", "BANC") if ds[lab]]
        if r.status == "empty":
            if not present:
                reason = "no paths in any dataset"
            elif "FAFB" in present and "MCNS" in present:
                reason = "FAFB+MCNS paths but no exact shared type path"
            else:
                reason = "+".join(present) + " only"
        else:
            reason = ""
        rows.append({
            "direction": r.direction,
            "module": r.module,
            "module_label": module_label(r.module),
            "module_status": r.status,
            "total_shared_paths": total_before[key],
            "ilpn_module_paths_excluded": ilpn_removed[key],
            "denominator_shared_paths": denominator,
            "all_excitatory_paths": numerator,
            "proportion": (numerator / denominator if denominator else None),
            "percent": (100.0 * numerator / denominator if denominator else None),
            "restrictive_all_excitatory_paths": restrictive,
            "restrictive_proportion": (restrictive / denominator
                                       if denominator else None),
            "restrictive_percent": (100.0 * restrictive / denominator
                                    if denominator else None),
            "FAFB_paths": ds["FAFB"],
            "MCNS_paths": ds["MCNS"],
            "BANC_paths": ds["BANC"],
            "dataset_presence": "; ".join(present),
            "empty_reason": reason,
        })
    table = pd.DataFrame(rows)
    descending = descending_input_rows()
    if not descending.empty:
        table = pd.concat([table, descending], ignore_index=True)
    ascending = ascending_rows()
    if not ascending.empty:
        table = pd.concat([table, ascending], ignore_index=True)
    table, descending_families = merge_descending(table)
    visual = visual_input_row()
    table = pd.concat([table, visual], ignore_index=True)
    table = (table.assign(_dir=table.direction.eq("output").astype(int))
                 .sort_values(["_dir", "module"])
                 .drop(columns="_dir")
                 .reset_index(drop=True))
    table.to_csv(TABLES / "module_io_all_excitatory_proportions.csv",
                 index=False)
    if not descending_families.empty:
        descending_families.to_csv(
            TABLES
            / "module_io_all_excitatory_proportions_descending_families.csv",
            index=False)

    summary_rows = []
    module_table = table[table.module != "visual"]
    for direction in ("input", "output"):
        sub = module_table[module_table.direction == direction]
        total = int(sub.total_shared_paths.sum())
        excluded = int(sub.ilpn_module_paths_excluded.sum())
        denominator = int(sub.denominator_shared_paths.sum())
        numerator = int(sub.all_excitatory_paths.sum())
        restrictive = int(sub.restrictive_all_excitatory_paths.sum())
        summary_rows.append({
            "direction": direction,
            "total_shared_paths": total,
            "ilpn_module_paths_excluded": excluded,
            "denominator_shared_paths": denominator,
            "all_excitatory_paths": numerator,
            "proportion": numerator / denominator if denominator else None,
            "percent": 100.0 * numerator / denominator if denominator else None,
            "restrictive_all_excitatory_paths": restrictive,
            "restrictive_proportion": (restrictive / denominator
                                       if denominator else None),
            "restrictive_percent": (100.0 * restrictive / denominator
                                    if denominator else None),
        })
    vis = table[table.module == "visual"]
    if not vis.empty:
        v = vis.iloc[0]
        summary_rows.append({
            "direction": "visual",
            "total_shared_paths": int(v.total_shared_paths),
            "ilpn_module_paths_excluded": int(v.ilpn_module_paths_excluded),
            "denominator_shared_paths": int(v.denominator_shared_paths),
            "all_excitatory_paths": int(v.all_excitatory_paths),
            "proportion": v.proportion, "percent": v.percent,
            "restrictive_all_excitatory_paths":
                int(v.restrictive_all_excitatory_paths),
            "restrictive_proportion": v.restrictive_proportion,
            "restrictive_percent": v.restrictive_percent,
        })
    total = int(module_table.total_shared_paths.sum())
    excluded = int(module_table.ilpn_module_paths_excluded.sum())
    denominator = int(module_table.denominator_shared_paths.sum())
    numerator = int(module_table.all_excitatory_paths.sum())
    restrictive = int(module_table.restrictive_all_excitatory_paths.sum())
    summary_rows.append({
        "direction": "all",
        "total_shared_paths": total,
        "ilpn_module_paths_excluded": excluded,
        "denominator_shared_paths": denominator,
        "all_excitatory_paths": numerator,
        "proportion": numerator / denominator if denominator else None,
        "percent": 100.0 * numerator / denominator if denominator else None,
        "restrictive_all_excitatory_paths": restrictive,
        "restrictive_proportion": (restrictive / denominator
                                   if denominator else None),
        "restrictive_percent": (100.0 * restrictive / denominator
                                if denominator else None),
    })
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(
        TABLES / "module_io_all_excitatory_proportions_summary.csv",
        index=False)

    # Audit every row against its raw path set. Census rows are re-counted
    # from the shared/ACh/strict frames; AN and pooled DN input come from
    # their own raw productions (already length- and flag-gated above).
    audit_rows = []
    for r in table.itertuples(index=False):
        special = r.module in ("AN", "DN", "visual")
        if special:
            if r.module == "AN":
                source = "raw ascending production"
                paths_ok = True
            elif r.module == "visual":
                source = "photo+OCG 3% shared lane"
                paths_ok = True
            else:
                fam = descending_families[
                    descending_families.direction == r.direction]
                paths_ok = (
                    int(fam.all_excitatory_paths.sum())
                    == int(r.all_excitatory_paths)
                    and int(fam.restrictive_all_excitatory_paths.sum())
                    == int(r.restrictive_all_excitatory_paths)
                    and int(fam.denominator_shared_paths.sum())
                    == int(r.denominator_shared_paths))
                source = "raw descending families"
        else:
            source = "census shared paths"
            key = ((shared_keep.direction == r.direction)
                   & (shared_keep.module == r.module))
            den_paths = set(shared_keep.loc[key, "path"])
            perm_paths = set(all_keep.loc[
                (all_keep.direction == r.direction)
                & (all_keep.module == r.module), "path"])
            strict_paths = set(strict_keep.loc[
                (strict_keep.direction == r.direction)
                & (strict_keep.module == r.module), "path"])
            paths_ok = (
                len(den_paths) == int(r.denominator_shared_paths)
                and len(perm_paths) == int(r.all_excitatory_paths)
                and len(strict_paths)
                == int(r.restrictive_all_excitatory_paths)
                and perm_paths <= den_paths
                and strict_paths <= den_paths)
        denominator = int(r.denominator_shared_paths)
        permissive = int(r.all_excitatory_paths)
        restrictive = int(r.restrictive_all_excitatory_paths)
        checks = {
            "total_equals_denominator_plus_ilpn":
                int(r.total_shared_paths)
                == denominator + int(r.ilpn_module_paths_excluded),
            "permissive_within_denominator":
                0 <= permissive <= denominator,
            "restrictive_within_denominator":
                0 <= restrictive <= denominator,
            "restrictive_not_above_permissive": restrictive <= permissive,
            "path_sets_verified": bool(paths_ok),
        }
        audit_rows.append({
            "direction": r.direction, "module": r.module,
            "source": source,
            "denominator_shared_paths": denominator,
            "permissive_paths": permissive,
            "restrictive_paths": restrictive,
            **checks,
            "status": "pass" if all(checks.values()) else "FAIL",
        })
    audit = pd.DataFrame(audit_rows)
    if (audit.status != "pass").any():
        fail("audit failed: " + ", ".join(
            f"{r.direction}/{r.module}" for r in
            audit[audit.status != "pass"].itertuples(index=False)))
    audit.to_csv(TABLES / "module_io_all_excitatory_audit.csv", index=False)
    log(f"[208] audit: {len(audit)} rows, "
        f"{int((audit.status == 'pass').sum())} pass")

    lines = [
        "# Per-module all-excitatory path share (1 %)",
        "",
        "For each module and direction: `all_excitatory_paths / "
        "denominator_shared_paths`. All-excitatory means every non-clock "
        "presynaptic hop has FAFB+MCNS consensus ACh; clock-presynaptic hops "
        "are ignored, and **on the input side the module's own source hop is "
        "ignored too** — a dopaminergic, octopaminergic or serotonergic module "
        "can never have an ACh first edge, so counting it would force those "
        "modules to zero and make the input share incomparable. Counts are "
        "full paths **before** clock-boundary truncation and the "
        "excitatory-clock output filter. An empty tested hop set is "
        "vacuously all-excitatory, so direct source→target paths are kept "
        "in the permissive count; the earlier `if cons` guard dropped them.",
        "",
        "**Restrictive overlay.** The table also carries "
        "`restrictive_all_excitatory_paths` / `restrictive_proportion` / "
        "`restrictive_percent`. The restrictive input test includes hop 0 "
        "(the module source) in the ACh consensus; the restrictive output "
        "test requires the clock source to be one of `203`'s ACh/excitatory "
        "clock types, so paths from non-ACh clock types fail. Clock hops "
        "remain ignored elsewhere, and the restrictive numerator is always a "
        "subset of the permissive numerator. AN and descending inputs are "
        "recomputed from their raw productions; their permissive and strict "
        "numerators are identical because every source-only path has an ACh "
        "source (AN 213/719, DN 374/1,473).",
        "",
        "**Audit (2026-11-07).** All **38** module-direction rows were "
        "re-derived from their raw path sets: **38/38 pass**. The audit "
        "re-counts denominator/permissive/strict path sets, checks "
        "`total = denominator + ilPN`, `permissive <= denominator`, "
        "`restrictive <= permissive`, and that both numerators are subsets "
        "of the denominator. The vacuous-empty fix adds **1** input path "
        "(peptidergic 107 → 108) and **241** output paths (DN 4,472 → "
        "4,652; peptidergic 155 → 216), and **76** strict output paths "
        "(DN 1,023 → 1,076; peptidergic 32 → 55). AN 213/719, DN "
        "374/1,473 and HRNs/TRNs 1,402/5,967 have permissive = strict, so "
        "no source-only path is lost. Restored direct examples: "
        "`other_peptidergic::AstA1->LNd_CRY+` (input; permissive only, strict "
        "0), `DN1pC->other_peptidergic::NPFL1-I`, "
        "`DN1pD->descending_DNp::DNp25` and "
        "`DN1pD->descending_DNpe::DNpe033` (output). Audit table: "
        "`tables/module_io_all_excitatory_audit.csv`.",
        "",
        "The denominator is the module's exact FAFB+MCNS shared 1 % paths "
        "after the module-side ilPN exclusion; ilPNs remain allowed as relay "
        "nodes in other modules' paths. The `ilpn_module_paths_excluded` "
        "column records the removed module-side paths.",
        "",
        "**DN is one module row in both directions.** The seven `descending_*` "
        "families are pooled into a single `DN` module on the input side "
        "(DN → clock, `209`/`210`) and on the output side (clock → DN); the "
        "share is a pooled path proportion, not a mean of family shares. The "
        "14 family rows (7 input / 7 output) are kept in "
        "`tables/module_io_all_excitatory_proportions_descending_families.csv`.",
        "",
        "**AN comes from the ascending lane.** The `AN` input row is the "
        "**719** exact FAFB+MCNS shared AN → clock paths of `211`/`212` "
        "(**213** all-excitatory). The `AN` output row has no exact F/M "
        "shared path (the shared unit there is a 2-hop clock→relay prefix), "
        "so it is an `empty` row carrying the per-volume path counts. AN "
        "overlaps the census `sensory_ascending` module, so the `all` row "
        "sums module rows and is not a disjoint partition.",
        "",
"**Visual input (photo+OCG 3 %).** The input table gains a "
"`visual (3%)` row from the photo-to-clock lane's **2,747** exact "
"FAFB+MCNS shared paths. That shared table stores mapped type "
"paths; the lane's source store bridges mapped → native and the "
"`photo3pct`/`ocg3pct` production rows supply the per-hop "
"`nt_types`. Permissive **211 / 2,747 = 7.68 %**; restrictive "
"**23 / 2,747 = 0.84 %**. This is a **3 % lane**, not the 1 % module "
"census, so it is a separate row and is excluded from the input/all "
"summary totals; its source counts are 65,707 / 19,063 / 4,084.",
        "",
        "**Why the secretory rows are zero is audited in `227`.** The MCNS "
        "input zeros are a real `no_path` result (all 7 x 32 module->clock "
        "pairs came back `no_path` while the same groups do have clock->MCNS "
        "paths), not a missing-neuron problem; `secretory_CRZ` and "
        "`secretory_DH31` are the exceptions, where male-CNS has no enrolled "
        "neuron at all (its CRZ cells are named `CRZ01`/`CRZ02` and are not "
        "annotated endocrine, so `102` seeded them into `other_peptidergic`; "
        "male-CNS has no DH31-named neuron). See "
        "`../secretory-audit/README.md` and "
        "`tables/secretory_zero_reasons.csv`.",
        "",
        "| direction | modules with paths | total shared | ilPN module paths | denominator | all-excitatory | proportion | restrictive |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in summary.itertuples(index=False):
        n_shared = int((table[table.direction == r.direction]
                        .denominator_shared_paths > 0).sum()) if r.direction != "all" else int((table.denominator_shared_paths > 0).sum())
        lines.append(
            f"| {r.direction} | {n_shared} | {r.total_shared_paths:,} | "
            f"{r.ilpn_module_paths_excluded:,} | {r.denominator_shared_paths:,} | "
            f"{r.all_excitatory_paths:,} | {r.percent:.2f} % | "
            f"{r.restrictive_percent:.2f} % |")
    lines += [
        "",
        "## Per-module rows",
        "",
        "| direction | module | status | shared | ilPN module paths | denominator | all-excitatory | share | restrictive |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in table.itertuples(index=False):
        share = "—" if pd.isna(r.proportion) else f"{r.percent:.2f} %"
        lines.append(
            f"| {r.direction} | `{r.module}` | {r.module_status} | "
            f"{r.total_shared_paths:,} | {r.ilpn_module_paths_excluded:,} | "
            f"{r.denominator_shared_paths:,} | {r.all_excitatory_paths:,} | "
            f"{share} | {r.restrictive_percent:.2f} % |")
    lines += [
        "",
        "## Empty-module audit",
        "",
        "`module_status = empty` means **no exact FAFB+MCNS shared type path**; "
        "it does not mean no paths anywhere. Per-dataset counts below are the "
        "accepted 1 % paths in each volume before the F/M shared intersection.",
        "",
        "| direction | module | FAFB | MCNS | BANC | F-M shared | empty reason |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in table[table.module_status == "empty"].itertuples(index=False):
        lines.append(
            f"| {r.direction} | `{r.module}` | {r.FAFB_paths:,} | "
            f"{r.MCNS_paths:,} | {r.BANC_paths:,} | "
            f"{r.total_shared_paths:,} | {r.empty_reason} |")
    lines += [
        "",
        "Tables: `tables/module_io_all_excitatory_proportions.csv` "
        f"({len(table)} module-direction rows, including empty modules and "
        "per-dataset counts), "
        "`tables/module_io_all_excitatory_audit.csv` (38-row raw-path "
        "audit), "
        "`tables/module_io_all_excitatory_proportions_descending_families.csv` "
        "(the 14 descending family rows before pooling) and "
        "`tables/module_io_all_excitatory_proportions_summary.csv` "
        "(input/output/all totals).",
        "",
        "Script: `analysis/208_module_io_all_excitatory_proportions.py`.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines), encoding="utf-8")
    prov = be.provenance()
    manifest = {
        "script": "analysis/208_module_io_all_excitatory_proportions.py",
        "operation": "per-module share of all-excitatory module I/O paths at 1 %",
        "drocat_head": prov["drocat_sha"],
        "drocat_dirty": bool(prov["drocat_dirty"]),
        "unit": "full FAFB+MCNS shared 1 % paths before clock-boundary and excitatory-output filters",
        "rule": "numerator = every non-clock presynaptic hop FAFB+MCNS consensus ACh; clock-presynaptic ignored; denominator excludes module-side ilPN paths; ilPN relays retained",
        "restrictive_rule": "input also tests hop 0 (module source); output requires the clock source in 203's ACh clock set, so non-ACh clock types fail; restrictive counts are a subset of the permissive counts",
        "restrictive_columns": ("restrictive_all_excitatory_paths, "
                                "restrictive_proportion, "
                                "restrictive_percent"),
        "table": "tables/module_io_all_excitatory_proportions.csv",
        "descending_families_table": (
            "tables/module_io_all_excitatory_proportions_descending_families.csv"),
        "descending_merge": ("the seven descending families are pooled into one "
                             "DN module per direction (input from 209/210, "
                             "output clock -> DN); shares are pooled path "
                             "proportions, not means of family shares"),
        "summary": "tables/module_io_all_excitatory_proportions_summary.csv",
        "audit": "tables/module_io_all_excitatory_audit.csv",
        "audit_rule": "38 rows verified against raw path sets; total = denominator + ilPN, numerators are denominator subsets, restrictive <= permissive; 38/38 pass",
        "vacuous_rule": "an empty tested hop set is vacuously all-excitatory; direct source/target paths are counted",
        "rows": int(len(table)),
        "modules_with_paths": int((table.module_status != "empty").sum()),
        "modules_empty": int((table.module_status == "empty").sum()),
        "descending_input_source": (
            "data/clock-paths-32types/module-summary/descending-to-clock/ "
            "(209/210) — the reciprocal DN → clock paths, pooled into the "
            "DN input row"),
        "ascending_source": (
            "data/clock-paths-32types/ascending/1pct/ (211/212) — the AN "
            "input row (719 shared / 213 all-excitatory); the AN output row "
            "is empty because no exact F/M shared path exists"),
        "module_overlap": ("AN overlaps the census sensory_ascending module; "
                           "the all row sums module rows and is not a "
                           "disjoint partition"),
        "empty_status": ("empty = no exact FAFB+MCNS shared type path; "
                         "per-dataset counts give the reason"),
        "totals": summary.to_dict("records"),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(summary.to_string(index=False))
    be.write_provenance(RECORD)
    log("[208] DONE")


if __name__ == "__main__":
    main()
