"""Tests for parse.py."""

from schematictruth.parse import parse_answer, validate_format


def test_parse_answer_exact_match():
    """Test parsing with exact match."""
    response = "Let me analyze this.\n\nANSWER: Resistor"
    choices = ["Resistor", "Capacitor", "Voltage Source"]
    
    parsed, valid = parse_answer(response, choices)
    
    assert valid
    assert parsed == "Resistor"


def test_parse_answer_case_insensitive():
    """Test parsing is case-insensitive."""
    response = "ANSWER: resistor"
    choices = ["Resistor", "Capacitor"]
    
    parsed, valid = parse_answer(response, choices)
    
    assert valid
    assert parsed == "Resistor"  # Returns canonical choice


def test_parse_answer_with_quotes():
    """Test parsing removes quotes."""
    response = 'ANSWER: "Resistor"'
    choices = ["Resistor", "Capacitor"]
    
    parsed, valid = parse_answer(response, choices)
    
    assert valid
    assert parsed == "Resistor"


def test_parse_answer_not_in_choices():
    """Test parsing when answer not in choices."""
    response = "ANSWER: Inductor"
    choices = ["Resistor", "Capacitor"]
    
    parsed, valid = parse_answer(response, choices)
    
    assert not valid
    assert parsed == "Inductor"


def test_parse_answer_missing():
    """Test parsing when no ANSWER: found."""
    response = "I think it's a resistor."
    choices = ["Resistor", "Capacitor"]
    
    parsed, valid = parse_answer(response, choices)
    
    assert not valid
    assert parsed == ""


def test_parse_answer_multiple_lines():
    """Test parsing takes last ANSWER: line."""
    response = """
    First I need to analyze.
    ANSWER: Wrong
    Actually, let me reconsider.
    ANSWER: Resistor
    """
    choices = ["Resistor", "Capacitor"]
    
    parsed, valid = parse_answer(response, choices)
    
    assert valid
    assert parsed == "Resistor"


def test_validate_format_valid():
    """Test format validation with valid response."""
    response = "Some reasoning.\nANSWER: Value"
    
    assert validate_format(response)


def test_validate_format_invalid():
    """Test format validation with invalid response."""
    response = "Some reasoning without answer format."
    
    assert not validate_format(response)


def test_parse_answer_partial_match():
    """Test parsing with partial match."""
    response = "ANSWER: Yes, they are connected"
    choices = ["Yes", "No"]
    
    parsed, valid = parse_answer(response, choices)
    
    assert valid
    assert parsed == "Yes"
