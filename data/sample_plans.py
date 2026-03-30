"""
Sample Floor Plans - Synthetic data for testing and validation
Plan A: Simple rectangular layout (Baseline)
Plan B: Multi-room with kitchen/laundry (Primary evaluation)
Plan C: L-shaped outline (Non-rectangular boundary)
"""

def create_plan_a():
    """Plan A: Simple 10m x 8m rectangular layout with one central partition"""
    walls = [
        # Outer boundary
        {"start": (0, 0), "end": (10000, 0), "length": 10000, "angle": 0},     # Bottom
        {"start": (10000, 0), "end": (10000, 8000), "length": 8000, "angle": 90},   # Right
        {"start": (10000, 8000), "end": (0, 8000), "length": 10000, "angle": 180},  # Top
        {"start": (0, 8000), "end": (0, 0), "length": 8000, "angle": 270},          # Left
        
        # Central partition wall
        {"start": (5000, 0), "end": (5000, 8000), "length": 8000, "angle": 90},     # Central
    ]
    
    rooms = [
        {
            "area": 40000,
            "centroid": (2500, 4000),
            "vertices": [[0, 0], [5000, 0], [5000, 8000], [0, 8000]]
        },
        {
            "area": 40000,
            "centroid": (7500, 4000),
            "vertices": [[5000, 0], [10000, 0], [10000, 8000], [5000, 8000]]
        }
    ]
    
    return {
        "name": "Plan A - Simple Rectangular",
        "description": "Baseline 10m x 8m rectangle with central partition",
        "walls": walls,
        "rooms": rooms,
        "total_area": 80000  # 80 m2
    }

def create_plan_b():
    """Plan B: Multi-room 15m x 12m layout with living, bedrooms, kitchen, laundry"""
    walls = [
        # Outer boundary
        {"start": (0, 0), "end": (15000, 0), "length": 15000, "angle": 0},
        {"start": (15000, 0), "end": (15000, 12000), "length": 12000, "angle": 90},
        {"start": (15000, 12000), "end": (0, 12000), "length": 15000, "angle": 180},
        {"start": (0, 12000), "end": (0, 0), "length": 12000, "angle": 270},
        
        # Internal partitions
        {"start": (5000, 0), "end": (5000, 7000), "length": 7000, "angle": 90},      # Left vertical
        {"start": (10000, 0), "end": (10000, 12000), "length": 12000, "angle": 90},  # Right vertical
        {"start": (0, 7000), "end": (5000, 7000), "length": 5000, "angle": 0},       # Horizontal
        {"start": (5000, 7000), "end": (10000, 7000), "length": 5000, "angle": 0},   # Horizontal
        {"start": (10000, 5000), "end": (15000, 5000), "length": 5000, "angle": 0},  # Horizontal
    ]
    
    rooms = [
        {
            "name": "Master Bedroom",
            "area": 35000,
            "centroid": (2500, 3500),
            "vertices": [[0, 0], [5000, 0], [5000, 7000], [0, 7000]]
        },
        {
            "name": "Living Room",
            "area": 35000,
            "centroid": (7500, 3500),
            "vertices": [[5000, 0], [10000, 0], [10000, 7000], [5000, 7000]]
        },
        {
            "name": "Kitchen",
            "area": 25000,
            "centroid": (12500, 2500),
            "vertices": [[10000, 0], [15000, 0], [15000, 5000], [10000, 5000]]
        },
        {
            "name": "Laundry/Utility",
            "area": 15000,
            "centroid": (12500, 8000),
            "vertices": [[10000, 5000], [15000, 5000], [15000, 12000], [10000, 12000]]
        },
        {
            "name": "Bedroom 2",
            "area": 25000,
            "centroid": (2500, 9500),
            "vertices": [[0, 7000], [5000, 7000], [5000, 12000], [0, 12000]]
        },
        {
            "name": "Hallway",
            "area": 20000,
            "centroid": (7500, 9500),
            "vertices": [[5000, 7000], [10000, 7000], [10000, 12000], [5000, 12000]]
        }
    ]
    
    return {
        "name": "Plan B - Multi-room Residential",
        "description": "15m x 12m layout with living, 2 bedrooms, kitchen, laundry",
        "walls": walls,
        "rooms": rooms,
        "total_area": 180000  # 180 m2
    }

def create_plan_c():
    """Plan C: L-shaped layout testing non-rectangular boundary"""
    walls = [
        # Outer boundary (L-shape)
        {"start": (0, 0), "end": (12000, 0), "length": 12000, "angle": 0},      # Bottom
        {"start": (12000, 0), "end": (12000, 8000), "length": 8000, "angle": 90},   # Right bottom
        {"start": (12000, 8000), "end": (8000, 8000), "length": 4000, "angle": 180},# Top right horizontal
        {"start": (8000, 8000), "end": (8000, 12000), "length": 4000, "angle": 90}, # Right top vertical
        {"start": (8000, 12000), "end": (0, 12000), "length": 8000, "angle": 180},  # Top
        {"start": (0, 12000), "end": (0, 0), "length": 12000, "angle": 270},        # Left
        
        # Internal partitions
        {"start": (4000, 0), "end": (4000, 8000), "length": 8000, "angle": 90},     # Left vertical
        {"start": (0, 6000), "end": (8000, 6000), "length": 8000, "angle": 0},      # Horizontal divider
        {"start": (8000, 8000), "end": (8000, 12000), "length": 4000, "angle": 90}, # Upper vertical
    ]
    
    rooms = [
        {
            "name": "Living Room",
            "area": 48000,
            "centroid": (6000, 3000),
            "vertices": [[0, 0], [12000, 0], [12000, 6000], [0, 6000]]
        },
        {
            "name": "Kitchen/Dining",
            "area": 32000,
            "centroid": (6000, 10000),
            "vertices": [[0, 6000], [8000, 6000], [8000, 12000], [0, 12000]]
        },
        {
            "name": "Bedroom",
            "area": 32000,
            "centroid": (10000, 10000),
            "vertices": [[8000, 6000], [12000, 6000], [12000, 8000], [8000, 8000], [8000, 12000]]
        }
    ]
    
    return {
        "name": "Plan C - L-Shaped Layout",
        "description": "L-shaped layout testing non-rectangular boundary handling",
        "walls": walls,
        "rooms": rooms,
        "total_area": 112000  # 112 m2
    }

def get_sample_floor_plans():
    """Return all sample floor plans"""
    return {
        "Plan_A": create_plan_a(),
        "Plan_B": create_plan_b(),
        "Plan_C": create_plan_c()
    }

def get_floor_plan(plan_name):
    """Get specific floor plan by name"""
    plans = get_sample_floor_plans()
    return plans.get(plan_name)
