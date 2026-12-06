#!/usr/bin/env python
"""Find a circuit that passes gate validation."""

import sys
sys.path.insert(0, 'src')

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.gate import gate

for seed in range(100):
    for difficulty in ["easy", "medium", "hard"]:
        circuit = generate_circuit(seed, difficulty)
        spec = layout(circuit)
        
        if len(spec.dots) == 0:
            continue
        
        png_bytes = render(spec)
        result = gate(circuit, spec, png_bytes)
        
        if result['passed']:
            print(f"Found valid circuit: seed={seed}, difficulty={difficulty}, dots={len(spec.dots)}")
            break
    else:
        continue
    break
else:
    print("No valid circuits found in first 100 seeds across all difficulties")
