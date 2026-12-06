"""Fast gate sweep for first 10 seeds."""

import sys
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.gate import gate


def main():
    """Run gate on seeds 0-9 for all difficulties."""
    failures = []
    
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(10):
            circuit = generate_circuit(seed=seed, difficulty=difficulty)
            spec = layout(circuit)
            png_bytes = render(spec)
            
            result = gate(circuit, spec, png_bytes)
            if not result['passed']:
                failures.append({
                    'seed': seed,
                    'difficulty': difficulty,
                    'family': circuit.family,
                    'message': result['failures'][0] if result['failures'] else "unknown"
                })
    
    # Print summary
    print(f"\nTotal failures: {len(failures)} / 30")
    
    if failures:
        print("\nFailures:")
        for f in failures:
            print(f"  seed={f['seed']} difficulty={f['difficulty']} family={f['family']}")
            print(f"    {f['message']}")
    else:
        print("\nAll tests passed!")


if __name__ == "__main__":
    main()
