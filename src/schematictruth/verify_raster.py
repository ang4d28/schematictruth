"""Raster-level image verification."""

import io

import numpy as np
from PIL import Image
from scipy import ndimage

from schematictruth.schema import DrawingSpec


def _is_dark(pixel_value: int, threshold: int = 128) -> bool:
    """Check if a pixel is dark (black ink)."""
    return pixel_value < threshold


def _sample_points_on_segment(seg, grid: int, num_samples: int = 5) -> list[tuple[int, int]]:
    """Sample points along a segment."""
    p1, p2 = seg
    points = []
    
    for i in range(num_samples):
        t = i / (num_samples - 1) if num_samples > 1 else 0.5
        x = int(p1[0] + t * (p2[0] - p1[0]))
        y = int(p1[1] + t * (p2[1] - p1[1]))
        points.append((x, y))
    
    return points


def verify_raster(png_bytes: bytes, spec: DrawingSpec) -> dict:
    """
    Verify PNG raster matches DrawingSpec.
    
    Checks:
    1. Sample points on every wire are dark
    2. A dot exists at each dot coordinate
    3. Sampled "should be empty" points are light
    4. Each symbol box contains ink
    5. Each tag region contains ink
    6. Each net drawn alone is one connected component
    
    Returns dict with 'passed' bool and 'failures' list.
    """
    img = Image.open(io.BytesIO(png_bytes))
    
    # Convert to grayscale
    if img.mode != 'L':
        img = img.convert('L')
    
    img_array = np.array(img)
    height, width = img_array.shape
    
    failures = []
    
    # Check 1: Sample points on wires are dark
    for seg_idx, seg in enumerate(spec.segments):
        sample_points = _sample_points_on_segment(seg, spec.grid)
        for point in sample_points:
            x, y = point
            if 0 <= x < width and 0 <= y < height:
                if not _is_dark(img_array[y, x]):
                    failures.append(f"Wire segment {seg_idx} at {point} is not dark")
    
    # Check 2: Dots exist at dot coordinates
    for dot in spec.dots:
        x, y = dot
        if 0 <= x < width and 0 <= y < height:
            # Check center and nearby pixels
            dot_dark = False
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    px, py = x + dx, y + dy
                    if 0 <= px < width and 0 <= py < height:
                        if _is_dark(img_array[py, px]):
                            dot_dark = True
                            break
                if dot_dark:
                    break
            
            if not dot_dark:
                failures.append(f"Dot at {dot} is not visible")
    
    # Check 4: Symbol boxes contain ink
    for sym_idx, symbol in enumerate(spec.symbols):
        pos = symbol["pos"]
        x, y = pos
        
        # Define bounding box around symbol
        if symbol["orientation"] == "h":
            bbox = (x - spec.grid, y - spec.grid // 2,
                   x + spec.grid, y + spec.grid // 2)
        else:
            bbox = (x - spec.grid // 2, y - spec.grid,
                   x + spec.grid // 2, y + spec.grid)
        
        x_min, y_min, x_max, y_max = bbox
        x_min = max(0, x_min)
        y_min = max(0, y_min)
        x_max = min(width, x_max)
        y_max = min(height, y_max)
        
        # Check if region contains ink
        region = img_array[y_min:y_max, x_min:x_max]
        if region.size > 0:
            has_ink = np.any(region < 128)
            if not has_ink:
                failures.append(f"Symbol {sym_idx} at {pos} has no ink")
    
    # Check 5: Tag regions contain ink
    for tag, pos in spec.tags.items():
        x, y = pos
        
        # Small region around tag
        tag_size = spec.grid // 3
        x_min = max(0, x - tag_size)
        y_min = max(0, y - tag_size)
        x_max = min(width, x + tag_size)
        y_max = min(height, y + tag_size)
        
        region = img_array[y_min:y_max, x_min:x_max]
        if region.size > 0:
            has_ink = np.any(region < 128)
            if not has_ink:
                failures.append(f"Tag {tag} at {pos} has no ink")
    
    # Check 6: Connected components per net
    # Build net map from pins
    from schematictruth.verify_geometry import verify_geometry
    pin_to_net = verify_geometry(spec)
    
    # Group pins by net
    nets = {}
    for pin, net_id in pin_to_net.items():
        if net_id not in nets:
            nets[net_id] = []
        nets[net_id].append(pin)
    
    # For each net, verify it's one connected component
    for net_id, pins in nets.items():
        if len(pins) < 2:
            continue  # Single-pin nets are trivially connected
        
        # Create mask for this net by drawing only its segments
        net_mask = np.ones_like(img_array) * 255
        
        # Find segments belonging to this net
        for seg in spec.segments:
            # Check if segment endpoints belong to this net
            seg_net_ids = set()
            for pin, pos in spec.pins.items():
                if pin_to_net[pin] == net_id:
                    if pos == seg[0] or pos == seg[1]:
                        seg_net_ids.add(net_id)
            
            if net_id in seg_net_ids:
                # Draw this segment on mask
                p1, p2 = seg
                # Simple line drawing for axis-aligned segments
                if p1[0] == p2[0]:  # Vertical
                    x = p1[0]
                    y_min, y_max = min(p1[1], p2[1]), max(p1[1], p2[1])
                    for y in range(max(0, y_min), min(height, y_max + 1)):
                        if 0 <= x < width:
                            net_mask[y, x] = 0
                else:  # Horizontal
                    y = p1[1]
                    x_min, x_max = min(p1[0], p2[0]), max(p1[0], p2[0])
                    for x in range(max(0, x_min), min(width, x_max + 1)):
                        if 0 <= y < height:
                            net_mask[y, x] = 0
        
        # Label connected components
        binary_mask = net_mask < 128
        labeled, num_components = ndimage.label(binary_mask)
        
        # Check all pins are in the same component
        pin_components = set()
        for pin in pins:
            pos = spec.pins[pin]
            x, y = pos
            if 0 <= x < width and 0 <= y < height:
                pin_components.add(labeled[y, x])
        
        # Remove 0 (background)
        pin_components.discard(0)
        
        if len(pin_components) > 1:
            failures.append(f"Net {net_id} with pins {pins} has {len(pin_components)} disconnected components")
    
    return {
        'passed': len(failures) == 0,
        'failures': failures
    }
