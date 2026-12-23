import pytest
from research.nra_event.benchmark_g4_equal_supervision_control import _seed_run, summarize

def test_equal_supervision_budget_and_label_protocol():
    row=_seed_run(919,components_per_side=2,component_episodes=8,train_length=4,heldout_per_pair=5,heldout_length=5)
    c=row["configuration"]
    assert c["training_episodes_total_per_route"]==32
    assert c["training_event_symbols_total_per_route"]==128
    assert "both supervision channels" in c["direct_label_encoding"]
    assert set(row["methods"])=={"compositional_reuse","direct_rpni_equal_supervision","direct_edsm_equal_supervision"}

def test_summary_reports_seed_bootstrap():
    def row(seed,score):
        m={"mean_exact_sequence_rate":score,"exact_composed_task_rate":score,"setup_wall_ms":1.0}
        return {"configuration":{"training_episodes_total_per_route":512,"training_event_symbols_total_per_route":4096,"heldout_sequences_total":1600},
          "methods":{"compositional_reuse":m,"direct_rpni_equal_supervision":m,"direct_edsm_equal_supervision":m}}
    s=summarize([row(1,.8),row(2,1.0)],1000)
    assert s["seed_count"]==2
    assert s["training_episodes_per_seed_per_route"]==512
