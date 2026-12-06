"""Simple standalone test."""
import sys
sys.path.insert(0, 'src')

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render

# Test basic workflow
circuit = generate_circuit(42, "medium")
print(f"Generated circuit: {circuit.circuit_id}, family: {circuit.family}")

spec = layout(circuit)
print(f"Layout complete: {spec.canvas_w}x{spec.canvas_h}")

png_bytes = render(spec)
print(f"Rendered PNG: {len(png_bytes)} bytes")

# Test determinism
circuit2 = generate_circuit(42, "medium")
spec2 = layout(circuit2)
png_bytes2 = render(spec2)

if png_bytes == png_bytes2:
    print("✓ Deterministic rendering verified")
else:
    print("✗ Rendering not deterministic!")
    sys.exit(1)

print("\nAll basic tests passed!")
