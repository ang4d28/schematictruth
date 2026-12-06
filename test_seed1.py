"""Debug seed 1 easy."""
import sys
sys.path.insert(0, 'src')

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout

circuit = generate_circuit(1, "easy")
spec = layout(circuit)

print(f"Circuit: {circuit.circuit_id}, family: {circuit.family}")
print(f"Components: {len(circuit.components)}")

for comp in circuit.components:
    print(f"  {comp.tag}: {comp.type.value} {comp.n1}-{comp.n2}")

print(f"\nSymbols: {len(spec.symbols)}")

# Check bounding boxes
bboxes = []
for i, symbol in enumerate(spec.symbols):
    pos = symbol["pos"]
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
    print(f"Symbol {i}: {symbol['type']} {symbol['orientation']} at {pos}, bbox {bbox}")

# Check overlaps
for i, bbox1 in enumerate(bboxes):
    for j, bbox2 in enumerate(bboxes[i+1:], start=i+1):
        x1_min, y1_min, x1_max, y1_max = bbox1
        x2_min, y2_min, x2_max, y2_max = bbox2
        
        x_overlap = x1_min < x2_max and x2_min < x1_max
        y_overlap = y1_min < y2_max and y2_min < y1_max
        
        if x_overlap and y_overlap:
            if not (x1_max == x2_min or x2_max == x1_min or 
                    y1_max == y2_min or y2_max == y1_min):
                print(f"✗ OVERLAP between symbols {i} and {j}")
                print(f"  {i}: {bbox1}")
                print(f"  {j}: {bbox2}")
