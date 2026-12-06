"""Grid-based circuit layout: CircuitGraph -> DrawingSpec."""

from schematictruth.schema import CircuitGraph, DrawingSpec, Component, ComponentType


def _layout_chain(circuit: CircuitGraph, grid: int) -> DrawingSpec:
    """
    Layout chain family as a rectangular loop.
    Components placed clockwise around the perimeter.
    """
    num_components = len(circuit.components)
    
    # Determine rectangle dimensions to fit all components
    # Distribute components across 4 sides
    if num_components <= 4:
        top_count = 1
        right_count = 1
        bottom_count = 1
        left_count = num_components - 3
    else:
        # Distribute roughly equally
        side = (num_components + 3) // 4
        top_count = side
        right_count = side
        bottom_count = side
        left_count = num_components - (top_count + right_count + bottom_count)
    
    # Canvas dimensions with extra spacing
    width = (top_count * 2 + 4) * grid
    height = max(6, (max(left_count, right_count) * 2 + 4)) * grid
    
    pins: dict[str, tuple[int, int]] = {}
    segments: list[tuple[tuple[int, int], tuple[int, int]]] = []
    dots: list[tuple[int, int]] = []
    symbols: list[dict] = []
    tags: dict[str, tuple[int, int]] = {}
    
    # Place components around the loop
    comp_idx = 0
    current_x = grid
    current_y = grid
    
    # Top row (left to right)
    for i in range(top_count):
        if comp_idx >= num_components:
            break
        comp = circuit.components[comp_idx]
        
        p1 = (current_x, current_y)
        p2 = (current_x + 2 * grid, current_y)
        
        pins[comp.n1] = p1
        pins[comp.n2] = p2
        segments.append((p1, p2))
        
        symbols.append({
            "tag": comp.tag,
            "type": comp.type.value,
            "pos": (current_x + grid, current_y),
            "orientation": "h"
        })
        tags[comp.tag] = (current_x + grid, current_y - grid // 2)
        
        current_x += 2 * grid
        comp_idx += 1
    
    # Right side (top to bottom)
    current_x = width - grid
    current_y = grid
    for i in range(right_count):
        if comp_idx >= num_components:
            break
        comp = circuit.components[comp_idx]
        
        p1 = (current_x, current_y)
        p2 = (current_x, current_y + 2 * grid)
        
        pins[comp.n1] = p1
        pins[comp.n2] = p2
        segments.append((p1, p2))
        
        symbols.append({
            "tag": comp.tag,
            "type": comp.type.value,
            "pos": (current_x, current_y + grid),
            "orientation": "v"
        })
        tags[comp.tag] = (current_x + grid // 2, current_y + grid)
        
        current_y += 2 * grid
        comp_idx += 1
    
    # Bottom row (right to left)
    current_y = height - grid
    current_x = width - grid
    for i in range(bottom_count):
        if comp_idx >= num_components:
            break
        comp = circuit.components[comp_idx]
        
        p1 = (current_x, current_y)
        p2 = (current_x - 2 * grid, current_y)
        
        pins[comp.n1] = p1
        pins[comp.n2] = p2
        segments.append((p1, p2))
        
        symbols.append({
            "tag": comp.tag,
            "type": comp.type.value,
            "pos": (current_x - grid, current_y),
            "orientation": "h"
        })
        tags[comp.tag] = (current_x - grid, current_y + grid // 2)
        
        current_x -= 2 * grid
        comp_idx += 1
    
    # Left side (bottom to top)
    current_x = grid
    current_y = height - grid
    for i in range(left_count):
        if comp_idx >= num_components:
            break
        comp = circuit.components[comp_idx]
        
        p1 = (current_x, current_y)
        p2 = (current_x, current_y - 2 * grid)
        
        pins[comp.n1] = p1
        pins[comp.n2] = p2
        segments.append((p1, p2))
        
        symbols.append({
            "tag": comp.tag,
            "type": comp.type.value,
            "pos": (current_x, current_y - grid),
            "orientation": "v"
        })
        tags[comp.tag] = (current_x - grid // 2, current_y - grid)
        
        current_y -= 2 * grid
        comp_idx += 1
    
    # Add connection wires between components (close the loop)
    # Collect unique pins and connect adjacent ones
    unique_pins = {}
    for node, pos in pins.items():
        if node not in unique_pins:
            unique_pins[node] = []
        unique_pins[node].append(pos)
    
    # Add dots at multi-connection points
    for node, positions in unique_pins.items():
        if len(positions) > 1:
            # Pick first position as the connection point
            dots.append(positions[0])
    
    return DrawingSpec(
        circuit_id=circuit.circuit_id,
        canvas_w=width + grid,
        canvas_h=height + grid,
        grid=grid,
        pins=pins,
        segments=segments,
        dots=dots,
        symbols=symbols,
        tags=tags,
        crossings=[]
    )


def _layout_series_parallel(circuit: CircuitGraph, grid: int) -> DrawingSpec:
    """
    Layout series-parallel family.
    Source on left rail, SP block recursively, return wire along bottom.
    """
    # Find voltage source
    v_source = None
    other_comps = []
    for comp in circuit.components:
        if comp.type == ComponentType.VOLTAGE_SOURCE:
            v_source = comp
        else:
            other_comps.append(comp)
    
    # Simple layout: vertical stack with source on left
    num_other = len(other_comps)
    
    # Layout components in a row
    width = (num_other * 2 + 4) * grid
    height = 6 * grid
    
    pins: dict[str, tuple[int, int]] = {}
    segments: list[tuple[tuple[int, int], tuple[int, int]]] = []
    dots: list[tuple[int, int]] = []
    symbols: list[dict] = []
    tags: dict[str, tuple[int, int]] = {}
    
    # Place voltage source on left rail
    left_x = 2 * grid
    top_y = 2 * grid
    bottom_y = height - 2 * grid
    
    pins[v_source.n1] = (left_x, top_y)
    pins[v_source.n2] = (left_x, bottom_y)
    segments.append(((left_x, top_y), (left_x, bottom_y)))
    symbols.append({
        "tag": v_source.tag,
        "type": v_source.type.value,
        "pos": (left_x, (top_y + bottom_y) // 2),
        "orientation": "v"
    })
    tags[v_source.tag] = (left_x + grid // 2, (top_y + bottom_y) // 2)
    
    # Place other components horizontally
    current_x = left_x + 2 * grid
    for comp in other_comps:
        p1 = (current_x, top_y)
        p2 = (current_x + 2 * grid, top_y)
        
        pins[comp.n1] = p1
        pins[comp.n2] = p2
        segments.append((p1, p2))
        
        symbols.append({
            "tag": comp.tag,
            "type": comp.type.value,
            "pos": (current_x + grid, top_y),
            "orientation": "h"
        })
        tags[comp.tag] = (current_x + grid, top_y - grid // 2)
        
        current_x += 2 * grid
    
    # Return wire along bottom
    right_x = current_x
    segments.append(((left_x, top_y), (right_x, top_y)))
    segments.append(((right_x, top_y), (right_x, bottom_y)))
    segments.append(((right_x, bottom_y), (left_x, bottom_y)))
    
    # Add dots at ALL junctions (every T-junction must have a dot)
    # Build set of all segment endpoints
    endpoint_counts = {}
    for seg in segments:
        p1, p2 = seg
        endpoint_counts[p1] = endpoint_counts.get(p1, 0) + 1
        endpoint_counts[p2] = endpoint_counts.get(p2, 0) + 1
    
    # Add dots at points with 3+ endpoints
    for point, count in endpoint_counts.items():
        if count >= 3:
            dots.append(point)
    
    # Also check for endpoints that lie on segment interiors (T-junctions)
    for point in endpoint_counts.keys():
        for seg in segments:
            seg_p1, seg_p2 = seg
            if point == seg_p1 or point == seg_p2:
                continue  # Point is endpoint of this segment
            
            # Check if point lies on segment interior
            x, y = point
            x1, y1 = seg_p1
            x2, y2 = seg_p2
            
            if x1 == x2:  # Vertical segment
                if x == x1 and min(y1, y2) < y < max(y1, y2):
                    if point not in dots:
                        dots.append(point)
            else:  # Horizontal segment
                if y == y1 and min(x1, x2) < x < max(x1, x2):
                    if point not in dots:
                        dots.append(point)
    
    return DrawingSpec(
        circuit_id=circuit.circuit_id,
        canvas_w=width,
        canvas_h=height,
        grid=grid,
        pins=pins,
        segments=segments,
        dots=dots,
        symbols=symbols,
        tags=tags,
        crossings=[]
    )


def _layout_bridge(circuit: CircuitGraph, grid: int) -> DrawingSpec:
    """
    Layout bridge (Wheatstone) family with axis-aligned routing.
    Simple layout: 4 corner hubs, direct Manhattan routes between them.
    """
    v_source = None
    other_comps = []
    for comp in circuit.components:
        if comp.type == ComponentType.VOLTAGE_SOURCE:
            v_source = comp
        else:
            other_comps.append(comp)
    
    width = 18 * grid
    height = 14 * grid
    
    pins: dict[str, tuple[int, int]] = {}
    segments: list[tuple[tuple[int, int], tuple[int, int]]] = []
    dots: list[tuple[int, int]] = []
    symbols: list[dict] = []
    tags: dict[str, tuple[int, int]] = {}
    
    # Four hub nodes - well spaced
    hub = {
        'n0': (3 * grid, 10 * grid),   # bottom left
        'n1': (5 * grid, 3 * grid),    # top left
        'n2': (13 * grid, 3 * grid),   # top right
        'n3': (15 * grid, 10 * grid)   # bottom right
    }
    
    # All pins at hubs
    for comp in [v_source] + other_comps:
        pins[comp.n1] = hub[comp.n1]
        pins[comp.n2] = hub[comp.n2]
    
    # Group by edge
    edges = {}
    for comp in [v_source] + other_comps:
        edge = tuple(sorted([comp.n1, comp.n2]))
        if edge not in edges:
            edges[edge] = []
        edges[edge].append(comp)
    
    # Simple routing: each edge gets ONE path
    y_mid = 6 * grid  # Common horizontal routing level
    
    # (n0, n1) - left vertical
    if ('n0', 'n1') in edges:
        # Route: n0 -> (n0.x, y_mid) -> (n1.x, y_mid) -> n1
        segments.append((hub['n0'], (hub['n0'][0], y_mid)))
        segments.append(((hub['n0'][0], y_mid), (hub['n1'][0], y_mid)))
        segments.append(((hub['n1'][0], y_mid), hub['n1']))
        dots.extend([(hub['n0'][0], y_mid), (hub['n1'][0], y_mid)])
        # Symbols
        x_sym = (hub['n0'][0] + hub['n1'][0]) // 2
        for i, comp in enumerate(edges[('n0', 'n1')]):
            symbols.append({"tag": comp.tag, "type": comp.type.value, "pos": (x_sym, y_mid + i * grid // 3), "orientation": "h"})
            tags[comp.tag] = (x_sym, y_mid - grid // 2 + i * grid // 3)
    
    # (n0, n2) - cross bottom-left to top-right
    if ('n0', 'n2') in edges:
        x_route = 8 * grid
        # Route: n0 -> (x_route, n0.y) -> (x_route, y_mid) -> (n2.x, y_mid) -> n2
        segments.append((hub['n0'], (x_route, hub['n0'][1])))
        segments.append(((x_route, hub['n0'][1]), (x_route, y_mid)))
        segments.append(((x_route, y_mid), (hub['n2'][0], y_mid)))
        segments.append(((hub['n2'][0], y_mid), hub['n2']))
        dots.extend([(x_route, hub['n0'][1]), (x_route, y_mid), (hub['n2'][0], y_mid)])
        # Symbols
        for i, comp in enumerate(edges[('n0', 'n2')]):
            y_sym = (hub['n0'][1] + y_mid) // 2
            symbols.append({"tag": comp.tag, "type": comp.type.value, "pos": (x_route + i * grid // 2, y_sym), "orientation": "v"})
            tags[comp.tag] = (x_route - grid // 2 + i * grid // 2, y_sym)
    
    # (n0, n3) - bottom edge
    if ('n0', 'n3') in edges:
        segments.append((hub['n0'], hub['n3']))
        x_sym = (hub['n0'][0] + hub['n3'][0]) // 2
        for i, comp in enumerate(edges[('n0', 'n3')]):
            symbols.append({"tag": comp.tag, "type": comp.type.value, "pos": (x_sym + i * 2 * grid, hub['n0'][1]), "orientation": "h"})
            tags[comp.tag] = (x_sym + i * 2 * grid, hub['n0'][1] + grid // 2)
    
    # (n1, n2) - top edge
    if ('n1', 'n2') in edges:
        segments.append((hub['n1'], hub['n2']))
        num = len(edges[('n1', 'n2')])
        for i, comp in enumerate(edges[('n1', 'n2')]):
            x_sym = hub['n1'][0] + (i + 1) * (hub['n2'][0] - hub['n1'][0]) // (num + 1)
            symbols.append({"tag": comp.tag, "type": comp.type.value, "pos": (x_sym, hub['n1'][1]), "orientation": "h"})
            tags[comp.tag] = (x_sym, hub['n1'][1] - grid // 2 - (i % 3) * grid // 4)
    
    # (n1, n3) - cross top-left to bottom-right
    if ('n1', 'n3') in edges:
        x_route = 10 * grid
        # Route: n1 -> (x_route, n1.y) -> (x_route, n3.y) -> n3
        segments.append((hub['n1'], (x_route, hub['n1'][1])))
        segments.append(((x_route, hub['n1'][1]), (x_route, hub['n3'][1])))
        segments.append(((x_route, hub['n3'][1]), hub['n3']))
        dots.extend([(x_route, hub['n1'][1]), (x_route, hub['n3'][1])])
        # Symbols
        for i, comp in enumerate(edges[('n1', 'n3')]):
            y_sym = (hub['n1'][1] + hub['n3'][1]) // 2
            symbols.append({"tag": comp.tag, "type": comp.type.value, "pos": (x_route + i * grid // 2, y_sym), "orientation": "v"})
            tags[comp.tag] = (x_route + grid // 2 + i * grid // 2, y_sym)
    
    # (n2, n3) - right vertical
    if ('n2', 'n3') in edges:
        # Route: n2 -> (n2.x, y_mid) -> (n3.x, y_mid) -> n3
        segments.append((hub['n2'], (hub['n2'][0], y_mid)))
        segments.append(((hub['n2'][0], y_mid), (hub['n3'][0], y_mid)))
        segments.append(((hub['n3'][0], y_mid), hub['n3']))
        dots.extend([(hub['n2'][0], y_mid), (hub['n3'][0], y_mid)])
        # Symbols
        x_sym = (hub['n2'][0] + hub['n3'][0]) // 2
        for i, comp in enumerate(edges[('n2', 'n3')]):
            symbols.append({"tag": comp.tag, "type": comp.type.value, "pos": (x_sym, y_mid - i * grid // 3), "orientation": "h"})
            tags[comp.tag] = (x_sym, y_mid + grid // 2 - i * grid // 3)
    
    # Dots at hubs
    dots.extend([hub['n0'], hub['n1'], hub['n2'], hub['n3']])
    
    return DrawingSpec(
        circuit_id=circuit.circuit_id,
        canvas_w=width,
        canvas_h=height,
        grid=grid,
        pins=pins,
        segments=segments,
        dots=dots,
        symbols=symbols,
        tags=tags,
        crossings=[]
    )


def layout(circuit: CircuitGraph, grid: int = 60) -> DrawingSpec:
    """
    Convert CircuitGraph to DrawingSpec using grid-based layout.
    
    All coordinates are integer grid points.
    Each component spans 2 grid units along its axis with pins at both ends.
    """
    if circuit.family == "chain":
        return _layout_chain(circuit, grid)
    elif circuit.family == "series_parallel":
        return _layout_series_parallel(circuit, grid)
    elif circuit.family == "bridge":
        return _layout_bridge(circuit, grid)
    else:
        raise ValueError(f"Unknown family: {circuit.family}")
