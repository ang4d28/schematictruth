"""Debug bridge layout connectivity."""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.verify_geometry import verify_geometry

# Generate hard seed 0
circuit = generate_circuit(seed=0, difficulty="hard")
spec = layout(circuit)

print("Circuit components:")
for i, comp in enumerate(circuit.components):
    print(f"  {i}. {comp.tag}: {comp.type.value} between {comp.n1} and {comp.n2}")
print()

print("Pin positions:")
for pin, pos in sorted(spec.pins.items()):
    print(f"  {pin}: {pos}")
print()

print("Unique pin positions:")
unique_positions = {}
for pin, pos in spec.pins.items():
    if pos not in unique_positions:
        unique_positions[pos] = []
    unique_positions[pos].append(pin)
for pos, pins in sorted(unique_positions.items()):
    print(f"  {pos}: {pins}")
print()

print("Segments:")
for i, seg in enumerate(spec.segments):
    print(f"  {i}. {seg[0]} -> {seg[1]}")
print()

# Check if all segments connect to pins or other segments
print("Segment connectivity check:")
all_points = set()
for seg in spec.segments:
    all_points.add(seg[0])
    all_points.add(seg[1])

pin_positions = set(spec.pins.values())
print(f"  Total unique points in segments: {len(all_points)}")
print(f"  Points that are pins: {len(all_points & pin_positions)}")
print(f"  Points that are NOT pins:")
for pt in sorted(all_points - pin_positions):
    print(f"    {pt}")
print()

print("Dots:")
for dot in spec.dots:
    print(f"  {dot}")
print()

# Check geometry
pin_to_net = verify_geometry(spec)
print("Pin-to-net mapping (from geometry):")
for pin, net in sorted(pin_to_net.items()):
    print(f"  {pin} -> net {net}")
print()

# Check which pins share nodes in circuit
print("Circuit connectivity (expected):")
nodes_to_pins = {}
for comp in circuit.components:
    for node in [comp.n1, comp.n2]:
        if node not in nodes_to_pins:
            nodes_to_pins[node] = []
        nodes_to_pins[node].append(node)  # All components map to node names

for node in sorted(nodes_to_pins.keys()):
    print(f"  {node}: should all be in same net")
