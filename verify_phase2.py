"""Verify phase 2 requirements manually."""
import io
from PIL import Image
from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render

print("Testing Phase 2 requirements...")

# Test 1: Coordinates on grid (10 seeds)
print("\n1. Testing coordinates on grid...")
for seed in range(10):
    for diff in ["easy", "medium", "hard"]:
        circuit = generate_circuit(seed, diff)
        spec = layout(circuit)
        
        for node, pos in spec.pins.items():
            assert pos[0] % spec.grid == 0, f"Pin {node} x not on grid"
            assert pos[1] % spec.grid == 0, f"Pin {node} y not on grid"
        
        for seg in spec.segments:
            for point in seg:
                assert point[0] % spec.grid == 0, f"Segment point x not on grid"
                assert point[1] % spec.grid == 0, f"Segment point y not on grid"

print("✓ All coordinates on grid")

# Test 2: No overlapping bounding boxes (10 seeds)
print("\n2. Testing no overlapping bounding boxes...")
for seed in range(10):
    for diff in ["easy", "medium", "hard"]:
        circuit = generate_circuit(seed, diff)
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
                        raise AssertionError(f"{diff} {seed}: symbols {i} and {j} overlap")

print("✓ No overlapping bounding boxes")

# Test 3: Byte-identical renders (5 seeds)
print("\n3. Testing byte-identical renders...")
for seed in range(5):
    for diff in ["easy", "medium", "hard"]:
        circuit = generate_circuit(seed, diff)
        spec = layout(circuit)
        
        bytes1 = render(spec)
        bytes2 = render(spec)
        
        assert bytes1 == bytes2, f"{diff} {seed}: renders not identical"

print("✓ Renders are byte-identical")

# Test 4: PNG has no text chunks (5 seeds)
print("\n4. Testing PNG has no text chunks...")
for seed in range(5):
    for diff in ["easy", "medium", "hard"]:
        circuit = generate_circuit(seed, diff)
        spec = layout(circuit)
        png_bytes = render(spec)
        
        img = Image.open(io.BytesIO(png_bytes))
        info = img.info
        text_keys = ['tEXt', 'zTXt', 'iTXt', 'Comment', 'Software', 'Author']
        
        for key in text_keys:
            assert key not in info, f"{diff} {seed}: PNG has text chunk {key}"

print("✓ PNGs have no text chunks")

# Test 5: Valid PNG output (5 seeds)
print("\n5. Testing valid PNG output...")
for seed in range(5):
    for diff in ["easy", "medium", "hard"]:
        circuit = generate_circuit(seed, diff)
        spec = layout(circuit)
        png_bytes = render(spec)
        
        img = Image.open(io.BytesIO(png_bytes))
        assert img.format == 'PNG'
        assert img.size[0] > 0
        assert img.size[1] > 0

print("✓ All PNGs are valid")

# Test 6: Deterministic across runs
print("\n6. Testing deterministic across runs...")
seed = 42
circuit1 = generate_circuit(seed, "medium")
spec1 = layout(circuit1)
bytes1 = render(spec1)

circuit2 = generate_circuit(seed, "medium")
spec2 = layout(circuit2)
bytes2 = render(spec2)

assert bytes1 == bytes2, "Not deterministic across runs"
print("✓ Deterministic across runs")

print("\n" + "="*50)
print("All Phase 2 requirements verified!")
print("="*50)
