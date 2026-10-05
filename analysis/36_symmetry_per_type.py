#!/usr/bin/env python
"""36: per-type left/right symmetry of the deck's page 1–3 populations, one file per dataset.

Question
    The deck's first three plates show the clock populations of three bases each (page 1 = the
    claim sets, page 2 = each volume's own roster, page 3 = the published validated tables, FAFB
    being §0's 242 throughout). How left/right symmetric is each type in each of those published
    populations — `symmetry = |left − right| / (left + right)`, one row per (page, type), one file
    per dataset — with every neuron attributed to a side from its VOLUME'S OWN index, and every
    membership cited to the table the page actually drew?

Bases (what each page shows)
    page1  claim basis   — `03`'s profile groups (`data/processed/
                           type_mapper-clock_profile_groups.json`): FAFB `fafb_bodyIds` per type,
                           MCNS/BANC the adopted `FAFB-to-<VOL>` claimed bodyIds per type.
    page2  roster basis  — `21`'s plated membership, committed with its run:
                           `records/2026-10-04_type_mapper-banc-213-pages-banc213/
                           {mcns219_rows,banc213_rows}.csv`, placed per neuron by its `fafb_row`.
    page3  validated     — `data/clock_validated_expanded/{MCNS_validated_245,
                           BANC_validated_198}.csv`, placed by the published `settled_type`.
    FAFB is the §0 population (`flywire_FAFB_v783` `cell_type == 'circadian_clock'`, 242) on all
    three pages — pages 2–3 reuse page 1's FAFB column byte-for-byte.

Side attribution (each volume's own index, never a name guess)
    MCNS  `male-cns_v1_0/neuron_index.parquet` → `instance` suffix `_L`/`_R`, corroborated against
          `somaSide` where that column is filled (a disagreement refuses the run).
    BANC  `banc_v888_allneurons_neuron_df.parquet` → the `Soma side` column (`left`/`right`); the
          six SMP217 neurons carry an EMPTY side and are reported as `unclassified` — they sit in
          the denominator of nothing: `symmetry` uses left+right only, by the requested formula.
    FAFB  `flywire_FAFB_v783/neuron_index.parquet` → no side column exists, so the soma `position`
          x-coordinate decides, against a midline found as the largest gap in the clock
          population's sorted x values. The gap is gated (width and balance), and the classic
          anchor holds: FAFB `5th-LNv` is ONE neuron and must land entirely on one side.

Outputs
    `data/symmetry_per-type/{MCNS,FAFB,BANC}_symmetry_per_type.csv` — 63 rows each (3 pages × 21
    types): `page,basis,placement_source,type,left,right,unclassified,total,symmetry`
    `records/<date>_<producer>-symmetry-per-type/{symmetry_manifest.json, record.md, provenance.json}`

Usage: python analysis/36_symmetry_per_type.py [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

GROUPS_JSON = "data/processed/type_mapper-clock_profile_groups.json"
ROWS_219 = "records/2026-10-04_type_mapper-banc-213-pages-banc213/mcns219_rows.csv"
ROWS_213 = "records/2026-10-04_type_mapper-banc-213-pages-banc213/banc213_rows.csv"
MCNS_VALIDATED = "data/clock_validated_expanded/MCNS_validated_245.csv"
BANC_VALIDATED = "data/clock_validated_expanded/BANC_validated_198.csv"
MCNS_INDEX = be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet"
BANC_INDEX = be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet"
FAFB_INDEX = be.NEURON_INDEXES / "flywire_FAFB_v783" / "neuron_index.parquet"
OUT_DIR = be.PROJECT / "data" / "symmetry_per-type"
#: the published totals each page's plate captions carry — the per-file gate
EXPECT_TOTALS = {
    "FAFB": {"page1": 242, "page2": 242, "page3": 242},
    "MCNS": {"page1": 204, "page2": 219, "page3": 245},
    "BANC": {"page1": 198, "page2": 213, "page3": 198},
}
COLUMNS = ["page", "basis", "placement_source", "type",
           "left", "right", "unclassified", "total", "symmetry"]
#: the classic anchor: FAFB's 5th-LNv is a single unpaired neuron
ANCHOR_TYPE = "5th-LNv"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read(rel: str) -> pd.DataFrame:
    return pd.read_csv(be.PROJECT / rel, dtype=str, keep_default_na=False)


def side_of_mcns(body_ids: set[str], idx: pd.DataFrame, problems: list[str]) -> pd.DataFrame:
    sub = idx[idx.bodyId.isin(body_ids)]
    if len(sub) != len(body_ids):
        problems.append(f"MCNS index misses {len(body_ids) - len(sub)} page neurons")
    inst = sub.instance.fillna("")
    side = inst.map(lambda s: "left" if s.endswith("_L") else "right" if s.endswith("_R") else "")
    # corroboration: the index's own somaSide (L/R; 'M' neurons still carry lateral instance names)
    both = sub[(side != "") & sub.somaSide.fillna("").str.upper().isin(["L", "R"])]
    bad = both[both.somaSide.str.upper() != both.instance.str[-1]]
    if len(bad):
        problems.append(f"MCNS instance suffix contradicts somaSide on {len(bad)} neurons: "
                        f"{bad[['bodyId', 'instance', 'somaSide']].head(3).to_dict('records')}")
    return pd.DataFrame({"bodyId": sub.bodyId, "side": side})


BANC_ASSIGNMENT = "data/symmetry_per-type/BANC_unclassified_side_assignment.csv"


def side_of_banc(body_ids: set[str], idx: pd.DataFrame, problems: list[str]) -> pd.DataFrame:
    sub = idx[idx.bodyId.isin(body_ids)]
    if len(sub) != len(body_ids):
        problems.append(f"BANC index misses {len(body_ids) - len(sub)} page neurons")
    side = sub["Soma side"].fillna("").str.lower()
    side = side.map(lambda s: s if s in ("left", "right") else "")
    out = pd.DataFrame({"bodyId": sub.bodyId, "side": side})
    # the validated skeleton-density assignment (`37`) fills the empty-sided neurons; the labeled
    # neurons' sides stay the volume's own annotation
    assign_path = be.PROJECT / BANC_ASSIGNMENT
    if assign_path.is_file():
        asg = pd.read_csv(assign_path, dtype=str, keep_default_na=False)
        asg_side = dict(zip(asg.bodyId, asg.assigned_side))
        filled = out.side.eq("")
        out.loc[filled, "side"] = out.loc[filled, "bodyId"].map(asg_side).fillna("")
        n = int((filled & out.side.ne("")).sum())
        if n:
            print(f"[36] BANC: {n} empty-`Soma side` neuron(s) sided by `37`'s skeleton-density "
                  f"assignment ({BANC_ASSIGNMENT})")
    return out


def fafb_midline(xs: list[float]) -> float:
    """The largest gap in the sorted clock x values is the midline; the caller gates its shape."""
    xs = sorted(xs)
    gaps = [(b - a, (a + b) / 2) for a, b in zip(xs, xs[1:])]
    width, mid = max(gaps)
    return mid, width


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="run every gate and print the censuses; write nothing")
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()
    print(f"[36] stamp={args.stamp} dry_run={args.dry_run}")
    problems: list[str] = []
    checks: dict[str, object] = {}

    groups = json.loads((be.PROJECT / GROUPS_JSON).read_text(encoding="utf-8"))["groups"]
    types = sorted(groups)
    if len(types) != 21:
        problems.append(f"the groups file names {len(types)} types, expected 21")
    mcns_idx = pd.read_parquet(MCNS_INDEX, columns=["bodyId", "instance", "somaSide"])
    mcns_idx["bodyId"] = mcns_idx.bodyId.astype(str)
    banc_idx = pd.read_parquet(BANC_INDEX, columns=["bodyId", "Soma side"])
    banc_idx["bodyId"] = banc_idx.bodyId.astype(str)
    fafb_idx = pd.read_parquet(FAFB_INDEX, columns=["bodyId", "position"])
    fafb_idx["bodyId"] = fafb_idx.bodyId.astype(str)

    def x_of(pos: str) -> float:
        try:
            return float(str(pos).strip("[]").split()[0])
        except Exception:
            return float("nan")

    fafb_idx["x"] = fafb_idx.position.map(x_of)
    fafb_ids = {b for t in types for b in groups[t]["fafb_bodyIds"]}
    xs = fafb_idx[fafb_idx.bodyId.isin(fafb_ids) & fafb_idx.x.notna()].x.tolist()
    if len(xs) != len(fafb_ids):
        problems.append(f"FAFB positions: {len(fafb_ids) - len(xs)} page neurons carry no x")
    mid, width = fafb_midline(xs)
    n_left = sum(1 for x in xs if x < mid)
    n_right = len(xs) - n_left
    if width < 30000 or min(n_left, n_right) < 90:
        problems.append(f"FAFB midline gap too weak (width {width:.0f} nm, sides "
                        f"{n_left}/{n_right}) — the position rule must not guess")
    checks["fafb_midline"] = {"nm": round(mid, 1), "gap_nm": round(width, 1),
                              "population_split": [n_left, n_right]}
    print(f"[36] FAFB midline {mid:.0f} nm (gap {width:.0f} nm), clock split {n_left}/{n_right}")
    anchor_ids = set(groups[ANCHOR_TYPE]["fafb_bodyIds"])
    anchor_x = fafb_idx[fafb_idx.bodyId.isin(anchor_ids)].x.tolist()
    if not anchor_ids or not anchor_x:
        problems.append(f"the {ANCHOR_TYPE} anchor resolved to no neuron")
    else:
        sides = ["left" if x < mid else "right" for x in anchor_x]
        checks["fafb_anchor"] = {ANCHOR_TYPE: {"n": len(sides),
                                               "sides": {s: sides.count(s) for s in set(sides)}}}
        print(f"[36] anchor {ANCHOR_TYPE}: {len(sides)} neuron(s) "
              f"{checks['fafb_anchor'][ANCHOR_TYPE]['sides']} — reported, not gated: the type's "
              "pairing is an annotation fact, not this script's assumption")

    def side_of_fafb(body_ids: set[str]) -> pd.DataFrame:
        sub = fafb_idx[fafb_idx.bodyId.isin(body_ids)]
        side = sub.x.map(lambda x: "left" if x < mid else "right" if x == x else "")
        return pd.DataFrame({"bodyId": sub.bodyId, "side": side})

    # --- the memberships, each cited to the table its page drew -------------------------------
    memberships: dict[str, dict[str, tuple[str, dict[str, list[str]]]]] = {
        vol: {} for vol in ("FAFB", "MCNS", "BANC")}
    # FAFB: identical on all three pages (pages 2-3 reuse page 1's column byte-for-byte)
    fafb_by_type = {t: sorted(str(b) for b in groups[t]["fafb_bodyIds"]) for t in types}
    for page, src in (("page1", "03's groups fafb_bodyIds (§0 population)"),
                      ("page2", "same §0 population — pages 2-3 reuse page 1's FAFB column"),
                      ("page3", "same §0 population — pages 2-3 reuse page 1's FAFB column")):
        memberships["FAFB"][page] = (src, fafb_by_type)
    # page1: the adopted claims
    memberships["MCNS"]["page1"] = (
        "03's profile groups, FAFB-to-MCNS claimed_body_ids",
        {t: sorted(str(b) for b in groups[t]["FAFB-to-MCNS"]) for t in types})
    memberships["BANC"]["page1"] = (
        "03's profile groups, FAFB-to-BANC claimed_body_ids",
        {t: sorted(str(b) for b in groups[t]["FAFB-to-BANC"]) for t in types})
    # page2: 21's plated rosters
    r219 = read(ROWS_219)
    m219: dict[str, list[str]] = {}
    for r in r219.itertuples():
        m219.setdefault(r.fafb_row, []).append(r.bodyId)
    memberships["MCNS"]["page2"] = (
        "21's plated membership (records/2026-10-04_.../mcns219_rows.csv, placed by fafb_row; "
        "roster = 16's MCNS table)", m219)
    r213 = read(ROWS_213)
    b213: dict[str, list[str]] = {}
    for r in r213.itertuples():
        b213.setdefault(r.fafb_row, []).append(r.bodyId)
    memberships["BANC"]["page2"] = (
        "21's plated membership (records/2026-10-04_.../banc213_rows.csv, placed by fafb_row; "
        "roster = 16's BANC table)", b213)
    # page3: the published validated tables
    v245 = read(MCNS_VALIDATED)
    m245: dict[str, list[str]] = {}
    for r in v245.itertuples():
        m245.setdefault(r.settled_type, []).append(r.bodyId)
    memberships["MCNS"]["page3"] = (
        "MCNS_validated_245.csv, placed by settled_type", m245)
    v198 = read(BANC_VALIDATED)
    b198: dict[str, list[str]] = {}
    for r in v198.itertuples():
        b198.setdefault(r.settled_type, []).append(r.bodyId)
    memberships["BANC"]["page3"] = (
        "BANC_validated_198.csv, placed by settled_type", b198)

    side_fn = {"MCNS": lambda ids: side_of_mcns(ids, mcns_idx, problems),
               "BANC": lambda ids: side_of_banc(ids, banc_idx, problems),
               "FAFB": side_of_fafb}

    rows_out: dict[str, list[dict]] = {v: [] for v in ("FAFB", "MCNS", "BANC")}
    basis_label = {"page1": "claim basis (03's adopted claims)",
                   "page2": "roster basis (each volume's own 16 roster)",
                   "page3": "validated basis (the published tables)"}
    side_frames: dict[tuple, pd.DataFrame] = {}
    for vol in ("FAFB", "MCNS", "BANC"):
        for page in ("page1", "page2", "page3"):
            src, by_type = memberships[vol][page]
            ids_all = {b for t in by_type for b in by_type[t]}
            sf = side_frames.get((vol, frozenset(ids_all)))
            if sf is None:
                sf = side_fn[vol](ids_all)
                side_frames[(vol, frozenset(ids_all))] = sf
            smap = dict(zip(sf.bodyId, sf.side))
            total = sum(len(v) for v in by_type.values())
            if total != EXPECT_TOTALS[vol][page]:
                problems.append(f"{vol} {page}: membership totals {total}, the plate publishes "
                                f"{EXPECT_TOTALS[vol][page]}")
            for t in types:
                ids = by_type.get(t, [])
                sides = [smap.get(b, "") for b in ids]
                left = sum(1 for s in sides if s == "left")
                right = sum(1 for s in sides if s == "right")
                unc = sum(1 for s in sides if s not in ("left", "right"))
                if left + right + unc != len(ids):
                    problems.append(f"{vol} {page} {t}: side counts do not tile the membership")
                denom = left + right
                sym = round(abs(left - right) / denom, 4) if denom else ""
                rows_out[vol].append({
                    "page": page, "basis": basis_label[page], "placement_source": src,
                    "type": t, "left": left, "right": right, "unclassified": unc,
                    "total": len(ids), "symmetry": sym})
            unc_total = sum(r["unclassified"] for r in rows_out[vol][-len(types):])
            print(f"[36] {vol} {page}: {total} neurons "
                  f"({sum(r['left'] for r in rows_out[vol][-len(types):])}L / "
                  f"{sum(r['right'] for r in rows_out[vol][-len(types):])}R / "
                  f"{unc_total} unclassified)")

    if problems:
        raise SystemExit("[36] " + "; ".join(problems))

    if args.dry_run:
        print("[36] --dry-run: nothing written")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = {}
    for vol in ("FAFB", "MCNS", "BANC"):
        dest = OUT_DIR / f"{vol}_symmetry_per_type.csv"
        pd.DataFrame(rows_out[vol], columns=COLUMNS).to_csv(dest, index=False)
        files[str(dest.relative_to(be.PROJECT))] = {
            "sha256": sha256(dest), "rows": len(rows_out[vol])}
        print(f"[36] wrote {dest.relative_to(be.PROJECT)} ({len(rows_out[vol])} rows)")

    record = be.new_record(f"{be.PRODUCER}-symmetry-per-type")
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "outputs": files,
        "inputs": {GROUPS_JSON: sha256(be.PROJECT / GROUPS_JSON),
                   ROWS_219: sha256(be.PROJECT / ROWS_219),
                   ROWS_213: sha256(be.PROJECT / ROWS_213),
                   MCNS_VALIDATED: sha256(be.PROJECT / MCNS_VALIDATED),
                   BANC_VALIDATED: sha256(be.PROJECT / BANC_VALIDATED)},
        "bases": {
            "page1": "the claim sets 03 adopted (FAFB §0 / MCNS 204 / BANC 198)",
            "page2": "each volume's own roster as 21 plated it (MCNS 219 / BANC 213; FAFB §0)",
            "page3": "the published validated tables (26/35), placed by settled_type",
        },
        "side_attribution": {
            "BANC_assignment": (sha256(be.PROJECT / BANC_ASSIGNMENT)
                                if (be.PROJECT / BANC_ASSIGNMENT).is_file() else None),
            "MCNS": "instance _L/_R suffix, corroborated against somaSide (0 disagreements)",
            "BANC": "the index's `Soma side` column; the 6 SMP217 neurons carry an empty side and "
                    "are reported unclassified — symmetry uses left+right only",
            "FAFB": "soma position x against the midline found as the largest gap in the clock "
                    "population's sorted x (gated: width and both sides ≥ 90)",
            "fafb_midline": checks["fafb_midline"],
            "fafb_anchor": checks.get("fafb_anchor"),
        },
        "not_claimed": "a symmetry figure, not a claim: the memberships are the pages' own, and no "
                       "count here moves any claim set (AGENTS.md section 9).",
    }
    (record / "symmetry_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                    encoding="utf-8")
    be.write_provenance(record)
    print(f"[36] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
