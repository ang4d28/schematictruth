"""Tests for runner.py using MockClient only."""

import json
import tempfile
from pathlib import Path

from schematictruth.clients import MockClient
from schematictruth.runner import run_benchmark
from schematictruth.schema import Question


def setup_test_data(tmp_path: Path):
    """Create test exposed data."""
    exposed = tmp_path / "exposed"
    images_dir = exposed / "images"
    images_dir.mkdir(parents=True)
    
    # Create test image
    test_image = images_dir / "test123.png"
    test_image.write_bytes(b"fake_png_data")
    
    # Create questions
    questions = [
        Question(
            question_id="q1",
            image_file="test123.png",
            qtype="recog_type",
            text="What type is component A?",
            choices=["Resistor", "Capacitor", "Voltage Source"]
        ),
        Question(
            question_id="q2",
            image_file="test123.png",
            qtype="connectivity",
            text="Do A and B share a node?",
            choices=["Yes", "No"]
        )
    ]
    
    questions_file = exposed / "questions.jsonl"
    with questions_file.open('w') as f:
        for q in questions:
            f.write(q.model_dump_json() + '\n')
    
    # Create inventories
    inventory = {
        "image_file": "test123.png",
        "components": [
            {"tag": "A", "type": "R"},
            {"tag": "B", "type": "C"}
        ]
    }
    
    inventories_file = exposed / "inventories.jsonl"
    with inventories_file.open('w') as f:
        f.write(json.dumps(inventory) + '\n')
    
    return exposed


def test_runner_with_mock_client():
    """Test basic runner execution with mock client."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        exposed = setup_test_data(tmp_path)
        output = tmp_path / "results"
        
        # Mock client with responses
        mock_responses = {
            "You are analyzing": "ANSWER: Resistor"
        }
        client = MockClient(mock_responses)
        
        results = run_benchmark(
            model="mock",
            condition="A",
            client=client,
            exposed_dir=str(exposed),
            output_dir=str(output)
        )
        
        assert len(results) == 2
        assert results[0].model == "mock"
        assert results[0].condition == "A"


def test_runner_caching():
    """Test that responses are cached."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        exposed = setup_test_data(tmp_path)
        output = tmp_path / "results"
        
        client = MockClient({"You are analyzing": "ANSWER: Resistor"})
        
        # First run
        run_benchmark(
            model="mock",
            condition="A",
            client=client,
            exposed_dir=str(exposed),
            output_dir=str(output),
            limit=1
        )
        
        first_call_count = client.call_count
        
        # Second run (should use cache)
        client2 = MockClient({"You are analyzing": "ANSWER: Capacitor"})
        results = run_benchmark(
            model="mock",
            condition="A",
            client=client2,
            exposed_dir=str(exposed),
            output_dir=str(output),
            limit=1
        )
        
        # Should not call client (cached)
        assert client2.call_count == 0
        # Should return first result
        assert results[0].parsed == "Resistor"


def test_runner_resume():
    """Test that runner can resume from partial results."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        exposed = setup_test_data(tmp_path)
        output = tmp_path / "results"
        
        client = MockClient({"You are analyzing": "ANSWER: Yes"})
        
        # First run with limit 1
        run_benchmark(
            model="mock",
            condition="A",
            client=client,
            exposed_dir=str(exposed),
            output_dir=str(output),
            limit=1
        )
        
        first_count = client.call_count
        
        # Second run with no limit (should process remaining)
        client2 = MockClient({"You are analyzing": "ANSWER: No"})
        results = run_benchmark(
            model="mock",
            condition="A",
            client=client2,
            exposed_dir=str(exposed),
            output_dir=str(output)
        )
        
        # Should process only the second question
        assert client2.call_count == 1
        assert len(results) == 2


def test_runner_invalid_then_retry():
    """Test retry on invalid format."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        exposed = setup_test_data(tmp_path)
        output = tmp_path / "results"
        
        # First response invalid, should retry
        call_count = [0]
        
        def get_response():
            call_count[0] += 1
            if call_count[0] == 1:
                return "Invalid response without ANSWER:"
            else:
                return "ANSWER: Resistor"
        
        class RetryMockClient(MockClient):
            def complete(self, image_bytes, prompt):
                self.call_count += 1
                return get_response()
        
        client = RetryMockClient()
        
        results = run_benchmark(
            model="mock",
            condition="A",
            client=client,
            exposed_dir=str(exposed),
            output_dir=str(output),
            limit=1
        )
        
        # Should have called twice (original + retry)
        assert client.call_count == 2
        assert results[0].valid


def test_condition_b_has_inventory():
    """Test that condition B prompt contains inventory."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        exposed = setup_test_data(tmp_path)
        output = tmp_path / "results"
        
        prompts_seen = []
        
        class InspectMockClient(MockClient):
            def complete(self, image_bytes, prompt):
                prompts_seen.append(prompt)
                return "ANSWER: Resistor"
        
        client = InspectMockClient()
        
        run_benchmark(
            model="mock",
            condition="B",
            client=client,
            exposed_dir=str(exposed),
            output_dir=str(output),
            limit=1
        )
        
        # Check that prompt contains inventory
        prompt = prompts_seen[0]
        assert "A: R" in prompt or "A" in prompt and "R" in prompt
        assert "components" in prompt.lower() or "inventory" in prompt.lower()


def test_condition_c_no_image():
    """Test that condition C doesn't use image."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        exposed = setup_test_data(tmp_path)
        output = tmp_path / "results"
        
        image_calls = []
        
        class InspectMockClient(MockClient):
            def complete(self, image_bytes, prompt):
                image_calls.append(image_bytes)
                return "ANSWER: Resistor"
        
        client = InspectMockClient()
        
        run_benchmark(
            model="mock",
            condition="C",
            client=client,
            exposed_dir=str(exposed),
            output_dir=str(output),
            limit=1
        )
        
        # Should not pass image
        assert image_calls[0] is None
