import json

from schematictruth.schema import (
    Component,
    ComponentType,
    CircuitGraph,
    DrawingSpec,
    Question,
    SealedAnswer,
    ModelResult,
)


def test_component_roundtrip():
    comp = Component(tag="A", type=ComponentType.RESISTOR, n1="n0", n2="n1")
    data = comp.model_dump()
    restored = Component.model_validate(data)
    assert restored == comp
    json_str = comp.model_dump_json()
    from_json = Component.model_validate_json(json_str)
    assert from_json == comp


def test_circuit_graph_roundtrip():
    cg = CircuitGraph(
        circuit_id="ckt_001",
        difficulty="easy",
        family="series",
        components=[
            Component(tag="A", type=ComponentType.RESISTOR, n1="n0", n2="n1"),
            Component(tag="B", type=ComponentType.VOLTAGE_SOURCE, n1="n1", n2="n0"),
        ],
    )
    data = cg.model_dump()
    restored = CircuitGraph.model_validate(data)
    assert restored == cg
    json_str = cg.model_dump_json()
    from_json = CircuitGraph.model_validate_json(json_str)
    assert from_json == cg


def test_drawing_spec_roundtrip():
    ds = DrawingSpec(
        circuit_id="ckt_001",
        canvas_w=600,
        canvas_h=400,
        grid=60,
        pins={"n0": (100, 200), "n1": (300, 200)},
        segments=[((100, 200), (300, 200))],
        dots=[(200, 200)],
        symbols=[{"type": "R", "pos": (200, 150), "orientation": "h"}],
        tags={"A": (200, 170)},
        crossings=[],
    )
    data = ds.model_dump()
    restored = DrawingSpec.model_validate(data)
    assert restored == ds
    json_str = ds.model_dump_json()
    from_json = DrawingSpec.model_validate_json(json_str)
    # After JSON roundtrip, verify structure (tuples may become lists)
    assert from_json.circuit_id == ds.circuit_id
    assert from_json.canvas_w == ds.canvas_w
    assert from_json.canvas_h == ds.canvas_h
    assert len(from_json.segments) == len(ds.segments)
    assert len(from_json.symbols) == len(ds.symbols)


def test_question_roundtrip():
    q = Question(
        question_id="q_001",
        image_file="abc123.png",
        qtype="recognition",
        text="What component is tagged A?",
        choices=["Resistor", "Capacitor", "Voltage Source", "None"],
    )
    data = q.model_dump()
    restored = Question.model_validate(data)
    assert restored == q
    json_str = q.model_dump_json()
    from_json = Question.model_validate_json(json_str)
    assert from_json == q


def test_sealed_answer_roundtrip():
    sa = SealedAnswer(question_id="q_001", answer="Resistor", qtype="recognition")
    data = sa.model_dump()
    restored = SealedAnswer.model_validate(data)
    assert restored == sa
    json_str = sa.model_dump_json()
    from_json = SealedAnswer.model_validate_json(json_str)
    assert from_json == sa


def test_model_result_roundtrip():
    mr = ModelResult(
        question_id="q_001",
        model="gpt-4o",
        condition="A",
        raw="The component is a resistor.",
        parsed="Resistor",
        valid=True,
    )
    data = mr.model_dump()
    restored = ModelResult.model_validate(data)
    assert restored == mr
    json_str = mr.model_dump_json()
    from_json = ModelResult.model_validate_json(json_str)
    assert from_json == mr
