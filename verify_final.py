"""Final verification - minimal tests."""
import sys
sys.path.insert(0, 'src')

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render
from PIL import Image
import io

print("Running final verification...")

# Test a few seeds only
for seed in [0, 1, 42]:
    for diff in ["easy", "medium", "hard"]:
        circuit = generate_circuit(seed, diff)
        spec = layout(circuit)
        png_bytes = render(spec)
        
        # Check it's valid PNG
        img = Image.open(io.BytesIO(png_bytes))
        assert img.format == 'PNG'
        
        # Check determinism
        png_bytes2 = render(spec)
        assert png_bytes == png_bytes2
        
        print(f"✓ {diff:6s} seed {seed:3d}: {len(png_bytes):6d} bytes")

print("\nAll checks passed!")
print(f"\nDemo files in demo_out/:")
import os
for f in os.listdir('demo_out'):
    size = os.path.getsize(os.path.join('demo_out', f))
    print(f"  {f}: {size} bytes")
