"""Visualize hard seed 0 net connectivity issue."""

import sys
import json
import numpy as np
from pathlib import Path
from PIL import Image
import matplotlib.pyplot as plt
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.verify_geometry import verify_geometry

# Generate
circuit = generate_circuit(seed=0, difficulty="hard")
spec = layout(circuit)
png_bytes = render(spec)

# Create debug output
debug_dir = Path("debug_out")
debug_dir.mkdir(exist_ok=True)

# Save rendered image
with open(debug_dir / "hard_0_rendered.png", "wb") as f:
    f.write(png_bytes)

# Save spec
with open(debug_dir / "hard_0_spec.json", "w") as f:
    json.dump(spec.model_dump(), f, indent=2)

# Get pin-to-net mapping
pin_to_net = verify_geometry(spec)

# Group pins by net
nets = {}
for pin, net_id in pin_to_net.items():
    if net_id not in nets:
        nets[net_id] = []
    nets[net_id].append(pin)

print(f"Nets: {len(nets)}")
for net_id, pins in sorted(nets.items()):
    print(f"  Net {net_id}: {sorted(pins)}")
print()

# Load image
img = Image.open(debug_dir / "hard_0_rendered.png")
img_array = np.array(img.convert('L'))

# Focus on net 0
net_id = 0
pins = nets[net_id]

print(f"Analyzing Net {net_id} with pins: {sorted(pins)}")
print()

# Create mask for net 0 based on segments
net_mask = np.ones_like(img_array) * 255

# Find segments belonging to net 0
for seg in spec.segments:
    # Check if segment endpoints belong to net 0
    seg_pins = []
    for pin, pos in spec.pins.items():
        if pin_to_net[pin] == net_id:
            if pos == seg[0] or pos == seg[1]:
                seg_pins.append(pin)
    
    if seg_pins:
        # Draw this segment
        p1, p2 = seg
        if p1[0] == p2[0]:  # Vertical
            x = p1[0]
            y_min, y_max = min(p1[1], p2[1]), max(p1[1], p2[1])
            for y in range(y_min, y_max + 1):
                if 0 <= y < net_mask.shape[0] and 0 <= x < net_mask.shape[1]:
                    net_mask[y, x] = 0
        else:  # Horizontal
            y = p1[1]
            x_min, x_max = min(p1[0], p2[0]), max(p1[0], p2[0])
            for x in range(x_min, x_max + 1):
                if 0 <= x < net_mask.shape[1] and 0 <= y < net_mask.shape[0]:
                    net_mask[y, x] = 0

# Label connected components
binary_mask = net_mask < 128
labeled, num_components = ndimage.label(binary_mask)

print(f"Number of connected components in net mask: {num_components}")
print()

# Check which pins are in which component
pin_positions = {}
for pin in pins:
    pos = spec.pins[pin]
    pin_positions[pin] = pos
    x, y = pos
    if 0 <= x < labeled.shape[1] and 0 <= y < labeled.shape[0]:
        comp_id = labeled[y, x]
        print(f"  Pin {pin} at {pos}: component {comp_id}")

# Visualize
fig, axes = plt.subplots(2, 3, figsize=(18, 12))

# Original image
axes[0, 0].imshow(img_array, cmap='gray')
axes[0, 0].set_title("Original Image")
for pin, pos in pin_positions.items():
    axes[0, 0].plot(pos[0], pos[1], 'ro', markersize=8)
    axes[0, 0].text(pos[0], pos[1] - 15, pin, color='red', fontsize=10,
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
axes[0, 0].axis('off')

# Net mask (what verify_raster draws)
axes[0, 1].imshow(net_mask, cmap='gray')
axes[0, 1].set_title("Net Mask (from segments)")
for pin, pos in pin_positions.items():
    axes[0, 1].plot(pos[0], pos[1], 'ro', markersize=8)
    axes[0, 1].text(pos[0], pos[1] - 15, pin, color='red', fontsize=10,
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
axes[0, 1].axis('off')

# Labeled components
colored_components = np.zeros((*labeled.shape, 3), dtype=np.uint8)
colors = [[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 0], [255, 0, 255]]
for comp_id in range(1, num_components + 1):
    mask = labeled == comp_id
    color = colors[(comp_id - 1) % len(colors)]
    colored_components[mask] = color

axes[0, 2].imshow(colored_components)
axes[0, 2].set_title(f"Connected Components ({num_components})")
for pin, pos in pin_positions.items():
    axes[0, 2].plot(pos[0], pos[1], 'wo', markersize=10, markeredgecolor='black', markeredgewidth=2)
    axes[0, 2].text(pos[0], pos[1] - 15, pin, color='white', fontsize=10,
                   bbox=dict(boxstyle='round', facecolor='black', alpha=0.8))
axes[0, 2].axis('off')

# Show segments
axes[1, 0].imshow(img_array, cmap='gray', alpha=0.5)
axes[1, 0].set_title("Segments (green) and Pins (red)")
for seg in spec.segments:
    p1, p2 = seg
    axes[1, 0].plot([p1[0], p2[0]], [p1[1], p2[1]], 'g-', linewidth=2)
for pin, pos in spec.pins.items():
    axes[1, 0].plot(pos[0], pos[1], 'ro', markersize=6)
    axes[1, 0].text(pos[0] + 10, pos[1], pin, color='red', fontsize=8)
axes[1, 0].axis('off')

# Show dots
axes[1, 1].imshow(img_array, cmap='gray', alpha=0.5)
axes[1, 1].set_title(f"Dots ({len(spec.dots)}) and Crossings ({len(spec.crossings)})")
for dot in spec.dots:
    axes[1, 1].plot(dot[0], dot[1], 'bo', markersize=10)
for crossing in spec.crossings:
    p1, p2, p3, p4 = crossing
    axes[1, 1].plot([p1[0], p2[0]], [p1[1], p2[1]], 'r-', linewidth=1, alpha=0.5)
    axes[1, 1].plot([p3[0], p4[0]], [p3[1], p4[1]], 'b-', linewidth=1, alpha=0.5)
axes[1, 1].axis('off')

# Zoomed view
# Find bounding box of net 0 pins
xs = [pos[0] for pos in pin_positions.values()]
ys = [pos[1] for pos in pin_positions.values()]
x_min, x_max = max(0, min(xs) - 100), min(img_array.shape[1], max(xs) + 100)
y_min, y_max = max(0, min(ys) - 100), min(img_array.shape[0], max(ys) + 100)

axes[1, 2].imshow(img_array[y_min:y_max, x_min:x_max], cmap='gray')
axes[1, 2].set_title("Zoomed Net 0 Region")
for pin, pos in pin_positions.items():
    if x_min <= pos[0] < x_max and y_min <= pos[1] < y_max:
        axes[1, 2].plot(pos[0] - x_min, pos[1] - y_min, 'ro', markersize=10)
        axes[1, 2].text(pos[0] - x_min, pos[1] - y_min - 15, pin, color='red', fontsize=12,
                       bbox=dict(boxstyle='round', facecolor='white', alpha=0.9))
# Draw segments in zoomed view
for seg in spec.segments:
    p1, p2 = seg
    if x_min <= p1[0] < x_max and y_min <= p1[1] < y_max:
        axes[1, 2].plot([p1[0] - x_min, p2[0] - x_min], [p1[1] - y_min, p2[1] - y_min], 
                       'g-', linewidth=2, alpha=0.6)
axes[1, 2].axis('off')

plt.tight_layout()
plt.savefig(debug_dir / "hard_0_analysis.png", dpi=150, bbox_inches='tight')
print(f"\nSaved: {debug_dir / 'hard_0_analysis.png'}")
