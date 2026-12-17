from research.nra_event.benchmark_stateful_structural_robustness import make_machine, run
import random


def test_structural_benchmark_covers_nonbinary_alphabets_and_aggregates_seeds():
    machine = make_machine(random.Random(7), states=4, alphabet_size=3, output_size=4)
    assert machine.reachable_states >= 1
    assert all(0 <= output < 4 for row in machine.outputs for output in row)

    result = run(
        tasks=1, seeds=(11, 12), state_sizes=(2,),
        alphabet_sizes=(3,), output_sizes=(4,), budgets=(1,),
        train_length=3, test_sequences=3,
    )
    assert result["configuration"]["input_alphabet_sizes"] == [3]
    assert result["configuration"]["output_alphabet_sizes"] == [4]
    assert len(result["runs"]) == 2
    assert {row["learner"] for row in result["aggregate"]} == {
        "prefix_tree", "state_merging", "edsm_mealy"
    }
    assert all(row["seed_count"] == 2 for row in result["aggregate"])
