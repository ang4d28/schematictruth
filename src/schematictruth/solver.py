"""Circuit analysis and answer calculation using only definitions.py."""

from schematictruth.definitions import relation, shares_node
from schematictruth.schema import CircuitGraph, ComponentType, Question, SealedAnswer


def solve(circuit: CircuitGraph, question: Question) -> SealedAnswer:
    """
    Compute the answer to a question using only CircuitGraph and definitions.py.
    
    Args:
        circuit: The circuit graph
        question: The question to answer
    
    Returns:
        SealedAnswer with the correct answer
    """
    qtype = question.qtype
    answer = ""
    
    if qtype == "recog_type":
        # Extract tag from question text
        # Format: "What type of component is tagged X?"
        words = question.text.split()
        tag = words[-1].rstrip("?")
        
        # Find component with this tag
        comp = None
        for c in circuit.components:
            if c.tag == tag:
                comp = c
                break
        
        if comp:
            type_map = {
                ComponentType.RESISTOR: "Resistor",
                ComponentType.CAPACITOR: "Capacitor",
                ComponentType.VOLTAGE_SOURCE: "Voltage Source"
            }
            answer = type_map[comp.type]
        else:
            answer = "None of these"
    
    elif qtype == "recog_count":
        # Extract type from question text
        # Format: "How many resistors/capacitors are in this circuit?"
        text_lower = question.text.lower()
        
        if "resistor" in text_lower:
            target_type = ComponentType.RESISTOR
        elif "capacitor" in text_lower:
            target_type = ComponentType.CAPACITOR
        else:
            target_type = None
        
        if target_type:
            count = sum(1 for c in circuit.components if c.type == target_type)
            answer = str(count)
        else:
            answer = "0"
    
    elif qtype == "connectivity":
        # Extract tags from question text
        # Format: "Do components X and Y share a node?"
        words = question.text.split()
        # Find the two component tags
        tag1 = None
        tag2 = None
        
        for i, word in enumerate(words):
            if word == "components" and i + 3 < len(words):
                tag1 = words[i + 1]
                tag2 = words[i + 3]
                break
        
        if tag1 and tag2:
            comp1 = None
            comp2 = None
            
            for c in circuit.components:
                if c.tag == tag1:
                    comp1 = c
                if c.tag == tag2:
                    comp2 = c
            
            if comp1 and comp2:
                if shares_node(comp1, comp2):
                    answer = "Yes"
                else:
                    answer = "No"
            else:
                answer = "No"
        else:
            answer = "No"
    
    elif qtype == "series_parallel":
        # Extract tags from question text
        # Format: "What is the relationship between components X and Y?"
        words = question.text.split()
        tag1 = None
        tag2 = None
        
        for i, word in enumerate(words):
            if word == "components" and i + 3 < len(words):
                tag1 = words[i + 1]
                tag2 = words[i + 3].rstrip("?")
                break
        
        if tag1 and tag2:
            comp1 = None
            comp2 = None
            
            for c in circuit.components:
                if c.tag == tag1:
                    comp1 = c
                if c.tag == tag2:
                    comp2 = c
            
            if comp1 and comp2:
                rel = relation(comp1, comp2, circuit)
                # Capitalize first letter
                answer = rel.capitalize()
            else:
                answer = "Neither"
        else:
            answer = "Neither"
    
    return SealedAnswer(
        question_id=question.question_id,
        answer=answer,
        qtype=qtype
    )
