"""Circuit topology generation with deterministic seeding."""

import random
from pathlib import Path
from typing import Literal

import networkx as nx
import yaml

from schematictruth.schema import CircuitGraph, Component, ComponentType


def _load_config() -> dict:
    """Load dataset configuration."""
    config_path = Path("configs/dataset.yaml")
    if config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f)
    return {"families": ["chain", "series_parallel", "bridge"]}


def _available_tags() -> list[str]:
    """Return list of single-letter tags excluding reserved letters."""
    excluded = {"I", "O", "R", "C", "V", "B"}
    return [chr(i) for i in range(ord("A"), ord("Z") + 1) if chr(i) not in excluded]


def _assign_tags(components: list[Component], rng: random.Random) -> None:
    """Assign unique random tags to components in-place."""
    tags = _available_tags()
    rng.shuffle(tags)
    for i, comp in enumerate(components):
        comp.tag = tags[i]


def _generate_chain(
    num_components: int, rng: random.Random
) -> tuple[list[Component], dict]:
    """
    Generate a simple chain (all components in series).
    Returns (components, sp_tree).
    """
    components = []
    
    # Place voltage source first
    v_pos = rng.randint(0, num_components - 1)
    
    # Build chain of nodes
    nodes = [f"n{i}" for i in range(num_components)]
    # Close the loop
    nodes.append(nodes[0])
    
    for i in range(num_components):
        n1, n2 = nodes[i], nodes[i + 1]
        if i == v_pos:
            comp_type = ComponentType.VOLTAGE_SOURCE
        else:
            comp_type = rng.choice([ComponentType.RESISTOR, ComponentType.CAPACITOR])
        components.append(Component(tag="", type=comp_type, n1=n1, n2=n2))
    
    _assign_tags(components, rng)
    
    sp_tree = {"type": "chain", "components": [c.tag for c in components]}
    return components, sp_tree


def _generate_series_parallel(
    num_components: int, rng: random.Random
) -> tuple[list[Component], dict]:
    """
    Generate series-parallel circuit.
    Strategy: build a chain of series/parallel groups.
    """
    components = []
    num_non_source = num_components - 1
    
    # Decide how to partition components into groups
    # Each group: either single component or 2-3 parallel components
    groups = []
    remaining = num_non_source
    
    while remaining > 0:
        if remaining == 1:
            groups.append(1)
            remaining = 0
        elif remaining == 2:
            # Either 2 singles or 1 pair
            if rng.random() < 0.5:
                groups.append(2)
                remaining = 0
            else:
                groups.append(1)
                remaining -= 1
        else:
            # Choose 1, 2, or 3 component group
            size = rng.choice([1, 2, 3])
            size = min(size, remaining)
            groups.append(size)
            remaining -= size
    
    # Build circuit with these groups
    node_idx = 0
    sp_tree = {"type": "series_parallel", "groups": []}
    
    for group_size in groups:
        n_start = f"n{node_idx}"
        n_end = f"n{node_idx + 1}"
        node_idx += 1
        
        group_comps = []
        for _ in range(group_size):
            comp_type = rng.choice([ComponentType.RESISTOR, ComponentType.CAPACITOR])
            comp = Component(tag="", type=comp_type, n1=n_start, n2=n_end)
            components.append(comp)
            group_comps.append(comp)
        
        if group_size == 1:
            sp_tree["groups"].append({"type": "single", "tag": None})
        else:
            sp_tree["groups"].append({"type": "parallel", "tags": []})
    
    # Add voltage source to close the loop
    v_comp = Component(
        tag="",
        type=ComponentType.VOLTAGE_SOURCE,
        n1=f"n{node_idx}",
        n2="n0",
    )
    components.append(v_comp)
    
    _assign_tags(components, rng)
    
    # Update sp_tree with actual tags
    comp_idx = 0
    for group_info in sp_tree["groups"]:
        if group_info["type"] == "single":
            group_info["tag"] = components[comp_idx].tag
            comp_idx += 1
        else:
            group_size = len(group_info["tags"]) if isinstance(group_info.get("tags"), list) else 0
            # Count how many parallel components
            group_start = comp_idx
            while comp_idx < len(components) - 1:  # -1 to exclude voltage source
                if components[comp_idx].n1 == components[group_start].n1:
                    group_info["tags"].append(components[comp_idx].tag)
                    comp_idx += 1
                else:
                    break
    
    sp_tree["voltage_source"] = v_comp.tag
    return components, sp_tree


def _generate_bridge(
    num_components: int, rng: random.Random
) -> tuple[list[Component], dict]:
    """
    Generate bridge circuit (Wheatstone bridge variant).
    Minimum 6 components: 4 arms + 1 bridge + 1 source.
    """
    components = []
    
    # Basic bridge structure: n0 -> n1/n2 -> n3 -> n0
    # Four arms: n0-n1, n0-n2, n1-n3, n2-n3
    # Bridge: n1-n2
    # Source: n3-n0
    
    # Create basic bridge (5 components + source = 6)
    arm_positions = [
        ("n0", "n1"),
        ("n0", "n2"),
        ("n1", "n3"),
        ("n2", "n3"),
        ("n1", "n2"),  # bridge component
    ]
    
    for n1, n2 in arm_positions:
        comp_type = rng.choice([ComponentType.RESISTOR, ComponentType.CAPACITOR])
        components.append(Component(tag="", type=comp_type, n1=n1, n2=n2))
    
    # Add extra components in parallel with existing arms if needed
    num_extra = num_components - 6
    for _ in range(num_extra):
        # Pick a random existing arm to parallel
        arm = rng.choice(arm_positions)
        comp_type = rng.choice([ComponentType.RESISTOR, ComponentType.CAPACITOR])
        components.append(Component(tag="", type=comp_type, n1=arm[0], n2=arm[1]))
    
    # Add voltage source
    v_comp = Component(tag="", type=ComponentType.VOLTAGE_SOURCE, n1="n3", n2="n0")
    components.append(v_comp)
    
    _assign_tags(components, rng)
    
    sp_tree = {
        "type": "bridge",
        "arms": [c.tag for c in components[:-1]],
        "voltage_source": v_comp.tag,
    }
    return components, sp_tree


def generate_circuit(
    seed: int,
    difficulty: Literal["easy", "medium", "hard"],
) -> CircuitGraph:
    """
    Generate a random circuit with deterministic seeding.
    
    Component counts (including voltage source):
    - easy: 4-6
    - medium: 7-9
    - hard: 10-12
    
    Guarantees:
    - Connected graph
    - Every node degree >= 2
    - Unique random tags per steering rules
    - Exactly one voltage source
    """
    rng = random.Random(seed)
    
    # Load available families
    config = _load_config()
    available_families = config.get("families", ["chain", "series_parallel", "bridge"])
    
    # Determine component count
    count_ranges = {
        "easy": (4, 6),
        "medium": (7, 9),
        "hard": (10, 12),
    }
    min_count, max_count = count_ranges[difficulty]
    num_components = rng.randint(min_count, max_count)
    
    # Choose family based on difficulty and component count
    if difficulty == "easy":
        # Simple circuits only
        candidates = [f for f in ["chain", "series_parallel"] if f in available_families]
        family = rng.choice(candidates) if candidates else available_families[0]
    elif difficulty == "medium":
        # Introduce more series-parallel
        candidates = [f for f in ["chain", "series_parallel", "series_parallel"] if f in available_families]
        family = rng.choice(candidates) if candidates else available_families[0]
    else:  # hard
        # Include bridges if available
        if num_components >= 6 and "bridge" in available_families:
            family = rng.choice(["series_parallel", "bridge"])
        else:
            candidates = [f for f in ["series_parallel"] if f in available_families]
            family = candidates[0] if candidates else available_families[0]
    
    # Generate based on family
    if family == "chain":
        components, sp_tree = _generate_chain(num_components, rng)
    elif family == "series_parallel":
        components, sp_tree = _generate_series_parallel(num_components, rng)
    else:  # bridge
        components, sp_tree = _generate_bridge(num_components, rng)
    
    circuit_id = f"gen_{difficulty}_{seed}"
    
    return CircuitGraph(
        circuit_id=circuit_id,
        difficulty=difficulty,
        family=family,
        components=components,
        sp_tree=sp_tree,
    )
