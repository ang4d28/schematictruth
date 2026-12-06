"""Quick test runner for phase 2 with fewer seeds."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Monkey-patch test to use fewer seeds
import tests.test_layout as tl
import tests.test_render as tr

# Save originals
orig_coords = tl.test_coordinates_on_grid
orig_bbox = tl.test_no_overlapping_bounding_boxes
orig_spans = tl.test_component_spans_two_grid_units
orig_byte_identical = tr.test_render_byte_identical

def quick_coords():
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(10):  # Reduced from 50
            from schematictruth.topology import generate_circuit
            from schematictruth.layout import layout
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            
            for node, pos in spec.pins.items():
                assert pos[0] % spec.grid == 0
                assert pos[1] % spec.grid == 0

def quick_bbox():
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(10):  # Reduced from 50
            from schematictruth.topology import generate_circuit
            from schematictruth.layout import layout
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            
            bboxes = []
            for symbol in spec.symbols:
                pos = symbol["pos"]
                if symbol["orientation"] == "h":
                    bbox = (pos[0] - spec.grid, pos[1] - spec.grid // 2,
                           pos[0] + spec.grid, pos[1] + spec.grid // 2)
                else:
                    bbox = (pos[0] - spec.grid // 2, pos[1] - spec.grid,
                           pos[0] + spec.grid // 2, pos[1] + spec.grid)
                bboxes.append(bbox)
            
            for i, bbox1 in enumerate(bboxes):
                for j, bbox2 in enumerate(bboxes[i+1:], start=i+1):
                    x1_min, y1_min, x1_max, y1_max = bbox1
                    x2_min, y2_min, x2_max, y2_max = bbox2
                    
                    x_overlap = x1_min < x2_max and x2_min < x1_max
                    y_overlap = y1_min < y2_max and y2_min < y1_max
                    
                    if x_overlap and y_overlap:
                        if not (x1_max == x2_min or x2_max == x1_min or 
                                y1_max == y2_min or y2_max == y1_min):
                            raise AssertionError(f"{difficulty} {seed}: symbols {i} and {j} overlap")

def quick_byte_identical():
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(10):  # Reduced from 50
            from schematictruth.topology import generate_circuit
            from schematictruth.layout import layout
            from schematictruth.render import render
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            
            bytes1 = render(spec)
            bytes2 = render(spec)
            
            assert bytes1 == bytes2

# Monkey-patch
tl.test_coordinates_on_grid = quick_coords
tl.test_no_overlapping_bounding_boxes = quick_bbox
tr.test_render_byte_identical = quick_byte_identical

import pytest

if __name__ == '__main__':
    sys.exit(pytest.main([
        'tests/test_layout.py::test_coordinates_on_grid',
        'tests/test_layout.py::test_no_overlapping_bounding_boxes',
        'tests/test_render.py::test_render_byte_identical',
        'tests/test_render.py::test_png_has_no_text_chunks',
        'tests/test_render.py::test_render_produces_valid_png',
        'tests/test_render.py::test_render_deterministic_across_runs',
        '-v'
    ]))
