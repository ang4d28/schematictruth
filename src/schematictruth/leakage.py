"""Answer leakage detection."""

import json
from pathlib import Path
from collections import Counter

from PIL import Image


def check_exposed_data(exposed_dir: str = "data/exposed") -> dict:
    """
    Check exposed data for answer leakage.
    
    Checks:
    1. No answer or sealed fields in exposed files
    2. Filenames are opaque (not seed/circuit_id based)
    3. PNGs have no metadata
    
    Returns dict with 'passed' bool and 'issues' list.
    """
    exposed_path = Path(exposed_dir)
    issues = []
    
    # Check questions.jsonl
    questions_file = exposed_path / "questions.jsonl"
    if questions_file.exists():
        with questions_file.open() as f:
            for line_num, line in enumerate(f, 1):
                data = json.loads(line)
                
                # Check for leaked fields
                if 'answer' in data:
                    issues.append(f"questions.jsonl line {line_num}: contains 'answer' field")
                if 'sealed' in data:
                    issues.append(f"questions.jsonl line {line_num}: contains 'sealed' field")
                
                # Check image filename is opaque
                if 'image_file' in data:
                    fname = data['image_file']
                    # Opaque means no obvious seed/circuit_id patterns
                    if 'seed' in fname.lower() or 'circuit' in fname.lower() or 'gen_' in fname:
                        issues.append(f"questions.jsonl line {line_num}: filename '{fname}' not opaque")
    
    # Check inventories.jsonl
    inventories_file = exposed_path / "inventories.jsonl"
    if inventories_file.exists():
        with inventories_file.open() as f:
            for line_num, line in enumerate(f, 1):
                data = json.loads(line)
                
                if 'answer' in data:
                    issues.append(f"inventories.jsonl line {line_num}: contains 'answer' field")
                if 'sealed' in data:
                    issues.append(f"inventories.jsonl line {line_num}: contains 'sealed' field")
    
    # Check PNGs have no metadata
    images_dir = exposed_path / "images"
    if images_dir.exists():
        for png_file in images_dir.glob("*.png"):
            img = Image.open(png_file)
            info = img.info
            
            # Check for text metadata
            text_keys = ['tEXt', 'zTXt', 'iTXt', 'Comment', 'Software', 'Author', 'Description']
            for key in text_keys:
                if key in info:
                    issues.append(f"{png_file.name}: has metadata key '{key}'")
    
    return {
        'passed': len(issues) == 0,
        'issues': issues
    }


def print_answer_balance(sealed_dir: str = "data/sealed") -> None:
    """
    Print answer balance table from sealed answers.
    
    Shows distribution of answers for each question type.
    """
    sealed_path = Path(sealed_dir)
    answers_file = sealed_path / "answers.jsonl"
    
    if not answers_file.exists():
        print("No answers file found")
        return
    
    # Collect answers by question type
    answers_by_type = {}
    
    with answers_file.open() as f:
        for line in f:
            data = json.loads(line)
            qtype = data.get('qtype', 'unknown')
            answer = data.get('answer', '')
            
            if qtype not in answers_by_type:
                answers_by_type[qtype] = []
            answers_by_type[qtype].append(answer)
    
    # Print balance table
    print("\n" + "="*60)
    print("ANSWER BALANCE TABLE")
    print("="*60)
    
    for qtype in sorted(answers_by_type.keys()):
        answers = answers_by_type[qtype]
        counter = Counter(answers)
        total = len(answers)
        
        print(f"\n{qtype} (n={total}):")
        print("-" * 40)
        
        for answer, count in counter.most_common():
            percentage = (count / total * 100) if total > 0 else 0
            print(f"  {answer:20s}: {count:4d} ({percentage:5.1f}%)")
    
    print("\n" + "="*60)
