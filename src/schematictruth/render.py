"""PNG rendering with matplotlib."""

import io
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
from PIL import Image

from schematictruth.schema import DrawingSpec

# Use non-interactive backend
matplotlib.use('Agg')

# Find DejaVu Sans from matplotlib
_FONT_PATH = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"


def _draw_resistor(ax, x: int, y: int, orientation: str, grid: int):
    """Draw resistor zigzag symbol."""
    if orientation == "h":
        # Horizontal zigzag
        zigzag_width = grid * 0.8
        zigzag_height = grid * 0.3
        x_start = x - zigzag_width / 2
        x_end = x + zigzag_width / 2
        
        points_x = [
            x_start,
            x_start + zigzag_width * 0.1,
            x_start + zigzag_width * 0.3,
            x_start + zigzag_width * 0.5,
            x_start + zigzag_width * 0.7,
            x_start + zigzag_width * 0.9,
            x_end
        ]
        points_y = [
            y,
            y - zigzag_height / 2,
            y + zigzag_height / 2,
            y - zigzag_height / 2,
            y + zigzag_height / 2,
            y - zigzag_height / 2,
            y
        ]
        ax.plot(points_x, points_y, 'k-', linewidth=3, solid_capstyle='butt')
    else:  # vertical
        zigzag_height = grid * 0.8
        zigzag_width = grid * 0.3
        y_start = y - zigzag_height / 2
        y_end = y + zigzag_height / 2
        
        points_y = [
            y_start,
            y_start + zigzag_height * 0.1,
            y_start + zigzag_height * 0.3,
            y_start + zigzag_height * 0.5,
            y_start + zigzag_height * 0.7,
            y_start + zigzag_height * 0.9,
            y_end
        ]
        points_x = [
            x,
            x - zigzag_width / 2,
            x + zigzag_width / 2,
            x - zigzag_width / 2,
            x + zigzag_width / 2,
            x - zigzag_width / 2,
            x
        ]
        ax.plot(points_x, points_y, 'k-', linewidth=3, solid_capstyle='butt')


def _draw_capacitor(ax, x: int, y: int, orientation: str, grid: int):
    """Draw capacitor as two parallel plates."""
    plate_length = grid * 0.6
    plate_gap = grid * 0.2
    
    if orientation == "h":
        # Vertical plates
        x1 = x - plate_gap / 2
        x2 = x + plate_gap / 2
        y_top = y - plate_length / 2
        y_bottom = y + plate_length / 2
        
        ax.plot([x1, x1], [y_top, y_bottom], 'k-', linewidth=3)
        ax.plot([x2, x2], [y_top, y_bottom], 'k-', linewidth=3)
    else:  # vertical
        # Horizontal plates
        y1 = y - plate_gap / 2
        y2 = y + plate_gap / 2
        x_left = x - plate_length / 2
        x_right = x + plate_length / 2
        
        ax.plot([x_left, x_right], [y1, y1], 'k-', linewidth=3)
        ax.plot([x_left, x_right], [y2, y2], 'k-', linewidth=3)


def _draw_voltage_source(ax, x: int, y: int, orientation: str, grid: int):
    """Draw voltage source as long/short plates with + by long plate."""
    long_plate = grid * 0.6
    short_plate = grid * 0.3
    plate_gap = grid * 0.3
    
    if orientation == "h":
        # Vertical plates
        x_long = x - plate_gap / 2
        x_short = x + plate_gap / 2
        
        # Long plate (positive)
        y_top = y - long_plate / 2
        y_bottom = y + long_plate / 2
        ax.plot([x_long, x_long], [y_top, y_bottom], 'k-', linewidth=3)
        
        # Short plate
        y_top_short = y - short_plate / 2
        y_bottom_short = y + short_plate / 2
        ax.plot([x_short, x_short], [y_top_short, y_bottom_short], 'k-', linewidth=3)
        
        # + symbol next to long plate
        plus_x = x_long - grid * 0.15
        plus_size = grid * 0.1
        ax.plot([plus_x - plus_size, plus_x + plus_size], [y, y], 'k-', linewidth=2)
        ax.plot([plus_x, plus_x], [y - plus_size, y + plus_size], 'k-', linewidth=2)
    else:  # vertical
        # Horizontal plates
        y_long = y - plate_gap / 2
        y_short = y + plate_gap / 2
        
        # Long plate (positive)
        x_left = x - long_plate / 2
        x_right = x + long_plate / 2
        ax.plot([x_left, x_right], [y_long, y_long], 'k-', linewidth=3)
        
        # Short plate
        x_left_short = x - short_plate / 2
        x_right_short = x + short_plate / 2
        ax.plot([x_left_short, x_right_short], [y_short, y_short], 'k-', linewidth=3)
        
        # + symbol next to long plate
        plus_y = y_long - grid * 0.15
        plus_size = grid * 0.1
        ax.plot([x, x], [plus_y - plus_size, plus_y + plus_size], 'k-', linewidth=2)
        ax.plot([x - plus_size, x + plus_size], [plus_y, plus_y], 'k-', linewidth=2)


def render(spec: DrawingSpec) -> bytes:
    """
    Render DrawingSpec to PNG bytes.
    
    Returns PNG with no metadata text chunks.
    """
    # Create figure with exact pixel dimensions
    dpi = 100
    fig_width = spec.canvas_w / dpi
    fig_height = spec.canvas_h / dpi
    
    fig, ax = plt.subplots(figsize=(fig_width, fig_height), dpi=dpi)
    
    # Set up coordinate system (origin at top-left, y increases downward)
    ax.set_xlim(0, spec.canvas_w)
    ax.set_ylim(spec.canvas_h, 0)  # Inverted y-axis
    ax.set_aspect('equal')
    ax.axis('off')
    
    # White background
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')
    
    # Draw segments (wires)
    for seg in spec.segments:
        p1, p2 = seg
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], 'k-', linewidth=3, solid_capstyle='butt')
    
    # Draw dots (connection points)
    for dot in spec.dots:
        circle = Circle(dot, radius=spec.grid * 0.08, color='black', zorder=10)
        ax.add_patch(circle)
    
    # Draw component symbols
    for symbol in spec.symbols:
        sym_type = symbol["type"]
        pos = symbol["pos"]
        orientation = symbol["orientation"]
        
        if sym_type == "R":
            _draw_resistor(ax, pos[0], pos[1], orientation, spec.grid)
        elif sym_type == "C":
            _draw_capacitor(ax, pos[0], pos[1], orientation, spec.grid)
        elif sym_type == "V":
            _draw_voltage_source(ax, pos[0], pos[1], orientation, spec.grid)
    
    # Draw component tags
    for tag, pos in spec.tags.items():
        ax.text(
            pos[0], pos[1], tag,
            fontsize=16,
            ha='center', va='center',
            family='DejaVu Sans',
            weight='normal',
            color='black'
        )
    
    # Remove all margins
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    
    # Render to bytes without metadata
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=dpi, bbox_inches='tight', pad_inches=0)
    plt.close(fig)
    
    # Strip metadata using PIL
    buf.seek(0)
    img = Image.open(buf)
    
    # Save without text chunks
    out_buf = io.BytesIO()
    img.save(out_buf, format='PNG', optimize=False)
    
    return out_buf.getvalue()
