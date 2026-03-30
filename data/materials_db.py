# Material Database for Structural Analysis
# Properties: tensile_strength (MPa), compressive_strength (MPa), cost_per_unit, density (kg/m3)

MATERIALS_DATABASE = {
    "AAC_Blocks": {
        "name": "AAC (Autoclaved Aerated Concrete) Blocks",
        "type": "partition",
        "tensile_strength": 0.5,  # MPa
        "compressive_strength": 3.5,  # MPa
        "cost_per_unit": 150,  # per m3
        "density": 600,  # kg/m3
        "suitable_for": ["partition_walls", "infill_walls"]
    },
    "Red_Brick": {
        "name": "Red Brick (Clay)",
        "type": "load_bearing",
        "tensile_strength": 1.0,  # MPa
        "compressive_strength": 3.5,  # MPa
        "cost_per_unit": 200,  # per m3
        "density": 1900,  # kg/m3
        "suitable_for": ["load_bearing_walls", "masonry"]
    },
    "Concrete_Blocks": {
        "name": "Concrete Blocks",
        "type": "load_bearing",
        "tensile_strength": 1.5,  # MPa
        "compressive_strength": 8.0,  # MPa
        "cost_per_unit": 250,  # per m3
        "density": 1850,  # kg/m3
        "suitable_for": ["load_bearing_walls", "basement"]
    },
    "RCC": {
        "name": "Reinforced Concrete (RCC)",
        "type": "structural",
        "tensile_strength": 2.5,  # MPa
        "compressive_strength": 30.0,  # MPa
        "cost_per_unit": 1600,  # per m3
        "density": 2400,  # kg/m3
        "suitable_for": ["columns", "beams", "slabs", "load_bearing"]
    },
    "Steel_Frames": {
        "name": "Structural Steel",
        "type": "structural",
        "tensile_strength": 250.0,  # MPa
        "compressive_strength": 250.0,  # MPa
        "cost_per_unit": 2000,  # per unit (kg)
        "density": 7850,  # kg/m3
        "suitable_for": ["columns", "beams", "high_rise"]
    },
    "Gypsum_Partition": {
        "name": "Gypsum Board Partition",
        "type": "partition",
        "tensile_strength": 0.1,  # MPa
        "compressive_strength": 0.5,  # MPa
        "cost_per_unit": 100,  # per m3
        "density": 800,  # kg/m3
        "suitable_for": ["partition_walls", "false_ceiling"]
    }
}

def get_material_score(material_name, wall_type="load_bearing"):
    """
    Calculate material score based on cost-strength tradeoff
    Formula: Score = (tensile_strength + compressive_strength) / cost_per_unit
    Higher score = better cost-effectiveness
    """
    if material_name not in MATERIALS_DATABASE:
        return None
    
    mat = MATERIALS_DATABASE[material_name]
    
    # Avoid division by zero
    if mat["cost_per_unit"] == 0:
        return float('inf')
    
    strength = mat["tensile_strength"] + mat["compressive_strength"]
    score = strength / mat["cost_per_unit"]
    
    return {
        "material": material_name,
        "name": mat["name"],
        "score": round(score, 6),
        "strength": strength,
        "cost": mat["cost_per_unit"],
        "density": mat["density"],
        "type": mat["type"]
    }

def recommend_material_for_wall(wall_type, wall_span=None):
    """
    Recommend best material for a wall type
    wall_type: 'load_bearing' or 'partition'
    wall_span: length in meters (for structural adequacy check)
    """
    best_material = None
    best_score = -1
    
    for mat_name in MATERIALS_DATABASE:
        mat = MATERIALS_DATABASE[mat_name]
        
        # Filter by wall type suitability
        if wall_type == "load_bearing":
            if wall_type not in mat["suitable_for"] and "load_bearing" not in mat["suitable_for"]:
                continue
        elif wall_type == "partition":
            if "partition" not in mat["suitable_for"]:
                continue
        
        score_data = get_material_score(mat_name)
        if score_data and score_data["score"] > best_score:
            best_score = score_data["score"]
            best_material = score_data
    
    return best_material
