"""Simple test of hard seed 0."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.gate import gate

print("Generating circuit...")
circuit = generate_circuit(seed=0, difficulty="hard")
print(f"Circuit: {len(circuit.components)} components, family={circuit.family}")

print("Creating layout...")
spec = layout(circuit)
print(f"Layout: {spec.canvas_w}x{spec.canvas_h}, {len(spec.segments)} segments")

print("Rendering...")
png_bytes = render(spec)
print(f"Rendered: {len(png_bytes)} bytes")

print("Running gate...")
try:
    result = gate(circuit, spec, png_bytes)
    if result['passed']:
        print("PASS")
    else:
        print(f"FAIL: {result['failures']}")
except Exception as e:
    print(f"ERROR: {e}")
