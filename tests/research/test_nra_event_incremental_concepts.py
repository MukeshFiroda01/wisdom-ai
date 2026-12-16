from collections import OrderedDict, defaultdict

from backend.knowledge.knowledge_base import Fact, KnowledgeBase
from backend.knowledge.ontology.concept_formation import ConceptFormation
from research.nra_event.incremental_concepts import IncrementalConceptIndex


class OntologyStub:
    def get_concept(self, name):
        return type("Concept", (), {"properties": {}, "domain": "test"})()


def make_kb(facts):
    kb = KnowledgeBase.__new__(KnowledgeBase)
    kb._facts = OrderedDict()
    kb._by_subject = defaultdict(set)
    kb._by_predicate = defaultdict(set)
    kb._by_object = defaultdict(set)
    kb._write_buffer = []
    kb._BUFFER_SIZE = 50
    for fact in facts:
        kb._facts[fact.fact_id] = fact
        kb._by_subject[fact.subject].add(fact.fact_id)
        kb._by_predicate[fact.predicate].add(fact.fact_id)
        kb._by_object[fact.obj].add(fact.fact_id)
    return kb


def fixture_facts():
    facts = []
    for name in ["python", "ruby", "perl", "bash", "javascript"]:
        facts.extend([
            Fact(name, "is_a", "scripting_language"),
            Fact(name, "has_property", "dynamic_typing", 0.9),
        ])
    facts.extend([
        Fact("noise", "is_a", "scripting_language"),
        Fact("noise", "has_property", "dynamic_typing", 0.2),
    ])
    return facts


def normalized_batch_candidates(facts):
    kb = make_kb(facts)
    result = ConceptFormation()._generalize_properties(kb, OntologyStub())
    return sorted(
        (x.category, x.property_name, x.property_value, x.confidence, x.instance_count)
        for x in result
    )


def normalized_incremental_candidates(facts):
    index = IncrementalConceptIndex(facts)
    result = index.candidates({"scripting_language"})
    return sorted(
        (x.category, x.property_name, x.property_value, x.confidence, x.instance_count)
        for x in result
    )


def test_incremental_candidates_match_real_batch_concept_formation():
    facts = fixture_facts()
    assert normalized_incremental_candidates(facts) == normalized_batch_candidates(facts)


def test_fact_arrival_order_does_not_change_candidate_values():
    facts = fixture_facts()
    assert normalized_incremental_candidates(facts) == normalized_incremental_candidates(
        list(reversed(facts))
    )


def test_property_confidence_update_replaces_old_evidence():
    facts = fixture_facts()
    index = IncrementalConceptIndex(facts)
    original = next(f for f in facts if f.subject == "python" and f.predicate == "has_property")
    updated = Fact("python", "has_property", "dynamic_typing", 0.6)
    updated.fact_id = original.fact_id
    index.upsert(updated)
    candidate = index.candidates({"scripting_language"})[0]
    assert candidate.confidence < 0.9


def test_category_retraction_removes_member_evidence():
    facts = fixture_facts()
    index = IncrementalConceptIndex(facts)
    for subject in ["python", "ruby", "perl", "bash", "javascript"]:
        member_fact = next(f for f in facts if f.subject == subject and f.predicate == "is_a")
        index.remove(member_fact.fact_id)
    assert index.candidates({"scripting_language"}) == []


def test_existing_ontology_property_is_excluded():
    index = IncrementalConceptIndex(fixture_facts())
    assert index.candidates(
        {"scripting_language"}, {"scripting_language": {"has_property"}}
    ) == []
