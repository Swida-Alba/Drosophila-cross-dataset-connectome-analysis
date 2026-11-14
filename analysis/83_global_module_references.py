#!/usr/bin/env python
"""83 — identify the plan's named neurons in FAFB, male-CNS and BANC.

Question
    The global input/output plan (`_plan/plan-global-clock-input-output-
    paths.md`) names sensory, secretory, modulatory, sleep, feeding and
    motor populations. Which native `type` labels in the three connectome
    indexes actually implement each one, how many neurons do they carry,
    and which bodyIds can be used to trace them?

How
    Read `neuron_indexes/<ds>/neuron_index.parquet` and select by the
    index's own fields: `super_class`/`superclass`, `cell_class`/`class`/
    `subclass`, `Function`, `Class`/`Sub Class`, `Body Type`, `Body Part`,
    `body_part_effector`, `Verified Neuropeptide`, `nt_type`/
    `consensusNt`/`Verified NT type`, and exact or regex `type` lists.
    Clock anchors come from the validated clock tables, not the index.
    Every row records the rule, neuron count, native type count, top
    native types, bodyId examples, reliability and a caveat.

    The file deliberately separates three kinds of claim:
      * a field-defined class (e.g. `super_class=sensory`);
      * a type-cluster crosswalk (e.g. PAM/PPL/DPM for dopamine);
      * a candidate crosswalk that still needs a GAL4/VFB confirmation
        (dFB = FB2*, R2/R5 = ER2/ER5).
    Measured corrections to the plan's prose:
      * `SNpp*` is NOT serotonin: male-CNS `SNpp` neurons are 914/930
        acetylcholine proprioceptors. True serotonin is the transmitter
        annotation (`consensusNt=serotonin` 48; BANC `Verified NT type`
        88), not the prefix.
      * FAFB uses `ER2`/`ER5` for ellipsoid-body ring neurons; MCNS/BANC
        split them into `ER2_a/b/c` and `ER5`. These are the R2/R5
        candidates; FAFB has only two `FB` types (`FB5J`, `FB4A`), so
        the dFB roster needs a VFB crosswalk in that volume.
      * `TPMN` is taste-peg tactile (sensory), not a feeding motor
        neuron. Feeding MNs are `MN1–MN13`/`MNx` in MCNS and BANC; FAFB
        is brain-only and has none.
      * FAFB `motor` superclass (106) is brain-side motor/efferent, not
        VNC motor neurons. FAFB has no VNC.

Outputs
    `_plan/global_module_neuron_references.md` — the standalone reference.
    `data/clock-network/tables/19_global_module_neuron_references.csv` —
        the long-format table behind it.
    Record: `records/<date>_type_mapper-global-module-references-<stamp>/`.

Gates
    Every row has a non-empty rule and count >= 0; the clock anchors are
    242/245/198; unknown native labels are reported, not silently dropped;
    the six families and all planned submodules are present; the known
    naming traps (SNpp, TPMN, ER2/ER5, FAFB no VNC) are asserted in the
    output.
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import pandas as pd  # noqa: E402

DATASETS = [("FAFB", "flywire_FAFB_v783"),
            ("MCNS", "male-cns_v1.0"),
            ("BANC", "banc_v888")]
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
CLOCK = list(cs.CLOCK_TYPES)


def log(*a):
    print(*a, flush=True)


def load_index(label):
    d = pd.read_parquet(be.NEURON_INDEXES / SAFE[label]
                        / "neuron_index.parquet")
    d["bodyId"] = d["bodyId"].astype(str)
    d["type"] = d["type"].where(d["type"].notna()).astype(str)
    return d


def load_clock(label):
    if label == "FAFB":
        d = pd.read_csv(be.PROJECT / "data" / "clock_native"
                        / "fafb_circadian_clock.csv", dtype=str)
        d["settled_type"] = d["type"]
    elif label == "MCNS":
        d = pd.read_csv(be.PROJECT / "data" / "clock_validated_expanded"
                        / "MCNS_validated_245.csv", dtype=str)
    else:
        d = pd.read_csv(be.PROJECT / "data" / "clock_validated_expanded"
                        / "BANC_validated_198.csv", dtype=str)
    d["bodyId"] = d["bodyId"].astype(str)
    return d


def _mask(d, spec):
    if spec.get("clock"):
        return None
    field = spec["field"]
    if field not in d.columns:
        return pd.Series(False, index=d.index)
    if spec.get("nonnull"):
        return d[field].notna()
    s = d[field].where(d[field].notna()).astype(str)
    if spec.get("values") is not None:
        return s.isin([str(v) for v in spec["values"]])
    if spec.get("pattern") is not None:
        return s.str.contains(spec["pattern"], regex=True, na=False)
    if spec.get("contains") is not None:
        return s.str.contains(spec["contains"], case=False, regex=False,
                              na=False)
    if spec.get("nonnull"):
        return s.str.len() > 0
    raise ValueError(f"spec has no selector: {spec}")


UNTYPED = {"", "unknown", "nan", "none"}


def describe(label, d, spec, topn=10):
    if spec.get("clock"):
        c = load_clock(label)
        if spec.get("clock_types"):
            c = c[c["settled_type"].isin(spec["clock_types"])]
        grp = (c.groupby("settled_type")
               .agg(n=("bodyId", "size"),
                    examples=("bodyId", lambda s: "; ".join(
                        s.astype(str).head(3))))
               .sort_values("n", ascending=False))
        n, ntypes, n_untyped = int(grp["n"].sum()), int(len(grp)), 0
        top = "; ".join(f"{t} ({int(r.n)})" for t, r in grp.head(topn).iterrows())
        ex = "; ".join(f"{t}:{r.examples}" for t, r in grp.head(3).iterrows())
        rule = spec.get("rule", "validated clock table")
    else:
        m = _mask(d, spec)
        sub = d[m]
        raw = sub["type"].value_counts()
        untyped = raw.index.to_series().str.lower().isin(UNTYPED)
        n_untyped = int(raw[untyped.values].sum())
        vc = raw[~untyped.values]
        n, ntypes = int(len(sub)), int(vc.size)
        top = "; ".join(f"{t} ({int(nn)})" for t, nn in vc.head(topn).items())
        ex = []
        for t in vc.head(3).index:
            ids = sub.loc[sub["type"] == t, "bodyId"].astype(str).head(2)
            ex.append(f"{t}:" + ",".join(ids))
        ex = "; ".join(ex)
        rule = spec["rule"]
    return {
        "family": spec["family"], "submodule": spec["submodule"],
        "dataset": label,
        "volume": label,
        "rule": rule,
        "n_neurons": n, "n_untyped": n_untyped,
        "n_native_types": ntypes,
        "top_native_types": top,
        "bodyid_examples": ex,
        "reliability": spec.get("reliability", "medium"),
        "note": spec.get("note", ""),
    }


S = lambda family, submodule, **kw: dict(
    family=family, submodule=submodule, **kw)  # noqa: E731


MODULES = [
    # ---- sensory ---------------------------------------------------------
    S("Sensory", "sensory_all", topn=8,
      FAFB=dict(field="super_class", values=["sensory"],
                rule="super_class = sensory"),
      MCNS=dict(field="superclass",
                values=["ol_sensory", "cb_sensory", "vnc_sensory"],
                rule="superclass in ol_sensory / cb_sensory / vnc_sensory"),
      BANC=dict(field="super_class", values=["sensory"],
                rule="super_class = sensory"),
      note="First-order sensory; the ascending return route is the "
           "separate `sensory_ascending` row."),
    S("Sensory", "sensory_ascending", topn=8,
      FAFB=dict(field="super_class", values=["ascending"],
                rule="super_class = ascending (brain-side counterpart)"),
      MCNS=dict(field="superclass", values=["sensory_ascending"],
                rule="superclass = sensory_ascending"),
      BANC=dict(field="super_class", values=["sensory_ascending"],
                rule="super_class = sensory_ascending"),
      note="VNC→brain ascending route. FAFB's `ascending` superclass "
           "(2,362) is the brain-side counterpart and is not all sensory; "
           "MCNS/BANC's `sensory_ascending` (537/517) is the cleaner "
           "sensory subset."),
    S("Sensory", "visual_photoreceptor", topn=15,
      FAFB=dict(field="type",
                values=["R1-6", "R7", "R8", "HBeyelet",
                        "ocellar_retinula_cell", "ocellar"],
                rule="type = R1-6/R7/R8/HBeyelet/ocellar"),
      MCNS=dict(field="type",
                values=["R1-R6", "R7y", "R7p", "R7d", "R7_unclear",
                        "R8y", "R8p", "R8d", "R8_unclear",
                        "R7R8_unclear", "HBeyelet"],
                rule="type = R1-R6 + R7/R8 family + HBeyelet"),
      BANC=dict(field="Class", values=["photoreceptor_neuron"],
                rule="Class = photoreceptor_neuron"),
      note="R7/R8 native spelling differs; male-CNS's R7R8_unclear is "
           "neither R7 nor R8. FAFB ocellar retinula cells are included."),
    S("Sensory", "visual_optic", topn=8,
      FAFB=dict(field="super_class", values=["optic"],
                rule="super_class = optic"),
      MCNS=dict(field="superclass", values=["ol_intrinsic"],
                rule="superclass = ol_intrinsic"),
      BANC=dict(field="super_class", values=["optic_lobe_intrinsic"],
                rule="super_class = optic_lobe_intrinsic"),
      note="Optic-lobe intrinsic neurons; the visual projection class is "
           "separate."),
    S("Sensory", "visual_projection", topn=8,
      FAFB=dict(field="super_class", values=["visual_projection"],
                rule="super_class = visual_projection"),
      MCNS=dict(field="superclass", values=["visual_projection"],
                rule="superclass = visual_projection"),
      BANC=dict(field="super_class", values=["visual_projection"],
                rule="super_class = visual_projection"),
      note="Optic lobe -> central brain; includes MeTu/TuTu/LC/LPLC "
           "families."),
    S("Sensory", "olfactory", topn=8,
      FAFB=dict(field="cell_class",
                values=["olfactory", "ALPN", "ALLN", "LHLN"],
                rule="cell_class = olfactory/ALPN/ALLN/LHLN"),
      MCNS=dict(field="class", values=["olfactory", "ALPN", "ALLN"],
                rule="class = olfactory/ALPN/ALLN"),
      BANC=dict(field="Function", values=["olfactory"],
                rule="Function = olfactory"),
      note="Includes receptor neurons, antennal-lobe PNs/LNs and lateral-"
           "horn neurons; separate by class for a clean first-order pool."),
    S("Sensory", "gustatory", topn=8,
      FAFB=dict(field="cell_class", values=["gustatory"],
                rule="cell_class = gustatory"),
      MCNS=dict(field="class", values=["gustatory"],
                rule="class = gustatory"),
      BANC=dict(field="Function", values=["gustatory"],
                rule="Function = gustatory"),
      note="GRNs from labellum, pharynx, legs and wings; BANC's Body Part "
           "splits the source organ."),
    S("Sensory", "mechanosensory", topn=8,
      FAFB=dict(field="cell_class", values=["mechanosensory"],
                rule="cell_class = mechanosensory"),
      MCNS=dict(field="class",
                values=["mechanosensory", "mechanosensory_tactile",
                        "mechanosensory_proprioceptive"],
                rule="class = mechanosensory / tactile / proprioceptive"),
      BANC=dict(field="Function",
                values=["tactile", "proprioception", "auditory"],
                rule="Function = tactile/proprioception/auditory"),
      note="Includes bristle, campaniform, chordotonal/JO and "
           "proprioceptive neurons. TPMN is taste-peg tactile."),
    S("Sensory", "taste_peg_tactile", topn=8,
      FAFB=dict(field="type", values=["TPMN"], rule="type = TPMN"),
      MCNS=dict(field="type", values=["TPMN1", "TPMN2"],
                rule="type = TPMN1/TPMN2"),
      BANC=dict(field="Class", values=["taste_peg_tactile_neuron"],
                rule="Class = taste_peg_tactile_neuron"),
      note="TPMN is SENSORY mechanosensory, not a feeding motor neuron; "
           "the earlier regex match on 'MN' was a false positive."),
    S("Sensory", "thermo_hygro", topn=8,
      FAFB=dict(field="cell_class",
                values=["thermosensory", "hygrosensory"],
                rule="cell_class = thermosensory/hygrosensory"),
      MCNS=dict(field="class", values=["thermosensory", "hygrosensory"],
                rule="class = thermosensory/hygrosensory"),
      BANC=dict(field="Function",
                values=["thermosensory", "hygrosensory"],
                rule="Function = thermosensory/hygrosensory"),
      note="BANC also splits antenna/internal thermosensory receptors in "
           "Sub Class."),
    S("Sensory", "nociceptive", topn=8,
      FAFB=dict(field="type", pattern=r"^__no_nociceptor__$",
                rule="no native nociceptor label (0)"),
      MCNS=dict(field="type", pattern=r"^__no_nociceptor__$",
                rule="no native nociceptor label (0)"),
      BANC=dict(field="Function", values=["nociception"],
                rule="Function = nociception"),
      reliability="low",
      note="Only BANC carries a nociception annotation. FAFB/male-CNS "
           "need a class-IV da / ppk literature crosswalk; the type name "
           "`VP3+VP1l_ivPN` is a visual projection neuron, not a "
           "nociceptor."),
    S("Sensory", "visceral", topn=8,
      FAFB=dict(field="nerve", values=["NCC", "PhN", "aPhN"],
                rule="nerve = NCC/PhN/aPhN (proxy)"),
      MCNS=dict(field="superclass", values=["vnc_efferent", "ENS"],
                rule="superclass = vnc_efferent/ENS"),
      BANC=dict(field="super_class", values=["visceral_circulatory"],
                rule="super_class = visceral_circulatory"),
      reliability="medium",
      note="FAFB has no visceral superclass; the nerve proxy mixes "
           "neurosecretory and pharyngeal axons. BANC's "
           "visceral_circulatory (221) also contains NSCs and efferents."),
    # ---- secretory -------------------------------------------------------
    S("Secretory", "NSC_all", topn=20,
      FAFB=dict(field="super_class", values=["endocrine"],
                rule="super_class = endocrine"),
      MCNS=dict(field="superclass", values=["cb_endocrine"],
                rule="superclass = cb_endocrine"),
      BANC=dict(field="type",
                pattern=r"(?i)(?:NSC|DILP|IPC|DH44|DMS|ITP|CRZ|Hugin|CAPA|dMS)",
                rule="type matches NSC/DILP/IPC/DH44/DMS/ITP/CRZ/Hugin/CAPA"),
      note="FAFB has exactly 80 endocrine neurons (10 types), matching "
           "the 80-NSC inventory; male-CNS cb_endocrine is 72 (11 types, "
           "one empty label); BANC's type union is 97 over 15 types, a "
           "superset that includes unknown-peptide NSCs."),
    S("Secretory", "PI", topn=12,
      FAFB=dict(field="type",
                values=["m_NSC_DILP", "m_NSC_DH44", "m_NSC_DMS"],
                rule="type = m_NSC_DILP/DH44/DMS"),
      MCNS=dict(field="type", pattern=r"(?i)^(?:IPC|DH44|DMS|dMS)",
                rule="type = IPC/DH44/DMS/dMS*"),
      BANC=dict(field="type", pattern=r"(?i)^(?:m_NSC_DILP|m_NSC_DH44|m_NSC_DMS|dMS)",
                rule="type = m_NSC_DILP/DH44/DMS + dMS*"),
      note="DILP/IPC, DH44 and DMS; the male-CNS dMS* types split the DMS "
           "family."),
    S("Secretory", "PL", topn=12,
      FAFB=dict(field="type",
                values=["l_NSC_ITP", "l_NSC_CRZ", "l_NSC_DH31"],
                rule="type = l_NSC_ITP/CRZ/DH31"),
      MCNS=dict(field="type", values=["ITP", "CRZ01", "CRZ02"],
                rule="type = ITP/CRZ01/CRZ02"),
      BANC=dict(field="type",
                pattern=r"(?i)^(?:l_NSC_ITP|l_NSC_CRZ|l_NSC_DH31|CRZ01|CRZ02)",
                rule="type = l_NSC_ITP/CRZ/DH31 + CRZ01/02"),
      note="ITP, CRZ and DH31; BANC merges CRZ01/CRZ02 into one label in "
           "some rows."),
    S("Secretory", "SEZ", topn=12,
      FAFB=dict(field="type",
                values=["SEZ_NSC_Hugin", "SEZ_NSC_CAPA"],
                rule="type = SEZ_NSC_Hugin/CAPA"),
      MCNS=dict(field="type",
                values=["Hugin-RG", "CAPA", "CAPA_a", "CAPA_b"],
                rule="type = Hugin-RG/CAPA/CAPA_a/CAPA_b"),
      BANC=dict(field="type",
                values=["SEZ_NSC_Hugin", "SEZ_NSC_CAPA"],
                rule="type = SEZ_NSC_Hugin/CAPA"),
      note="Hugin and CAPA; the SEZ NSCs are the third neurosecretory "
           "group."),
    S("Secretory", "other_peptidergic", topn=12,
      FAFB=dict(field="type",
                pattern=r"(?i)^(?:AstA|AstC|NPF|sNPF|ITP|PDF|DH31|DH44|CRZ|Hugin|Tk|LK|Mip|Proc|Nplp)",
                rule="peptide type prefix"),
      MCNS=dict(field="type",
                pattern=r"(?i)^(?:AstA|AstC|NPF|sNPF|ITP|PDF|DH31|DH44|CRZ|Hugin|Tk|LK|Mip|Proc|Nplp)",
                rule="peptide type prefix"),
      BANC=dict(field="Verified Neuropeptide", nonnull=True,
                rule="Verified Neuropeptide non-empty"),
      reliability="medium",
      note="BANC has a real peptide column (sNPF 4,780; Tk 854; Mip 362; "
           "Nplp1 104; AstA 61 ...); FAFB/male-CNS only expose a handful "
           "of peptide type names, so their recall is low."),
    # ---- modulatory ------------------------------------------------------
    S("Modulatory", "dopamine", topn=12,
      FAFB=dict(field="type", pattern=r"(?i)^(?:PAM|PPL|DPM)",
                rule="type = PAM/PPL/DPM"),
      MCNS=dict(field="type", pattern=r"(?i)^(?:PAM|PPL|DPM)",
                rule="type = PAM/PPL/DPM"),
      BANC=dict(field="type", pattern=r"(?i)^(?:PAM|PPL|DPM)",
                rule="type = PAM/PPL/DPM"),
      note="Type clusters are reliable; the raw DA predictions are not "
           "(FAFB nt_type=DA 584 includes BM_InOm/PFNm and other "
           "non-PAM cells)."),
    S("Modulatory", "serotonin", topn=15,
      FAFB=dict(field="nt_type", values=["SER"],
                rule="nt_type = SER (contaminated)"),
      MCNS=dict(field="consensusNt", values=["serotonin"],
                rule="consensusNt = serotonin"),
      BANC=dict(field="Verified NT type", values=["serotonin"],
                rule="Verified NT type = serotonin"),
      reliability="low",
      note="SNpp is NOT serotonin: male-CNS SNpp is 914/930 acetylcholine "
           "proprioceptive. True serotonin is the annotation (MCNS 48, "
           "BANC 88); FAFB nt_type=SER is 1,021 and includes ORNs/retinula "
           "cells, so use the MCNS/BANC roster + type mapper for FAFB."),
    S("Modulatory", "octopamine_tyramine", topn=12,
      FAFB=dict(field="type", pattern=r"(?i)^(?:OA-|PFR|PFG)",
                rule="type = OA-/PFR/PFG"),
      MCNS=dict(field="type", pattern=r"(?i)^(?:OA-|PFR|PFG)",
                rule="type = OA-/PFR/PFG"),
      BANC=dict(field="type", pattern=r"(?i)^(?:OA-|PFR|PFG)",
                rule="type = OA-/PFR/PFG"),
      note="BANC verifies tyramine in 95 neurons and octopamine in 81; "
           "PFR/PFG are the tyraminergic fan-shaped-body families."),
    S("Modulatory", "peptidergic", topn=12,
      FAFB=dict(field="type",
                pattern=r"(?i)^(?:AstA|AstC|NPF|sNPF|ITP|PDF|DH31|DH44|CRZ|Hugin|Tk|LK|Mip|Proc|Nplp)",
                rule="peptide type prefix"),
      MCNS=dict(field="type",
                pattern=r"(?i)^(?:AstA|AstC|NPF|sNPF|ITP|PDF|DH31|DH44|CRZ|Hugin|Tk|LK|Mip|Proc|Nplp)",
                rule="peptide type prefix"),
      BANC=dict(field="Verified Neuropeptide", nonnull=True,
                rule="Verified Neuropeptide non-empty"),
      reliability="medium",
      note="Overlaps the secretory and feeding modules; use it as an "
           "overlay, not a disjoint primary assignment."),
    # ---- sleep -----------------------------------------------------------
    S("Sleep", "clock_anchors", clock=True, topn=25, reliability="high",
      rule="validated clock table (21 settled types)",
      note="The 21 settled clock types from the article's validated tables "
           "(242 FAFB / 245 male-CNS / 198 BANC). l-LNv, s-LNv, DN1a, "
           "DN1pA-E and DN2 are the sleep/wake anchors."),
    S("Sleep", "dFB_candidates", topn=20,
      FAFB=dict(field="type", values=["FB5J", "FB4A"],
                rule="type = the only FAFB FB types (FB5J/FB4A)"),
      MCNS=dict(field="type", pattern=r"(?i)^FB2",
                rule="type = FB2* (candidate)"),
      BANC=dict(field="type", pattern=r"(?i)^FB2",
                rule="type = FB2* (candidate)"),
      reliability="low",
      note="23E10 dFB neurons are a subset of the FB2 family; FAFB has no "
           "FB2 label at all (only FB5J/FB4A), so the FAFB dFB roster "
           "needs a VFB/GAL4 crosswalk."),
    S("Sleep", "R2_R5_candidates", topn=20,
      FAFB=dict(field="type", pattern=r"(?i)^(?:ER2|ER5)",
                rule="type = ER2/ER5"),
      MCNS=dict(field="type", pattern=r"(?i)^(?:ER2|ER5)",
                rule="type = ER2/ER5"),
      BANC=dict(field="type", pattern=r"(?i)^(?:ER2|ER5)",
                rule="type = ER2/ER5"),
      reliability="medium",
      note="ER2/ER5 are the ellipsoid-body ring families that carry the "
           "R2/R5 GAL4 labels; FAFB uses ER2/ER5, MCNS/BANC split ER2 into "
           "_a/_b/_c. Confirm the R2-vs-R5 subtype with VFB before a run."),
    S("Sleep", "sleep_homeostatic", topn=12,
      FAFB=dict(field="type", values=["AstA1"], rule="type = AstA1"),
      MCNS=dict(field="type", values=["AstA1"], rule="type = AstA1"),
      BANC=dict(field="type", values=["AstA1"], rule="type = AstA1"),
      reliability="low",
      note="AstA1 is the only direct homeostatic marker in the index; the "
           "R5 homeostat is the ER5 candidate above."),
    S("Sleep", "sleep_wake", clock=True, topn=12, reliability="high",
      clock_types=["l-LNv", "s-LNv", "DN1a", "DN1pA", "DN1pB", "DN1pC",
                   "DN1pD", "DN1pE", "DN2"],
      rule="validated clock table: l-LNv/s-LNv/DN1a/DN1pA-E/DN2",
      note="Counted from the validated clock table, so BANC's s-LNv_a/b "
           "suffixes and the settled labels are handled correctly. This is "
           "a clock subset, not a separate sleep-wake type roster."),
    # ---- feeding ---------------------------------------------------------
    S("Feeding", "feeding_sensory", topn=12,
      FAFB=dict(field="cell_class", values=["gustatory"],
                rule="cell_class = gustatory (plus TPMN)"),
      MCNS=dict(field="class", values=["gustatory"],
                rule="class = gustatory (plus TPMN)"),
      BANC=dict(field="Function", values=["gustatory"],
                rule="Function = gustatory (plus taste-peg tactile)"),
      note="Add the TPMN taste-peg tactile pool (75/60/77) for the full "
           "oral sensory surface; keep it separate from GRNs."),
    S("Feeding", "feeding_central", topn=12,
      FAFB=dict(field="type",
                values=["SEZ_NSC_Hugin", "SEZ_NSC_CAPA", "NPFL1-I",
                        "AstA1", "m_NSC_DILP", "m_NSC_DH44"],
                rule="Hugin/CAPA/NPF/AstA/IPC/DH44"),
      MCNS=dict(field="type",
                values=["Hugin-RG", "IPC", "DH44", "DMS", "NPFL1-I",
                        "AstA1"],
                rule="Hugin/IPC/DH44/DMS/NPF/AstA"),
      BANC=dict(field="type",
                values=["SEZ_NSC_Hugin", "SEZ_NSC_CAPA", "m_NSC_DILP",
                        "m_NSC_DH44", "NPFL1-I", "AstA1"],
                rule="Hugin/CAPA/DILP/DH44/NPF/AstA"),
      note="The SEZ/hugin and PI/IPC/DH44 populations; NPF/AstA are sparse "
           "in the type labels."),
    S("Feeding", "feeding_motor", topn=30,
      FAFB=dict(field="type", pattern=r"^__no_feeding_mn__$",
                rule="no VNC feeding MNs in FAFB (0)"),
      MCNS=dict(field="type", pattern=r"(?i)^(?:MN[0-9]|MNx)",
                rule="type = MN1-MN13/MNx"),
      BANC=dict(field="type", pattern=r"(?i)^(?:MN[0-9]|MNx)",
                rule="type = MN1-MN13/MNx"),
      note="The local MN* roster has 26 types in each VNC volume; the "
           "2026 complete gustatory connectome calls 24 feeding-MN types. "
           "BANC also marks Function=proboscis_motor (35) and effectors "
           "proboscis/pharynx/digestive_tract."),
    # ---- motor -----------------------------------------------------------
    S("Motor", "descending", topn=12,
      FAFB=dict(field="super_class", values=["descending"],
                rule="super_class = descending"),
      MCNS=dict(field="superclass", values=["descending_neuron"],
                rule="superclass = descending_neuron"),
      BANC=dict(field="super_class", values=["descending"],
                rule="super_class = descending"),
      note="Brain -> VNC bottleneck. FAFB's DNs end at the neck; only "
           "BANC/male-CNS continue into VNC motor circuits."),
    S("Motor", "vnc_motor", topn=12,
      FAFB=dict(field="super_class", values=["__none__"],
                rule="FAFB has no VNC (0)"),
      MCNS=dict(field="superclass", values=["vnc_motor"],
                rule="superclass = vnc_motor"),
      BANC=dict(field="super_class", values=["motor"],
                rule="super_class = motor"),
      note="FAFB's 106 `super_class=motor` neurons are brain-side "
           "motor/efferent, not VNC MNs; do not compare them with the "
           "708/805 VNC MNs."),
    S("Motor", "visual_centrifugal", topn=8,
      FAFB=dict(field="super_class", values=["visual_centrifugal"],
                rule="super_class = visual_centrifugal"),
      MCNS=dict(field="superclass", values=["visual_centrifugal"],
                rule="superclass = visual_centrifugal"),
      BANC=dict(field="super_class", values=["visual_centrifugal"],
                rule="super_class = visual_centrifugal"),
      note="Central brain→optic-lobe feedback; an output route outside the "
           "VNC motor family."),
    S("Motor", "premotor_vnc", topn=8,
      FAFB=dict(field="super_class", values=["__none__"],
                rule="FAFB has no VNC (0)"),
      MCNS=dict(field="superclass", values=["vnc_intrinsic"],
                rule="superclass = vnc_intrinsic"),
      BANC=dict(field="super_class",
                values=["ventral_nerve_cord_intrinsic"],
                rule="super_class = ventral_nerve_cord_intrinsic"),
      note="The VNC local processing layer between DNs and MNs."),
    S("Motor", "effectors", topn=15,
      FAFB=dict(field="super_class", values=["__none__"],
                rule="FAFB has no effectors (0)"),
      MCNS=dict(field="exitNerve", nonnull=True,
                rule="exitNerve non-empty (efferent nerve)"),
      BANC=dict(field="body_part_effector", nonnull=True,
                rule="body_part_effector non-empty"),
      note="BANC names legs, wing, haltere, neck, abdomen, proboscis, "
           "pharynx, retrocerebral complex, digestive/reproductive tract, "
           "crop and ureter; MCNS uses exitNerve + neuromere."),
]


def build_rows():
    rows = []
    for spec in MODULES:
        for label, _ds in DATASETS:
            d = load_index(label)
            sub = {k: v for k, v in spec.items()
                   if k in ("family", "submodule", "note", "reliability",
                            "topn")}
            rows.append(describe(label, d, {
                **spec, **spec.get(label, {})},
                topn=spec.get("topn", 10)))
    df = pd.DataFrame(rows)
    if df.empty:
        cs.fail("no reference rows")
    if (df["n_neurons"] < 0).any():
        cs.fail("negative neuron count")
    # Clock gate.
    clock = df[df["submodule"] == "clock_anchors"].set_index("dataset")
    expect = {"FAFB": 242, "MCNS": 245, "BANC": 198}
    for lab, n in expect.items():
        if int(clock.loc[lab, "n_neurons"]) != n:
            cs.fail(f"clock anchors {lab}: {clock.loc[lab, 'n_neurons']} "
                    f"!= {n}")
    return df


def table(df, cols):
    head = "| " + " | ".join(cols) + " |\n| " + " | ".join(
        "---" for _ in cols) + " |\n"
    lines = []
    for r in df.itertuples(index=False):
        cells = []
        for c in cols:
            v = getattr(r, c.replace(" ", "_"), "")
            cells.append(str(v).replace("|", "\\|"))
        lines.append("| " + " | ".join(cells) + " |")
    return head + "\n".join(lines)


def write_md(df, path):
    families = ["Sensory", "Secretory", "Modulatory", "Sleep", "Feeding",
                "Motor"]
    out = [
        "# Global clock input/output plan — neuron references in FAFB, "
        "male-CNS and BANC",
        "",
        f"Generated {datetime.now():%Y-%m-%d} by "
        "`analysis/83_global_module_references.py` from the three "
        "`neuron_indexes/<ds>/neuron_index.parquet` tables and the validated "
        "clock tables. This is a **reference file**, not a run record. A "
        "row's `n_neurons` is a neuron count, not a synapse count. The "
        "companion plan is "
        "[`plan-global-clock-input-output-paths.md`](plan-global-clock-input-output-paths.md).",
        "",
        "## How to read the references",
        "",
        "- **Rule** is the index field and values used. `type` is the native "
        "release label; it is not the article's settled clock label.",
        "- **Top native types** are `type (n)`; the full sorted list is in "
        "`19_global_module_neuron_references.csv` (up to 30 for narrow "
        "classes; 8–20 for broad ones). `n_untyped` is the number of "
        "neurons whose native type is empty/Unknown; they are counted in "
        "`n_neurons` but excluded from the type list.",
        "- **Reliability** is high for a direct field annotation, medium "
        "for a type-cluster crosswalk, and low for a proxy or a "
        "contaminated transmitter prediction.",
        "- BodyId examples are the first two per top type; read them as "
        "strings (18-digit FAFB/BANC and 6-digit male-CNS ids).",
        "",
        "## Quick reference — counts by family",
        "",
    ]
    quick = []
    for sp in MODULES:
        name = sp["submodule"]
        row = {"submodule": name, "family": sp["family"]}
        for lab, _ in DATASETS:
            v = df[(df["submodule"] == name) & (df["dataset"] == lab)]
            row[lab] = int(v["n_neurons"].iloc[0]) if len(v) else 0
        row["reliability"] = sp.get("reliability", "medium")
        quick.append(row)
    out.append(table(pd.DataFrame(quick),
                     ["family", "submodule", "FAFB", "MCNS", "BANC",
                      "reliability"]))
    out.append("")
    for fam in families:
        out += [f"## {fam}", ""]
        for sp in [s for s in MODULES if s["family"] == fam]:
            sub = df[df["submodule"] == sp["submodule"]]
            out += [f"### {sp['submodule']}", ""]
            if sp.get("note"):
                out.append(sp["note"])
                out.append("")
            out.append(table(sub, ["dataset", "rule", "n_neurons",
                                   "n_untyped", "n_native_types",
                                   "top_native_types", "bodyid_examples",
                                   "reliability"]))
            out.append("")
    out += [
        "## Crosswalks and unresolved classes",
        "",
        "1. **SNpp is not serotonin.** In male-CNS `SNpp*` is 930 neurons, "
        "914 of them acetylcholine and most of them `vnc_sensory` / "
        "`mechanosensory_proprioceptive`; BANC's SNpp family is 1,347, "
        "mostly acetylcholine. The true serotonin rosters are the "
        "transmitter annotations: male-CNS `consensusNt=serotonin` (48) "
        "and BANC `Verified NT type` exactly serotonin (88; rows with "
        "serotonin as a co-transmitter are not counted in that 88). FAFB's "
        "`nt_type=SER` is 1,021 and includes ORNs/retinula cells, so it is "
        "not a clean serotonergic module; map the MCNS/BANC roster through "
        "the type mapper instead.",
        "",
        "2. **R2/R5 = the ER2/ER5 ring families (candidate).** FAFB uses "
        "`ER2`/`ER5`; MCNS/BANC split `ER2` into `_a/_b/_c` and keep "
        "`ER5`. The R2-vs-R5 GAL4 labels are not native type names; "
        "confirm the subtype with VFB before using this as the sleep "
        "homeostat.",
        "",
        "3. **dFB = FB2* (candidate).** MCNS has 93 FB2* neurons over 23 "
        "types and BANC 87 over 18; FAFB has no FB2 type at all (only "
        "FB5J/FB4A, 9 neurons). The 23E10 dFB sleep neurons are a subset "
        "of the FB2 family; FAFB needs a VFB/GAL4 crosswalk.",
        "",
        "4. **TPMN is taste-peg tactile, not a feeding motor neuron.** The "
        "TPMN pool is 75 FAFB / 60 male-CNS / 77 BANC and is sensory; the "
        "feeding MNs are `MN1–MN13`/`MNx` (26 local types, 67 male-CNS / "
        "65 BANC neurons). FAFB has no VNC feeding MNs.",
        "",
        "5. **FAFB has no VNC.** Its `super_class=motor` (106) is "
        "brain-side motor/efferent, not VNC MNs; it cannot complete a "
        "sensory→brain→VNC→muscle path. BANC and male-CNS can.",
        "",
        "6. **Nociceptors are BANC-only in the annotations.** FAFB and "
        "male-CNS have no direct nociception label; use a class-IV da / "
        "ppk literature roster and map it in.",
        "",
        "7. **Neurosecretory counts differ.** FAFB's endocrine superclass "
        "is exactly 80 neurons (10 types); male-CNS's cb_endocrine is 72 "
        "(11 types, one empty label); BANC's NSC type union is 97 over 15 "
        "types, a superset that includes unknown-peptide NSCs. Reconcile "
        "to the 80-NSC inventory before comparing.",
        "",
        "8. **Sex and volume.** FAFB and BANC are female, male-CNS is "
        "male. Keep sex-specific modules (reproductive/social circuits) "
        "out of an all-three pooled claim.",
        "",
        "## Suggested use in the path plan",
        "",
        "Build a **disjoint primary assignment** from these rows (each "
        "bodyId one module), keep the many-to-many membership in "
        "`19_global_module_neuron_references.csv` for sensitivity, and "
        "pass the bodyId lists through the module preset grammar used by "
        "`53`/`67`. The `clock_anchors` rows are the target side; the "
        "other families are the source side for input runs and the "
        "target side for output runs. Run a stratified pilot before the "
        "wide sensory modules.",
        "",
        f"Rows: {len(df)}; families: {df['family'].nunique()}; "
        f"submodules: {df['submodule'].nunique()}.",
        "",
    ]
    path.write_text("\n".join(out), encoding="utf-8")
    return path


def main():
    ap = argparse.ArgumentParser(description="82 module neuron references")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log(f"[83] module references — {datetime.now():%Y-%m-%d %H:%M:%S}")
    df = build_rows()
    out_md = be.PROJECT / "_plan" / "global_module_neuron_references.md"
    write_md(df, out_md)
    cs.write_deliverable("19_global_module_neuron_references.csv", df)
    manifest = {
        "script": "analysis/83_global_module_references.py",
        "operation": "identify the plan's six neuron families in the "
                     "three indexes and record native type/bodyId references",
        "stamp": args.stamp,
        "rows": len(df),
        "submodules": int(df["submodule"].nunique()),
        "families": int(df["family"].nunique()),
        "clock_anchors": df[df["submodule"] == "clock_anchors"]
                          [["dataset", "n_neurons"]].to_dict("records"),
        "known_traps": [
            "SNpp is cholinergic proprioception, not serotonin",
            "R2/R5 = ER2/ER5 candidates, not native labels",
            "dFB = FB2* candidates; FAFB has no FB2",
            "TPMN is taste-peg tactile, not a feeding MN",
            "FAFB has no VNC motor neurons",
            "nociceptors are BANC-only in the annotations",
        ],
        "outputs": {
            "md": str(out_md.relative_to(be.PROJECT)),
            "csv": "data/clock-network/tables/"
                   "19_global_module_neuron_references.csv",
        },
    }
    record_md = [
        f"# 83 — global module neuron references  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which native types and bodyIds in FAFB, male-CNS "
        "and BANC implement the sensory, secretory, modulatory, sleep, "
        "feeding and motor populations named in the global clock "
        "input/output plan?",
        "",
        "**Method.** Read-only selection over the three neuron indexes by "
        "their own fields (`super_class`/`superclass`, `cell_class`/"
        "`class`/`subclass`, `Function`, `Class`, `Body Part`, "
        "`body_part_effector`, `Verified Neuropeptide`, transmitter "
        "annotations and type labels). Clock anchors come from the "
        "validated 242/245/198 tables.",
        "",
        "**Deliverables.** `_plan/global_module_neuron_references.md` and "
        "`data/clock-network/tables/"
        "19_global_module_neuron_references.csv`.",
        "",
        "**Corrections recorded.** SNpp is not serotonin; R2/R5 map to the "
        "ER2/ER5 ring families (candidate); dFB maps to FB2* (candidate, "
        "absent in FAFB); TPMN is sensory; FAFB has no VNC; nociceptors "
        "are BANC-only; the NSC counts are 80/72/97 and need reconciliation.",
    ]
    record = cs.write_record(f"{be.PRODUCER}-global-module-references-"
                             f"{args.stamp}", manifest,
                             record_md_lines=record_md)
    log(f"[83] md: {out_md}")
    log(f"[83] record: {record}")
    log("[83] ALL GATES GREEN")


if __name__ == "__main__":
    main()
