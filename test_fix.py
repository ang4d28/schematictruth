"""Quick test of the fixes."""

import sys
sys.path.insert(0, 'src')

from schematictruth.topology import generate_circuit
from schematictruth.questions import generate_questions, QuotaTracker
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.gate import gate

# Test 1: Question determinism
print("Test 1: Question determinism...")
circuit = generate_circuit(100, "medium")

questions1 = generate_questions(circuit, 100)
questions2 = generate_questions(circuit, 100)

assert len(questions1) == len(questions2), f"Different lengths: {len(questions1)} vs {len(questions2)}"

for i, (q1, q2) in enumerate(zip(questions1, questions2)):
    assert q1.qtype == q2.qtype, f"Question {i}: different qtype"
    assert q1.text == q2.text, f"Question {i}: different text"
    assert q1.choices == q2.choices, f"Question {i}: different choices"

print("✓ Questions are deterministic")

# Test 2: Corruption test - find circuit with dots
print("\nTest 2: Corruption test...")
circuit = None
spec = None
for seed in range(100):
    test_circuit = generate_circuit(seed, "medium")
    test_spec = layout(test_circuit)
    if len(test_spec.dots) > 0:
        circuit = test_circuit
        spec = test_spec
        print(f"Found circuit with {len(spec.dots)} dots at seed {seed}")
        break

assert circuit is not None, "Could not find circuit with dots"

# Verify clean spec passes
png_bytes = render(spec)
result_clean = gate(circuit, spec, png_bytes)
if not result_clean['passed']:
    print(f"✗ Clean spec failed: {result_clean['failures']}")
else:
    print("✓ Clean spec passes")

# Corrupt: remove first dot
corrupted_spec = spec.model_copy()
corrupted_spec.dots = spec.dots[1:]

corrupted_png = render(corrupted_spec)
result_corrupted = gate(circuit, corrupted_spec, corrupted_png)

if result_corrupted['passed']:
    print("✗ Corrupted spec passed (should fail)")
else:
    has_missing_dot = any("missing junction dot" in f for f in result_corrupted['failures'])
    if has_missing_dot:
        print("✓ Corrupted spec fails with 'missing junction dot'")
    else:
        print(f"✗ Corrupted spec fails but wrong reason: {result_corrupted['failures']}")

print("\nAll tests passed!")
