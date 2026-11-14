#!/usr/bin/env python
"""112 — direct photo→clock pathfinding for FAFB, MCNS and BANC.

Threshold is configurable (default 2 %; the current 3 % run uses
`--threshold 0.03`).

Question
    What are the photo→clock paths when FAFB, MCNS and BANC are each
    pathfound at the **2 % type-level adjusted-ratio** gate, ≥3 synapses,
    top-1000 per (source,target) pair?

Inputs
    /tmp/mcns_grouped_mapping.json (R7/R8 groups + 21 clock targets)
    the three connection caches and neuron indexes

Outputs
    data/processed/clock_network/clock_net_photo_to_clock_2pct_fm_banc_v1/
      runs/<ds>/{discover,produce}
      discovery/<ds>/scope_table.csv
      scope/scope_common_<ds>.csv
      production/<ds>/route_paths_type.csv

Stages
    prepare   write parameters/run folders
    discover  top-k=1 discovery at 2 %
    scope     common FAFB+MCNS Lt; BANC local scope
    produce   top-1000 production with external scope
    gate      path counts and threshold checks
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = cs.PROCESSED_RUNS / "clock_net_photo_to_clock_2pct_fm_banc_v1"
RUNS, DISC, SCOPE, PROD = ROOT/"runs", ROOT/"discovery", ROOT/"scope", ROOT/"production"
MAPPING = Path("/tmp/mcns_grouped_mapping.json")
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB":"flywire_FAFB_v783","MCNS":"male-cns_v1_0","BANC":"banc_v888"}
DATASETS = {"FAFB":"flywire_FAFB_v783","MCNS":"male-cns:v1.0","BANC":"banc_v888"}
SOURCES = {
 "FAFB":['R7','R8','R1-6','HBeyelet'],
 "MCNS":['R7','R8','R1-R6','HBeyelet'],
 "BANC":['R7','R8','L1','L2','L3','L4','T1','aMe1','aMe3','aMe6a','aMe10','MTe40','cM09'],
}
THRESHOLD=0.02

def configure(threshold):
    global THRESHOLD, ROOT, RUNS, DISC, SCOPE, PROD
    THRESHOLD=float(threshold)
    tag=f"{THRESHOLD*100:g}pct"
    ROOT=cs.PROCESSED_RUNS/f"clock_net_photo_to_clock_{tag}_fm_banc_v1"
    RUNS, DISC, SCOPE, PROD=ROOT/"runs",ROOT/"discovery",ROOT/"scope",ROOT/"production"

def log(*a): print(*a, flush=True)

def params(path,lab,mode,topk,scope=None):
    lines=[
      f"dataset: {DATASETS[lab]}",
      f"source neurons: {SOURCES[lab]!r}",
      f"target neurons: {list(cs.CLOCK_TYPES)!r}",
      "min synapse number: 3","max interlayer: 3","path_mode: all",
      "type_pruned: True","type prune basis: ratio_adj",
      f"type min ratio adj: {THRESHOLD}","type min synapse: 0","type min wmax: 0",
      f"type top k: {topk}","type revisit policy: simple","type walk cap: 50000000",
      "per pair scope: True",f"scope lt mode: {mode}",
      "scope pad: 1","scope hard cap: 0","scope discovery cap: 8",
      f"custom mapping file: {MAPPING}"]
    if scope is not None: lines.append(f"scope table: {scope}")
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text("\n".join(lines)+"\n")

def cli(run_dir,out,topk,time_budget,scope=None):
    cmd=[sys.executable,str(be.SCRIPTS/"CorridorDeepDive.py"),str(run_dir),"--out",str(out),
         "--type-pruned","--per-pair-scope","--type-revisit-policy","simple",
         "--type-min-ratio-adj",str(THRESHOLD),"--type-top-k",str(topk),
         "--type-walk-cap","50000000","--scope-pad","1","--scope-hard-cap","0",
         "--scope-discovery-cap","8","--time-budget",str(time_budget),
         "--asked","3","--allow-clock-relays","--trigger","photo-2pct-direct"]
    if scope is None: cmd += ["--scope-lt-mode","discover"]
    else: cmd += ["--scope-lt-mode","external","--scope-table",str(scope)]
    out.mkdir(parents=True,exist_ok=True)
    log("[112] "+" ".join(cmd))
    p=subprocess.run(cmd,cwd=be.DROCAT,text=True,capture_output=True)
    (out/"run.log").write_text(p.stdout+("\n--- stderr ---\n"+p.stderr if p.stderr else ""))
    if p.returncode!=0: cs.fail(f"run failed {p.returncode}: {out}/run.log")

def prepare():
    for lab in LABELS:
        d=RUNS/lab/"discover"; p=RUNS/lab/"produce"
        params(d/"parameters.txt",lab,"discover",1)
        params(p/"parameters.txt",lab,"external",1000,SCOPE/f"scope_common_{SAFES[lab]}.csv")

def discover(labels=LABELS):
    for lab in labels:
        out=DISC/SAFES[lab]
        if (out/"scope_table.csv").is_file(): log("skip discover",lab); continue
        cli(RUNS/lab/"discover",out,1,3600)

def scope(labels=LABELS):
    tables={}
    for lab in LABELS:
        if not (DISC/SAFES[lab]/"scope_table.csv").is_file():
            continue
        d=pd.read_csv(DISC/SAFES[lab]/"scope_table.csv")
        d["source_norm"]=d.source_type.replace({"R1-R6":"R1-6"})
        tables[lab]=d.set_index(["source_norm","target_type"])
    # F/M common max Lt; per-volume native source rows
    for lab in [x for x in ("FAFB","MCNS") if x in labels]:
        rows=[]
        d=pd.read_csv(DISC/SAFES[lab]/"scope_table.csv")
        for r in d.itertuples():
            sn="R1-6" if r.source_type=="R1-R6" else r.source_type
            lts=[tables[x].loc[(sn,r.target_type)].Lt_i for x in ("FAFB","MCNS")
                 if (sn,r.target_type) in tables[x].index and pd.notna(tables[x].loc[(sn,r.target_type)].Lt_i)]
            if not lts:
                lt=None; bound=None; status="no_path"
            else:
                lt=max(lts); bound=lt+1; status="exhausted"
            rows.append({"source_type":r.source_type,"target_type":r.target_type,
              "Lt":lt,"max_hops":bound,"status":status,"asked":3,"threshold":THRESHOLD,
              "scope_pad":1,"scope_hard_cap":0,"scope_mode":"per_pair_shortest_plus_2",
              "scope_lt":"max_local_validated","revisit_policy":"simple",
              "clock_relay_mode":"all","type_map_sha":r.type_map_sha})
        out=SCOPE/f"scope_common_{SAFES[lab]}.csv"; out.parent.mkdir(parents=True,exist_ok=True)
        pd.DataFrame(rows).to_csv(out,index=False)
    # BANC local scope table copied as external
    if "BANC" in labels and (DISC/SAFES["BANC"]/"scope_table.csv").is_file():
        b=pd.read_csv(DISC/SAFES["BANC"]/"scope_table.csv")
        b.to_csv(SCOPE/f"scope_common_{SAFES['BANC']}.csv",index=False)

def produce(labels=LABELS):
    for lab in labels:
        out=PROD/SAFES[lab]
        if (out/"route_paths_type.csv").is_file(): log("skip produce",lab); continue
        cli(RUNS/lab/"produce",out,1000,0,SCOPE/f"scope_common_{SAFES[lab]}.csv")

def gate(labels=LABELS):
    rows=[]
    for lab in labels:
        d=pd.read_csv(PROD/SAFES[lab]/"route_paths_type.csv",dtype={"path":str})
        src=d.path.str.split("->").str[0]; tgt=d.path.str.split("->").str[-1]
        if set(tgt)-set(cs.CLOCK_TYPES): cs.fail(f"{lab}: non-clock target")
        if set(src)-set(SOURCES[lab]): cs.fail(f"{lab}: unknown source")
        if (d.min_ratio_adj<=THRESHOLD).any(): cs.fail(f"{lab}: path fails {THRESHOLD*100:g}% gate")
        tk_path=PROD/SAFES[lab]/"route_topk_pairs.csv"
        certified=None; uncertified_pairs=None; topk_full_pairs=None
        if tk_path.is_file():
            tk=pd.read_csv(tk_path)
            if "certified" in tk.columns:
                certified=int(tk.certified.fillna(False).astype(bool).sum())
                uncertified_pairs=int((~tk.certified.fillna(False).astype(bool)).sum())
            topk_full_pairs=int((tk.accepted>=1000).sum()) if "accepted" in tk.columns else None
        rows.append({"dataset":lab,"paths":len(d),"sources":src.nunique(),
          "targets":tgt.nunique(),"min_ratio_adj":float(d.min_ratio_adj.min()),
          "clock_types":len(set(tgt)&set(cs.CLOCK_TYPES)),
          "topk_pairs":(len(tk) if tk_path.is_file() else None),
          "topk_certified_pairs":certified,
          "topk_uncertified_pairs":uncertified_pairs,
          "topk_full_pairs":topk_full_pairs})
    g=pd.DataFrame(rows); g.to_csv(ROOT/"gate.csv",index=False); log(g.to_string(index=False))

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--stage",default="all",
      choices=["prepare","discover","scope","produce","gate","all"])
    ap.add_argument("--threshold",type=float,default=0.02,
      help="exact realized adjusted-ratio gate (default 0.02)")
    ap.add_argument("--only",default="FAFB,MCNS,BANC",
      help="comma list for incremental stages")
    a=ap.parse_args()
    want=[x.strip().upper() for x in a.only.split(",") if x.strip()]
    bad=set(want)-set(LABELS)
    if bad: cs.fail(f"unknown --only labels {sorted(bad)}")
    configure(a.threshold)
    log(f"[112] direct photo {THRESHOLD*100:g}% — {datetime.now():%Y-%m-%d %H:%M:%S}  only={want}  root={ROOT}")
    if a.stage in ("prepare","all"): prepare()
    if a.stage in ("discover","all"): discover(want)
    if a.stage in ("scope","all"): scope(want)
    if a.stage in ("produce","all"): produce(want)
    if a.stage in ("gate","all"): gate(want)
    log("[112] DONE")

if __name__=="__main__": main()
