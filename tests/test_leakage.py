"""Tests for leakage detection."""

import json
from pathlib import Path

from schematictruth.leakage import check_exposed_data


def test_no_leaked_fields_in_questions():
    """Check that questions.jsonl has no answer fields."""
    exposed_dir = Path("data/exposed")
    questions_file = exposed_dir / "questions.jsonl"
    
    if not questions_file.exists():
        # No data generated yet, skip
        return
    
    with questions_file.open() as f:
        for line in f:
            data = json.loads(line)
            assert 'answer' not in data, "questions.jsonl contains 'answer' field"
            assert 'sealed' not in data, "questions.jsonl contains 'sealed' field"


def test_no_leaked_fields_in_inventories():
    """Check that inventories.jsonl has no answer fields."""
    exposed_dir = Path("data/exposed")
    inventories_file = exposed_dir / "inventories.jsonl"
    
    if not inventories_file.exists():
        # No data generated yet, skip
        return
    
    with inventories_file.open() as f:
        for line in f:
            data = json.loads(line)
            assert 'answer' not in data, "inventories.jsonl contains 'answer' field"
            assert 'sealed' not in data, "inventories.jsonl contains 'sealed' field"


def test_filenames_are_opaque():
    """Check that image filenames don't leak circuit info."""
    exposed_dir = Path("data/exposed")
    questions_file = exposed_dir / "questions.jsonl"
    
    if not questions_file.exists():
        return
    
    with questions_file.open() as f:
        for line in f:
            data = json.loads(line)
            if 'image_file' in data:
                fname = data['image_file'].lower()
                # Should not contain obvious patterns
                assert 'seed' not in fname, f"Filename contains 'seed': {data['image_file']}"
                assert 'circuit' not in fname, f"Filename contains 'circuit': {data['image_file']}"
                assert 'gen_' not in fname, f"Filename contains 'gen_': {data['image_file']}"


def test_pngs_have_no_metadata():
    """Check that PNGs have no text metadata."""
    from PIL import Image
    
    exposed_dir = Path("data/exposed")
    images_dir = exposed_dir / "images"
    
    if not images_dir.exists():
        return
    
    for png_file in images_dir.glob("*.png"):
        img = Image.open(png_file)
        info = img.info
        
        text_keys = ['tEXt', 'zTXt', 'iTXt', 'Comment', 'Software', 'Author']
        for key in text_keys:
            assert key not in info, f"{png_file.name} has metadata key '{key}'"


def test_check_exposed_data_comprehensive():
    """Run comprehensive leakage check."""
    result = check_exposed_data("data/exposed")
    
    if not Path("data/exposed").exists():
        # No data generated yet
        return
    
    if not result['passed']:
        print("\nLeakage issues found:")
        for issue in result['issues']:
            print(f"  - {issue}")
    
    assert result['passed'], f"Leakage check failed: {result['issues']}"
