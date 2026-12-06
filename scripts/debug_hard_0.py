"""Debug hard seed 0 gate failure."""

import sys
import json
import numpy as np
from pathlib import Path
from PIL import Image
import matplotlib.pyplot as plt
from scipy import ndimage

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from schematictruth.topology import generate_circuit
from schematictruth.layout import layout
from schematictruth.render import render
from schematictruth.verify_geometry import verify_geometry


def debug_hard_0():
    """Debug hard seed 0."""
    circuit = generate_circuit(seed=0, difficulty="hard")
    spec = layout(circuit)
    png_bytes = render(spec)
    
    # Create debug output directory
    debug_dir = Path("debug_out")
    debug_dir.mkdir(exist_ok=True)
    
    # Save rendered image
    with open(debug_dir / "hard_0_rendered.png", "wb") as f:
        f.write(png_bytes)
    
    # Save DrawingSpec as JSON
    with open(debug_dir / "hard_0_spec.json", "w") as f:
        json.dump(spec.model_dump(), f, indent=2)
    
    # Get pin-to-net mapping from geometry
    pin_to_net = verify_geometry(spec)
    
    # Load image and convert to binary mask
    img = Image.open(debug_dir / "hard_0_rendered.png")
    img_gray = img.convert('L')
    img_array = np.array(img_gray)
    
    # Binary mask: 1 for wire (black), 0 for background (white)
    wire_mask = (img_array < 128).astype(np.uint8)
    
    # Build net masks from geometry
    nets = {}
    for pin, net_id in pin_to_net.items():
        if net_id not in nets:
            nets[net_id] = []
        nets[net_id].append(pin)
    
    print(f"Circuit: {len(circuit.components)} components, {len(nets)} nets")
    print()
    
    # Check each net for connectivity in raster
    for net_id, pins in sorted(nets.items()):
        # Build mask for this net from pin coordinates
        net_mask = np.zeros_like(wire_mask)
        
        # Get all segments that connect pins in this net
        for seg in spec.segments:
            if seg.net in pins:
                # Rasterize this segment
                x1, y1 = seg.x1, seg.y1
                x2, y2 = seg.x2, seg.y2
                
                # Draw line on net_mask
                # Simple Bresenham-like approach
                dx = abs(x2 - x1)
                dy = abs(y2 - y1)
                steps = max(dx, dy)
                
                if steps > 0:
                    for i in range(steps + 1):
                        t = i / steps
                        x = int(x1 + t * (x2 - x1))
                        y = int(y1 + t * (y2 - y1))
                        
                        # 3-pixel radius for wire thickness
                        for dy_offset in range(-3, 4):
                            for dx_offset in range(-3, 4):
                                ny = y + dy_offset
                                nx = x + dx_offset
                                if 0 <= ny < net_mask.shape[0] and 0 <= nx < net_mask.shape[1]:
                                    net_mask[ny, nx] = 1
        
        # Also add dots at pins
        for comp in circuit.components:
            if comp.pin_a in pins:
                for dy in range(-5, 6):
                    for dx in range(-5, 6):
                        y = spec.pins[comp.pin_a][1] + dy
                        x = spec.pins[comp.pin_a][0] + dx
                        if 0 <= y < net_mask.shape[0] and 0 <= x < net_mask.shape[1]:
                            net_mask[y, x] = 1
            if comp.pin_b in pins:
                for dy in range(-5, 6):
                    for dx in range(-5, 6):
                        y = spec.pins[comp.pin_b][1] + dy
                        x = spec.pins[comp.pin_b][0] + dx
                        if 0 <= y < net_mask.shape[0] and 0 <= x < net_mask.shape[1]:
                            net_mask[y, x] = 1
        
        # Intersect with actual wire pixels
        net_mask = net_mask & wire_mask
        
        # Label connected components
        labeled, num_components = ndimage.label(net_mask)
        
        if num_components > 1:
            print(f"Net {net_id} with pins {sorted(pins)} has {num_components} disconnected components")
            
            # Create debug visualization
            fig, axes = plt.subplots(1, 3, figsize=(18, 6))
            
            # Original image
            axes[0].imshow(img_array, cmap='gray')
            axes[0].set_title(f"Original Image")
            axes[0].axis('off')
            
            # Net mask with components colored
            colored_components = np.zeros((*net_mask.shape, 3), dtype=np.uint8)
            colors = [
                [255, 0, 0],    # Red
                [0, 255, 0],    # Green
                [0, 0, 255],    # Blue
                [255, 255, 0],  # Yellow
                [255, 0, 255],  # Magenta
                [0, 255, 255],  # Cyan
            ]
            
            for comp_id in range(1, num_components + 1):
                mask = labeled == comp_id
                color = colors[(comp_id - 1) % len(colors)]
                colored_components[mask] = color
            
            axes[1].imshow(colored_components)
            axes[1].set_title(f"Net {net_id} Components ({num_components})")
            
            # Mark pin positions
            for pin in pins:
                x, y = spec.pins[pin]
                axes[1].plot(x, y, 'wo', markersize=10, markeredgecolor='black', markeredgewidth=2)
                axes[1].text(x, y - 20, pin, color='white', fontsize=8, 
                           bbox=dict(boxstyle='round', facecolor='black', alpha=0.7))
            axes[1].axis('off')
            
            # Zoom on problem area
            ys, xs = np.where(net_mask > 0)
            if len(ys) > 0:
                y_min, y_max = max(0, ys.min() - 50), min(net_mask.shape[0], ys.max() + 50)
                x_min, x_max = max(0, xs.min() - 50), min(net_mask.shape[1], xs.max() + 50)
                
                axes[2].imshow(img_array[y_min:y_max, x_min:x_max], cmap='gray')
                axes[2].set_title(f"Zoomed Region")
                
                # Mark pins in zoomed view
                for pin in pins:
                    x, y = spec.pins[pin]
                    if x_min <= x < x_max and y_min <= y < y_max:
                        axes[2].plot(x - x_min, y - y_min, 'ro', markersize=8)
                        axes[2].text(x - x_min, y - y_min - 15, pin, color='red', fontsize=8,
                                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.7))
                axes[2].axis('off')
            
            plt.tight_layout()
            plt.savefig(debug_dir / f"net_{net_id}_components.png", dpi=150, bbox_inches='tight')
            plt.close()
            
            print(f"  Saved debug image: net_{net_id}_components.png")
            print()
        else:
            print(f"Net {net_id} with pins {sorted(pins)}: OK ({num_components} component)")


if __name__ == "__main__":
    debug_hard_0()
