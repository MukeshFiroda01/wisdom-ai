"""Fail-closed evaluator for frozen NRA Seven-Gate acceptance requirements.

This module evaluates supplied evidence only. It never creates evidence, runs
experiments, or infers missing metrics. Missing provenance/control fields fail.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Any, Mapping

@dataclass(frozen=True)
class GateResult:
    gate: str
    passed: bool
    observed: dict[str, Any]
    blockers: tuple[str, ...]

def _number(e: Mapping[str, Any], key: str, blockers: list[str]) -> float | None:
    value = e.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        blockers.append(f"missing_or_invalid:{key}")
        return None
    return float(value)

def _count(e: Mapping[str, Any], key: str, blockers: list[str]) -> int | None:
    value = e.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        blockers.append(f"missing_or_invalid:{key}")
        return None
    return value

def _true(e: Mapping[str, Any], key: str, blockers: list[str]) -> None:
    if e.get(key) is not True:
        blockers.append(f"required_control_not_confirmed:{key}")

def evaluate_gate(gate: str, evidence: Mapping[str, Any]) -> GateResult:
    """Evaluate frozen numerical floors plus minimum evidence-integrity controls."""
    blockers: list[str] = []
    observed: dict[str, Any] = {}
    if gate == "G1":
        correct = _number(evidence, "exact_correctness", blockers)
        false_rate = _number(evidence, "false_discovery_rate", blockers)
        null_n = _count(evidence, "null_tasks_per_family", blockers)
        if correct is not None and correct < .99: blockers.append("exact_correctness_below_0.99")
        if false_rate is not None and false_rate > .01: blockers.append("false_discovery_rate_above_0.01")
        if null_n is not None and null_n < 10000: blockers.append("fewer_than_10000_null_tasks_per_family")
        for k,v in (("exact_correctness",correct),("false_discovery_rate",false_rate),("null_tasks_per_family",null_n)):
            if v is not None: observed[k]=v
    elif gate == "G2":
        score = _number(evidence, "unseen_task_accuracy", blockers)
        n = _count(evidence, "unseen_task_count", blockers)
        _true(evidence, "heldout_split_preregistered", blockers)
        _true(evidence, "discovery_and_reuse_costs_reported", blockers)
        if score is not None and score < .95: blockers.append("unseen_task_accuracy_below_0.95")
        if n is not None and n < 200: blockers.append("fewer_than_200_unseen_tasks")
        if score is not None: observed["unseen_task_accuracy"]=score
        if n is not None: observed["unseen_task_count"]=n
    elif gate == "G3":
        score = _number(evidence, "unseen_composition_accuracy", blockers)
        n = _count(evidence, "unseen_composition_count", blockers)
        depths = evidence.get("tested_depths")
        if not isinstance(depths, list) or any(isinstance(x,bool) or not isinstance(x,int) for x in depths):
            blockers.append("missing_or_invalid:tested_depths")
            depths=[]
        _true(evidence, "heldout_composition_generator_independent", blockers)
        if score is not None and score < .90: blockers.append("composition_accuracy_below_0.90")
        if n is not None and n < 200: blockers.append("fewer_than_200_unseen_compositions")
        if not set(range(2,6)).issubset(depths): blockers.append("depths_2_through_5_not_all_tested")
        if score is not None: observed["unseen_composition_accuracy"]=score
        if n is not None: observed["unseen_composition_count"]=n
    elif gate == "G4":
        domains = evidence.get("independent_domains")
        if not isinstance(domains,list) or any(not isinstance(x,str) or not x.strip() for x in domains) or len(set(domains)) != len(domains):
            blockers.append("missing_or_invalid:independent_domains")
            domains=[]
        if len(domains) < 3: blockers.append("fewer_than_3_independent_domains")
        _true(evidence, "independence_review_passed", blockers)
        observed["independent_domain_count"]=len(domains)
    elif gate == "G5":
        saving = _number(evidence, "end_to_end_cost_reduction", blockers)
        lower = _number(evidence, "ci95_lower_bound", blockers)
        _true(evidence, "full_lifecycle_costs_included", blockers)
        if saving is not None and saving < .10: blockers.append("cost_reduction_below_0.10")
        if lower is not None and lower <= .05: blockers.append("ci95_lower_bound_not_above_0.05")
        if saving is not None: observed["end_to_end_cost_reduction"]=saving
        if lower is not None: observed["ci95_lower_bound"]=lower
    elif gate == "G6":
        clean = _number(evidence, "clean_advantage", blockers)
        stress = _number(evidence, "stress_advantage", blockers)
        _true(evidence, "paired_clean_stress_design", blockers)
        _true(evidence, "stressors_preregistered", blockers)
        if clean is not None and clean <= 0: blockers.append("clean_advantage_must_be_positive")
        retention = None if clean is None or stress is None or clean <= 0 else stress / clean
        if retention is not None:
            observed["stress_retention_ratio"]=retention
            if retention < .80: blockers.append("stress_retention_below_0.80")
    elif gate == "G7":
        count = _count(evidence, "independent_reproduction_count", blockers)
        deviation = _number(evidence, "max_relative_deviation", blockers)
        _true(evidence, "manifest_valid", blockers)
        _true(evidence, "artifact_checksums_valid", blockers)
        if count is not None and count < 1: blockers.append("no_independent_reproduction")
        if deviation is not None and (deviation < 0 or deviation > .20): blockers.append("reproduction_deviation_outside_0_to_0.20")
        if count is not None: observed["independent_reproduction_count"]=count
        if deviation is not None: observed["max_relative_deviation"]=deviation
    else:
        blockers.append("unknown_gate")
    return GateResult(gate=gate, passed=not blockers, observed=observed, blockers=tuple(blockers))
