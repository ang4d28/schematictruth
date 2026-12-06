"""Geometric layout verification using union-find on DrawingSpec."""

from schematictruth.schema import DrawingSpec


class UnionFind:
    """Union-find data structure for tracking connected components."""
    
    def __init__(self):
        self.parent = {}
        self.rank = {}
    
    def make_set(self, x):
        """Create a new set containing x."""
        if x not in self.parent:
            self.parent[x] = x
            self.rank[x] = 0
    
    def find(self, x):
        """Find the root of the set containing x."""
        self.make_set(x)
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]
    
    def union(self, x, y):
        """Union the sets containing x and y."""
        root_x = self.find(x)
        root_y = self.find(y)
        
        if root_x == root_y:
            return
        
        # Union by rank
        if self.rank[root_x] < self.rank[root_y]:
            self.parent[root_x] = root_y
        elif self.rank[root_x] > self.rank[root_y]:
            self.parent[root_y] = root_x
        else:
            self.parent[root_y] = root_x
            self.rank[root_x] += 1


def _segments_touch(seg1, seg2) -> bool:
    """Check if two segments share an endpoint."""
    p1_start, p1_end = seg1
    p2_start, p2_end = seg2
    
    return (p1_start == p2_start or p1_start == p2_end or
            p1_end == p2_start or p1_end == p2_end)


def _point_on_segment(point, segment) -> bool:
    """Check if a point lies on a segment (axis-aligned)."""
    p1, p2 = segment
    x, y = point
    
    # Check if point is on horizontal segment
    if p1[1] == p2[1] == y:
        min_x = min(p1[0], p2[0])
        max_x = max(p1[0], p2[0])
        return min_x <= x <= max_x
    
    # Check if point is on vertical segment
    if p1[0] == p2[0] == x:
        min_y = min(p1[1], p2[1])
        max_y = max(p1[1], p2[1])
        return min_y <= y <= max_y
    
    return False


def _segments_cross_at(seg1, seg2) -> tuple[int, int] | None:
    """
    Check if two axis-aligned segments cross.
    Returns crossing point if they cross, None otherwise.
    """
    p1, p2 = seg1
    p3, p4 = seg2
    
    # One must be horizontal, one vertical
    if p1[1] == p2[1] and p3[0] == p4[0]:
        # seg1 horizontal, seg2 vertical
        h_y = p1[1]
        v_x = p3[0]
        
        h_x_min, h_x_max = min(p1[0], p2[0]), max(p1[0], p2[0])
        v_y_min, v_y_max = min(p3[1], p4[1]), max(p3[1], p4[1])
        
        if h_x_min < v_x < h_x_max and v_y_min < h_y < v_y_max:
            return (v_x, h_y)
    
    elif p1[0] == p2[0] and p3[1] == p4[1]:
        # seg1 vertical, seg2 horizontal
        v_x = p1[0]
        h_y = p3[1]
        
        v_y_min, v_y_max = min(p1[1], p2[1]), max(p1[1], p2[1])
        h_x_min, h_x_max = min(p3[0], p4[0]), max(p3[0], p4[0])
        
        if h_x_min < v_x < h_x_max and v_y_min < h_y < v_y_max:
            return (v_x, h_y)
    
    return None


def verify_geometry(spec: DrawingSpec) -> dict[str, int]:
    """
    Build nets from DrawingSpec using union-find.
    
    Rules:
    - Touching endpoints connect
    - T-contacts connect (segment endpoint on another segment)
    - Dotted crossings connect
    - Plain crossings do NOT connect
    
    Returns pin->net mapping where net is an integer ID.
    """
    uf = UnionFind()
    
    # Create a unique identifier for each segment endpoint
    segment_points = set()
    for seg in spec.segments:
        segment_points.add(seg[0])
        segment_points.add(seg[1])
        uf.make_set(seg[0])
        uf.make_set(seg[1])
    
    # Connect endpoints within each segment
    for seg in spec.segments:
        uf.union(seg[0], seg[1])
    
    # Connect touching segments (shared endpoints)
    for i, seg1 in enumerate(spec.segments):
        for seg2 in spec.segments[i+1:]:
            if _segments_touch(seg1, seg2):
                uf.union(seg1[0], seg2[0])
    
    # Connect T-junctions (segment endpoint on another segment)
    for point in segment_points:
        for seg in spec.segments:
            if point not in seg and _point_on_segment(point, seg):
                # T-junction: point touches seg
                uf.union(point, seg[0])
    
    # Connect crossings with dots
    dot_set = set(spec.dots)
    for i, seg1 in enumerate(spec.segments):
        for seg2 in spec.segments[i+1:]:
            crossing = _segments_cross_at(seg1, seg2)
            if crossing and crossing in dot_set:
                # Dotted crossing: connect the nets
                uf.union(seg1[0], seg2[0])
    
    # Map pins to net IDs
    pin_to_net = {}
    for pin, pos in spec.pins.items():
        # Find which net this pin belongs to
        # Pins connect to segments at their position
        connected = False
        for seg in spec.segments:
            if pos == seg[0] or pos == seg[1] or _point_on_segment(pos, seg):
                net_root = uf.find(seg[0])
                # Normalize net ID to be deterministic
                pin_to_net[pin] = net_root
                connected = True
                break
        
        if not connected:
            # Isolated pin (shouldn't happen in valid circuits)
            pin_to_net[pin] = pos
    
    # Normalize net IDs to integers
    unique_nets = {}
    next_id = 0
    normalized = {}
    
    for pin, net in pin_to_net.items():
        if net not in unique_nets:
            unique_nets[net] = next_id
            next_id += 1
        normalized[pin] = unique_nets[net]
    
    return normalized
