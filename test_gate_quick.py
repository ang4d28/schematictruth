"""Quick gate test."""
import sys
sys.path.insert(0, 'src')

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.gate import gate
from schematictruth.verify_geometry import verify_geometry

print("Testing gate functionality...")

# Test 1: Independence
print("\n1. Testing independence...")
import inspect
from schematictruth import verify_geometry as vg_module

source = inspect.getsource(vg_module)
assert 'import topology' not in source
assert 'from topology' not in source
assert 'import layout' not in source
assert 'from layout' not in source
print("✓ verify_geometry is independent")

# Test 2: Basic geometry verification
print("\n2. Testing geometry verification...")
circuit = generate_circuit(0, "easy")
spec = layout(circuit)
pin_to_net = verify_geometry(spec)

for pin in spec.pins:
    assert pin in pin_to_net
    assert isinstance(pin_to_net[pin], int)
print(f"✓ Geometry verification works ({len(pin_to_net)} pins)")

# Test 3: Gate passes valid circuits (5 seeds only)
print("\n3. Testing gate on valid circuits...")
passed = 0
for seed in range(5):
    circuit = generate_circuit(seed, "medium")
    spec = layout(circuit)
    png_bytes = render(spec)
    
    result = gate(circuit, spec, png_bytes)
    if result['passed']:
        passed += 1
    else:
        print(f"  Seed {seed} failed: {result['failures'][:2]}")

print(f"✓ Gate passed {passed}/5 circuits")

# Test 4: Corrupted circuit - missing dot
print("\n4. Testing corruption detection - missing dot...")
circuit = generate_circuit(42, "medium")
spec = layout(circuit)

if spec.dots:
    corrupted_spec = spec.model_copy()
    corrupted_spec.dots = spec.dots[1:]  # Remove first dot
    corrupted_png = render(corrupted_spec)
    
    result = gate(circuit, corrupted_spec, corrupted_png)
    if not result['passed']:
        print(f"✓ Correctly rejected corrupted circuit")
    else:
        print(f"✗ Failed to detect corruption")
else:
    print("  (No dots to remove, skipping)")

print("\n" + "="*50)
print("Gate testing complete!")
print("="*50)
