from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ComponentType(str, Enum):
    RESISTOR = "R"
    CAPACITOR = "C"
    VOLTAGE_SOURCE = "V"


class Component(BaseModel):
    tag: str
    type: ComponentType
    n1: str
    n2: str


class CircuitGraph(BaseModel):
    circuit_id: str
    difficulty: str
    family: str
    components: list[Component]
    sp_tree: Optional[dict] = None


class DrawingSpec(BaseModel):
    circuit_id: str
    canvas_w: int
    canvas_h: int
    grid: int
    pins: dict[str, tuple[int, int]]
    segments: list[tuple[tuple[int, int], tuple[int, int]]]
    dots: list[tuple[int, int]]
    symbols: list[dict]
    tags: dict[str, tuple[int, int]]
    crossings: list[tuple[tuple[int, int], tuple[int, int], tuple[int, int], tuple[int, int]]]


class Question(BaseModel):
    question_id: str
    image_file: str
    qtype: str
    text: str
    choices: list[str]


class SealedAnswer(BaseModel):
    question_id: str
    answer: str
    qtype: str


class ModelResult(BaseModel):
    question_id: str
    model: str
    condition: str
    raw: str
    parsed: str
    valid: bool
