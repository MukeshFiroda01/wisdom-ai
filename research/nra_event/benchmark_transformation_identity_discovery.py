"""Compare exhaustive, adaptive, and generator-table identity discovery."""
from __future__ import annotations
import argparse, json, random, time
from statistics import mean
from research.nra_event.transformation_identity_discovery import discover_transformation_identities, discover_via_generator_tables, make_word_oracle

def _partition(result):
    return {frozenset((g.representative,*g.equivalent_words)) for g in result.classes}

def run(tasks=30, states=17, max_length=5, seed=20261217):
    rng=random.Random(seed)
    families={
      "cyclic":lambda n:[tuple((x+1)%n for x in range(n)),tuple(range(n))],
      "dihedral":lambda n:[tuple((x+1)%n for x in range(n)),tuple((-x)%n for x in range(n))],
      "noninvertible":lambda n:[tuple((x+1)%n for x in range(n)),tuple(0 for _ in range(n))],
    }
    output={}
    for name,build in families.items():
        aq=[]; tq=[]; full=[]; at=[]; tt=[]; words=[]; classes=[]; agrees=[]
        for _ in range(tasks):
            gs=build(states); p=list(range(states)); rng.shuffle(p); inv=[0]*states
            for old,new in enumerate(p): inv[new]=old
            gs=[tuple(p[g[inv[x]]] for x in range(states)) for g in gs]
            oracle=make_word_oracle(gs)
            t=time.perf_counter(); a=discover_transformation_identities(oracle,alphabet_size=len(gs),state_count=states,max_word_length=max_length); at.append(time.perf_counter()-t)
            t=time.perf_counter(); b=discover_via_generator_tables(oracle,alphabet_size=len(gs),state_count=states,max_word_length=max_length); tt.append(time.perf_counter()-t)
            aq.append(a.oracle_queries); tq.append(b.oracle_queries); full.append(a.exhaustive_queries); words.append(a.word_count); classes.append(len(b.classes)); agrees.append(_partition(a)==_partition(b))
        output[name]={"tasks":tasks,"words_per_task":mean(words),"mean_adaptive_oracle_queries":mean(aq),"mean_generator_table_oracle_queries":mean(tq),"mean_exhaustive_word_state_evaluations":mean(full),"table_query_reduction_vs_exhaustive":1-mean(tq)/mean(full),"table_query_reduction_vs_adaptive":1-mean(tq)/mean(aq),"mean_adaptive_seconds":mean(at),"mean_table_reconstruction_seconds":mean(tt),"mean_distinct_actions":mean(classes),"partitions_exactly_agree":all(agrees)}
    return {"states":states,"alphabet_size":2,"max_word_length":max_length,"results":output,"limitations":["Complete finite state domain and generator alphabet must be known.","Exact only over that finite domain; word length is bounded.","Table reconstruction trades oracle calls for stored tables and local composition.","Wall-clock results are machine-dependent.","No noisy, continuous-state, or neural-model comparison is claimed."]}

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--tasks",type=int,default=30); p.add_argument("--states",type=int,default=17); p.add_argument("--max-length",type=int,default=5); p.add_argument("--seed",type=int,default=20261217)
    a=p.parse_args(); print(json.dumps(run(a.tasks,a.states,a.max_length,a.seed),indent=2))
