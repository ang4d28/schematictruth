"""Tests for topology.py generation invariants."""

import networkx as nx

from schematictruth.definitions import degree
from schematictruth.schema import ComponentType
from schematictruth.topology import generate_circuit


def collect_nodes(circuit):
    """Collect all unique nodes from circuit components."""
    nodes = set()
    for comp in circuit.components:
        nodes.add(comp.n1)
        nodes.add(comp.n2)
    return nodes


def is_connected(circuit):
    """Check if circuit graph is connected."""
    G = nx.Graph()
    for comp in circuit.components:
        G.add_edge(comp.n1, comp.n2)
    return nx.is_connected(G)


def test_component_count_easy():
    """Easy circuits should have 4-6 components."""
    for seed in range(50):
        circuit = generate_circuit(seed, "easy")
        assert 4 <= len(circuit.components) <= 6, f"Seed {seed}: {len(circuit.components)} components"


def test_component_count_medium():
    """Medium circuits should have 7-9 components."""
    for seed in range(50):
        circuit = generate_circuit(seed, "medium")
        assert 7 <= len(circuit.components) <= 9, f"Seed {seed}: {len(circuit.components)} components"


def test_component_count_hard():
    """Hard circuits should have 10-12 components."""
    for seed in range(50):
        circuit = generate_circuit(seed, "hard")
        assert 10 <= len(circuit.components) <= 12, f"Seed {seed}: {len(circuit.components)} components"


def test_exactly_one_voltage_source():
    """Every circuit must have exactly one voltage source."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(50):
            circuit = generate_circuit(seed, difficulty)
            voltage_sources = [c for c in circuit.components if c.type == ComponentType.VOLTAGE_SOURCE]
            assert len(voltage_sources) == 1, f"{difficulty} seed {seed}: {len(voltage_sources)} voltage sources"


def test_unique_tags():
    """All component tags must be unique."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(50):
            circuit = generate_circuit(seed, difficulty)
            tags = [c.tag for c in circuit.components]
            assert len(tags) == len(set(tags)), f"{difficulty} seed {seed}: duplicate tags"


def test_valid_tags():
    """Tags must be single letters excluding I, O, R, C, V, B."""
    excluded = {"I", "O", "R", "C", "V", "B"}
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(50):
            circuit = generate_circuit(seed, difficulty)
            for comp in circuit.components:
                assert len(comp.tag) == 1, f"{difficulty} seed {seed}: tag '{comp.tag}' not single letter"
                assert comp.tag.isupper(), f"{difficulty} seed {seed}: tag '{comp.tag}' not uppercase"
                assert comp.tag not in excluded, f"{difficulty} seed {seed}: tag '{comp.tag}' is excluded"


def test_connected_graph():
    """Circuit graph must be connected."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(50):
            circuit = generate_circuit(seed, difficulty)
            assert is_connected(circuit), f"{difficulty} seed {seed}: graph not connected"


def test_node_degree_at_least_two():
    """Every node must have degree >= 2."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(50):
            circuit = generate_circuit(seed, difficulty)
            nodes = collect_nodes(circuit)
            for node in nodes:
                deg = degree(node, circuit)
                assert deg >= 2, f"{difficulty} seed {seed}: node {node} has degree {deg}"


def test_deterministic_generation():
    """Same seed must produce identical circuit."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(20):
            circuit1 = generate_circuit(seed, difficulty)
            circuit2 = generate_circuit(seed, difficulty)
            
            assert circuit1.circuit_id == circuit2.circuit_id
            assert circuit1.difficulty == circuit2.difficulty
            assert circuit1.family == circuit2.family
            assert len(circuit1.components) == len(circuit2.components)
            
            for c1, c2 in zip(circuit1.components, circuit2.components):
                assert c1.tag == c2.tag
                assert c1.type == c2.type
                assert c1.n1 == c2.n1
                assert c1.n2 == c2.n2


def test_family_stored():
    """Circuit family must be stored."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(20):
            circuit = generate_circuit(seed, difficulty)
            assert circuit.family in ["chain", "series_parallel", "bridge"]


def test_sp_tree_stored():
    """SP tree must be stored."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(20):
            circuit = generate_circuit(seed, difficulty)
            assert circuit.sp_tree is not None
            assert isinstance(circuit.sp_tree, dict)
            assert "type" in circuit.sp_tree


def test_all_invariants_200_seeds():
    """Run all invariant checks on 200 seeds per difficulty."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(200):
            circuit = generate_circuit(seed, difficulty)
            
            # Component count
            count_ranges = {"easy": (4, 6), "medium": (7, 9), "hard": (10, 12)}
            min_c, max_c = count_ranges[difficulty]
            assert min_c <= len(circuit.components) <= max_c
            
            # Exactly one voltage source
            v_count = sum(1 for c in circuit.components if c.type == ComponentType.VOLTAGE_SOURCE)
            assert v_count == 1
            
            # Unique tags
            tags = [c.tag for c in circuit.components]
            assert len(tags) == len(set(tags))
            
            # Connected
            assert is_connected(circuit)
            
            # Node degrees
            nodes = collect_nodes(circuit)
            for node in nodes:
                assert degree(node, circuit) >= 2
