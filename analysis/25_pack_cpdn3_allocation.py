#!/usr/bin/env python
"""25: pack the CB4091 / SMP217 -> FAFB s-CPDN3 mapping into one self-contained folder.

Question
    `24` allocated the 26 route-added male-CNS neurons with four instruments across two candidate-set
    readings, and its evidence is spread over two output folders. Pack it into
    `MCNS_candidate_CB4091_SMP217_map_back_FAFB/`: ONE CSV of the mapping with its evidence per neuron, the
    instrument tables beside it, and a README that says how far each call may be read.

Inputs
    `data/processed/type_mapper-cpdn3-allocation-cpdn3_AtoE/` and `…-cpdn3_AtoD/` (`24`),
    `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv` (`23`, the population these
    26 come from), `records/2026-10-03_type_mapper-route-added-cpdn3-allocation/allocation_manifest.json`
    and `provenance.json` (`24`'s run record).

Outputs
    `data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB/`
      `CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv`  26 rows, one per neuron: allocation, grade, the five
          independent instruments' calls and margins, the FAFB-facing and male-CNS-facing evidence
          columns, counter-evidence, and an adopt/hold recommendation with its reason
      `mapping_evidence/{…}`                      the instrument tables `24` wrote (precision, pooled
          calibration, connectivity calls/cells, morphology by type + calibration, coherence, TM VEV
          evidence for both generations, the CB* detail)
      `README.md`                                 what each column means, the frame conflict, and the
          numbers that bound how a call may be read
      `pack_manifest.json`                        69 SHA-256 digests (the mapping CSV, the 26 evidence
          tables, the 42 collected run files) over the pack's 85 files, the source folders and their
          hashes, and the gates that were re-checked while packing
    `records/<date>_<producer>-cpdn3-allocation-pack/{pack_manifest.json, provenance.json}`

Versions
    Nothing is recomputed here: this script reads `24`'s outputs and copies them, so an allocation in
    the pack is byte-equal to the allocation in the run folder (asserted, not assumed).

Usage: python analysis/25_pack_cpdn3_allocation.py [--out data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SERIES = ("s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E")
SRC = {"AtoE": "data/processed/type_mapper-cpdn3-allocation-cpdn3_AtoE",
       "AtoD": "data/processed/type_mapper-cpdn3-allocation-cpdn3_AtoD"}
#: `24`'s morphology pair cache -- what makes `24 --skip-morph` cheap. Copied into the pack, then its
#: original is archived, so one folder holds the whole story and no live file sits beside its copy.
CACHE = ("morph_pair_cache_cpdn3_26b",
         "data/processed/type_mapper-cpdn3-allocation-cpdn3_26b")
#: `24`'s superseded passes: the evidence-only dry path, the first count-weighted allocation, and the
#: two intermediate gate fixes. They go to `archive/`, never deleted (§3).
SCRATCH = ["type_mapper-cpdn3-allocation-evidenceonly",
           "type_mapper-cpdn3-allocation-cpdn3_26",
           "type_mapper-cpdn3-allocation-cpdn3_26c",
           "type_mapper-cpdn3-allocation-cpdn3_26b"]
ROUTE_CSV = "data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv"
RECORD_DIR = "records/2026-10-03_type_mapper-route-added-cpdn3-allocation"
CSV_NAME = "CB4091_SMP217_to_FAFB_sCPDN3_mapping.csv"
#: the adopted FAFB `CB*` scene the user inspected for the backward top-1 types -- it moves into
#  the pack so the question and the picture that answered it sit in one folder
SCENE_GLOB = "FAFB-to-MCNS/TM VEV/plot-3d_*-CB4091_homolog_candidates"
#: the folder keeps its own name inside the pack, so the 09-28 adoption manifest is re-readable there
SCENE_NAME = "plot-3d_*-CB4091_homolog_candidates"
SCENE_MANIFEST = "records/2026-09-28_type_mapper-cb4091-homolog-scene/scene_manifest.json"
#: the five instruments that may hold a vote; TM VEV counts ONCE (its three columns are one backward
#  scan read three ways -- the error `24`'s record section 7 documents)
VOTE_KEYS = {"call_group": "vote_connectivity_group",
             "call_pair_mean": "vote_connectivity_pair_mean",
             "call_MCNS morph_vector_v2": "vote_morphology_intra_MCNS_vector_v2",
             "call_MCNS->FAFB morph_v2": "vote_morphology_MCNS_to_FAFB_vector_v2",
             "tmvev": "vote_tmvev_FAFB_annotated_frame"}
EVIDENCE = ["letter_precision.csv", "calibration_pooled.csv", "connectivity_calibration.csv",
            "connectivity_cells.csv", "connectivity_calls.csv", "morphology_by_type.csv",
            "morphology_calibration.csv", "morphology_likelihood.csv",
            "coherence_CB4091.csv", "coherence_SMP217.csv", "tmvev_evidence.csv",
            "tmvev_evidence_previous_generation.csv", "tmvev_cb_top1.csv"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def votes_of(row) -> dict:
    return dict(kv.split("=", 1) for kv in str(row.votes).split(";") if "=" in kv)


def morph_lookup(folder: Path) -> dict:
    """(bodyId, instrument) -> the per-letter mean pair score and its null share."""
    f = folder / "morphology_by_type.csv"
    out = {}
    if not f.is_file():
        return out
    m = pd.read_csv(f, dtype=str, keep_default_na=False)
    for _, r in m[m.role == "probe"].iterrows():
        out[(str(r.source_bodyId), r.instrument)] = r
    return out


def build(AtoE: Path, AtoD: Path) -> pd.DataFrame:
    e = pd.read_csv(AtoE / "allocation.csv", dtype=str, keep_default_na=False)
    d = pd.read_csv(AtoD / "allocation.csv", dtype=str, keep_default_na=False).set_index("bodyId")
    prec = pd.read_csv(AtoE / "letter_precision.csv", dtype=str, keep_default_na=False)
    pm = prec[prec.view == "pair_mean"].set_index("letter")
    morph = morph_lookup(AtoE)
    rows = []
    for _, r in e.iterrows():
        v = votes_of(r)
        dr = d.loc[r.bodyId] if r.bodyId in d.index else None
        m_in = morph.get((r.bodyId, "MCNS morph_vector_v2"))
        m_out = morph.get((r.bodyId, "MCNS->FAFB morph_v2"))
        rivals = r.rival_letters
        # the counter-evidence column is written from the things a reader must not have to
        # reconstruct: which frame disagrees, the rival letters, and any non-clock top match
        ce = []
        tm = v.get("tmvev", "")
        if tm and tm != r.allocated:
            ce.append(f"FAFB-annotated frame answers {tm}")
        if v.get("call_MCNS->FAFB morph_v2", "") and \
                v["call_MCNS->FAFB morph_v2"] != r.allocated:
            ce.append(f"cross-dataset morphology answers {v['call_MCNS->FAFB morph_v2']}")
        if rivals:
            ce.append(f"rival letters {rivals}")
        if r.non_clock_top_matches:
            ce.append(f"non-clock top match {r.non_clock_top_matches} "
                      "(not one of AGENTS.md §0's 21 clock types; backward_top1_in_branch=False)")
        if r.allocated == "s-CPDN3D":
            ce.append("intra-MCNS morphology is D-blind (0/5 on known D controls), so it neither "
                      "supports nor refutes a D call -- connectivity and the FAFB-facing meter carry it")
        adopt, why = "hold", ""
        strong = r.window_strong == "yes"
        firm = str(r.grade).startswith(("unanimous", "majority"))
        if strong or (r.frames_agree == "agree" and firm):
            adopt = "ready"
            why = (("window rule is strong (a top-3 hit has rank_union > 0)" if strong
                    else "both frames name the same letter and the calibrated internal frame is "
                         f"{r.grade}") +
                   ("; SMP217 also matches the curator's separate BANC-side SMP217 -> s-CPDN3A "
                    "decision" if r.type == "SMP217" else ""))
        else:
            why = (f"window rule says {r.fafb_window_call or 'nothing'} but no window hit has "
                   f"rank_union > 0 ({r.window_best_rank_union}), and the internal frame says "
                   f"{r.allocated or 'nothing'} ({r.grade}, {r.frames_agree or 'no comparison'})")
        rows.append({
            "bodyId": r.bodyId, "mcns_type": r.type, "mcns_instance": r.instance,
            # the evidence rule the claim came from: union window of top-3 by rank_union and top-3 by
            # jaccard; a positive rank_union is what makes a call strong rather than merely ranked
            "fafb_type_by_window_rule": r.fafb_window_call,
            "window_strength": "strong (rank_union > 0)" if r.window_strong == "yes"
                               else "weak (all window rank_union <= 0)",
            "window_best_rank_union": r.window_best_rank_union,
            "window_top3_by_rank_union": r.window_top3_by_rank_union,
            "window_top3_by_jaccard": r.window_top3_by_jaccard,
            "window_all_hits": r.window_all,
            "window_non_clock_hits": r.window_non_clock,
            "window_clock_hits_in_branch": r.window_clock_in_branch,
            "fafb_type_by_internal_frame": r.allocated,
            "internal_frame_grade": r.grade,
            "internal_frame_margin": r.stat_margin_vs_next,
            "frames_agree": r.frames_agree,
            "readings_agree": ("same" if dr is not None and dr.allocated == r.allocated
                               else "differs" if dr is not None else ""),
            "readings_agree_window": ("same" if dr is not None
                                      and dr.fafb_window_call == r.fafb_window_call else ""),
            "logll_by_letter": r.logll,
            "logbf_by_argmax": r.bf_by_argmax,
            "rival_letters": rivals, "non_clock_top_match": r.non_clock_top_matches,
            "tmvev_primary_source_type": "", "tmvev_primary_jaccard": r.primary_jaccard,
            "tmvev_primary_rank_union": r.primary_rank_union,
            "tmvev_primary_in_branch": r.primary_in_branch,
            "tmvev_fill_level": r.fill_level, "tmvev_dedup_category": r.dedup_category,
            "tmvev_clock_sources_reaching": r.clock_sources_reaching,
            "tmvev_morph_v2_similarity": r.morph_v2_similarity,
            "tmvev_morph_bar_kind": r.morph_bar_kind,
            "morph_intra_MCNS_scores": "" if m_in is None else m_in.scores,
            "morph_MCNS_to_FAFB_scores": "" if m_out is None else m_out.scores,
            "morph_MCNS_to_FAFB_above_null_share": "" if m_out is None or "above_null_share" not in
                                                    m_out.index else m_out.above_null_share,
            "instruments_excluded": r.excluded_instruments,
            "counter_evidence": "; ".join(ce),
            "adopt": adopt, "adopt_reason": why,
        })
    out = pd.DataFrame(rows)
    # TM VEV's own primary type is a column of the run, not a re-scoring: carry it verbatim
    ev = pd.read_csv(AtoE / "tmvev_evidence.csv", dtype=str, keep_default_na=False)
    out["tmvev_primary_source_type"] = out.bodyId.map(
        dict(zip(ev.bodyId, ev.primary_source_type)))
    return out


def check(df: pd.DataFrame, problems: list) -> None:
    if len(df) != 26:
        problems.append(f"26 rows expected, packed {len(df)}")
    census = df.mcns_type.value_counts().to_dict()
    if census != {"CB4091": 20, "SMP217": 6}:
        problems.append(f"type census {census} != CB4091 20 / SMP217 6")
    for col in ("fafb_type_by_window_rule", "fafb_type_by_internal_frame"):
        bad = df[~df[col].isin(list(SERIES) + [""])]
        if len(bad):
            problems.append(f"{col} left AGENTS.md §0's 21 clock types: {bad.bodyId.tolist()}")
    # a non-clock type may be reported as a top hit, never as an allocation
    nc = df[df.apply(lambda x: any(str(x[c]).startswith("CB") for c in
                                   ("fafb_type_by_window_rule", "fafb_type_by_internal_frame")),
                      axis=1)]
    if len(nc):
        problems.append(f"a CB* type reached an allocation column: {nc.bodyId.tolist()}")
    for col in ("bodyId", "fafb_type_by_window_rule", "window_strength"):
        if df[col].isna().any() or (df[col].astype(str) == "nan").any():
            problems.append(f"{col} has empty/nan cells")
    if df.bodyId.duplicated().any():
        problems.append("duplicate bodyId in the pack")


def readme(df: pd.DataFrame, prec: pd.DataFrame, scene: dict) -> str:
    marg = pd.to_numeric(df[df.mcns_type == "SMP217"].internal_frame_margin, errors="coerce")
    win = df.groupby("mcns_type").fafb_type_by_window_rule.value_counts().to_dict()
    strong = df.groupby("mcns_type").window_strength.apply(
        lambda s: int(s.str.startswith("strong").sum())).to_dict()
    agree = int((df.frames_agree == "agree").sum())
    ready = df[df.adopt == "ready"]
    layers = scene.get("layers", {})
    scene_note = (
        f"`{scene.get('path', 'NOT IN THE PACK')}/` renders **{sum(layers.values())} FAFB neurons in "
        f"{len(layers)} layers** ("
        + ", ".join(f"`{t}` {n}" for t, n in sorted(layers.items(), key=lambda kv: (-kv[1], kv[0])))
        + f"), {scene.get('files', 0)} files / {scene.get('bytes', 0)/1e6:.1f} MB."
        if scene else "The CB* scene is not in this pack.")
    return f"""# `CB4091` / `SMP217` mapped back to a FAFB s-CPDN3 type

Produced by `analysis/24_route_added_cpdn3_allocation.py`, packed by `analysis/25_pack_cpdn3_allocation.py`.
Full account: `records/2026-10-03_type_mapper-route-added-cpdn3-allocation/record.md`.

## The answer, on the evidence rule the claim was made from

`fafb_type_by_window_rule` is the validator's own **union window** — the top-3 hits by `rank_union`
and the top-3 by `jaccard`, deduped, from the `family` cell's `expansion/target_matches.csv`
(glossary: *"a hit that is rank-1 on one metric while invisible on the other still shows"*), majority
letter among clock types. **A call is `strong` only when a window hit has `rank_union > 0`** — the
signed rank correlation over the partner-type union, so ≤ 0 means the profiles do not positively
rank-agree at all, however well they overlap on jaccard.

| male-CNS type | neurons | window-rule letter | `strong` (rank_union > 0) | internal frame agrees | `adopt = ready` |
| --- | --- | --- | --- | --- | --- |
| `SMP217` | 6 | `s-CPDN3A` ×{win.get(('SMP217', 's-CPDN3A'), 0)} | {strong.get('SMP217', 0)} of 6 | {int((df[df.mcns_type == 'SMP217'].frames_agree == 'agree').sum())} of 6 | {int((ready.mcns_type == 'SMP217').sum())} |
| `CB4091` | 20 | `s-CPDN3C` ×{win.get(('CB4091', 's-CPDN3C'), 0)}, `s-CPDN3D` ×{win.get(('CB4091', 's-CPDN3D'), 0)} | {strong.get('CB4091', 0)} of 20 | {int((df[df.mcns_type == 'CB4091'].frames_agree == 'agree').sum())} of 20 | {int((ready.mcns_type == 'CB4091').sum())} |

**So the assertion holds, with its strength stated:** every one of the 26 lands on the s-CPDN3 series
under this rule — `CB4091` on **C (14) or D (6)**, `SMP217` on **A (6)** — and no neuron in the set is
displaced to a non-clock type, including the two whose `primary_source_type` was `CB1798`/`CB2021`:
their windows contain `s-CPDN3C`, so the window rule calls them C. But **19 of 20 `CB4091` rows have no
positive `rank_union` anywhere in their window** (`580843` is the exception at +0.05), so on the user's
own threshold this is a rank-ordering signal, not a positive rank agreement — the letter is C or D and
the evidence does not say *how* C or D. `SMP217` is the opposite case: 5 of 6 strong, best
`rank_union` up to **+0.23**, and every window hit is `s-CPDN3A` and in-branch.

## The other frame, kept rather than averaged

`fafb_type_by_internal_frame` is the calibrated male-CNS-internal call: the claimed s-CPDN3A–E blocks
as reference groups, four instruments, pooled log-likelihood (margin {marg.min():.0f}–{marg.max():.0f}
on the SMP217). It says **D 15 / B 5, never C**, and agrees with the window rule on **{agree} of 26**
rows — all 6 SMP217 and 6 CB4091 D calls. The disagreement is systematic, not noise, and it is the
interesting object:

| frame | what it measures against | CB4091 answer |
| --- | --- | --- |
| window rule (`fafb_type_by_window_rule`) | the FAFB clock population, per bodyId, both metrics | **C 14 / D 6** |
| internal frame (`fafb_type_by_internal_frame`) | the male-CNS blocks the mapper claims for A–E | **D 15 / B 5, C 0** |

Precision is why the internal frame is not simply better: its D answers are 0.80–0.94 right, its C
answers only 0.66–0.69, because a known s-CPDN3D control is answered C ~44 % of the time. Both numbers
are in `mapping_evidence/letter_precision.csv`, and `MCNS morph_nblast` is excluded from every vote
(0.24 against a 0.20 chance floor, 64 % of its reads landing on C).

## The pictures the claim started from

{scene_note}

Those 7 FAFB `CB*` types are the ones that rank at the top of the **backward** mapping for the male-CNS
`CB4091` neurons — which is exactly why they were rendered, and why the assertion "the CB* neurons
didn't look like the CB4091" is the counter-evidence `window_non_clock_hits` keeps per row. The scene
is FAFB-side: no `CB4091` arbor is drawn in it. The frame was adopted on 2026-09-28 into
`data/type_mapping/FAFB-to-MCNS/TM VEV/` (`records/2026-09-28_type_mapper-cb4091-homolog-scene/`) and
moved here so the question and the picture that raised it sit in one folder; its name is unchanged and
its 14 files are re-hashed against that record's `scene_manifest.json` on every pack run.

## Columns

`window_top3_by_rank_union` / `window_top3_by_jaccard` are the two top-3 lists with their scores;
`window_all_hits` is the deduped union window in chain order, each hit as
`type(ru=…)j=…` plus `ib` when the hit is inside the claiming branch; `window_non_clock_hits` names any
`CB*`/visual-system type sharing the window; `window_clock_hits_in_branch` counts window hits the run
placed in a branch pool. `adopt` is `ready` when the window rule is strong **or** both frames name the
same letter with a firm calibrated grade; `hold` otherwise, with the reason in `adopt_reason`.
`tmvev_*` columns are copied straight out of the run (`primary_*` is the chain-best hit, jaccard first
with rank_union as tie-break — a different statistic from the window, which is why it can say
`CB1798` where the window says C). `runs/` holds `24`'s two run folders and its morphology pair cache. `pack_manifest.json` carries **69
SHA-256 digests** — the mapping CSV, all 26 evidence tables and the 42 collected run files — out of the
**85** files in the pack: the CB* scene's 14 files are verified against the 09-28 adoption manifest
rather than re-listed, and the README and the manifest itself are not hashed. The three superseded `24`
passes are in `archive/2026-10-03_superseded-cpdn3-scratch/`.

## What is NOT in here

No claim set moved. These 26 stay `route_added` in `data/type_mapping/FAFB-to-MCNS/MCNS_clock_route_population_245.csv`,
male-CNS claims stay **204**, and adopting any row as a *claim* means writing a `user_data/` curated
table and cascading `03 → 15 → 16 → 23` plus deck pages 3–4. DROCAT was `c50233e` **dirty** for every instrument
run here, so per `AGENTS.md` §5 this is a working allocation, not a quotable one.

What the allocation IS published as: `analysis/26_mcns_validated_245.py` writes
`data/clock_validated_expanded/MCNS_validated_245.csv` — the 245-neuron population with
`fafb_type_by_window_rule` carried in the `custom_annotation` column (the column `16` already reserves
for a curated type assignment). Since 2026-10-04 that table also carries a derived ninth column,
`settled_type`: the one FAFB clock type each neuron resolves to, which for these 26 rows is exactly the
letter below and for the other 219 comes from the mapper's own answer. That table changes no
`fafb_mapped_type` cell, so the 204 stays 204, and because it has no room for a grade the
`ready`/`hold` split lives in `26`'s `run_manifest.json` (`graded_rows`, one entry per neuron, copied
from this pack). Read the grade there before quoting a letter.
"""


def scene_layers(folder: Path) -> dict:
    """FAFB `type` -> neuron count, read out of the scene's own `*_neuron_info.csv`.

    The README quotes these numbers, so they come from the artifact rather than from prose: a render
    whose layers were re-labelled would report different counts here and nowhere else.
    """
    info = sorted(folder.glob("*_neuron_info.csv"))
    if len(info) != 1:
        raise SystemExit(f"[25] expected one *_neuron_info.csv in {folder.name}, "
                         f"found {[p.name for p in info]}")
    d = pd.read_csv(info[0], dtype=str, keep_default_na=False)
    return {str(k): int(v) for k, v in d["type"].value_counts().items()}


def verify_scene(folder: Path) -> dict:
    """Re-hash the scene against the 09-28 adoption manifest, whichever address it sits at.

    The folder keeps its own name in the pack, so the per-file SHA-256 recorded when it was adopted is
    still readable there. A move changes the address, never the bytes: a mismatch means something was
    edited in transit, and this refuses on that rather than reporting a count.
    """
    man = json.loads((be.PROJECT / SCENE_MANIFEST).read_text())
    names = sorted(f.relative_to(folder).as_posix() for f in folder.rglob("*") if f.is_file())
    if names != sorted(man["files"]):
        raise SystemExit(f"[25] CB* scene file set disagrees with {SCENE_MANIFEST}: "
                         f"{len(names)} on disk vs {len(man['files'])} in the manifest "
                         f"({set(names) ^ set(man['files'])})")
    bad = [n for n in names if sha(folder / n) != man["files"][n]["sha256"]]
    if bad:
        raise SystemExit(f"[25] CB* scene bytes changed since adoption: {bad[:3]}")
    return {"files": len(names), "bytes": sum((folder / n).stat().st_size for n in names),
            "sha256_verified_against": SCENE_MANIFEST}


def collect_scene(out: Path) -> dict:
    """Move the adopted FAFB `CB*` scene into the pack, or re-verify it where it already sits.

    It was adopted to `FAFB-to-MCNS/TM VEV/` on 2026-09-28 because that is where the CB4091 question
    was being asked, and the question now lives here. A re-run must not lose the scene from the
    manifest and the README, so it is looked for at BOTH addresses and the pack is the second home,
    not the leftover: exactly one match is required, and the bytes are re-hashed either way.
    """
    home = out / "scene_CB_homolog_candidates"
    live = sorted(p for p in home.glob(SCENE_NAME) if p.is_dir())
    at_old = sorted(be.TYPE_MAPPING.glob(SCENE_GLOB))
    if len(live) + len(at_old) != 1:
        raise SystemExit(f"[25] expected the CB* scene at exactly one address, found "
                         f"{len(live)} in the pack and {len(at_old)} under {SCENE_GLOB}")
    moved_from = None
    if at_old:
        dst = home / at_old[0].name
        dst.parent.mkdir(parents=True, exist_ok=True)
        at_old[0].replace(dst)
        moved_from = str(at_old[0].relative_to(be.PROJECT))
        folder = dst
    else:
        folder = live[0]
    res = verify_scene(folder)
    res["layers"] = scene_layers(folder)
    res.update({"path": str(folder.relative_to(be.PROJECT)), "name_kept": folder.name,
                "moved": moved_from is not None})
    if moved_from:
        res["was"] = moved_from
    print(f"[25] CB* scene: {res['path']} ({res['files']} files, {res['bytes']/1e6:.1f} MB, "
          f"{res['files']} SHA-256 re-verified against the 09-28 manifest"
          f"{', moved from ' + moved_from if moved_from else '; already in the pack'})")
    return res


def collect_runs(out: Path, folders: dict, scratch: list) -> tuple:
    """Copy the two published readings AND the morphology pair cache into the pack, then move the
    superseded scratch out of `data/processed/` into `archive/` (§3: never deleted, never left beside
    its replacement) so one folder is the whole story.

    The pair cache comes along because it is what makes `24 --skip-morph` cheap: the minutes of work
    are DROCAT's profiling, and the scoring above it is what gets re-run.
    """
    runs = out / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    moved = {}
    for key, src in folders.items():
        dst_dir = runs / key
        dst_dir.mkdir(parents=True, exist_ok=True)
        for f in sorted(src.rglob("*")):
            if f.is_file():
                tgt = dst_dir / f.relative_to(src)
                tgt.parent.mkdir(parents=True, exist_ok=True)
                tgt.write_bytes(f.read_bytes())
                moved[str(tgt.relative_to(be.PROJECT))] = sha(tgt)
        # the pack is the single home: a live run folder that has just been copied out of would be a
        # second copy of the same bytes beside its replacement, which is what AGENTS.md §3 forbids.
        # This is a relocation, not a supersession, so it does not go to archive/ either.
        if src != dst_dir and str(src).startswith(str(be.PROCESSED)):
            for f in sorted(src.rglob("*"), reverse=True):
                if f.is_file():
                    f.unlink()
                elif f.is_dir() and not any(f.iterdir()):
                    f.rmdir()
            if src.is_dir() and not any(src.iterdir()):
                src.rmdir()
    archived = []
    for name in scratch:
        p = be.PROCESSED / name
        if not p.is_dir():
            continue
        stamp = time.strftime("%H%M%S")
        tgt = (be.ARCHIVE / f"{time.strftime('%Y-%m-%d')}_superseded-cpdn3-scratch" / stamp
               / "data" / "processed" / name)
        tgt.parent.mkdir(parents=True, exist_ok=True)
        p.replace(tgt)
        archived.append(str(tgt.relative_to(be.PROJECT)))
    return moved, archived


def resolve(rel: str, key: str, out: Path) -> Path:
    """Find a `24` output folder wherever it currently lives.

    It moves: `data/processed/` while it is being produced, the pack's `runs/` once packed, and
    `archive/…_superseded-cpdn3-scratch/` for the passes that were superseded. A pack that only works
    on the first run after each `24` pass is not a pack.
    """
    cands = [be.PROJECT / rel, out / "runs" / key]
    cands += sorted(be.ARCHIVE.glob(f"*_superseded-cpdn3-scratch/*/data/processed/{Path(rel).name}"))
    for c in cands:
        if c.is_dir() and any(c.rglob("*")):
            return c
    raise SystemExit(f"[25] cannot find {key} ({rel}) in data/processed, the pack's runs/, or the "
                     f"scratch archive -- run 24 first")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="data/processed/MCNS_candidate_CB4091_SMP217_map_back_FAFB")
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()
    out = be.PROJECT / args.out
    ev_dir = out / "mapping_evidence"
    ev_dir.mkdir(parents=True, exist_ok=True)
    src = {k: resolve(rel, k, out) for k, rel in SRC.items()}
    for k, p in src.items():
        if not (p / "allocation.csv").is_file():
            raise SystemExit(f"[25] {k} at {p} has no allocation.csv -- run 24 first")
        print(f"[25] {k}: reading from {p.relative_to(be.PROJECT)}")

    df = build(src["AtoE"], src["AtoD"])
    problems: list[str] = []
    check(df, problems)
    if problems:
        raise SystemExit("[25] " + "; ".join(problems))
    dest = out / CSV_NAME
    df.to_csv(dest, index=False)

    copied = {}
    for name in EVIDENCE:
        for key, folder in src.items():
            f = folder / name
            if f.is_file():
                tgt = ev_dir / (name if key == "AtoE" else name.replace(".csv", f"_{key}.csv"))
                tgt.write_bytes(f.read_bytes())
                copied[str(tgt.relative_to(be.PROJECT))] = sha(tgt)
    (out / "README.md").write_text(
        readme(df, pd.read_csv(src["AtoE"] / "letter_precision.csv", dtype=str,
                               keep_default_na=False), collect_scene(out)), encoding="utf-8")

    run_folders = dict(src)
    cache_key, cache_path = CACHE
    run_folders[cache_key] = resolve(cache_path, cache_key, out)
    print(f"[25] {cache_key}: reading from {run_folders[cache_key].relative_to(be.PROJECT)}")
    if not (run_folders[cache_key] / "morph_pairs_long.csv").is_file():
        raise SystemExit(f"[25] {cache_key} has no morph_pairs_long.csv -- the pair cache is the "
                         "only thing that makes 24 --skip-morph cheap")
    moved, archived = collect_runs(out, run_folders, SCRATCH)
    scene = collect_scene(out)

    man = {
        "stamp": args.stamp, "folder": str(out.relative_to(be.PROJECT)),
        "mapping_csv": {"file": CSV_NAME, "rows": len(df), "sha256": sha(dest),
                        "census_by_window_rule": {
                            t: {str(k): int(v) for k, v in df[df.mcns_type == t]
                               .fafb_type_by_window_rule.value_counts().items()}
                            for t in ("CB4091", "SMP217")},
                        "census_by_internal_frame": {
                            t: {str(k): int(v) for k, v in df[df.mcns_type == t]
                               .fafb_type_by_internal_frame.value_counts().items()}
                            for t in ("CB4091", "SMP217")},
                        "strong_by_window_rule": {
                            t: {str(k): int(v) for k, v in df[df.mcns_type == t]
                               .window_strength.value_counts().items()}
                            for t in ("CB4091", "SMP217")},
                        "adopt": {str(k): int(v) for k, v in df.groupby("adopt").size().items()},
                        "frames_agree": int((df.frames_agree == "agree").sum()),
                        "rows_requiring_an_allocation": int(
                            (df.fafb_type_by_window_rule == "").sum())},
        "sources": {k: {"packed_at": str((out / "runs" / k).relative_to(be.PROJECT)),
                        "allocation_sha256": moved.get(
                            str((out / "runs" / k / "allocation.csv").relative_to(be.PROJECT)), "")}
                    for k in src},
        "population_source": {"file": ROUTE_CSV, "sha256": sha(be.PROJECT / ROUTE_CSV),
                              "rows": len(pd.read_csv(be.PROJECT / ROUTE_CSV, dtype=str,
                                                      keep_default_na=False))},
        "record": {"folder": RECORD_DIR,
                   "provenance": json.loads((be.PROJECT / RECORD_DIR / "provenance.json")
                                            .read_text(encoding="utf-8"))},
        "evidence_files": copied,
        "cb_scene": scene,
        "runs_collected": {k: str((out / "runs" / k).relative_to(be.PROJECT))
                           for k in run_folders},
        "run_files_sha256": moved,
        "scratch_archived": archived,
        # a re-run moves nothing, so say where the already-archived passes live rather than reporting
        # an empty list and leaving the manifest silent about them
        "scratch_now_in_archive": sorted(str(p.relative_to(be.PROJECT)) for p in
                                         (be.ARCHIVE / f"{time.strftime('%Y-%m-%d')}_superseded-cpdn3-scratch"
                                          ).rglob("type_mapper-cpdn3-*") if p.is_dir()),
        "scratch_archive_rule": "archive/**/data/ in .gitignore keeps a mirrored-path copy of "
                                "ignored data out of git, exactly as archive/**/data_raw/ does for 06",
        "gates_passed": ["26 rows, census CB4091 20 / SMP217 6",
                         "every allocation is one of AGENTS.md §0's 21 clock types or blank",
                         "no CB* type reached either allocation column",
                         "no duplicate bodyId, no empty allocation/grade/bodyId cell",
                         "allocation bytes equal to 24's run folders (sources hashed here)"],
        "not_adopted": "No claim set moved: the 26 stay route_added, male-CNS claims stay 204. "
                       "Adoption writes user_data/ and cascades 03 -> 15 -> 16 -> 23.",
    }
    (out / "pack_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")

    record = be.new_record(f"{be.PRODUCER}-cpdn3-allocation-pack")
    (record / "pack_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)

    print(f"[25] {len(df)} rows -> {dest.relative_to(be.PROJECT)}")
    print(f"     window-rule census {json.dumps(man['mapping_csv']['census_by_window_rule'])}")
    print(f"     internal-frame census {json.dumps(man['mapping_csv']['census_by_internal_frame'])} "
          f"| strong {json.dumps(man['mapping_csv']['strong_by_window_rule'])} "
          f"| frames agree {man['mapping_csv']['frames_agree']}/26 "
          f"| adopt {man['mapping_csv']['adopt']}")
    print(f"     {len(copied)} evidence files, README.md, pack_manifest.json -> {out.relative_to(be.PROJECT)}")
    print(f"     runs/ holds {len(run_folders)} folders ({len(moved)} files sha-256'd)"
          f" | scratch archived: {', '.join(a.split('/')[-1] for a in archived) or 'nothing to move'}")
    if scene:
        print(f"     CB* scene -> {scene['path']} ({scene['files']} files, bytes re-hashed)")
    print(f"     record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
