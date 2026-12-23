"""Fixed-budget G6 repetition-versus-diversity sweep; exploratory, not a gate replacement."""
from __future__ import annotations
import argparse, json, random, statistics
from pathlib import Path
from typing import Sequence
import numpy as np
from research.nra_event.benchmark_stateful_sample_efficiency import PrefixTree, _random_mealy_machine, _score
from research.nra_event.stateful_edsm import discover_edsm_mealy
from research.nra_event.stateful_primitives import discover_stateful_primitive

SEEDS=tuple(range(20280501,20280531)); RATES=(0.0,0.01,0.05,0.10)
FACTORS=(1,2,4,8); EPISODES=16; LENGTH=8; HELDOUT=100; BOOT=10000
LEARNERS={"prefix_tree":PrefixTree,"state_merging":discover_stateful_primitive,"edsm_mealy":discover_edsm_mealy}

def _flip(y,rng,rate):
    return tuple(1-v if rng.random()<rate else v for v in y)

def build_design(truth,inputs,factor,rng,rate):
    if factor not in FACTORS or len(inputs)!=EPISODES: raise ValueError("invalid factor or input count")
    groups=[]; raw=[]
    for seq in inputs[:EPISODES//factor]:
        g=[(seq,_flip(truth(seq),rng,rate)) for _ in range(factor)]
        groups.append(g); raw.extend(g)
    denoised=[]
    for g in groups:
        seq=g[0][0]
        y=tuple((1 if sum(x[1][i] for x in g)*2>len(g) else 0 if sum(x[1][i] for x in g)*2<len(g) else g[0][1][i]) for i in range(LENGTH))
        denoised.append((seq,y))
    assert len(raw)==EPISODES and len(denoised)==EPISODES//factor
    return raw,denoised

def _fit(learner,traces,heldout):
    try: model=learner(traces)
    except ValueError: model=None
    if model is None: return {"exact_rate":0.0,"defined_rate":0.0,"rejected":True}
    s=_score(model,heldout)
    return {"exact_rate":float(s["exact_rate"]),"defined_rate":float(s["defined_rate"]),"rejected":False}

def run_seed(seed,tasks=20,heldout_count=HELDOUT):
    if tasks<1 or heldout_count<1: raise ValueError("positive task and heldout counts required")
    root=random.Random(seed); rows=[]
    for task in range(tasks):
        mr=random.Random(root.randrange(2**32)); dr=random.Random(root.randrange(2**32))
        truth=_random_mealy_machine(mr,states=4,alphabet=2)
        held=[]
        for _ in range(heldout_count):
            x=tuple(dr.randrange(2) for _ in range(LENGTH)); held.append((x,truth(x)))
        ir=random.Random(root.randrange(2**32)); pool=set()
        while len(pool)<EPISODES: pool.add(tuple(ir.randrange(2) for _ in range(LENGTH)))
        inputs=sorted(pool)
        for rate in RATES:
            for factor in FACTORS:
                nr=random.Random(seed*1000003+task*1009+int(rate*1000)*31+factor)
                raw,den=build_design(truth,inputs,factor,nr,rate)
                for design,traces in (("raw",raw),("majority",den)):
                    for lname,learner in LEARNERS.items():
                        result=_fit(learner,traces,held)
                        rows.append({"noise_rate":rate,"repetition_factor":factor,"unique_sequences":EPISODES//factor,
                          "design":design,"learner":lname,"oracle_episodes":EPISODES,
                          "oracle_symbols":EPISODES*LENGTH,"learner_input_traces":len(traces),**result})
    cond=[]
    for rate in RATES:
      for factor in FACTORS:
       for design in ("raw","majority"):
        for learner in LEARNERS:
         g=[r for r in rows if r["noise_rate"]==rate and r["repetition_factor"]==factor and r["design"]==design and r["learner"]==learner]
         cond.append({"noise_rate":rate,"repetition_factor":factor,"unique_sequences":EPISODES//factor,
          "design":design,"learner":learner,"mean_exact_rate":statistics.mean(x["exact_rate"] for x in g),
          "mean_defined_rate":statistics.mean(x["defined_rate"] for x in g),"fit_rejections":sum(x["rejected"] for x in g),"tasks":len(g)})
    return {"seed":seed,"tasks":tasks,"heldout_per_task":heldout_count,"conditions":cond}

def summarize(seed_rows,bootstrap_replicates=BOOT):
    if len(seed_rows)<2 or bootstrap_replicates<1000: raise ValueError("need >=2 seeds and >=1000 bootstraps")
    rng=np.random.default_rng(20281227); ix=rng.integers(0,len(seed_rows),size=(bootstrap_replicates,len(seed_rows)))
    def val(row,rate,factor,design,learner):
        return next(x["mean_exact_rate"] for x in row["conditions"] if x["noise_rate"]==rate and x["repetition_factor"]==factor and x["design"]==design and x["learner"]==learner)
    acc={}
    for rate in RATES:
     for factor in FACTORS:
      for design in ("raw","majority"):
       for learner in LEARNERS:
        v=np.asarray([val(r,rate,factor,design,learner) for r in seed_rows]); draws=v[ix].mean(axis=1)
        acc[f"{rate:.2f}|{factor}|{design}|{learner}"]={"mean_exact_rate":float(v.mean()),"seed_bootstrap_95_ci":[float(x) for x in np.quantile(draws,[.025,.975])]}
    retention={}
    for factor in FACTORS:
     for design in ("raw","majority"):
      for learner in ("state_merging","edsm_mealy"):
       clean=np.asarray([val(r,0.0,factor,design,learner)-val(r,0.0,factor,design,"prefix_tree") for r in seed_rows])
       for rate in RATES[1:]:
        v=[]
        for row,a in zip(seed_rows,clean):
         if a>0: v.append((val(row,rate,factor,design,learner)-val(row,rate,factor,design,"prefix_tree"))/a)
        v=np.asarray(v)
        key=f"{rate:.2f}|{factor}|{design}|{learner}"
        if len(v):
         j=rng.integers(0,len(v),size=(bootstrap_replicates,len(v))); d=v[j].mean(axis=1)
         retention[key]={"mean_advantage_retention":float(v.mean()),"seed_bootstrap_95_ci":[float(x) for x in np.quantile(d,[.025,.975])],"valid_seed_count":int(len(v))}
        else: retention[key]=None
    return {"seed_count":len(seed_rows),"tasks_per_seed":seed_rows[0]["tasks"],"heldout_sequences_per_task":seed_rows[0]["heldout_per_task"],
      "episodes_per_condition":EPISODES,"symbols_per_condition":EPISODES*LENGTH,"accuracy":acc,
      "advantage_retention_vs_same_design_prefix_tree":retention,
      "warning":"Exploratory fixed-budget acquisition sweep. Every condition uses 16 raw episodes/128 symbols, but unique-sequence diversity differs; majority methods train on compressed traces. Not a frozen G6 gate audit."}

def run_many(seeds=SEEDS,tasks=20):
    if len(seeds)<2 or len(set(seeds))!=len(seeds): raise ValueError("need two unique seeds")
    rows=[run_seed(s,tasks) for s in seeds]
    return {"protocol":{"seeds":list(seeds),"tasks_per_seed":tasks,"noise_rates":list(RATES),"repetition_factors":list(FACTORS),
      "machine":"four-state deterministic binary Mealy","episodes":EPISODES,"sequence_length":LENGTH,
      "event_symbols":EPISODES*LENGTH,"heldout_sequences_per_task":HELDOUT,"bootstrap_unit":"seed","bootstrap_replicates":BOOT},
      "summary":summarize(rows),"per_seed":rows}

if __name__=="__main__":
 p=argparse.ArgumentParser(); p.add_argument("--seeds",nargs="+",type=int,default=list(SEEDS)); p.add_argument("--tasks",type=int,default=20); p.add_argument("--output",type=Path,required=True); a=p.parse_args()
 a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(run_many(tuple(a.seeds),a.tasks),indent=2,allow_nan=False)+"\n")
