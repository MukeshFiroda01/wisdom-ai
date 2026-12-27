import pytest
from research.nra_event.benchmark_g4_equal_supervision_control import _seed_run, summarize

def test_equal_supervision_budget_and_label_protocol():
    row=_seed_run(919,components_per_side=2,component_episodes=8,train_length=4,heldout_per_pair=5,heldout_length=5)
    c=row["configuration"]
    assert c["training_episodes_total_per_route"]==32
    assert c["training_event_symbols_total_per_route"]==128
    assert c["compositional_output_label_channel_values_total"]==128
    assert c["direct_output_label_channel_values_total"]==256
    assert c["direct_to_compositional_output_label_channel_value_ratio"]==2.0
    assert "input-event budget matched only" in c["intermediate_supervision"]
    assert "both supervision channels" in c["direct_label_encoding"]
    assert c["direct_output_label_matched_episodes_each_composed_task"]==4
    assert c["output_label_matched_direct_episodes_total"]==16
    assert c["output_label_matched_direct_event_symbols_total"]==64
    assert c["output_label_matched_direct_output_label_channel_values_total"]==128
    assert set(row["methods"])=={
        "compositional_reuse", "direct_rpni_input_event_matched",
        "direct_edsm_input_event_matched", "direct_rpni_output_label_matched",
        "direct_edsm_output_label_matched",
    }

def test_summary_reports_seed_bootstrap():
    def row(seed,score):
        comp={"mean_exact_sequence_rate":score,"exact_composed_task_rate":score,"setup_wall_ms":1.0}
        rpni={"mean_exact_sequence_rate":score-.1,"exact_composed_task_rate":score-.2,"setup_wall_ms":1.0}
        edsm={"mean_exact_sequence_rate":score-.05,"exact_composed_task_rate":score-.1,"setup_wall_ms":1.0}
        return {"configuration":{"training_episodes_total_per_route":512,"training_event_symbols_total_per_route":4096,"heldout_sequences_total":1600,"output_label_matched_direct_episodes_total":256,"output_label_matched_direct_event_symbols_total":2048},
          "methods":{"compositional_reuse":comp,"direct_rpni_input_event_matched":rpni,"direct_edsm_input_event_matched":edsm,"direct_rpni_output_label_matched":rpni,"direct_edsm_output_label_matched":edsm}}
    s=summarize([row(1,.8),row(2,1.0)],1000)
    assert s["seed_count"]==2
    assert s["training_episodes_per_seed_per_route"]==512
    paired=s["paired_comparisons"]["direct_rpni_input_event_matched"]
    assert paired["mean_exact_sequence_rate"]["mean_paired_delta_compositional_minus_direct"]==pytest.approx(.1)
    assert paired["exact_composed_task_rate"]["mean_paired_delta_compositional_minus_direct"]==pytest.approx(.2)
