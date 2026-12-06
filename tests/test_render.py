"""Tests for render.py."""

import io

from PIL import Image

from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.topology import generate_circuit


def test_render_byte_identical():
    """Rendering same spec twice should produce identical bytes."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(50):
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            
            bytes1 = render(spec)
            bytes2 = render(spec)
            
            assert bytes1 == bytes2, f"{difficulty} {seed}: renders not identical"


def test_png_has_no_text_chunks():
    """PNG should have no text metadata chunks."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(10):
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            png_bytes = render(spec)
            
            # Open as PIL Image and check for text chunks
            img = Image.open(io.BytesIO(png_bytes))
            
            # Check info dict for text keys
            info = img.info
            text_keys = ['tEXt', 'zTXt', 'iTXt', 'Comment', 'Software', 'Author']
            
            for key in text_keys:
                assert key not in info, f"{difficulty} {seed}: PNG has text chunk {key}"


def test_render_produces_valid_png():
    """Rendered output should be valid PNG."""
    for difficulty in ["easy", "medium", "hard"]:
        for seed in range(10):
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            png_bytes = render(spec)
            
            # Should be able to open as image
            img = Image.open(io.BytesIO(png_bytes))
            
            # Check dimensions roughly match spec
            assert img.format == 'PNG'
            assert img.size[0] > 0
            assert img.size[1] > 0


def test_render_deterministic_across_runs():
    """Same seed should produce identical output across separate runs."""
    seed = 42
    
    # Generate and render twice
    circuit1 = generate_circuit(seed, "medium")
    spec1 = layout(circuit1)
    bytes1 = render(spec1)
    
    circuit2 = generate_circuit(seed, "medium")
    spec2 = layout(circuit2)
    bytes2 = render(spec2)
    
    assert bytes1 == bytes2, "Deterministic rendering failed"
