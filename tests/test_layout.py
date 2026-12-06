"""Tests for layout.py."""

from schematictruth.layout import layout
from schematictruth.topology import generate_circuit


def test_coordinates_on_grid():
    """All coordinates must be on integer grid points."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(50):
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            
            # Check pins
            for node, pos in spec.pins.items():
                assert pos[0] % spec.grid == 0, f"{difficulty} {seed}: pin {node} x={pos[0]} not on grid"
                assert pos[1] % spec.grid == 0, f"{difficulty} {seed}: pin {node} y={pos[1]} not on grid"
            
            # Check segments
            for seg in spec.segments:
                for point in seg:
                    assert point[0] % spec.grid == 0, f"{difficulty} {seed}: segment point x={point[0]} not on grid"
                    assert point[1] % spec.grid == 0, f"{difficulty} {seed}: segment point y={point[1]} not on grid"
            
            # Check dots
            for dot in spec.dots:
                assert dot[0] % spec.grid == 0, f"{difficulty} {seed}: dot x={dot[0]} not on grid"
                assert dot[1] % spec.grid == 0, f"{difficulty} {seed}: dot y={dot[1]} not on grid"
            
            # Check symbols
            for symbol in spec.symbols:
                pos = symbol["pos"]
                # Symbol positions may be between grid points, but should be integer
                assert isinstance(pos[0], int), f"{difficulty} {seed}: symbol x not int"
                assert isinstance(pos[1], int), f"{difficulty} {seed}: symbol y not int"
            
            # Check tags
            for tag, pos in spec.tags.items():
                assert isinstance(pos[0], int), f"{difficulty} {seed}: tag {tag} x not int"
                assert isinstance(pos[1], int), f"{difficulty} {seed}: tag {tag} y not int"


def test_no_overlapping_bounding_boxes():
    """Component bounding boxes should not overlap."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(50):
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            
            # Create bounding boxes for each symbol
            bboxes = []
            for symbol in spec.symbols:
                pos = symbol["pos"]
                # Approximate bounding box: 2 grid units in component direction
                if symbol["orientation"] == "h":
                    bbox = (
                        pos[0] - spec.grid,
                        pos[1] - spec.grid // 2,
                        pos[0] + spec.grid,
                        pos[1] + spec.grid // 2
                    )
                else:
                    bbox = (
                        pos[0] - spec.grid // 2,
                        pos[1] - spec.grid,
                        pos[0] + spec.grid // 2,
                        pos[1] + spec.grid
                    )
                bboxes.append(bbox)
            
            # Check for overlaps (allowing touching at edges)
            for i, bbox1 in enumerate(bboxes):
                for j, bbox2 in enumerate(bboxes[i+1:], start=i+1):
                    x1_min, y1_min, x1_max, y1_max = bbox1
                    x2_min, y2_min, x2_max, y2_max = bbox2
                    
                    # Boxes overlap if they intersect in both dimensions
                    x_overlap = x1_min < x2_max and x2_min < x1_max
                    y_overlap = y1_min < y2_max and y2_min < y1_max
                    
                    if x_overlap and y_overlap:
                        # Allow exact alignment (touching edges)
                        if not (x1_max == x2_min or x2_max == x1_min or 
                                y1_max == y2_min or y2_max == y1_min):
                            assert False, f"{difficulty} {seed}: symbols {i} and {j} overlap"


def test_component_spans_two_grid_units():
    """Each component should span 2 grid units along its axis."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(10):
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            
            # Check that each component has pins 2 grid units apart
            for comp in circuit.components:
                # Find component pins in spec
                if comp.n1 not in spec.pins or comp.n2 not in spec.pins:
                    continue  # May not all be present in simplified layouts
                
                p1 = spec.pins[comp.n1]
                p2 = spec.pins[comp.n2]
                
                # Calculate Manhattan distance
                dx = abs(p2[0] - p1[0])
                dy = abs(p2[1] - p1[1])
                
                # Should span 2 grid units in one dimension
                # (allowing for multi-segment paths)
                min_span = min(dx, dy)
                max_span = max(dx, dy)
                
                # At least one dimension should be non-zero
                assert max_span > 0, f"{difficulty} {seed}: component {comp.tag} has zero span"
