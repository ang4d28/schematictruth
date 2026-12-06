"""Benchmark execution runner."""

import hashlib
import json
from pathlib import Path
from typing import Literal, Optional

from schematictruth.clients import VisionClient, load_client
from schematictruth.parse import parse_answer, validate_format
from schematictruth.schema import ModelResult, Question


def _load_prompts() -> dict:
    """Load prompt templates."""
    prompts_dir = Path("configs/prompts")
    
    prompts = {}
    prompts['conventions'] = (prompts_dir / "conventions.txt").read_text()
    prompts['cond_a'] = (prompts_dir / "cond_a.txt").read_text()
    prompts['cond_b'] = (prompts_dir / "cond_b.txt").read_text()
    prompts['cond_c'] = (prompts_dir / "cond_c.txt").read_text()
    
    return prompts


def _build_prompt(
    condition: Literal["A", "B", "C"],
    question: Question,
    inventory: Optional[dict],
    prompts: dict
) -> str:
    """Build prompt for a condition."""
    conventions = prompts['conventions']
    
    if condition == "A":
        template = prompts['cond_a']
        return template.format(
            conventions=conventions,
            question=question.text,
            choices=", ".join(question.choices)
        )
    elif condition == "B":
        template = prompts['cond_b']
        
        # Format inventory
        inventory_lines = []
        for comp in inventory['components']:
            inventory_lines.append(f"- {comp['tag']}: {comp['type']}")
        inventory_text = "\n".join(inventory_lines)
        
        return template.format(
            conventions=conventions,
            inventory=inventory_text,
            question=question.text,
            choices=", ".join(question.choices)
        )
    else:  # C
        template = prompts['cond_c']
        
        # Format inventory
        inventory_lines = []
        for comp in inventory['components']:
            inventory_lines.append(f"- {comp['tag']}: {comp['type']}")
        inventory_text = "\n".join(inventory_lines)
        
        return template.format(
            inventory=inventory_text,
            conventions=conventions,
            question=question.text,
            choices=", ".join(question.choices)
        )


def _get_cache_key(model: str, condition: str, question_id: str, prompt: str) -> str:
    """Generate cache key."""
    key_data = f"{model}:{condition}:{question_id}:{prompt}"
    return hashlib.sha256(key_data.encode()).hexdigest()


def _load_cache(cache_file: Path) -> dict:
    """Load response cache."""
    cache = {}
    
    if cache_file.exists():
        with cache_file.open() as f:
            for line in f:
                result = json.loads(line)
                key = _get_cache_key(
                    result['model'],
                    result['condition'],
                    result['question_id'],
                    result.get('_prompt', '')
                )
                cache[key] = result
    
    return cache


def run_benchmark(
    model: str,
    condition: Literal["A", "B", "C"],
    client: Optional[VisionClient] = None,
    limit: Optional[int] = None,
    exposed_dir: str = "data/exposed",
    output_dir: str = "results"
) -> list[ModelResult]:
    """
    Run benchmark on a model and condition.
    
    Args:
        model: Model name from config
        condition: Condition A, B, or C
        client: Optional pre-configured client (for testing)
        limit: Optional limit on number of questions
        exposed_dir: Path to exposed data
        output_dir: Path to output directory
        
    Returns:
        List of ModelResult objects
    """
    # Load client if not provided
    if client is None:
        client = load_client(model)
    
    # Load prompts
    prompts = _load_prompts()
    
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    raw_responses_dir = output_path / "raw_responses"
    raw_responses_dir.mkdir(exist_ok=True)
    
    # Output file
    output_file = raw_responses_dir / f"{model}_cond_{condition.lower()}.jsonl"
    
    # Load cache
    cache = _load_cache(output_file)
    
    # Load exposed data
    exposed_path = Path(exposed_dir)
    questions_file = exposed_path / "questions.jsonl"
    inventories_file = exposed_path / "inventories.jsonl"
    images_dir = exposed_path / "images"
    
    # Load questions
    questions = []
    with questions_file.open() as f:
        for line in f:
            questions.append(Question.model_validate_json(line))
    
    if limit:
        questions = questions[:limit]
    
    # Load inventories
    inventories = {}
    with inventories_file.open() as f:
        for line in f:
            inv = json.loads(line)
            inventories[inv['image_file']] = inv
    
    # Process questions
    results = []
    
    with output_file.open('a') as out_f:
        for q_idx, question in enumerate(questions):
            # Build prompt
            inventory = inventories.get(question.image_file)
            prompt = _build_prompt(condition, question, inventory, prompts)
            
            # Check cache
            cache_key = _get_cache_key(model, condition, question.question_id, prompt)
            
            if cache_key in cache:
                # Use cached result
                cached = cache[cache_key]
                result = ModelResult(
                    question_id=cached['question_id'],
                    model=cached['model'],
                    condition=cached['condition'],
                    raw=cached['raw'],
                    parsed=cached['parsed'],
                    valid=cached['valid']
                )
                results.append(result)
                continue
            
            # Load image if needed
            image_bytes = None
            if condition in ["A", "B"]:
                image_path = images_dir / question.image_file
                if image_path.exists():
                    image_bytes = image_path.read_bytes()
            
            # Call model
            try:
                response = client.complete(image_bytes, prompt)
            except Exception as e:
                # Log error and skip
                print(f"Error on question {question.question_id}: {e}")
                response = ""
            
            # Parse response
            parsed, valid = parse_answer(response, question.choices)
            
            # Retry once if invalid (either format problem or answer not in choices)
            if not valid:
                try:
                    response = client.complete(image_bytes, prompt)
                    parsed, valid = parse_answer(response, question.choices)
                except Exception:
                    pass
            
            # Create result
            result = ModelResult(
                question_id=question.question_id,
                model=model,
                condition=condition,
                raw=response,
                parsed=parsed,
                valid=valid
            )
            
            results.append(result)
            
            # Write to output (with prompt for cache key)
            result_dict = result.model_dump()
            result_dict['_prompt'] = prompt  # Store for cache key
            out_f.write(json.dumps(result_dict) + '\n')
            out_f.flush()
            
            # Update cache
            cache[cache_key] = result_dict
            
            if (q_idx + 1) % 10 == 0:
                print(f"  Processed {q_idx + 1}/{len(questions)} questions")
    
    print(f"Completed {len(results)} questions for {model} condition {condition}")
    return results
