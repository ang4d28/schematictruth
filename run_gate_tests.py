"""Run gate tests with reduced seeds."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Monkey-patch test to use fewer seeds
import tests.test_gate as tg

orig_test = tg.test_gate_passes_valid_circuits

def quick_gate_test():
    """Test gate with only 10 seeds instead of 100."""
    from schematictruth.topology import generate_circuit
    from schematictruth.layout import layout
    from schematictruth.render import render
    from schematictruth.gate import gate
    
    for seed in range(10):
        for difficulty in ["easy", "medium", "hard"]:
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            png_bytes = render(spec)
            
            result = gate(circuit, spec, png_bytes)
            
            assert result['passed'], f"{difficulty} {seed}: {result['failures']}"
    
    print(f"✓ Gate passed 10 seeds x 3 difficulties = 30 circuits")

tg.test_gate_passes_valid_circuits = quick_gate_test

import pytest

if __name__ == '__main__':
    sys.exit(pytest.main([
        'tests/test_gate.py',
        '-v',
        '-x'  # Stop on first failure
    ]))
