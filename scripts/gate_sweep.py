"""Sweep gate tests across seeds and difficulties."""

import sys
from pathlib import Path
from collections import defaultdict

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.gate import gate


def main():
    """Run gate on seeds 0-99 for all difficulties."""
    failures = []
    
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(100):
            circuit = generate_circuit(seed=seed, difficulty=difficulty)
            spec = layout(circuit)
            png_bytes = render(spec)
            
            result = gate(circuit, spec, png_bytes)
            
            status = "PASS" if result['passed'] else "FAIL"
            print(f"{circuit.family:20s} {difficulty:8s} seed={seed:3d} {status}")
            
            if not result['passed']:
                failures.append({
                    'seed': seed,
                    'difficulty': difficulty,
                    'family': circuit.family,
                    'failures': result['failures']
                })
    
    # Write summary to file
    output_path = Path("results/gate_sweep.txt")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with output_path.open('w') as f:
        f.write(f"Gate Sweep Summary (seeds 0-99, all difficulties)\n")
        f.write(f"=" * 60 + "\n\n")
        f.write(f"Total failures: {len(failures)} / 300\n\n")
        
        # By family
        by_family = defaultdict(int)
        for fail in failures:
            by_family[fail['family']] += 1
        
        f.write("Failures by family:\n")
        for family in sorted(by_family.keys()):
            f.write(f"  {family:20s}: {by_family[family]:3d}\n")
        f.write("\n")
        
        # By difficulty
        by_difficulty = defaultdict(int)
        for fail in failures:
            by_difficulty[fail['difficulty']] += 1
        
        f.write("Failures by difficulty:\n")
        for diff in ["easy", "medium", "hard"]:
            count = by_difficulty[diff]
            f.write(f"  {diff:8s}: {count:3d}\n")
        f.write("\n")
        
        # By failure message
        by_message = defaultdict(int)
        for fail in failures:
            # Get first failure message
            msg = fail['failures'][0] if fail['failures'] else "unknown"
            by_message[msg] += 1
        
        f.write("Failures by message:\n")
        for msg in sorted(by_message.keys(), key=lambda x: by_message[x], reverse=True):
            f.write(f"  {by_message[msg]:3d}  {msg}\n")
        f.write("\n")
        
        # Detail first 10 failures
        f.write("First 10 failures:\n")
        for i, fail in enumerate(failures[:10]):
            f.write(f"{i+1}. seed={fail['seed']} difficulty={fail['difficulty']} family={fail['family']}\n")
            for msg in fail['failures']:
                f.write(f"   - {msg}\n")
    
    print(f"\nSummary written to {output_path}")
    print(f"\nTotal: {len(failures)} failures / 300 circuits")


if __name__ == "__main__":
    main()
