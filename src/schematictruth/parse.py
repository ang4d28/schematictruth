"""Response parsing from model outputs."""

import re


def parse_answer(response: str, choices: list[str]) -> tuple[str, bool]:
    """
    Parse answer from model response.
    
    Expected format: last line is "ANSWER: <value>"
    
    Args:
        response: Raw model response
        choices: Valid answer choices
        
    Returns:
        Tuple of (parsed_answer, is_valid)
        - parsed_answer: The extracted and normalized answer
        - is_valid: Whether answer was found and matches choices
    """
    # Find last line with "ANSWER:"
    lines = response.strip().split('\n')
    answer_line = None
    
    for line in reversed(lines):
        if 'ANSWER:' in line.upper():
            answer_line = line
            break
    
    if not answer_line:
        return ("", False)
    
    # Extract value after "ANSWER:"
    match = re.search(r'ANSWER:\s*(.+)', answer_line, re.IGNORECASE)
    if not match:
        return ("", False)
    
    answer = match.group(1).strip()
    
    # Remove quotes if present
    answer = answer.strip('"\'')
    
    # Normalize and match against choices
    answer_lower = answer.lower()
    
    for choice in choices:
        if answer_lower == choice.lower():
            return (choice, True)  # Return the canonical choice
    
    # Try partial match
    for choice in choices:
        if answer_lower in choice.lower() or choice.lower() in answer_lower:
            return (choice, True)
    
    # Answer not in choices
    return (answer, False)


def validate_format(response: str) -> bool:
    """
    Check if response has valid format (contains ANSWER: line).
    
    Args:
        response: Raw model response
        
    Returns:
        True if format is valid
    """
    lines = response.strip().split('\n')
    
    for line in reversed(lines):
        if 'ANSWER:' in line.upper():
            return True
    
    return False
