"""Quick test of generation pipeline."""
import sys
sys.path.insert(0, 'src')

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.gate import gate
from schematictruth.questions import generate_questions
from schematictruth.solver import solve

print("Testing generation pipeline...")

# Generate a circuit
circuit = generate_circuit(42, "medium")
print(f"✓ Generated circuit: {circuit.circuit_id}")

# Layout
spec = layout(circuit)
print(f"✓ Layout: {spec.canvas_w}x{spec.canvas_h}")

# Render
png_bytes = render(spec)
print(f"✓ Rendered: {len(png_bytes)} bytes")

# Gate
gate_result = gate(circuit, spec, png_bytes)
print(f"✓ Gate: {'PASS' if gate_result['passed'] else 'FAIL'}")
if not gate_result['passed']:
    print(f"  Failures: {gate_result['failures']}")

# Questions
questions = generate_questions(circuit, 42)
print(f"✓ Generated {len(questions)} questions")

for q in questions:
    print(f"  - {q.qtype}: {q.text[:50]}...")

# Solve
print("\nTesting solver...")
for q in questions:
    answer = solve(circuit, q)
    print(f"  {q.qtype}: {answer.answer}")
    
    # Verify answer is in choices
    if q.choices and answer.answer not in q.choices:
        print(f"    ✗ Answer not in choices!")
    else:
        print(f"    ✓")

print("\n" + "="*50)
print("Pipeline test complete!")
print("="*50)
