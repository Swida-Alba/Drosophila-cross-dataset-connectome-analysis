#!/usr/bin/env python
"""165 — photo-to-descending paths on the 32-type clock map.

Question
    Do the photo sources that reach the 32 clock types also reach the
    descending neurons, and which of those photo -> descending paths pass
    through a clock neuron?  The clock-paths photo lane stops at clock
    targets; the module lane runs clock -> descending.  This lane runs the
    missing direct photo -> descending search and keeps the clock-including
    subset as its standalone summary.

Inputs
    data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json
    data/clock-paths-32types/modules/census/module_scope_all.csv
    the three native neuron indexes (photo source membership)
    data/processed/clock_network_32types_paths/photo3pct/production/<ds>/
      route_paths_type.csv                       (photo -> clock 3 %)
    data/processed/clock_network_32types_paths/
      clock_net_module_type_paths_1pct_sparse_output_desc_v1/production/
      output_desc/<ds>/route_paths_type.csv      (clock -> DN, 1 %)

Outputs
    data/processed/clock_network_32types_paths/photo_to_descending_v1/
      preflight/bridge_hops_<level>_<ds>.csv
      mappings/<level>_<ds>.json
      runs/<level>/<ds>/{discover,produce}/parameters.txt
      discovery/<level>/<ds>/scope_table.csv
      scope/<level>/scope_common_<ds>.csv
      production/<level>/<ds>/route_paths_type.csv
      gate_<level>.csv
    data/clock-paths-32types/photo-to-descending/ (views, by 166)

Rule
    Photo sources = the photo lane's per-volume roster (R7 R8 R1-6
    HBeyelet on F/M; R7 R8 + the 11 BANC layer-2 types on BANC).
    Targets = the kept `descending` census rows, either the seven DN
    families (`descending_DNc`, ...) or exact native type labels
    (`descending_DNc::DNc01`, ...).

    DROCAT type-pruned COMPLETE lane, >=3 synapses, type-simple, top-1000
    per pair, exact realized min_ratio_adj > 3 %, per-pair scope.  Clock
    types are ordinary intermediates: the lane targets are DNs, so
    --allow-clock-relays is deliberately NOT passed (DROCAT derives its
    clock set from the target labels).  Clock inclusion is computed from
    the interior path tokens.

    The per-pair scope is raised above the discovered shortest path when
    the stored photo->clock and clock->DN tables show a clock bridge:
    max_hops = max(Lt + 1, shortest_photo->clock->DN + 1), capped at 14.
    That lets the direct search reach the clock-including routes without a
    global long-hop bound.  Family bounds are the scope supplier; the exact
    type run inherits them and marks every pair validation_cap.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
            "BANC": "banc_v888"}
LABELS = list(SAFES)
CLOCK = list(cs32.CLOCK_TYPES)
CLOCK_SET = set(CLOCK)
FAMILIES = ["DN_other", "DNc", "DNd", "DNg", "DNge", "DNp", "DNpe"]
BANC_LAYER2 = ["L1", "L2", "L3", "L4", "T1", "aMe1", "aMe3", "aMe6a",
               "aMe10", "MTe40", "cM09"]
PHOTO = {
    "FAFB": ["R7", "R8", "R1-6", "HBeyelet"],
    "MCNS": ["R7", "R8", "R1-6", "HBeyelet"],
    "BANC": ["R7", "R8"] + BANC_LAYER2,
}
NATIVE_SOURCE = {
    "R7": ("R7", "R7p", "R7y", "R7d", "R7_unclear"),
    "R8": ("R8", "R8p", "R8y", "R8d", "R8_unclear"),
    "R1-6": ("R1-6", "R1-R6"),
    "HBeyelet": ("HBeyelet",),
    **{t: (t,) for t in BANC_LAYER2},
}

THRESHOLD = 0.03
ASKED = 3
TOPK = 1000
SCOPE_PAD = 1
SCOPE_HARD_CAP = 0
DISCOVERY_CAP = 8
EXTRA_HOPS = 0
MAX_HOPS_CAP = 14

ROOT = cs32.PROCESSED_RUNS / "photo_to_descending_v1"
LANE = cs32.CLOCK_PATHS / "photo-to-descending"
PREFLIGHT = ROOT / "preflight"
MAPPINGS = ROOT / "mappings"
RUNS = ROOT / "runs"
DISCOVERY = ROOT / "discovery"
SCOPE = ROOT / "scope"
PRODUCTION = ROOT / "production"
PHOTO_PRODUCTION = cs32.PROCESSED_RUNS / "photo3pct" / "production"
CLOCK_DN = (cs32.PROCESSED_RUNS
            / "clock_net_module_type_paths_1pct_sparse_output_desc_v1"
            / "production" / "output_desc")
CENSUS = cs32.CLOCK_PATHS / "modules" / "census" / "module_scope_all.csv"


def log(*a):
    print("[165]", *a, flush=True)


def configure(threshold, tag, discovery_cap, extra_hops, top_k=1000):
    global THRESHOLD, DISCOVERY_CAP, EXTRA_HOPS, TOPK
    global ROOT, PREFLIGHT, MAPPINGS, RUNS, DISCOVERY, SCOPE, PRODUCTION
    THRESHOLD = float(threshold)
    DISCOVERY_CAP = int(discovery_cap)
    EXTRA_HOPS = int(extra_hops)
    TOPK = int(top_k)
    tag = tag or f"{THRESHOLD*100:g}pct"
    ROOT = cs32.PROCESSED_RUNS / f"photo_to_descending_{tag}_v1"
    PREFLIGHT = ROOT / "preflight"
    MAPPINGS = ROOT / "mappings"
    RUNS = ROOT / "runs"
    DISCOVERY = ROOT / "discovery"
    SCOPE = ROOT / "scope"
    PRODUCTION = ROOT / "production"


def native_index(lab):
    p = be.NEURON_INDEXES / SAFES[lab] / "neuron_index.parquet"
    d = pd.read_parquet(p, columns=["bodyId", "type"])
    d["bodyId"] = d.bodyId.astype(str)
    return d


def source_pools(lab):
    idx = native_index(lab)
    pools = {}
    for label in PHOTO[lab]:
        native = set(NATIVE_SOURCE[label])
        ids = sorted(idx.loc[idx.type.isin(native), "bodyId"].unique())
        if not ids:
            cs32.fail(f"{lab}: photo source {label} has no bodyIds")
        pools[label] = ids
    return pools


def load_dn_catalog():
    c = pd.read_csv(CENSUS, dtype={"bodyId": str})
    c = c[(c.module == "descending") & (c.kept.astype(bool))].copy()
    c["type_key_norm"] = (c.type_key.astype(str)
                          .str.replace(",", "|", regex=False))
    c["family_label"] = "descending_" + c.module_label.astype(str)
    c["type_label"] = (c.family_label + "::"
                       + c.type_key_norm.astype(str))
    return c


def target_labels(c, lab, level):
    d = c[c.dataset == lab]
    if level == "family":
        labels = [f"descending_{x}" for x in FAMILIES
                  if (d.family_label == f"descending_{x}").any()]
    else:
        labels = sorted(d.type_label.unique())
    if not labels:
        cs32.fail(f"{lab}/{level}: no descending target labels")
    return labels


def target_bodyids(c, lab, level, label):
    d = c[c.dataset == lab]
    if level == "family":
        ids = d.loc[d.family_label == label, "bodyId"]
    else:
        ids = d.loc[d.type_label == label, "bodyId"]
    return sorted(ids.astype(str).unique())


def clock_groups(lab):
    """The 32 clock labels as auxiliary mapping groups.

    The targets of this lane are DNs, so DROCAT would otherwise label an
    interior clock bodyId with its native type (`s-CPDN3A`, `APDN3`, ...).
    Adding the 32 labels to the custom map keeps the canonical subtype in
    the path token without making it a source or a target.
    """
    d = json.loads(cs32.LABEL_MAP.read_text())["source_mapping"]
    labels = list(d["custom_label"])
    rows = [[str(x) for x in group] for group in d[DATASETS[lab]]]
    return labels, rows


def write_mapping(c, lab, level):
    pools = source_pools(lab)
    source_labels = [x for x in PHOTO[lab] if pools.get(x)]
    targets = target_labels(c, lab, level)
    clock_labels, clock_rows = clock_groups(lab)
    labels = source_labels + clock_labels + targets
    rows = [pools[x] for x in source_labels]
    rows += clock_rows
    rows += [target_bodyids(c, lab, level, x) for x in targets]
    payload = {
        "format": "drocat_custom_groups/v1",
        "groups_meta": {
            "origin": "analysis/165_photo_to_descending_production.py",
            "basis": ("photo sources + the 32 auxiliary clock labels + "
                      "the descending census exact types"
                      if level == "type"
                      else "photo sources + the 32 auxiliary clock labels "
                      "+ the seven descending families"),
            "level": level,
            "dataset": DATASETS[lab],
            "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        },
        "source_mapping": {"custom_label": labels, DATASETS[lab]: rows},
        "target_mapping": {"custom_label": labels, DATASETS[lab]: rows},
    }
    path = MAPPINGS / f"{level}_{SAFES[lab]}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path, source_labels, targets


def write_params(path, lab, source, target, mapping, phase, scope=None):
    lines = [
        f"dataset: {DATASETS[lab]}",
        f"source neurons: {list(source)!r}",
        f"target neurons: {list(target)!r}",
        "min synapse number: 3",
        "max interlayer: 3",
        "path_mode: all",
        "type_pruned: True",
        "type prune basis: ratio_adj",
        f"type min ratio adj: {THRESHOLD}",
        "type min synapse: 0",
        "type min wmax: 0",
        f"type top k: {1 if phase == 'discover' else TOPK}",
        "type revisit policy: simple",
        "type walk cap: 50000000",
        "per pair scope: True",
        f"scope lt mode: {'discover' if phase == 'discover' else 'external'}",
        f"scope pad: {SCOPE_PAD}",
        f"scope hard cap: {SCOPE_HARD_CAP}",
        f"scope discovery cap: {DISCOVERY_CAP}",
        f"custom mapping file: {mapping}",
    ]
    if scope is not None:
        lines.append(f"scope table: {scope}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def run_cli(run_dir, out, level, phase, scope=None):
    cmd = [
        sys.executable, str(be.SCRIPTS / "CorridorDeepDive.py"), str(run_dir),
        "--out", str(out), "--type-pruned", "--per-pair-scope",
        "--type-revisit-policy", "simple",
        "--type-min-ratio-adj", repr(float(THRESHOLD)),
        "--type-top-k", str(1 if phase == "discover" else TOPK),
        "--type-walk-cap", "50000000",
        "--scope-pad", str(SCOPE_PAD),
        "--scope-hard-cap", str(SCOPE_HARD_CAP),
        "--scope-discovery-cap", str(DISCOVERY_CAP),
        "--time-budget", "3600" if phase == "discover" else "0",
        "--asked", str(ASKED),
        "--trigger", f"photo-to-descending-{level}-{phase}",
    ]
    if phase == "discover":
        cmd += ["--scope-lt-mode", "discover"]
    else:
        cmd += ["--scope-lt-mode", "external", "--scope-table", str(scope)]
    out.mkdir(parents=True, exist_ok=True)
    log("run:", " ".join(cmd))
    p = subprocess.run(cmd, cwd=be.DROCAT, text=True, capture_output=True)
    (out / "run.log").write_text(
        p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr else ""))
    if p.returncode != 0:
        cs32.fail(f"run failed {p.returncode}: {out}/run.log")


def preflight(only):
    """Read stored photo->clock 3 % and clock->DN 1 % tables, no pathfinding."""
    PREFLIGHT.mkdir(parents=True, exist_ok=True)
    for lab in only:
        safe = SAFES[lab]
        p = (PHOTO_PRODUCTION / safe / "route_paths_type.csv")
        if not p.is_file():
            cs32.fail(f"missing photo production: {p}")
        photo = pd.read_csv(p, dtype={"path": str},
                            usecols=["path", "length", "min_ratio_adj"])
        photo["source"] = photo.path.str.split("->").str[0]
        photo["clock"] = photo.path.str.split("->").str[-1]
        photo = photo[photo.clock.isin(CLOCK_SET)]
        left = (photo.groupby(["source", "clock"]).length.min()
                .reset_index().rename(columns={"length": "photo_hops"}))
        log(f"{lab}: photo source/clock pairs {len(left):,}")

        c = (CLOCK_DN / safe / "route_paths_type.csv")
        if not c.is_file():
            cs32.fail(f"missing clock->DN production: {c}")
        parts = []
        for chunk in pd.read_csv(
                c, dtype={"path": str}, chunksize=500_000,
                usecols=["path", "length", "min_ratio_adj"]):
            chunk = chunk[chunk.min_ratio_adj > THRESHOLD]
            if chunk.empty:
                continue
            chunk["clock"] = chunk.path.str.split("->").str[0]
            chunk["target"] = chunk.path.str.split("->").str[-1]
            chunk = chunk[chunk.clock.isin(CLOCK_SET)]
            parts.append(chunk[["clock", "target", "length"]])
        if not parts:
            cs32.fail(f"{lab}: no clock->DN path above {THRESHOLD}")
        right = (pd.concat(parts, ignore_index=True)
                 .groupby(["clock", "target"]).length.min()
                 .reset_index().rename(columns={"length": "clock_hops"}))
        log(f"{lab}: clock/target pairs {len(right):,}")

        # Family level: target label = descending_<family>.
        right["family"] = ("descending_"
                           + right.target.str.split("::").str[0]
                           .str.replace("descending_", "", regex=False))
        fam = (right.groupby(["clock", "family"]).clock_hops.min()
               .reset_index().rename(columns={"family": "target"}))
        for level, rr in (("family", fam), ("type", right)):
            joined = left.merge(rr, on="clock", how="inner")
            if joined.empty:
                cs32.fail(f"{lab}/{level}: no photo->clock->DN bridge")
            joined["bridge_hops"] = (joined.photo_hops
                                     + joined.clock_hops)
            idx = joined.groupby(["source", "target"]).bridge_hops.idxmin()
            best = joined.loc[idx].copy()
            clocks = (joined.sort_values("bridge_hops")
                      .groupby(["source", "target"]).clock
                      .apply(lambda s: ";".join(dict.fromkeys(s))))
            best["clock_types"] = best.set_index(
                ["source", "target"]).index.map(clocks)
            out = (best[["source", "target", "bridge_hops", "clock_types"]]
                   .rename(columns={"source": "source_type",
                                    "target": "target_type"})
                   .sort_values(["source_type", "target_type"]))
            path = PREFLIGHT / f"bridge_hops_{level}_{safe}.csv"
            out.to_csv(path, index=False)
            log(f"{lab}/{level}: bridge pairs {len(out):,}; "
                f"hops {int(out.bridge_hops.min())}-"
                f"{int(out.bridge_hops.max())}; "
                f"clock types {joined.clock.nunique()}")
    return True


def mappings(only):
    c = load_dn_catalog()
    for level in ("family", "type"):
        for lab in only:
            path, source, target = write_mapping(c, lab, level)
            log(f"{lab}/{level}: mapping {path.name} "
                f"({len(source)} sources x {len(target)} targets)")


def prepare_runs(only):
    c = load_dn_catalog()
    for level in ("family", "type"):
        for lab in only:
            mapping, source, target = write_mapping(c, lab, level)
            for phase in ("discover", "produce"):
                scope = None
                if phase == "produce":
                    scope = SCOPE / level / f"scope_common_{SAFES[lab]}.csv"
                write_params(
                    RUNS / level / SAFES[lab] / phase / "parameters.txt",
                    lab, source, target, mapping, phase, scope)
            log(f"{lab}/{level}: runs prepared "
                f"({len(source)} x {len(target)} pairs)")


def discover(only, level):
    for lab in only:
        out = DISCOVERY / level / SAFES[lab]
        if (out / "scope_table.csv").is_file():
            log(f"skip discover {level}/{lab}")
            continue
        run_cli(RUNS / level / SAFES[lab] / "discover", out, level,
                "discover")


def build_type_scope(only):
    """Inherit the family bounds for every exact DN type.

    The module lane's type-level production uses the group-level scope as an
    inherited, disclosed bound; this is the same pattern.  A type-specific
    bridge may be longer than its family's shortest bridge, so the bound is
    raised to that bridge + 1 and marked validation_cap.
    """
    c = load_dn_catalog()
    for lab in only:
        fam_path = SCOPE / "family" / f"scope_common_{SAFES[lab]}.csv"
        if not fam_path.is_file():
            cs32.fail(f"missing family scope table: {fam_path}")
        fam = pd.read_csv(fam_path).set_index(
            ["source_type", "target_type"])
        bpath = PREFLIGHT / f"bridge_hops_type_{SAFES[lab]}.csv"
        bridge = (pd.read_csv(bpath).set_index(
            ["source_type", "target_type"]) if bpath.is_file() else None)
        pools = source_pools(lab)
        sources = [x for x in PHOTO[lab] if pools.get(x)]
        targets = target_labels(c, lab, "type")
        rows = []
        for s in sources:
            for t in targets:
                family = t.split("::")[0]
                lt = max_h = None
                if (s, family) in fam.index:
                    rec = fam.loc[(s, family)]
                    if isinstance(rec, pd.DataFrame):
                        rec = rec.iloc[0]
                    lt = None if pd.isna(rec.Lt) else int(rec.Lt)
                    max_h = (None if pd.isna(rec.max_hops)
                             else int(rec.max_hops))
                b = None
                if bridge is not None and (s, t) in bridge.index:
                    br = bridge.loc[(s, t)]
                    if isinstance(br, pd.DataFrame):
                        br = br.iloc[0]
                    b = None if pd.isna(br.bridge_hops) else int(br.bridge_hops)
                raised = b is not None and (max_h is None or b + 1 > max_h)
                if raised:
                    max_h = b + 1
                capped = max_h is not None and max_h > MAX_HOPS_CAP
                if capped:
                    max_h = MAX_HOPS_CAP
                status = ("no_path" if max_h is None
                          else "capped" if capped else "validation_cap")
                rows.append({
                    "source_type": s, "target_type": t,
                    "Lt": lt, "max_hops": max_h, "status": status,
                    "asked": ASKED, "threshold": THRESHOLD,
                    "scope_pad": SCOPE_PAD,
                    "scope_hard_cap": SCOPE_HARD_CAP,
                    "scope_mode": "per_pair_shortest_plus_2",
                    "scope_lt": "inherited_family_scope",
                    "revisit_policy": "simple",
                    "clock_relay_mode": "off",
                    "bridge_hops": b,
                    "bridge_scope_capped": capped,
                })
        out = pd.DataFrame(rows)
        path = SCOPE / "type" / f"scope_common_{SAFES[lab]}.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(path, index=False)
        log(f"{lab}/type: scope {len(out):,} rows; "
            f"bounded {int(out.max_hops.notna().sum()):,}; "
            f"raised {int((out.bridge_hops.notna()).sum()):,}; "
            f"capped {int(out.bridge_scope_capped.sum()):,}; "
            f"no_path {int((out.status == 'no_path').sum()):,}")


def build_scope(only, level):
    if level == "type":
        build_type_scope(only)
        return
    for lab in only:
        dpath = DISCOVERY / level / SAFES[lab] / "scope_table.csv"
        if not dpath.is_file():
            cs32.fail(f"missing discovery scope table: {dpath}")
        d = pd.read_csv(dpath)
        bpath = PREFLIGHT / f"bridge_hops_{level}_{SAFES[lab]}.csv"
        if bpath.is_file():
            b = pd.read_csv(bpath)
            d = d.merge(b, on=["source_type", "target_type"], how="left")
        else:
            d["bridge_hops"] = None
            d["clock_types"] = None
        old = pd.to_numeric(d["max_hops"], errors="coerce")
        bridge = pd.to_numeric(d["bridge_hops"], errors="coerce")
        new = old.copy()
        raised = bridge.notna() & (bridge + 1 > old.fillna(0))
        new = new.where(~raised, bridge + 1)
        if EXTRA_HOPS:
            had_bound = new.notna()
            new = new + EXTRA_HOPS
        else:
            had_bound = pd.Series(False, index=new.index)
        capped = new > MAX_HOPS_CAP
        new = new.where(~capped, MAX_HOPS_CAP)
        status = d["status"].astype(str)
        status = status.where(~raised, "validation_cap")
        status = status.where(~had_bound, "validation_cap")
        status = status.where(~capped, "capped")
        no_bound = new.isna()
        status = status.where(~no_bound, "no_path")
        out = pd.DataFrame({
            "source_type": d.source_type,
            "target_type": d.target_type,
            "Lt": d.get("Lt"),
            "max_hops": new,
            "status": status,
            "asked": ASKED,
            "threshold": THRESHOLD,
            "scope_pad": SCOPE_PAD,
            "scope_hard_cap": SCOPE_HARD_CAP,
            "scope_mode": "per_pair_shortest_plus_2",
            "scope_lt": ("bridge_aware" if bpath.is_file()
                         else "continuous_shortest_plus_extra"),
            "revisit_policy": "simple",
            "clock_relay_mode": "off",
            "type_map_sha": d.get("type_map_sha"),
            "bridge_hops": bridge,
            "bridge_clock_types": d.get("clock_types"),
            "bridge_scope_capped": capped,
        })
        path = SCOPE / level / f"scope_common_{SAFES[lab]}.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(path, index=False)
        log(f"{lab}/{level}: scope {len(out):,} rows; "
            f"raised {int(raised.sum()):,}; capped {int(capped.sum()):,}; "
            f"no_path {int(no_bound.sum()):,}")


def produce(only, level):
    for lab in only:
        out = PRODUCTION / level / SAFES[lab]
        if (out / "route_paths_type.csv").is_file():
            log(f"skip produce {level}/{lab}")
            continue
        scope = SCOPE / level / f"scope_common_{SAFES[lab]}.csv"
        if not scope.is_file():
            cs32.fail(f"missing scope table: {scope}")
        run_cli(RUNS / level / SAFES[lab] / "produce", out, level,
                "produce", scope)


def gate(only, level):
    rows = []
    for lab in only:
        p = PRODUCTION / level / SAFES[lab] / "route_paths_type.csv"
        if not p.is_file():
            cs32.fail(f"missing production: {p}")
        d = pd.read_csv(p, dtype={"path": str})
        tok = d.path.str.split("->")
        src, tgt = tok.str[0], tok.str[-1]
        c = load_dn_catalog()
        allowed_src = set(PHOTO[lab])
        allowed_tgt = set(target_labels(c, lab, level))
        if set(src) - allowed_src:
            cs32.fail(f"{level}/{lab}: unknown source labels "
                      f"{sorted(set(src) - allowed_src)[:5]}")
        if set(tgt) - allowed_tgt:
            cs32.fail(f"{level}/{lab}: unknown target labels "
                      f"{sorted(set(tgt) - allowed_tgt)[:5]}")
        if set(tgt) & CLOCK_SET:
            cs32.fail(f"{level}/{lab}: clock target in a DN lane")
        interior = tok.str[1:-1]
        flags = interior.apply(
            lambda xs: any(x in CLOCK_SET for x in xs) if xs else False)
        rows.append({
            "level": level, "dataset": lab, "paths": len(d),
            "pairs_reached": int(d.groupby([src, tgt]).ngroups),
            "sources": int(src.nunique()), "targets": int(tgt.nunique()),
            "min_ratio_adj": float(d.min_ratio_adj.min()),
            "threshold": THRESHOLD,
            "clock_including": int(flags.sum()),
            "clock_free": int((~flags).sum()),
        })
    out = pd.DataFrame(rows)
    path = ROOT / f"gate_{level}.csv"
    out.to_csv(path, index=False)
    log(out.to_string(index=False))
    return out


def main():
    ap = argparse.ArgumentParser(description="165 photo-to-descending")
    ap.add_argument("--stage", required=True,
                    choices=["preflight", "mappings", "prepare", "discover",
                             "scope", "produce", "gate"])
    ap.add_argument("--level", default="family",
                    choices=["family", "type"])
    ap.add_argument("--only", default="FAFB,MCNS,BANC")
    ap.add_argument("--threshold", type=float, default=0.03)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--discovery-cap", type=int, default=8)
    ap.add_argument("--extra-hops", type=int, default=0)
    ap.add_argument("--top-k", type=int, default=1000)
    args = ap.parse_args()
    configure(args.threshold, args.tag, args.discovery_cap,
              args.extra_hops, args.top_k)
    only = [x.strip() for x in args.only.split(",") if x.strip()]
    log(f"{args.stage}/{args.level} — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"threshold={THRESHOLD:g} root={ROOT.name} "
        f"discovery_cap={DISCOVERY_CAP} extra_hops={EXTRA_HOPS}")
    if args.stage == "preflight":
        preflight(only)
    elif args.stage == "mappings":
        mappings(only)
    elif args.stage == "prepare":
        prepare_runs(only)
    elif args.stage == "discover":
        discover(only, args.level)
    elif args.stage == "scope":
        build_scope(only, args.level)
    elif args.stage == "produce":
        produce(only, args.level)
    elif args.stage == "gate":
        gate(only, args.level)


if __name__ == "__main__":
    main()
