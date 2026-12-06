"""Question generation with balanced class distribution."""

import random
from typing import Literal

from schematictruth.definitions import relation
from schematictruth.schema import CircuitGraph, Component, ComponentType, Question


class QuotaTracker:
    """
    Tracks series/parallel/neither quotas for balanced question generation.

    This is the only state carried between generate_questions calls. It is
    always passed explicitly; there are no module-level counters.
    """
    
    def __init__(self):
        self.series = 0
        self.parallel = 0
        self.neither = 0
    
    def get(self, key: str) -> int:
        """Get quota count for a class."""
        return getattr(self, key)
    
    def increment(self, key: str):
        """Increment quota count for a class."""
        setattr(self, key, getattr(self, key) + 1)


def generate_questions(circuit: CircuitGraph, seed: int, tracker: QuotaTracker | None = None) -> list[Question]:
    """
    Generate questions for a circuit.
    
    Per circuit:
    - 2 recognition questions (type or count)
    - 2 connectivity questions (1 yes, 1 no if both exist)
    - 1 series_parallel question (balanced by tracker quotas)
    
    Args:
        circuit: The circuit to generate questions for
        seed: Random seed for deterministic generation
        tracker: QuotaTracker for balancing series/parallel questions (creates fresh if None)
    
    Returns:
        List of Question objects (without image_file, set by caller)
    """
    if tracker is None:
        tracker = QuotaTracker()
    
    rng = random.Random(seed)
    questions = []
    
    # Get component tags
    components = circuit.components
    tags = [c.tag for c in components]
    
    if len(tags) < 2:
        # Not enough components for meaningful questions
        return questions
    
    # 1. Recognition: type
    target_comp = rng.choice(components)
    type_map = {
        ComponentType.RESISTOR: "Resistor",
        ComponentType.CAPACITOR: "Capacitor",
        ComponentType.VOLTAGE_SOURCE: "Voltage Source"
    }
    
    correct_type = type_map[target_comp.type]
    all_types = list(type_map.values())
    
    # Create choices with correct answer and distractors
    choices = [correct_type]
    for t in all_types:
        if t != correct_type and len(choices) < 4:
            choices.append(t)
    if len(choices) < 4:
        choices.append("None of these")
    
    rng.shuffle(choices)
    
    questions.append(Question(
        question_id=f"{circuit.circuit_id}_recog_type_0",
        image_file="",  # Set by caller
        qtype="recog_type",
        text=f"What type of component is tagged {target_comp.tag}?",
        choices=choices
    ))
    
    # 2. Recognition: count
    # Count one type
    count_type = rng.choice([ComponentType.RESISTOR, ComponentType.CAPACITOR])
    actual_count = sum(1 for c in components if c.type == count_type)
    
    type_name = "resistors" if count_type == ComponentType.RESISTOR else "capacitors"
    
    # Generate plausible wrong counts
    choices = [str(actual_count)]
    for offset in [-2, -1, 1, 2]:
        candidate = actual_count + offset
        if candidate > 0 and candidate < 20 and str(candidate) not in choices and len(choices) < 4:
            choices.append(str(candidate))
    
    # Fill with distinct random counts. No set() here: string hashing is
    # randomised per process, so set order would leak into rng.shuffle and
    # make questions.jsonl differ between runs.
    while len(choices) < 4:
        candidate = str(rng.randint(1, min(10, len(components) + 2)))
        if candidate not in choices:
            choices.append(candidate)

    rng.shuffle(choices)
    
    questions.append(Question(
        question_id=f"{circuit.circuit_id}_recog_count_0",
        image_file="",
        qtype="recog_count",
        text=f"How many {type_name} are in this circuit?",
        choices=choices
    ))
    
    # 3 & 4. Connectivity: aim for 1 yes and 1 no
    # Find all pairs and classify
    shared_pairs = []
    unshared_pairs = []
    
    for i, c1 in enumerate(components):
        for c2 in components[i+1:]:
            if c1.tag == c2.tag:
                continue
            shares = (c1.n1 == c2.n1 or c1.n1 == c2.n2 or c1.n2 == c2.n1 or c1.n2 == c2.n2)
            if shares:
                shared_pairs.append((c1, c2))
            else:
                unshared_pairs.append((c1, c2))
    
    # Add 1 yes if available
    if shared_pairs:
        c1, c2 = rng.choice(shared_pairs)
        questions.append(Question(
            question_id=f"{circuit.circuit_id}_connectivity_yes_0",
            image_file="",
            qtype="connectivity",
            text=f"Do components {c1.tag} and {c2.tag} share a node?",
            choices=["Yes", "No"]
        ))
    else:
        print(f"Warning: {circuit.circuit_id} has no shared pairs for connectivity yes question")
    
    # Add 1 no if available
    if unshared_pairs:
        c1, c2 = rng.choice(unshared_pairs)
        questions.append(Question(
            question_id=f"{circuit.circuit_id}_connectivity_no_0",
            image_file="",
            qtype="connectivity",
            text=f"Do components {c1.tag} and {c2.tag} share a node?",
            choices=["Yes", "No"]
        ))
    else:
        print(f"Warning: {circuit.circuit_id} has no unshared pairs for connectivity no question")
    
    # 5. Series/parallel with tracker quota balancing
    # Enumerate all pairs and classify
    series_pairs = []
    parallel_pairs = []
    neither_pairs = []
    
    for i, c1 in enumerate(components):
        for c2 in components[i+1:]:
            if c1.tag == c2.tag:
                continue
            rel = relation(c1, c2, circuit)
            if rel == "series":
                series_pairs.append((c1, c2))
            elif rel == "parallel":
                parallel_pairs.append((c1, c2))
            else:
                neither_pairs.append((c1, c2))
    
    # Choose pair from most under-represented class available in this circuit
    available = []
    if series_pairs:
        available.append(("series", series_pairs, tracker.get("series")))
    if parallel_pairs:
        available.append(("parallel", parallel_pairs, tracker.get("parallel")))
    if neither_pairs:
        available.append(("neither", neither_pairs, tracker.get("neither")))
    
    if available:
        # Sort by current quota (ascending) to pick the most under-represented
        available.sort(key=lambda x: x[2])
        chosen_class, pairs, _ = available[0]
        c1, c2 = rng.choice(pairs)
        
        # Update tracker quota
        tracker.increment(chosen_class)
        
        questions.append(Question(
            question_id=f"{circuit.circuit_id}_series_parallel_0",
            image_file="",
            qtype="series_parallel",
            text=f"What is the relationship between components {c1.tag} and {c2.tag}?",
            choices=["Series", "Parallel", "Neither"]
        ))
    
    return questions
