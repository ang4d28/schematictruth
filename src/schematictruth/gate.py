"""Gating checks before exposing images."""

import json
from collections import Counter
from pathlib import Path

from schematictruth.definitions import degree
from schematictruth.schema import CircuitGraph, DrawingSpec
from schematictruth.verify_geometry import verify_geometry
from schematictruth.verify_raster import verify_raster


def _get_circuit_partition(circuit: CircuitGraph) -> dict[str, int]:
    """
    Get node partition from CircuitGraph.
    Two nodes are in the same partition if connected by a component.
    """
    # Use union-find on nodes
    from schematictruth.verify_geometry import UnionFind
    
    uf = UnionFind()
    
    # Connect nodes through components
    for comp in circuit.components:
        uf.union(comp.n1, comp.n2)
    
    # Get partition
    partition = {}
    unique_nets = {}
    next_id = 0
    
    for comp in circuit.components:
        for node in [comp.n1, comp.n2]:
            if node not in partition:
                root = uf.find(node)
                if root not in unique_nets:
                    unique_nets[root] = next_id
                    next_id += 1
                partition[node] = unique_nets[root]
    
    return partition


Point = tuple[int, int]


def _in_segment_interior(point: Point, seg: tuple[Point, Point]) -> bool:
    """True if point lies strictly inside an axis-aligned segment (not at its ends)."""
    (x1, y1), (x2, y2) = seg
    x, y = point
    if x1 == x2 and x == x1:
        return min(y1, y2) < y < max(y1, y2)
    if y1 == y2 and y == y1:
        return min(x1, x2) < x < max(x1, x2)
    return False


def junction_points(segments) -> set[Point]:
    """
    Grid points that require a junction dot, computed from segments alone.

    A point is a junction if 3 or more segment endpoints meet there, or if a
    segment endpoint lies on the interior of another segment (T-junction).
    """
    segs = [(tuple(p1), tuple(p2)) for p1, p2 in segments]
    endpoint_counts: Counter[Point] = Counter()
    for p1, p2 in segs:
        endpoint_counts[p1] += 1
        endpoint_counts[p2] += 1

    junctions = {p for p, count in endpoint_counts.items() if count >= 3}
    for point in endpoint_counts:
        if any(_in_segment_interior(point, seg) for seg in segs):
            junctions.add(point)
    return junctions


def check_junction_dots(spec: DrawingSpec) -> list[str]:
    """Junction-dot invariant: dots == junction_points(segments)."""
    required = junction_points(spec.segments)
    dots = {tuple(d) for d in spec.dots}
    failures = [f"missing junction dot at ({x},{y})" for x, y in sorted(required - dots)]
    failures += [f"dot at ({x},{y}) not on a junction" for x, y in sorted(dots - required)]
    return failures


def check_symbol_tags(circuit: CircuitGraph, spec: DrawingSpec) -> list[str]:
    """
    Symbol/tag invariant:
    - every symbol names a circuit component via its "tag" key, at most once
    - every component has exactly one symbol, drawn with the component's type
    - every component has a tag label, and that label is strictly closer to
      its own symbol than to any other symbol
    """
    failures = []
    comp_by_tag = {c.tag: c for c in circuit.components}
    symbol_of: dict[str, int] = {}

    for i, sym in enumerate(spec.symbols):
        tag = sym.get("tag")
        if tag is None:
            failures.append(f"Symbol {i} has no tag")
            continue
        comp = comp_by_tag.get(tag)
        if comp is None:
            failures.append(f"Symbol {i} tag {tag} is not a circuit component")
            continue
        if tag in symbol_of:
            failures.append(f"Tag {tag} used by symbols {symbol_of[tag]} and {i}")
            continue
        symbol_of[tag] = i
        if sym["type"] != comp.type.value:
            failures.append(
                f"Symbol for {tag} drawn as {sym['type']} but component is {comp.type.value}"
            )

    for comp in circuit.components:
        if comp.tag not in symbol_of:
            failures.append(f"Component {comp.tag} has no symbol")
        if comp.tag not in spec.tags:
            failures.append(f"Component {comp.tag} has no tag label")

    def dist2(a, b) -> int:
        return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2

    for tag in sorted(spec.tags):
        pos = spec.tags[tag]
        if tag not in symbol_of:
            failures.append(f"Tag label {tag} has no symbol")
            continue
        own_idx = symbol_of[tag]
        own_d = dist2(pos, spec.symbols[own_idx]["pos"])
        if any(
            j != own_idx and dist2(pos, sym["pos"]) <= own_d
            for j, sym in enumerate(spec.symbols)
        ):
            failures.append(f"Tag {tag} at ({pos[0]},{pos[1]}) is not next to its symbol")

    return failures


def gate(circuit: CircuitGraph, spec: DrawingSpec, png_bytes: bytes) -> dict:
    """
    Run all gating checks.
    
    Returns dict with:
    - 'passed': bool
    - 'failures': list of failure reasons
    """
    failures = []
    
    # Check 1: Basic invariants
    # Every node has degree >= 2
    nodes = set()
    for comp in circuit.components:
        nodes.add(comp.n1)
        nodes.add(comp.n2)
    
    for node in nodes:
        deg = degree(node, circuit)
        if deg < 2:
            failures.append(f"Node {node} has degree {deg} < 2")
    
    # Check: All segments are axis-aligned and on grid points
    for seg_idx, seg in enumerate(spec.segments):
        p1, p2 = seg
        x1, y1 = p1
        x2, y2 = p2
        
        # Check grid alignment
        if x1 % spec.grid != 0 or y1 % spec.grid != 0 or x2 % spec.grid != 0 or y2 % spec.grid != 0:
            failures.append(f"Segment {seg_idx} {seg} not on grid points (grid={spec.grid})")
        
        # Check axis-aligned
        if x1 != x2 and y1 != y2:
            failures.append(f"Segment {seg_idx} {seg} is not axis-aligned")
    
    # Check: Symbol bounding boxes do not overlap
    for i, sym1 in enumerate(spec.symbols):
        pos1 = sym1["pos"]
        if sym1["orientation"] == "h":
            bbox1 = (pos1[0] - spec.grid, pos1[1] - spec.grid // 2,
                    pos1[0] + spec.grid, pos1[1] + spec.grid // 2)
        else:
            bbox1 = (pos1[0] - spec.grid // 2, pos1[1] - spec.grid,
                    pos1[0] + spec.grid // 2, pos1[1] + spec.grid)
        
        for j in range(i + 1, len(spec.symbols)):
            sym2 = spec.symbols[j]
            pos2 = sym2["pos"]
            if sym2["orientation"] == "h":
                bbox2 = (pos2[0] - spec.grid, pos2[1] - spec.grid // 2,
                        pos2[0] + spec.grid, pos2[1] + spec.grid // 2)
            else:
                bbox2 = (pos2[0] - spec.grid // 2, pos2[1] - spec.grid,
                        pos2[0] + spec.grid // 2, pos2[1] + spec.grid)
            
            x1_min, y1_min, x1_max, y1_max = bbox1
            x2_min, y2_min, x2_max, y2_max = bbox2
            
            # Check for overlap (not just touching)
            x_overlap = x1_min < x2_max and x2_min < x1_max
            y_overlap = y1_min < y2_max and y2_min < y1_max
            
            if x_overlap and y_overlap:
                # Allow exact edge alignment (touching)
                if not (x1_max == x2_min or x2_max == x1_min or y1_max == y2_min or y2_max == y1_min):
                    failures.append(f"Symbol overlap: symbols {i} and {j} at {pos1} and {pos2}")
    
    # Check: every T-junction/fork has a dot, and every dot is on one.
    # Derived from spec.segments only; spec.dots is what gets checked.
    failures.extend(check_junction_dots(spec))

    # Check: each symbol is tagged, drawn as its component's type, and
    # each tag label sits next to its own symbol.
    failures.extend(check_symbol_tags(circuit, spec))

    # Check 2: Geometry partition matches circuit partition
    circuit_partition = _get_circuit_partition(circuit)
    geometry_partition = verify_geometry(spec)
    
    # Check all pins are present
    circuit_nodes = set(circuit_partition.keys())
    geometry_nodes = set(geometry_partition.keys())
    
    if circuit_nodes != geometry_nodes:
        missing = circuit_nodes - geometry_nodes
        extra = geometry_nodes - circuit_nodes
        if missing:
            failures.append(f"Circuit nodes missing from geometry: {missing}")
        if extra:
            failures.append(f"Extra nodes in geometry: {extra}")
    
    # Check partitions match
    # Build equivalence classes for each partition
    circuit_classes = {}
    for node, net_id in circuit_partition.items():
        if net_id not in circuit_classes:
            circuit_classes[net_id] = set()
        circuit_classes[net_id].add(node)
    
    geometry_classes = {}
    for node, net_id in geometry_partition.items():
        if net_id not in geometry_classes:
            geometry_classes[net_id] = set()
        geometry_classes[net_id].add(node)
    
    # Check if partitions are equivalent
    circuit_sets = [frozenset(s) for s in circuit_classes.values()]
    geometry_sets = [frozenset(s) for s in geometry_classes.values()]
    
    if set(circuit_sets) != set(geometry_sets):
        failures.append(f"Geometry partition {geometry_sets} != circuit partition {circuit_sets}")
    
    # Check 3: Raster verification
    raster_result = verify_raster(png_bytes, spec)
    if not raster_result['passed']:
        failures.extend(raster_result['failures'])
    
    return {
        'passed': len(failures) == 0,
        'failures': failures,
        'circuit_id': circuit.circuit_id
    }


def log_gate_failure(result: dict, log_path: str = "results/gate_log.jsonl"):
    """Append gate failure to log file."""
    if not result['passed']:
        log_file = Path(log_path)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        with log_file.open('a') as f:
            json.dump(result, f)
            f.write('\n')
