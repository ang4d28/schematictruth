"""Tests for question generation and solving."""

from schematictruth.questions import generate_questions
from schematictruth.solver import solve
from schematictruth.topology import generate_circuit


def test_generate_questions_counts():
    """Test that correct number of questions are generated."""
    for seed in range(10):
        for difficulty in ["easy", "medium", "hard"]:
            circuit = generate_circuit(seed, difficulty)
            questions = generate_questions(circuit, seed)
            
            # Should generate up to 5 questions (2 recog, 2 conn, 1 sp)
            # But may be fewer if circuit is too small
            assert len(questions) >= 3, f"{difficulty} {seed}: too few questions"
            assert len(questions) <= 5, f"{difficulty} {seed}: too many questions"


def test_question_types_present():
    """Test that expected question types are generated."""
    circuit = generate_circuit(42, "medium")
    questions = generate_questions(circuit, 42)
    
    qtypes = [q.qtype for q in questions]
    
    # Should have recognition and series_parallel
    assert any("recog" in qt for qt in qtypes), "No recognition questions"
    assert "series_parallel" in qtypes, "No series_parallel question"


def test_solver_matches_questions():
    """Test that solver can answer generated questions."""
    for seed in range(5):
        circuit = generate_circuit(seed, "medium")
        questions = generate_questions(circuit, seed)
        
        for q in questions:
            answer = solve(circuit, q)
            
            # Answer should be in choices for multiple choice
            if q.choices:
                assert answer.answer in q.choices, \
                    f"Answer '{answer.answer}' not in choices {q.choices}"


def test_solver_recognition_type():
    """Test solver on recognition type questions."""
    circuit = generate_circuit(10, "medium")
    questions = generate_questions(circuit, 10)
    
    # Find a recog_type question
    recog_q = None
    for q in questions:
        if q.qtype == "recog_type":
            recog_q = q
            break
    
    if recog_q:
        answer = solve(circuit, recog_q)
        # Answer should be one of the component types
        valid_answers = ["Resistor", "Capacitor", "Voltage Source", "None of these"]
        assert answer.answer in valid_answers


def test_solver_connectivity():
    """Test solver on connectivity questions."""
    circuit = generate_circuit(20, "medium")
    questions = generate_questions(circuit, 20)
    
    # Find connectivity questions
    for q in questions:
        if q.qtype == "connectivity":
            answer = solve(circuit, q)
            # Answer should be Yes or No
            assert answer.answer in ["Yes", "No"]


def test_solver_series_parallel():
    """Test solver on series/parallel questions."""
    circuit = generate_circuit(30, "medium")
    questions = generate_questions(circuit, 30)
    
    # Find series_parallel question
    for q in questions:
        if q.qtype == "series_parallel":
            answer = solve(circuit, q)
            # Answer should be one of the relationship types
            assert answer.answer in ["Series", "Parallel", "Neither"]


def test_question_determinism():
    """Test that questions are deterministic given same seed."""
    circuit = generate_circuit(100, "medium")
    
    questions1 = generate_questions(circuit, 100)
    questions2 = generate_questions(circuit, 100)
    
    assert len(questions1) == len(questions2)
    
    for q1, q2 in zip(questions1, questions2):
        assert q1.qtype == q2.qtype
        assert q1.text == q2.text
        assert q1.choices == q2.choices


def test_question_determinism_fresh_tracker():
    """Same circuit + seed + fresh tracker twice gives identical questions."""
    from schematictruth.questions import QuotaTracker

    for seed in range(20):
        for difficulty in ["easy", "medium", "hard"]:
            circuit = generate_circuit(seed, difficulty)
            q1 = generate_questions(circuit, seed, QuotaTracker())
            q2 = generate_questions(circuit, seed, QuotaTracker())
            assert [q.model_dump() for q in q1] == [q.model_dump() for q in q2], \
                f"{difficulty} {seed}: questions differ between calls"


def test_question_tracker_is_only_shared_state():
    """A shared tracker only changes output through its explicit counts."""
    from schematictruth.questions import QuotaTracker

    circuit = generate_circuit(100, "medium")
    shared = QuotaTracker()
    generate_questions(generate_circuit(1, "medium"), 1, shared)

    # A fresh tracker primed to the same counts must give the same questions
    primed = QuotaTracker()
    for key in ("series", "parallel", "neither"):
        for _ in range(shared.get(key)):
            primed.increment(key)

    a = generate_questions(circuit, 100, shared)
    b = generate_questions(circuit, 100, primed)
    assert [q.model_dump() for q in a] == [q.model_dump() for q in b]


def test_gen_questions_jsonl_reproducible(tmp_path):
    """
    Two full 20-circuit gen runs give identical questions.jsonl bytes.

    Each run is a separate process with a different PYTHONHASHSEED, so any
    dependence on set/dict-of-str iteration order or other per-process state
    shows up as a byte difference.
    """
    import os
    import subprocess
    import sys
    from pathlib import Path

    repo_root = Path(__file__).resolve().parents[1]
    outputs = []
    for run, hash_seed in (("a", "1"), ("b", "2")):
        out_root = tmp_path / run
        env = dict(os.environ)
        env["PYTHONHASHSEED"] = hash_seed
        env["PYTHONIOENCODING"] = "utf-8"  # gen prints ✓/✗; cp1252 pipes would crash
        env["PYTHONPATH"] = str(repo_root / "src") + os.pathsep + env.get("PYTHONPATH", "")
        subprocess.run(
            [sys.executable, "-c",
             "import sys; from schematictruth.cli import gen; gen(20, sys.argv[1])",
             str(out_root)],
            cwd=repo_root, env=env, check=True, capture_output=True,
        )
        outputs.append((out_root / "exposed" / "questions.jsonl").read_bytes())

    assert outputs[0], "gen produced an empty questions.jsonl"
    assert outputs[0] == outputs[1], "questions.jsonl differs between two gen runs"


def test_question_class_balance():
    """Test that series_parallel classes are balanced across dataset."""
    from schematictruth.questions import QuotaTracker
    
    # Create a shared quota tracker
    tracker = QuotaTracker()
    
    # Generate 60 circuits and collect questions
    sp_counts = {"Series": 0, "Parallel": 0, "Neither": 0}
    connectivity_counts = {"Yes": 0, "No": 0}
    
    for seed in range(60):
        circuit = generate_circuit(seed, "medium")
        questions = generate_questions(circuit, seed, tracker)
        
        for q in questions:
            if q.qtype == "series_parallel":
                # Solve to get correct answer
                answer = solve(circuit, q)
                sp_counts[answer.answer] += 1
            elif q.qtype == "connectivity":
                # Solve to get correct answer
                answer = solve(circuit, q)
                connectivity_counts[answer.answer] += 1
    
    total_sp = sum(sp_counts.values())
    total_conn = sum(connectivity_counts.values())
    
    # Check series/parallel balance: each class 28%-38% (target 33%)
    for cls, count in sp_counts.items():
        pct = count / total_sp * 100
        assert 28 <= pct <= 38, f"{cls}: {pct:.1f}% (count {count}/{total_sp}) not in [28%, 38%]"
    
    # Check connectivity balance: 45%-55% (target 50%)
    for answer, count in connectivity_counts.items():
        pct = count / total_conn * 100
        assert 45 <= pct <= 55, f"Connectivity {answer}: {pct:.1f}% (count {count}/{total_conn}) not in [45%, 55%]"
    
    print(f"\nSeries/Parallel distribution:")
    for cls, count in sp_counts.items():
        print(f"  {cls}: {count}/{total_sp} ({count/total_sp*100:.1f}%)")
    
    print(f"\nConnectivity distribution:")
    for answer, count in connectivity_counts.items():
        print(f"  {answer}: {count}/{total_conn} ({count/total_conn*100:.1f}%)")
