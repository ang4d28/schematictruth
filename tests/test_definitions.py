"""Tests for definitions.py using gold circuits."""

import json
from pathlib import Path

from schematictruth.definitions import degree, nodes_of, parallel, relation, series, shares_node
from schematictruth.schema import CircuitGraph


def load_gold_circuit(name: str) -> tuple[CircuitGraph, dict]:
    """Load a gold circuit and its expected relations."""
    path = Path(__file__).parent / "gold" / f"{name}.json"
    data = json.loads(path.read_text())
    expected = data.pop("expected_relations")
    circuit = CircuitGraph.model_validate(data)
    return circuit, expected


def test_nodes_of():
    circuit, _ = load_gold_circuit("series_pair")
    comp_a = circuit.components[0]  # A: n0-n1
    assert nodes_of(comp_a) == {"n0", "n1"}


def test_degree():
    circuit, _ = load_gold_circuit("series_pair")
    # n0 connects to A and F (degree 2)
    # n1 connects to A and D (degree 2)
    # n2 connects to D and F (degree 2)
    assert degree("n0", circuit) == 2
    assert degree("n1", circuit) == 2
    assert degree("n2", circuit) == 2


def test_shares_node():
    circuit, _ = load_gold_circuit("series_pair")
    comp_a = circuit.components[0]  # A: n0-n1
    comp_d = circuit.components[1]  # D: n1-n2
    comp_f = circuit.components[2]  # F: n2-n0
    
    assert shares_node(comp_a, comp_d)  # share n1
    assert shares_node(comp_a, comp_f)  # share n0
    assert shares_node(comp_d, comp_f)  # share n2


def test_parallel_simple():
    circuit, _ = load_gold_circuit("two_parallel")
    comp_a = circuit.components[0]
    comp_d = circuit.components[1]
    comp_f = circuit.components[2]
    
    assert parallel(comp_a, comp_d)
    assert parallel(comp_a, comp_f)
    assert parallel(comp_d, comp_f)


def test_series_simple():
    circuit, _ = load_gold_circuit("series_pair")
    comp_a = circuit.components[0]  # A: n0-n1
    comp_d = circuit.components[1]  # D: n1-n2
    
    assert series(comp_a, comp_d, circuit)
    assert not parallel(comp_a, comp_d)


def test_gold_two_resistor_loop():
    circuit, expected = load_gold_circuit("two_resistor_loop")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_two_parallel():
    circuit, expected = load_gold_circuit("two_parallel")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_series_pair():
    circuit, expected = load_gold_circuit("series_pair")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_series_parallel_mix():
    circuit, expected = load_gold_circuit("series_parallel_mix")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_wheatstone_bridge():
    circuit, expected = load_gold_circuit("wheatstone_bridge")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_series_with_source():
    circuit, expected = load_gold_circuit("series_with_source")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_three_series():
    circuit, expected = load_gold_circuit("three_series")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_parallel_triple():
    circuit, expected = load_gold_circuit("parallel_triple")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_series_then_parallel():
    circuit, expected = load_gold_circuit("series_then_parallel")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_parallel_then_series():
    circuit, expected = load_gold_circuit("parallel_then_series")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_complex_series_parallel():
    circuit, expected = load_gold_circuit("complex_series_parallel")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"


def test_gold_t_network():
    circuit, expected = load_gold_circuit("t_network")
    comp_map = {c.tag: c for c in circuit.components}
    
    for pair_str, expected_rel in expected.items():
        tag_x, tag_y = pair_str.split("-")
        actual_rel = relation(comp_map[tag_x], comp_map[tag_y], circuit)
        assert actual_rel == expected_rel, f"{pair_str}: expected {expected_rel}, got {actual_rel}"
