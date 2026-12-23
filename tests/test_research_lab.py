from fractions import Fraction
import math
import pytest
from research_lab.divisions.nra import discover_affine, predict
from research_lab.divisions.materials import rank_candidates
from research_lab.divisions.energy import cycle_accounting
from research_lab.divisions.particles import ising_ring
from research_lab.divisions.scientific_discovery import dimensions_match, require_dimensions_match
from research_lab.divisions.protection import narrow_beam_transmission
from research_lab.divisions.planetary_resilience import service_retention

def test_nra_affine_discovery_and_unseen_prediction():
    model = discover_affine([(0, 3), (2, 7), (5, 13)])
    assert model == (Fraction(2), Fraction(3))
    assert predict(model, 100) == 203

def test_nra_rejects_inconsistent_demonstrations():
    with pytest.raises(ValueError): discover_affine([(0, 0), (1, 1), (2, 9)])

def test_materials_ranking_and_uncertainty():
    rows = rank_candidates({"A": {"abundance": (.9, .1)}, "B": {"abundance": (.6, .02)}}, {"abundance": 1})
    assert rows[0]["candidate"] == "A"
    assert rows[0]["standard_uncertainty"] == pytest.approx(.1)

def test_energy_conservation_accounting():
    result = cycle_accounting(100, 82)
    assert result["losses_j"] == 18
    assert result["round_trip_efficiency"] == pytest.approx(.82)
    with pytest.raises(ValueError): cycle_accounting(10, 11)

def test_ising_ring_known_states():
    assert ising_ring([1, 1, 1, 1])["energy"] == -4
    assert ising_ring([1, -1, 1, -1])["energy"] == 4

def test_dimensional_analysis():
    assert dimensions_match({"M": 1, "L": 1, "T": -2}, {"T": -2, "L": 1, "M": 1})
    with pytest.raises(ValueError): require_dimensions_match({"L": 1}, {"T": 1})

def test_attenuation_model_boundary_values():
    assert narrow_beam_transmission(0, 5) == 1
    assert narrow_beam_transmission(2, 0) == 1
    assert narrow_beam_transmission(1, 1) == pytest.approx(math.exp(-1))

def test_resilience_graph_degradation():
    edges = {"power": ["comms", "water"], "comms": ["health"], "water": ["health"]}
    assert service_retention(edges, ["power"], {"comms", "water", "health"}, set()) == 1
    assert service_retention(edges, ["power"], {"comms", "water", "health"}, {"power"}) == 0
