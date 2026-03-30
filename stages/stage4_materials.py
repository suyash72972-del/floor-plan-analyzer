"""
Stage 4: Material Analysis & Tradeoff
Recommends materials for each element using cost-strength weighted formula.
Formula: Score = (tensile_strength + compressive_strength) / cost_per_unit
"""

from typing import Dict, List
from data.materials_db import MATERIALS_DATABASE, get_material_score, recommend_material_for_wall

class MaterialAnalyzer:
    """Analyzes and recommends materials for structural elements"""
    
    def __init__(self):
        self.recommendations = {}
        self.material_costs = {}
        self.total_cost = 0
        
    def recommend_for_wall(self, wall_id: int, wall_data: Dict) -> Dict:
        """
        Recommend material for a specific wall
        wall_data should contain: type (load_bearing/partition), length, thickness
        """
        wall_type = wall_data.get("type", "partition")
        wall_length = wall_data.get("length", 0)
        thickness = wall_data.get("thickness", 0.2)
        
        # Get recommended material
        best_material = recommend_material_for_wall(wall_type, wall_length)
        
        if best_material is None:
            best_material = {
                "material": "AAC_Blocks",
                "name": "AAC Blocks",
                "score": 0,
                "cost": 150
            }
        
        # Calculate volume and cost
        volume = wall_length * 3.0 * thickness  # height = 3m standard
        cost = best_material["cost"] * volume
        
        recommendation = {
            "wall_id": wall_id,
            "wall_type": wall_type,
            "recommended_material": best_material["material"],
            "material_name": best_material["name"],
            "score": best_material["score"],
            "cost_per_unit": best_material["cost"],
            "volume": round(volume, 4),
            "total_cost": round(cost, 2),
            "length": wall_length,
            "thickness": thickness,
            "strength": best_material.get("strength", 0),
            "density": best_material.get("density", 0)
        }
        
        return recommendation
    
    def recommend_for_slab(self, slab_id: str, slab_data: Dict) -> Dict:
        """
        Recommend material for floor slab
        slab_data should contain: area, thickness, type
        """
        # RCC (Reinforced Concrete) is standard for slabs
        slab_type = slab_data.get("type", "floor_slab")
        area = slab_data.get("area", 0)
        thickness = slab_data.get("thickness", 0.15)
        
        slab_material = MATERIALS_DATABASE.get("RCC", {})
        material_score = get_material_score("RCC")
        
        volume = area * thickness
        cost = slab_material.get("cost_per_unit", 800) * volume
        
        recommendation = {
            "slab_id": slab_id,
            "type": slab_type,
            "recommended_material": "RCC",
            "material_name": slab_material.get("name", "Reinforced Concrete"),
            "score": material_score["score"] if material_score else 0,
            "cost_per_unit": slab_material.get("cost_per_unit", 800),
            "area": round(area, 2),
            "thickness": thickness,
            "volume": round(volume, 4),
            "total_cost": round(cost, 2),
            "strength": slab_material.get("compressive_strength", 30),
            "density": slab_material.get("density", 2400)
        }
        
        return recommendation
    
    def analyze_materials(self, graph: Dict, elements: List[Dict]) -> Dict:
        """
        Complete material analysis for all elements
        graph: geometry graph with edges and nodes
        elements: list of structural elements (walls, slabs, etc.)
        """
        material_recommendations = {}
        cost_breakdown = {
            "walls_total": 0,
            "slabs_total": 0,
            "materials": {}
        }
        
        # Analyze walls
        edges_data = graph.get("edges_data", {})
        for wall_id, wall_data in edges_data.items():
            recommendation = self.recommend_for_wall(int(wall_id), wall_data)
            material_recommendations[int(wall_id)] = recommendation["recommended_material"]
            
            # Track costs
            mat_name = recommendation["recommended_material"]
            if mat_name not in cost_breakdown["materials"]:
                cost_breakdown["materials"][mat_name] = {
                    "quantity": 0,
                    "unit": "m3",
                    "cost_per_unit": recommendation["cost_per_unit"],
                    "total_cost": 0
                }
            
            cost_breakdown["materials"][mat_name]["quantity"] += recommendation["volume"]
            cost_breakdown["materials"][mat_name]["total_cost"] += recommendation["total_cost"]
            cost_breakdown["walls_total"] += recommendation["total_cost"]
            
            self.recommendations[f"wall_{wall_id}"] = recommendation
        
        # Analyze slabs (from elements)
        for element in elements:
            if element.get("type") == "slab":
                slab_id = f"slab_{len(self.recommendations)}"
                recommendation = self.recommend_for_slab(slab_id, element)
                
                # Track costs
                mat_name = "RCC"
                if mat_name not in cost_breakdown["materials"]:
                    cost_breakdown["materials"][mat_name] = {
                        "quantity": 0,
                        "unit": "m3",
                        "cost_per_unit": recommendation["cost_per_unit"],
                        "total_cost": 0
                    }
                
                cost_breakdown["materials"][mat_name]["quantity"] += recommendation["volume"]
                cost_breakdown["materials"][mat_name]["total_cost"] += recommendation["total_cost"]
                cost_breakdown["slabs_total"] += recommendation["total_cost"]
                
                self.recommendations[slab_id] = recommendation
        
        cost_breakdown["total"] = cost_breakdown["walls_total"] + cost_breakdown["slabs_total"]
        
        return {
            "recommendations": self.recommendations,
            "material_map": material_recommendations,
            "cost_breakdown": cost_breakdown
        }
    
    def get_cost_summary(self) -> Dict:
        """Get summary of material costs"""
        by_material = {}
        total = 0
        
        for rec_id, recommendation in self.recommendations.items():
            mat = recommendation["recommended_material"]
            if mat not in by_material:
                by_material[mat] = {
                    "count": 0,
                    "total_cost": 0,
                    "avg_strength": 0
                }
            
            by_material[mat]["count"] += 1
            by_material[mat]["total_cost"] += recommendation["total_cost"]
            by_material[mat]["avg_strength"] += recommendation.get("strength", 0)
            total += recommendation["total_cost"]
        
        # Calculate averages
        for mat in by_material:
            if by_material[mat]["count"] > 0:
                by_material[mat]["avg_strength"] /= by_material[mat]["count"]
        
        return {
            "by_material": by_material,
            "total_cost": round(total, 2),
            "material_count": len(by_material)
        }
    
    def justify_recommendations(self) -> List[Dict]:
        """
        Generate justification for material recommendations
        Based on cost-strength tradeoff
        """
        justifications = []
        
        for rec_id, recommendation in self.recommendations.items():
            material = recommendation["recommended_material"]
            material_data = MATERIALS_DATABASE.get(material, {})
            wall_type = recommendation.get("wall_type", "slab")
            
            strength = recommendation.get("strength", 0)
            cost = recommendation.get("cost_per_unit", 0)
            
            if cost > 0:
                efficiency = strength / cost
            else:
                efficiency = 0
            
            justification = {
                "element_id": rec_id,
                "element_type": "wall" if "wall" in rec_id else "slab",
                "recommended_material": material,
                "material_name": material_data.get("name", material),
                "reason": f"Selected for {wall_type} due to optimal cost-strength efficiency (ratio: {efficiency:.4f})",
                "cost_efficiency_score": round(efficiency, 4),
                "suitable_for": material_data.get("suitable_for", []),
                "cost_per_unit": cost,
                "strength": strength
            }
            
            justifications.append(justification)
        
        return justifications

def analyze_materials(graph: Dict, elements: List[Dict]) -> Dict:
    """Convenience function for material analysis"""
    analyzer = MaterialAnalyzer()
    return analyzer.analyze_materials(graph, elements)
