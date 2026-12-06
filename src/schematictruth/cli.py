"""Command-line interface."""

import argparse
import hashlib
import json
from pathlib import Path

from schematictruth.gate import gate
from schematictruth.layout import layout
from schematictruth.leakage import check_exposed_data, print_answer_balance
from schematictruth.questions import generate_questions
from schematictruth.render import render
from schematictruth.solver import solve
from schematictruth.topology import generate_circuit


def demo(seed: int, output_dir: str = "./demo_out"):
    """
    Generate demo PNGs for each circuit family.
    
    Creates one PNG per family (chain, series_parallel, bridge) using the given seed.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    families = {
        "chain": "easy",
        "series_parallel": "medium",
        "bridge": "hard"
    }
    
    for family, difficulty in families.items():
        # Generate circuit with the seed, force the family
        circuit = generate_circuit(seed, difficulty)
        
        # Regenerate until we get the desired family
        attempt_seed = seed
        while circuit.family != family:
            attempt_seed += 1
            circuit = generate_circuit(attempt_seed, difficulty)
            if attempt_seed > seed + 1000:
                print(f"Warning: Could not generate {family} family, using {circuit.family}")
                break
        
        # Layout and render
        spec = layout(circuit)
        png_bytes = render(spec)
        
        # Save
        output_file = out_path / f"{family}_seed{seed}.png"
        output_file.write_bytes(png_bytes)
        print(f"Generated {output_file}")


def gen(n: int, out_root: str | Path = "data"):
    """
    Generate dataset with n circuits under out_root/exposed and out_root/sealed.

    Only circuits that pass the gate are included.
    Uses opaque hashes for filenames to prevent leakage.
    Deterministic: one QuotaTracker is created here and threaded through every
    generate_questions call, so identical inputs give identical bytes.
    """
    from schematictruth.questions import QuotaTracker

    print(f"Generating dataset with {n} circuits...")

    # Create directories
    exposed_dir = Path(out_root) / "exposed"
    sealed_dir = Path(out_root) / "sealed"
    
    (exposed_dir / "images").mkdir(parents=True, exist_ok=True)
    sealed_dir.mkdir(parents=True, exist_ok=True)
    
    # Open output files
    questions_file = exposed_dir / "questions.jsonl"
    inventories_file = exposed_dir / "inventories.jsonl"
    answers_file = sealed_dir / "answers.jsonl"
    graphs_dir = sealed_dir / "graphs"
    specs_dir = sealed_dir / "specs"
    
    graphs_dir.mkdir(exist_ok=True)
    specs_dir.mkdir(exist_ok=True)
    
    questions_fp = questions_file.open('w')
    inventories_fp = inventories_file.open('w')
    answers_fp = answers_file.open('w')
    
    manifest = {}
    generated_count = 0
    attempts = 0
    max_attempts = n * 10  # Try up to 10x to get n valid circuits
    
    # Create shared quota tracker for balancing series/parallel questions
    tracker = QuotaTracker()
    
    # Distribute difficulties
    difficulties = []
    for i in range(n):
        if i % 3 == 0:
            difficulties.append("easy")
        elif i % 3 == 1:
            difficulties.append("medium")
        else:
            difficulties.append("hard")
    
    for target_idx in range(n):
        difficulty = difficulties[target_idx]
        
        # Try to generate a valid circuit
        found_valid = False
        while attempts < max_attempts and not found_valid:
            seed = attempts
            attempts += 1
            
            # Generate circuit
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            png_bytes = render(spec)
            
            # Gate check
            gate_result = gate(circuit, spec, png_bytes)
            
            if gate_result['passed']:
                found_valid = True
                
                # Generate opaque hash from circuit + seed
                # Use hash of PNG bytes for truly opaque filename
                image_hash = hashlib.sha256(png_bytes).hexdigest()[:16]
                image_filename = f"{image_hash}.png"
                
                # Save image
                image_path = exposed_dir / "images" / image_filename
                image_path.write_bytes(png_bytes)
                
                # Generate questions with shared tracker
                questions = generate_questions(circuit, seed, tracker)
                
                # Set image_file for all questions
                for q in questions:
                    q.image_file = image_filename
                
                # Generate answers
                for q in questions:
                    answer = solve(circuit, q)
                    
                    # Write question (without answer)
                    questions_fp.write(q.model_dump_json() + '\n')
                    
                    # Write answer (sealed)
                    answers_fp.write(answer.model_dump_json() + '\n')
                
                # Write inventory (component list without nodes)
                inventory = {
                    "image_file": image_filename,
                    "components": [
                        {"tag": c.tag, "type": c.type.value}
                        for c in circuit.components
                    ]
                }
                inventories_fp.write(json.dumps(inventory) + '\n')
                
                # Save sealed data
                graph_file = graphs_dir / f"{image_hash}.json"
                graph_file.write_text(circuit.model_dump_json())
                
                spec_file = specs_dir / f"{image_hash}.json"
                spec_file.write_text(spec.model_dump_json())
                
                # Update manifest
                manifest[image_hash] = {
                    "circuit_id": circuit.circuit_id,
                    "difficulty": difficulty,
                    "family": circuit.family,
                    "image_sha256": hashlib.sha256(png_bytes).hexdigest(),
                    "graph_file": str(graph_file.relative_to(sealed_dir)),
                    "spec_file": str(spec_file.relative_to(sealed_dir))
                }
                
                generated_count += 1
                print(f"  {generated_count}/{n}: {difficulty:6s} {circuit.family:15s} -> {image_filename}")
                break
        
        if not found_valid:
            print(f"Warning: Could not generate valid circuit {target_idx+1} after {attempts} attempts")
    
    # Close files
    questions_fp.close()
    inventories_fp.close()
    answers_fp.close()
    
    # Write manifest with file hashes
    manifest_file = exposed_dir / "manifest.json"
    with manifest_file.open('w') as f:
        json.dump(manifest, f, indent=2)
    
    # Compute SHA-256 for all files
    print("\nComputing file hashes...")
    file_hashes = {}
    
    for file_path in exposed_dir.rglob("*"):
        if file_path.is_file():
            with file_path.open('rb') as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()
            rel_path = file_path.relative_to(exposed_dir)
            file_hashes[str(rel_path)] = file_hash
    
    # Update manifest with file hashes
    manifest["_file_hashes"] = file_hashes
    with manifest_file.open('w') as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\nGenerated {generated_count} circuits")
    print(f"Output: {exposed_dir}, {sealed_dir}")
    
    # Check for leakage
    print("\nChecking for leakage...")
    leakage_result = check_exposed_data(str(exposed_dir))
    if leakage_result['passed']:
        print("✓ No leakage detected")
    else:
        print("✗ Leakage issues found:")
        for issue in leakage_result['issues']:
            print(f"  - {issue}")
    
    # Print answer balance
    print_answer_balance(str(sealed_dir))


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(description="SchematicTruth CLI")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # demo command
    demo_parser = subparsers.add_parser("demo", help="Generate demo PNGs")
    demo_parser.add_argument("--seed", type=int, required=True, help="Random seed")
    demo_parser.add_argument("--output", type=str, default="./demo_out", help="Output directory")
    
    # gen command
    gen_parser = subparsers.add_parser("gen", help="Generate dataset")
    gen_parser.add_argument("--n", type=int, required=True, help="Number of circuits")
    gen_parser.add_argument("--out", type=str, default="data", help="Output root directory")

    args = parser.parse_args()
    
    if args.command == "demo":
        demo(args.seed, args.output)
    elif args.command == "gen":
        gen(args.n, args.out)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
