"""Tests for gate.py and verification."""

import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import pytest

from schematictruth.gate import gate, junction_points
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.topology import generate_circuit
from schematictruth.verify_geometry import verify_geometry
from schematictruth.verify_raster import verify_raster


DIFFICULTIES = ["easy", "medium", "hard"]


def _clean(seed: int, difficulty: str):
    """Build a circuit/spec/png and assert the clean version passes the gate."""
    circuit = generate_circuit(seed, difficulty)
    spec = layout(circuit)
    png_bytes = render(spec)
    result = gate(circuit, spec, png_bytes)
    assert result['passed'], f"clean {difficulty} {seed} should pass: {result['failures']}"
    return circuit, spec, png_bytes


def _gate_spec(circuit, spec):
    """Re-render a (corrupted) spec and gate it."""
    return gate(circuit, spec, render(spec))


def _assert_fails_with(result, text):
    assert not result['passed'], f"corruption not caught (expected '{text}')"
    assert any(text in f for f in result['failures']), \
        f"expected a failure containing '{text}', got: {result['failures']}"


def test_gate_passes_valid_circuits():
    """Gate should pass for 100 valid circuits."""
    for seed in range(100):
        for difficulty in ["easy", "medium", "hard"]:
            circuit = generate_circuit(seed, difficulty)
            spec = layout(circuit)
            png_bytes = render(spec)
            
            result = gate(circuit, spec, png_bytes)
            
            assert result['passed'], f"{difficulty} {seed}: {result['failures']}"


def test_verify_geometry_basic():
    """Test geometry verification on simple cases."""
    # Test will use real circuits since we can't import topology/layout
    circuit = generate_circuit(0, "easy")
    spec = layout(circuit)
    
    pin_to_net = verify_geometry(spec)
    
    # Check all pins are present
    for pin in spec.pins:
        assert pin in pin_to_net
    
    # Check nets are integers
    for net_id in pin_to_net.values():
        assert isinstance(net_id, int)


def test_corruption_missing_dot():
    """Gate should fail when a junction dot is missing."""
    # Find a circuit that actually has junction dots
    seed = next(
        (s for s in range(100) if layout(generate_circuit(s, "medium")).dots),
        None,
    )
    assert seed is not None, "Could not find a circuit with junction dots"
    circuit, spec, _ = _clean(seed, "medium")
    assert len(spec.dots) > 0, "Spec has no dots"

    # Corrupt: remove first dot
    removed = spec.dots[0]
    corrupted_spec = spec.model_copy(deep=True)
    corrupted_spec.dots = spec.dots[1:]

    result_corrupted = _gate_spec(circuit, corrupted_spec)
    _assert_fails_with(result_corrupted, f"missing junction dot at ({removed[0]},{removed[1]})")


@pytest.mark.parametrize("seed", range(20))
@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_corruption_all_dots_parametrized(seed, difficulty):
    """Deleting any single dot must be caught, for every seed/difficulty."""
    circuit, spec, _ = _clean(seed, difficulty)
    assert len(spec.dots) > 0, f"{difficulty} seed {seed}: circuit has no dots to delete"

    for dot_idx, removed in enumerate(spec.dots):
        corrupted_spec = spec.model_copy(deep=True)
        corrupted_spec.dots = spec.dots[:dot_idx] + spec.dots[dot_idx + 1:]

        result_corrupted = _gate_spec(circuit, corrupted_spec)
        _assert_fails_with(
            result_corrupted, f"missing junction dot at ({removed[0]},{removed[1]})"
        )


def test_corruption_extra_dot():
    """Gate should fail when a dot is placed on a plain corner (not a junction)."""
    circuit, spec, _ = _clean(42, "medium")

    required = junction_points(spec.segments)
    corners = sorted(
        p for seg in spec.segments for p in seg if p not in required
    )
    assert corners, "circuit has no non-junction wire endpoint to put a dot on"
    extra = corners[0]

    corrupted_spec = spec.model_copy(deep=True)
    corrupted_spec.dots = spec.dots + [extra]

    _assert_fails_with(
        _gate_spec(circuit, corrupted_spec), f"dot at ({extra[0]},{extra[1]}) not on a junction"
    )


def test_junction_points_from_segments_only():
    """junction_points uses segment geometry alone: forks/Ts yes, corners/joins no."""
    segments = [
        ((0, 0), (120, 0)),       # horizontal bar
        ((60, 0), (60, 60)),      # T: endpoint (60,0) on the bar's interior -> dot
        ((120, 0), (120, 60)),    # corner at (120,0): 2 endpoints -> no dot
        ((120, 60), (180, 60)),   # corner at (120,60) -> no dot
        ((180, 60), (240, 60)),   # straight join at (180,60): 2 endpoints -> no dot
        ((240, 60), (300, 60)),   # fork at (240,60): 3 endpoints -> dot
        ((240, 60), (240, 120)),
    ]
    assert junction_points(segments) == {(60, 0), (240, 60)}


@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_renderer_draws_every_dot(difficulty):
    """Every dot in spec.dots changes the rendered pixels around it."""
    _, spec, png_bytes = _clean(0, difficulty)
    assert spec.dots
    full = np.array(Image.open(io.BytesIO(png_bytes)).convert('L')).astype(int)

    for dot_idx, (x, y) in enumerate(spec.dots):
        without = spec.model_copy(deep=True)
        without.dots = spec.dots[:dot_idx] + spec.dots[dot_idx + 1:]
        img = np.array(Image.open(io.BytesIO(render(without))).convert('L')).astype(int)
        assert img.shape == full.shape

        r = 8
        window = (slice(max(0, y - r), y + r + 1), slice(max(0, x - r), x + r + 1))
        assert np.any(full[window] != img[window]), f"dot at {(x, y)} was not drawn"
        # ...and nothing outside that window depends on the dot
        diff = full != img
        diff[window] = False
        assert not diff.any(), f"dot at {(x, y)} changed pixels away from its position"


def test_corruption_shifted_wire():
    """Gate should fail when a wire endpoint is shifted."""
    circuit, spec, _ = _clean(42, "medium")

    vertical = [i for i, (p1, p2) in enumerate(spec.segments) if p1[0] == p2[0]]
    assert vertical, "circuit has no vertical wire to corrupt"
    idx = vertical[0]
    p1, p2 = spec.segments[idx]

    # Corrupt: shift one endpoint sideways by one grid unit
    corrupted_spec = spec.model_copy(deep=True)
    corrupted_spec.segments = list(spec.segments)
    corrupted_spec.segments[idx] = ((p1[0] + spec.grid, p1[1]), p2)

    _assert_fails_with(_gate_spec(circuit, corrupted_spec), "is not axis-aligned")


def test_corruption_wrong_symbol():
    """Gate should fail when a component is drawn with the wrong symbol type."""
    circuit, spec, _ = _clean(42, "medium")
    assert spec.symbols, "circuit has no symbols"

    swap = {"R": "C", "C": "R", "V": "R"}
    corrupted_spec = spec.model_copy(deep=True)
    sym = corrupted_spec.symbols[0]
    sym["type"] = swap[sym["type"]]

    _assert_fails_with(
        _gate_spec(circuit, corrupted_spec), f"Symbol for {sym['tag']} drawn as {sym['type']}"
    )


def test_corruption_erased_symbol():
    """Gate should fail when a symbol is erased from the image."""
    circuit, spec, png_bytes = _clean(42, "medium")
    assert spec.symbols, "circuit has no symbols"

    # Corrupt the PNG by painting over the first symbol
    img = Image.open(io.BytesIO(png_bytes))
    draw = ImageDraw.Draw(img)
    pos = spec.symbols[0]["pos"]
    draw.rectangle(
        [pos[0] - spec.grid, pos[1] - spec.grid, pos[0] + spec.grid, pos[1] + spec.grid],
        fill='white',
    )
    buf = io.BytesIO()
    img.save(buf, format='PNG')

    result = gate(circuit, spec, buf.getvalue())
    _assert_fails_with(result, "Symbol 0 at")


def test_corruption_swapped_tags():
    """Gate should fail when two tag labels swap positions."""
    circuit, spec, _ = _clean(42, "medium")
    assert len(spec.tags) >= 2, "circuit has fewer than two tags"

    a, b = sorted(spec.tags)[:2]
    corrupted_spec = spec.model_copy(deep=True)
    corrupted_spec.tags = dict(spec.tags)
    corrupted_spec.tags[a], corrupted_spec.tags[b] = spec.tags[b], spec.tags[a]

    result = _gate_spec(circuit, corrupted_spec)
    _assert_fails_with(result, f"Tag {a} at")
    _assert_fails_with(result, f"Tag {b} at")


def test_verify_geometry_independence():
    """Verify that verify_geometry doesn't import topology or layout."""
    import inspect
    from schematictruth import verify_geometry as vg_module
    
    source = inspect.getsource(vg_module)
    
    # Check source doesn't import topology or layout
    assert 'import topology' not in source
    assert 'from topology' not in source
    assert 'import layout' not in source
    assert 'from layout' not in source
    assert 'from schematictruth.topology' not in source
    assert 'from schematictruth.layout' not in source


def test_gate_hard_seed_0_series_parallel():
    """Regression test for hard seed 0 (now series_parallel with bridge disabled)."""
    circuit = generate_circuit(0, "hard")
    spec = layout(circuit)
    png_bytes = render(spec)
    
    result = gate(circuit, spec, png_bytes)
    
    assert result['passed'], f"hard seed 0 regression: {result['failures']}"


def test_only_series_parallel_generated():
    """Test that only series_parallel family is generated (chain and bridge disabled)."""
    for seed in range(100):
        for difficulty in ["easy", "medium", "hard"]:
            circuit = generate_circuit(seed=seed, difficulty=difficulty)
            assert circuit.family == "series_parallel", \
                f"seed {seed} difficulty {difficulty}: got family {circuit.family}, expected series_parallel"


def test_all_segments_axis_aligned():
    """Test that all generated layouts have only axis-aligned segments."""
    for seed in range(50):
        for difficulty in ["easy", "medium", "hard"]:
            for family in ["chain", "series_parallel", "bridge"]:
                # Generate circuit of this family
                circuit = generate_circuit(seed=seed, difficulty=difficulty)
                
                # Skip if wrong family (topology picks family by seed)
                if circuit.family != family:
                    continue
                
                spec = layout(circuit)
                
                # Check all segments are axis-aligned
                for seg_idx, seg in enumerate(spec.segments):
                    p1, p2 = seg
                    x1, y1 = p1
                    x2, y2 = p2
                    
                    # Must be either horizontal or vertical
                    is_horizontal = (y1 == y2 and x1 != x2)
                    is_vertical = (x1 == x2 and y1 != y2)
                    
                    assert is_horizontal or is_vertical, \
                        f"{difficulty} seed {seed} family {family}: segment {seg_idx} {seg} is not axis-aligned"
                    
                    # Check on grid
                    assert x1 % spec.grid == 0 and y1 % spec.grid == 0, \
                        f"{difficulty} seed {seed} family {family}: segment {seg_idx} start {p1} not on grid"
                    assert x2 % spec.grid == 0 and y2 % spec.grid == 0, \
                        f"{difficulty} seed {seed} family {family}: segment {seg_idx} end {p2} not on grid"


def test_gate_checks_symbol_overlap():
    """Test that gate detects overlapping symbols."""
    circuit, spec, _ = _clean(42, "medium")
    assert len(spec.symbols) >= 2, "circuit has fewer than two symbols"

    # Corrupt: move symbol 1 onto symbol 0 (deep copy: symbols are dicts)
    corrupted_spec = spec.model_copy(deep=True)
    corrupted_spec.symbols[1]["pos"] = spec.symbols[0]["pos"]
    corrupted_spec.symbols[1]["orientation"] = spec.symbols[0]["orientation"]

    _assert_fails_with(_gate_spec(circuit, corrupted_spec), "Symbol overlap")
