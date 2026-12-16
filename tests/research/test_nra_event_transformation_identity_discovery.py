from research.nra_event.transformation_identity_discovery import discover_transformation_identities, discover_via_generator_tables, make_word_oracle

def _partition(result):
    return {frozenset((g.representative,*g.equivalent_words)) for g in result.classes}

def test_table_reconstruction_matches_adaptive_classes():
    n=7; r=tuple((x+1)%n for x in range(n)); s=tuple((-x)%n for x in range(n))
    oracle=make_word_oracle([r,s])
    a=discover_transformation_identities(oracle,alphabet_size=2,state_count=n,max_word_length=4)
    b=discover_via_generator_tables(oracle,alphabet_size=2,state_count=n,max_word_length=4)
    assert _partition(a)==_partition(b)
    assert b.oracle_queries==2*n

def test_table_reconstruction_handles_noninvertible_maps():
    n=5; shift=tuple((x+1)%n for x in range(n)); reset=tuple(0 for _ in range(n))
    result=discover_via_generator_tables(make_word_oracle([shift,reset]),alphabet_size=2,state_count=n,max_word_length=5)
    assert result.oracle_queries==10
    assert ((1,),(1,1)) in result.relations

def test_table_reconstruction_rejects_invalid_domain():
    import pytest
    with pytest.raises(ValueError):
        discover_via_generator_tables(lambda w,s: 0,alphabet_size=0,state_count=3,max_word_length=2)
