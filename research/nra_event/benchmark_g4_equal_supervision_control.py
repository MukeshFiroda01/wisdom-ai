"""G4 equal-supervision control: direct learner receives both intermediate and final labels.

The direct learner is trained on the same input episodes as the composed task,
with each output encoded as 2*intermediate+final. Evaluation projects the
learned output back to its final bit. This removes the original information
advantage where only the compositional route received intermediate labels.
"""
from __future__ import annotations
import argparse,json,random,statistics,time
from pathlib import Path
from typing import Sequence
import numpy as np
from research.nra_event.benchmark_g4_matched_budget_fsm_domain import (
    _machine,_trace,_score,DEFAULT_SEEDS,COMPONENTS_PER_SIDE,COMPONENT_EPISODES,
    TRAIN_LENGTH,HELDOUT_PER_PAIR,HELDOUT_LENGTH,BOOTSTRAP_REPLICATES,
)
from research.nra_event.stateful_composition import compose_stateful_primitives
from research.nra_event.stateful_primitives import discover_stateful_primitive
from research.nra_event.stateful_edsm import discover_edsm_mealy

def _paired_trace(first,second,rng,length):
    events=tuple(rng.randrange(2) for _ in range(length))
    mid=first.apply(events)
    if mid is None: raise AssertionError("first component must be complete")
    final=second.apply(mid)
    if final is None: raise AssertionError("second component must be complete")
    encoded=tuple(2*m+f for m,f in zip(mid,final))
    return events,encoded

def _score_final_projection(model,heldout):
    exact=defined=0
    for events,expected in heldout:
        encoded=model.apply(events)
        actual=None if encoded is None else tuple(v%2 for v in encoded)
        defined+=int(actual is not None)
        exact+=int(actual==expected)
    n=len(heldout)
    return {"composed_tasks":1,"heldout_sequences":n,"mean_exact_sequence_rate":exact/n,
      "mean_defined_rate":defined/n,"exact_composed_tasks":int(exact==n),
      "exact_composed_task_rate":float(exact==n)}

def _seed_run(seed,components_per_side=COMPONENTS_PER_SIDE,component_episodes=COMPONENT_EPISODES,
              train_length=TRAIN_LENGTH,heldout_per_pair=HELDOUT_PER_PAIR,heldout_length=HELDOUT_LENGTH):
    if components_per_side<2 or component_episodes<8: raise ValueError("invalid component budget")
    total=2*components_per_side*component_episodes
    direct_per_pair,remainder=divmod(total,components_per_side**2)
    if remainder: raise ValueError("episode budget must divide evenly")
    root=random.Random(seed); mr=random.Random(root.randrange(2**32)); dr=random.Random(root.randrange(2**32))
    first_truth=[_machine(mr) for _ in range(components_per_side)]
    second_truth=[_machine(mr) for _ in range(components_per_side)]
    comp_ms=0.0; learned_first=[]; learned_second=[]
    for group,target in ((first_truth,learned_first),(second_truth,learned_second)):
        for machine in group:
            traces=[_trace(machine,dr,train_length) for _ in range(component_episodes)]
            start=time.perf_counter(); learned=discover_stateful_primitive(traces); comp_ms+=(time.perf_counter()-start)*1000
            if learned is None: raise AssertionError("component learner rejected deterministic traces")
            target.append(learned)
    if direct_per_pair % 2:
        raise ValueError("episode budget must be even for output-label-matched control")
    output_matched_per_pair = direct_per_pair // 2
    rows={k:[] for k in (
        "compositional_reuse", "direct_rpni_input_event_matched",
        "direct_edsm_input_event_matched", "direct_rpni_output_label_matched",
        "direct_edsm_output_label_matched",
    )}
    comp_build=direct_rpni_ms=direct_edsm_ms=0.0
    direct_rpni_output_matched_ms=direct_edsm_output_matched_ms=0.0
    heldout_total=0
    for i,first in enumerate(first_truth):
      for j,second in enumerate(second_truth):
        truth=compose_stateful_primitives(first,second)
        held=[_trace(truth,dr,heldout_length) for _ in range(heldout_per_pair)]
        heldout_total+=len(held)
        start=time.perf_counter(); composed=compose_stateful_primitives(learned_first[i],learned_second[j]); comp_build+=(time.perf_counter()-start)*1000
        rows["compositional_reuse"].append(_score(composed,held))
        # Direct route sees exactly the same two channels of supervision,
        # encoded jointly as one four-valued output symbol per input event.
        training=[_paired_trace(first,second,dr,train_length) for _ in range(direct_per_pair)]
        start=time.perf_counter(); rpni=discover_stateful_primitive(training); direct_rpni_ms+=(time.perf_counter()-start)*1000
        rows["direct_rpni_input_event_matched"].append(_score_final_projection(rpni,held) if rpni else {
          "composed_tasks":1,"heldout_sequences":len(held),"mean_exact_sequence_rate":0.0,
          "mean_defined_rate":0.0,"exact_composed_tasks":0,"exact_composed_task_rate":0.0})
        start=time.perf_counter(); edsm=discover_edsm_mealy(training); direct_edsm_ms+=(time.perf_counter()-start)*1000
        rows["direct_edsm_input_event_matched"].append(_score_final_projection(edsm,held) if edsm else {
          "composed_tasks":1,"heldout_sequences":len(held),"mean_exact_sequence_rate":0.0,
          "mean_defined_rate":0.0,"exact_composed_tasks":0,"exact_composed_task_rate":0.0})
        # Nested half-budget arm: two label-channel values per event, half as many events.
        output_training=training[:output_matched_per_pair]
        start=time.perf_counter(); rpni_out=discover_stateful_primitive(output_training); direct_rpni_output_matched_ms+=(time.perf_counter()-start)*1000
        rows["direct_rpni_output_label_matched"].append(_score_final_projection(rpni_out,held) if rpni_out else {
          "composed_tasks":1,"heldout_sequences":len(held),"mean_exact_sequence_rate":0.0,
          "mean_defined_rate":0.0,"exact_composed_tasks":0,"exact_composed_task_rate":0.0})
        start=time.perf_counter(); edsm_out=discover_edsm_mealy(output_training); direct_edsm_output_matched_ms+=(time.perf_counter()-start)*1000
        rows["direct_edsm_output_label_matched"].append(_score_final_projection(edsm_out,held) if edsm_out else {
          "composed_tasks":1,"heldout_sequences":len(held),"mean_exact_sequence_rate":0.0,
          "mean_defined_rate":0.0,"exact_composed_tasks":0,"exact_composed_task_rate":0.0})
    def aggregate(items):
        def field(row,primary,fallback):
            return row[primary] if primary in row else row[fallback]
        task_exact=[row["task_exact"] if "task_exact" in row else bool(row["exact_composed_task_rate"]) for row in items]
        return {"composed_tasks":len(items),"heldout_sequences":sum(field(x,"total_sequences","heldout_sequences") for x in items),
          "mean_exact_sequence_rate":statistics.mean(field(x,"exact_rate","mean_exact_sequence_rate") for x in items),
          "mean_defined_rate":statistics.mean(field(x,"defined_rate","mean_defined_rate") for x in items),
          "exact_composed_tasks":sum(task_exact),
          "exact_composed_task_rate":statistics.mean(float(v) for v in task_exact)}
    # The helper aggregation accepts both source row schemas.
    results={}
    for key,items in rows.items():
        results[key]=aggregate(items)
    results["compositional_reuse"].update({"component_learning_wall_ms":comp_ms,"composition_wall_ms":comp_build,"setup_wall_ms":comp_ms+comp_build})
    results["direct_rpni_input_event_matched"].update({"learning_wall_ms":direct_rpni_ms,"setup_wall_ms":direct_rpni_ms})
    results["direct_edsm_input_event_matched"].update({"learning_wall_ms":direct_edsm_ms,"setup_wall_ms":direct_edsm_ms})
    results["direct_rpni_output_label_matched"].update({"learning_wall_ms":direct_rpni_output_matched_ms,"setup_wall_ms":direct_rpni_output_matched_ms})
    results["direct_edsm_output_label_matched"].update({"learning_wall_ms":direct_edsm_output_matched_ms,"setup_wall_ms":direct_edsm_output_matched_ms})
    # A direct paired output is encoded as one four-valued symbol (2*m+f),
    # but represents two binary label-channel values. Count channel values,
    # not serialized integer symbols, in the supervision-volume comparison.
    return {"seed":seed,"configuration":{"components_per_side":components_per_side,"composed_tasks":components_per_side**2,
      "component_episodes_each":component_episodes,"direct_episodes_each_composed_task":direct_per_pair,
      "direct_output_label_matched_episodes_each_composed_task":output_matched_per_pair,
      "training_episodes_total_per_route":total,"training_event_symbols_total_per_route":total*train_length,
      "output_label_matched_direct_episodes_total":output_matched_per_pair*(components_per_side**2),
      "output_label_matched_direct_event_symbols_total":output_matched_per_pair*(components_per_side**2)*train_length,
      "compositional_output_label_channel_values_total":total*train_length,
      "direct_output_label_channel_values_total":2*total*train_length,
      "output_label_matched_direct_output_label_channel_values_total":2*output_matched_per_pair*(components_per_side**2)*train_length,
      "direct_to_compositional_output_label_channel_value_ratio":2.0,
      "direct_label_encoding":"2*intermediate_output + final_output; both supervision channels available on each direct episode",
      "intermediate_supervision":"input-event budget matched only; component route has one output channel per event, direct route has two; direct output-label channel-value volume is 2x",
      "heldout_sequences_total":heldout_total},"methods":results}

def summarize(rows,bootstrap_replicates=BOOTSTRAP_REPLICATES):
    if len(rows)<2 or bootstrap_replicates<1000: raise ValueError("need >=2 seeds and >=1000 bootstrap replicates")
    names=("compositional_reuse","direct_rpni_input_event_matched","direct_edsm_input_event_matched","direct_rpni_output_label_matched","direct_edsm_output_label_matched")
    rng=np.random.default_rng(20281228); ix=rng.integers(0,len(rows),size=(bootstrap_replicates,len(rows)))
    out={}
    for name in names:
        v=np.asarray([r["methods"][name]["mean_exact_sequence_rate"] for r in rows])
        t=np.asarray([r["methods"][name]["exact_composed_task_rate"] for r in rows])
        out[name]={"mean_exact_sequence_rate":float(v.mean()),
          "seed_bootstrap_95_ci":[float(x) for x in np.quantile(v[ix].mean(axis=1),[.025,.975])],
          "mean_exact_composed_task_rate":float(t.mean()),
          "exact_composed_task_seed_bootstrap_95_ci":[float(x) for x in np.quantile(t[ix].mean(axis=1),[.025,.975])],
          "median_setup_wall_ms":float(statistics.median(r["methods"][name]["setup_wall_ms"] for r in rows))}
    paired_rng=np.random.default_rng(20281230)
    paired={}
    for comparator in ("direct_rpni_input_event_matched","direct_edsm_input_event_matched","direct_rpni_output_label_matched","direct_edsm_output_label_matched"):
        paired[comparator]={}
        for metric in ("mean_exact_sequence_rate","exact_composed_task_rate"):
            delta=np.asarray([r["methods"]["compositional_reuse"][metric]-r["methods"][comparator][metric] for r in rows],dtype=float)
            draws=delta[paired_rng.integers(0,len(delta),size=(bootstrap_replicates,len(delta)))].mean(axis=1)
            paired[comparator][metric]={"mean_paired_delta_compositional_minus_direct":float(delta.mean()),
              "seed_paired_bootstrap_95_ci":[float(x) for x in np.quantile(draws,[.025,.975])],
              "seeds_compositional_wins":int((delta>0).sum()),"seeds_tied":int((delta==0).sum()),
              "seeds_direct_wins":int((delta<0).sum())}
    return {"seed_count":len(rows),"training_episodes_per_seed_per_route":rows[0]["configuration"]["training_episodes_total_per_route"],
      "training_event_symbols_per_seed_per_route":rows[0]["configuration"]["training_event_symbols_total_per_route"],
      "output_label_matched_direct_episodes_per_seed":rows[0]["configuration"]["output_label_matched_direct_episodes_total"],
      "output_label_matched_direct_event_symbols_per_seed":rows[0]["configuration"]["output_label_matched_direct_event_symbols_total"],
      "heldout_sequences_per_seed":rows[0]["configuration"]["heldout_sequences_total"],"methods":out,
      "paired_comparisons":paired,
      "scope_warning":"Synthetic deterministic binary Mealy domain. Input-event-matched and output-label-matched direct arms are both reported; the latter uses half as many episodes and input events. No single arm matches both budgets simultaneously. One domain cannot establish G4's three-independent-domain criterion."}

def run_many(seeds=DEFAULT_SEEDS):
    if len(seeds)<2 or len(set(seeds))!=len(seeds): raise ValueError("need >=2 unique seeds")
    rows=[_seed_run(s) for s in seeds]
    return {"protocol":{"seeds":list(seeds),"independent_seed_count":len(seeds),"episodes_per_route":2*COMPONENTS_PER_SIDE*COMPONENT_EPISODES,
      "event_symbols_per_route":2*COMPONENTS_PER_SIDE*COMPONENT_EPISODES*TRAIN_LENGTH,
      "direct_supervision":"two direct arms: input-event-matched (512 episodes) and output-label-matched (256 episodes); both intermediate and final labels observed per direct event","output_label_matched_direct_episodes":(2*COMPONENTS_PER_SIDE*COMPONENT_EPISODES)//2,"output_label_matched_direct_label_channel_values_match_compositional":True,"bootstrap_unit":"independent seed",
      "bootstrap_replicates":BOOTSTRAP_REPLICATES},"summary":summarize(rows),"per_seed":rows}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seeds",nargs="+",type=int,default=list(DEFAULT_SEEDS));p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(run_many(tuple(a.seeds)),indent=2,allow_nan=False)+"\n",encoding="utf-8")
