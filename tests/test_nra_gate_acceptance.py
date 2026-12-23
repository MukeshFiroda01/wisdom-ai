import pytest
from research_lab.nra_gates.acceptance import evaluate_gate

@pytest.mark.parametrize("gate,evidence", [
    ("G1", {"exact_correctness":.99,"false_discovery_rate":.01,"null_tasks_per_family":10000}),
    ("G2", {"unseen_task_accuracy":.95,"unseen_task_count":200,"heldout_split_preregistered":True,"discovery_and_reuse_costs_reported":True}),
    ("G3", {"unseen_composition_accuracy":.90,"unseen_composition_count":200,"tested_depths":[2,3,4,5],"heldout_composition_generator_independent":True}),
    ("G4", {"independent_domains":["dynamics","fsm","causal"],"independence_review_passed":True}),
    ("G5", {"end_to_end_cost_reduction":.10,"ci95_lower_bound":.050001,"full_lifecycle_costs_included":True}),
    ("G6", {"clean_advantage":.10,"stress_advantage":.08,"paired_clean_stress_design":True,"stressors_preregistered":True}),
    ("G7", {"independent_reproduction_count":1,"max_relative_deviation":.20,"manifest_valid":True,"artifact_checksums_valid":True}),
])
def test_frozen_gate_floors_accept_boundary_values(gate,evidence):
    assert evaluate_gate(gate,evidence).passed

def test_missing_evidence_fails_closed():
    result=evaluate_gate("G1",{})
    assert not result.passed
    assert "missing_or_invalid:exact_correctness" in result.blockers

def test_bool_is_not_accepted_as_numeric_evidence():
    result=evaluate_gate("G1",{"exact_correctness":True,"false_discovery_rate":0.0,"null_tasks_per_family":10000})
    assert not result.passed

def test_g3_requires_every_depth_2_through_5():
    result=evaluate_gate("G3",{"unseen_composition_accuracy":.99,"unseen_composition_count":200,"tested_depths":[2,3,5],"heldout_composition_generator_independent":True})
    assert "depths_2_through_5_not_all_tested" in result.blockers

def test_g5_ci_lower_bound_must_be_strictly_above_5_percent():
    result=evaluate_gate("G5",{"end_to_end_cost_reduction":.10,"ci95_lower_bound":.05,"full_lifecycle_costs_included":True})
    assert not result.passed
    assert "ci95_lower_bound_not_above_0.05" in result.blockers

def test_g6_zero_clean_advantage_cannot_divide_or_pass():
    result=evaluate_gate("G6",{"clean_advantage":0.0,"stress_advantage":0.0,"paired_clean_stress_design":True,"stressors_preregistered":True})
    assert not result.passed

def test_g7_negative_relative_deviation_is_invalid():
    result=evaluate_gate("G7",{"independent_reproduction_count":1,"max_relative_deviation":-0.1,"manifest_valid":True,"artifact_checksums_valid":True})
    assert not result.passed

def test_unknown_gate_fails_closed():
    assert not evaluate_gate("G8",{}).passed
