"""Tests for data-driven relation composition rule induction."""
from research.nra_event.relation_composition import RelationCompositionLearner


def training_facts():
    facts = []
    # Repeated examples teach a rule from data; names are not special to learner.
    for i in range(8):
        a, b, c = f"a{i}", f"b{i}", f"c{i}"
        facts.extend([
            (a, "r_alpha", b), (b, "r_beta", c),
            (a, "r_gamma", c),
        ])
    # Distractor compositions have no matching composed relation.
    for i in range(8):
        a, b, c = f"x{i}", f"y{i}", f"z{i}"
        facts.extend([(a, "r_noise", b), (b, "r_noise", c)])
    return facts


def test_learns_composition_from_examples_not_preloaded_rule():
    learner = RelationCompositionLearner(min_support=3, min_confidence=0.8)
    assert learner.predict("r_alpha", "r_beta") is None
    learner.fit(training_facts())
    rule = learner.predict("r_alpha", "r_beta")
    assert rule is not None
    assert rule.predicted_relation == "r_gamma"
    assert rule.support == 8
    assert rule.confidence == 1.0


def test_generalizes_to_unseen_entities():
    learner = RelationCompositionLearner(min_support=3).fit(training_facts())
    # The held-out entities and their composed fact were never in training.
    held_out = [
        ("new_a", "r_alpha", "new_b"),
        ("new_b", "r_beta", "new_c"),
    ]
    assert ("new_a", "r_gamma", "new_c") not in held_out
    prediction = learner.predict_triple(held_out[0], held_out[1])
    assert prediction == ("new_a", "r_gamma", "new_c")


def test_does_not_invent_rule_for_unseen_composition():
    learner = RelationCompositionLearner(min_support=3).fit(training_facts())
    assert learner.predict("r_noise", "r_noise") is None
    assert learner.predict("unknown", "relation") is None
    assert learner.predict_triple(
        ("x", "r_noise", "y"), ("y", "r_noise", "z")
    ) is None


def test_rejects_disconnected_edges():
    learner = RelationCompositionLearner(min_support=3).fit(training_facts())
    assert learner.predict_triple(
        ("new_a", "r_alpha", "new_b"),
        ("wrong_middle", "r_beta", "new_c"),
    ) is None


def test_confidence_threshold_blocks_ambiguous_rule():
    facts = training_facts()
    facts.extend([
        ("bad_a", "r_alpha", "bad_b"),
        ("bad_b", "r_beta", "bad_c"),
    ])
    learner = RelationCompositionLearner(min_support=3, min_confidence=0.9)
    learner.fit(facts)
    # 8 supported examples out of 9 paths: confidence 8/9, below 0.9.
    assert learner.predict("r_alpha", "r_beta") is None


def test_invalid_configuration_rejected():
    import pytest
    with pytest.raises(ValueError):
        RelationCompositionLearner(min_support=0)
    with pytest.raises(ValueError):
        RelationCompositionLearner(min_confidence=1.1)
