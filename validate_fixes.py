#!/usr/bin/env python
"""Validate both fixes without pytest."""

import sys
sys.path.insert(0, 'src')

def test_determinism():
    """Test question determinism."""
    from schematictruth.topology import generate_circuit
    from schematictruth.questions import generate_questions
    
    print("Testing question determinism...")
    circuit = generate_circuit(100, "medium")
    
    # Generate questions twice with same seed
    questions1 = generate_questions(circuit, 100)
    questions2 = generate_questions(circuit, 100)
    
    # Check lengths match
    if len(questions1) != len(questions2):
        print(f"❌ FAIL: Different lengths: {len(questions1)} vs {len(questions2)}")
        return False
    
    # Check all questions match
    for i, (q1, q2) in enumerate(zip(questions1, questions2)):
        if q1.qtype != q2.qtype:
            print(f"❌ FAIL: Question {i} different qtype: {q1.qtype} vs {q2.qtype}")
            return False
        if q1.text != q2.text:
            print(f"❌ FAIL: Question {i} different text")
            return False
        if q1.choices != q2.choices:
            print(f"❌ FAIL: Question {i} different choices: {q1.choices} vs {q2.choices}")
            return False
    
    print(f"✅ PASS: {len(questions1)} questions are deterministic")
    return True


def test_corruption():
    """Test corruption detection."""
    from schematictruth.topology import generate_circuit
    from schematictruth.layout import layout
    from schematictruth.render import render
    from schematictruth.gate import gate
    
    print("\nTesting corruption detection...")
    
    # Find a circuit with dots
    circuit = None
    spec = None
    found_seed = None
    for seed in range(100):
        test_circuit = generate_circuit(seed, "medium")
        test_spec = layout(test_circuit)
        if len(test_spec.dots) > 0:
            circuit = test_circuit
            spec = test_spec
            found_seed = seed
            break
    
    if circuit is None:
        print("❌ FAIL: Could not find circuit with dots")
        return False
    
    print(f"  Found circuit with {len(spec.dots)} dots at seed {found_seed}")
    
    # Test clean spec passes
    png_bytes = render(spec)
    result_clean = gate(circuit, spec, png_bytes)
    
    if not result_clean['passed']:
        print(f"❌ FAIL: Clean spec should pass but got: {result_clean['failures']}")
        return False
    
    print("  ✓ Clean spec passes gate")
    
    # Test corrupted spec fails
    corrupted_spec = spec.model_copy()
    corrupted_spec.dots = spec.dots[1:]  # Remove first dot
    
    corrupted_png = render(corrupted_spec)
    result_corrupted = gate(circuit, corrupted_spec, corrupted_png)
    
    if result_corrupted['passed']:
        print("❌ FAIL: Corrupted spec should fail but passed")
        return False
    
    # Check for correct failure reason
    has_missing_dot = any("missing junction dot" in f for f in result_corrupted['failures'])
    if not has_missing_dot:
        print(f"❌ FAIL: Expected 'missing junction dot' but got: {result_corrupted['failures']}")
        return False
    
    print(f"  ✓ Corrupted spec fails with correct reason")
    print(f"✅ PASS: Corruption detection works correctly")
    return True


def test_tracker_balancing():
    """Test that tracker balances classes."""
    from schematictruth.topology import generate_circuit
    from schematictruth.questions import generate_questions, QuotaTracker
    from schematictruth.solver import solve
    
    print("\nTesting quota tracker balancing...")
    
    tracker = QuotaTracker()
    sp_counts = {"Series": 0, "Parallel": 0, "Neither": 0}
    
    # Generate 30 circuits with shared tracker
    for seed in range(30):
        circuit = generate_circuit(seed, "medium")
        questions = generate_questions(circuit, seed, tracker)
        
        for q in questions:
            if q.qtype == "series_parallel":
                answer = solve(circuit, q)
                sp_counts[answer.answer] += 1
    
    total = sum(sp_counts.values())
    if total == 0:
        print("❌ FAIL: No series/parallel questions generated")
        return False
    
    print(f"  Generated {total} series/parallel questions")
    for cls, count in sp_counts.items():
        pct = count / total * 100
        print(f"    {cls}: {count} ({pct:.1f}%)")
    
    # Check each class is reasonably represented (25%-40% for 30 circuits)
    for cls, count in sp_counts.items():
        pct = count / total * 100
        if pct < 25 or pct > 40:
            print(f"❌ FAIL: {cls} at {pct:.1f}% is outside [25%, 40%] range")
            return False
    
    print(f"✅ PASS: Classes are balanced")
    return True


def main():
    """Run all validation tests."""
    print("=" * 60)
    print("VALIDATING FIXES")
    print("=" * 60)
    
    results = []
    results.append(("Determinism", test_determinism()))
    results.append(("Corruption", test_corruption()))
    results.append(("Tracker Balancing", test_tracker_balancing()))
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {name}")
    
    all_passed = all(passed for _, passed in results)
    
    if all_passed:
        print("\n🎉 All validations passed!")
        return 0
    else:
        print("\n❌ Some validations failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
