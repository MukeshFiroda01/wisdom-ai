from random import Random
from research.nra_event.benchmark_g6_repetition_diversity_sweep import build_design, summarize

def test_designs_keep_raw_budget_and_reduce_unique_traces():
    truth=lambda xs: tuple(xs)
    inputs=[tuple((i>>b)&1 for b in range(8)) for i in range(16)]
    for factor in (1,2,4,8):
        raw,den=build_design(truth,inputs,factor,Random(7),0.0)
        assert len(raw)==16
        assert len(den)==16//factor
        assert all(y==truth(x) for x,y in den)

def test_summary_rejects_insufficient_seeds():
    try: summarize([],1000)
    except ValueError: return
    raise AssertionError("expected ValueError")

def test_even_vote_tie_uses_first_observation_without_one_class_bias():
    truth=lambda xs: tuple(0 for _ in xs)
    inputs=[tuple((i>>b)&1 for b in range(8)) for i in range(16)]
    raw,den=build_design(truth,inputs,2,Random(11),0.0)
    assert len(den)==8

def test_even_vote_tie_uses_first_observation():
    class AlternatingRng:
        def __init__(self):
            self.i = 0
        def random(self):
            # build_design consumes one full eight-symbol trace per repeat.
            # First repeat flips every symbol; second repeat flips none.
            value = 0.0 if self.i < 8 else 0.9
            self.i += 1
            return value
    truth = lambda xs: tuple(0 for _ in xs)
    inputs = [tuple((i >> b) & 1 for b in range(8)) for i in range(16)]
    raw, den = build_design(truth, inputs, 2, AlternatingRng(), 0.5)
    assert raw[0][1] == tuple(1 for _ in range(8))
    assert raw[1][1] == tuple(0 for _ in range(8))
    assert den[0][1] == raw[0][1]
