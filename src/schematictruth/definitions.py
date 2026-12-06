"""Component and node relationship definitions per steering rules."""

from schematictruth.schema import CircuitGraph, Component


def nodes_of(component: Component) -> set[str]:
    """Return the set of nodes connected to a component."""
    return {component.n1, component.n2}


def degree(node: str, circuit: CircuitGraph) -> int:
    """Return node degree: number of component terminals attached to the node."""
    count = 0
    for comp in circuit.components:
        if comp.n1 == node:
            count += 1
        if comp.n2 == node:
            count += 1
    return count


def shares_node(x: Component, y: Component) -> bool:
    """Return True if X and Y have at least one node in common."""
    return bool(nodes_of(x) & nodes_of(y))


def parallel(x: Component, y: Component) -> bool:
    """Return True if X and Y have the same two nodes."""
    return nodes_of(x) == nodes_of(y) and len(nodes_of(x)) == 2


def series(x: Component, y: Component, circuit: CircuitGraph) -> bool:
    """
    Return True if X and Y are in series:
    - Not parallel
    - Share exactly one node
    - That shared node has degree 2
    """
    if parallel(x, y):
        return False
    
    shared = nodes_of(x) & nodes_of(y)
    if len(shared) != 1:
        return False
    
    shared_node = next(iter(shared))
    return degree(shared_node, circuit) == 2


def relation(x: Component, y: Component, circuit: CircuitGraph) -> str:
    """
    Return relationship between X and Y: "parallel", "series", or "neither".
    Check parallel first, then series.
    """
    if parallel(x, y):
        return "parallel"
    if series(x, y, circuit):
        return "series"
    return "neither"
