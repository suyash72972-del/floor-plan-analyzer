"""
Stage 3: 2D → 3D Model Generation
Extrudes walls to standard 3m height and adds floor slab.
Generates output for Three.js browser rendering.
"""

import json
import math
from typing import List, Dict, Tuple
import numpy as np

class Model3DGenerator:
    """Generates 3D model data from 2D geometry"""
    
    WALL_HEIGHT = 3.0  # meters
    SLAB_THICKNESS = 0.15  # meters (standard concrete slab)
    
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.vertices_map = {}  # (x, y, z) -> vertex_id
        self.materials = {}
        self.elements = []  # List of physical elements with properties
        
    def _add_vertex(self, x: float, y: float, z: float) -> int:
        """Add a vertex, return vertex_id (avoiding duplicates)"""
        vertex_key = (round(x, 2), round(y, 2), round(z, 2))
        
        if vertex_key in self.vertices_map:
            return self.vertices_map[vertex_key]
        
        vertex_id = len(self.vertices)
        self.vertices.append([x, y, z])
        self.vertices_map[vertex_key] = vertex_id
        
        return vertex_id
    
    def _add_face(self, vertex_ids: List[int], material_id: str = "default"):
        """Add a face (triangle or quad)"""
        face = {
            "vertices": vertex_ids,
            "material": material_id
        }
        self.faces.append(face)
    
    def extrude_wall(self, start_2d: Tuple[float, float], 
                    end_2d: Tuple[float, float],
                    thickness: float = 0.2,
                    wall_type: str = "partition",
                    material_recommendation: str = "AAC_Blocks") -> Dict:
        """
        Extrude a 2D wall line into a 3D wall element
        Creates a box from ground level (z=0) to WALL_HEIGHT
        """
        sx, sy = start_2d
        ex, ey = end_2d
        
        # Wall direction vector
        dx = ex - sx
        dy = ey - sy
        length = math.sqrt(dx*dx + dy*dy)
        
        if length < 0.01:  # Skip degenerate walls
            return None
        
        # Perpendicular vector (thickness direction)
        px = -dy / length * thickness / 2
        py = dx / length * thickness / 2
        
        # 8 vertices for a wall box (front and back faces)
        v0 = self._add_vertex(sx - px, sy - py, 0)  # front-bottom-start
        v1 = self._add_vertex(sx + px, sy + py, 0)  # back-bottom-start
        v2 = self._add_vertex(ex + px, ey + py, 0)  # back-bottom-end
        v3 = self._add_vertex(ex - px, ey - py, 0)  # front-bottom-end
        
        v4 = self._add_vertex(sx - px, sy - py, self.WALL_HEIGHT)  # front-top-start
        v5 = self._add_vertex(sx + px, sy + py, self.WALL_HEIGHT)  # back-top-start
        v6 = self._add_vertex(ex + px, ey + py, self.WALL_HEIGHT)  # back-top-end
        v7 = self._add_vertex(ex - px, ey - py, self.WALL_HEIGHT)  # front-top-end
        
        # Create faces
        mat_id = f"wall_{wall_type}_{material_recommendation}"
        
        # Bottom face
        self._add_face([v0, v3, v2, v1], mat_id)
        
        # Top face
        self._add_face([v4, v5, v6, v7], mat_id)
        
        # Front face
        self._add_face([v0, v4, v7, v3], mat_id)
        
        # Back face
        self._add_face([v1, v2, v6, v5], mat_id)
        
        # Side faces
        self._add_face([v0, v1, v5, v4], mat_id)
        self._add_face([v3, v7, v6, v2], mat_id)
        
        # Record element
        element = {
            "type": "wall",
            "wall_type": wall_type,
            "vertices": [v0, v1, v2, v3, v4, v5, v6, v7],
            "length": length,
            "height": self.WALL_HEIGHT,
            "thickness": thickness,
            "volume": length * self.WALL_HEIGHT * thickness,
            "material": material_recommendation,
            "material_id": mat_id
        }
        self.elements.append(element)
        
        return element
    
    def create_floor_slab(self, floor_vertices: List[Tuple[float, float]], 
                         material: str = "RCC") -> Dict:
        """
        Create a floor slab from a polygon boundary
        floor_vertices: list of (x, y) coordinates for slab boundary
        """
        if len(floor_vertices) < 3:
            return None
        
        # Calculate slab area
        area = self._polygon_area(floor_vertices)
        volume = area * self.SLAB_THICKNESS
        
        # Add slab vertices at z=0 (bottom) and z=SLAB_THICKNESS (top)
        bottom_vertices = []
        top_vertices = []
        
        for x, y in floor_vertices:
            v_bottom = self._add_vertex(x, y, 0)
            v_top = self._add_vertex(x, y, self.SLAB_THICKNESS)
            bottom_vertices.append(v_bottom)
            top_vertices.append(v_top)
        
        mat_id = f"slab_{material}"
        
        # Bottom face
        self._add_face(bottom_vertices, mat_id)
        
        # Top face (reversed for outward normal)
        self._add_face(list(reversed(top_vertices)), mat_id)
        
        # Side faces
        for i in range(len(bottom_vertices)):
            next_i = (i + 1) % len(bottom_vertices)
            self._add_face([
                bottom_vertices[i],
                bottom_vertices[next_i],
                top_vertices[next_i],
                top_vertices[i]
            ], mat_id)
        
        # Record element
        element = {
            "type": "slab",
            "vertices": bottom_vertices + top_vertices,
            "area": area,
            "thickness": self.SLAB_THICKNESS,
            "volume": volume,
            "material": material,
            "material_id": mat_id
        }
        self.elements.append(element)
        
        return element
    
    @staticmethod
    def _polygon_area(vertices: List[Tuple[float, float]]) -> float:
        """Calculate polygon area using shoelace formula"""
        if len(vertices) < 3:
            return 0
        
        area = 0
        for i in range(len(vertices)):
            x1, y1 = vertices[i]
            x2, y2 = vertices[(i + 1) % len(vertices)]
            area += x1 * y2 - x2 * y1
        
        return abs(area) / 2
    
    def get_three_js_scene(self) -> Dict:
        """
        Generate Three.js compatible scene data
        """
        return {
            "metadata": {
                "version": 4.5,
                "type": "Object",
                "generator": "FloorPlanAnalyzer"
            },
            "geometries": [
                {
                    "uuid": "main-geometry",
                    "type": "BufferGeometry",
                    "data": {
                        "attributes": {
                            "position": {
                                "itemSize": 3,
                                "type": "Float32Array",
                                "array": [coord for vertex in self.vertices for coord in vertex]
                            }
                        },
                        "index": {
                            "itemSize": 1,
                            "type": "Uint32Array",
                            "array": [idx for face in self.faces for idx in face["vertices"]]
                        }
                    }
                }
            ],
            "materials": self._generate_materials(),
            "object": {
                "uuid": "scene",
                "type": "Scene",
                "children": self._generate_objects()
            }
        }
    
    def _generate_materials(self) -> List[Dict]:
        """Generate material definitions for Three.js"""
        materials = []
        material_colors = {
            "load_bearing": "#8B4513",      # Brown
            "partition": "#D3D3D3",          # Light gray
            "slab": "#A9A9A9",               # Dark gray
        }
        
        for element in self.elements:
            mat_id = element.get("material_id", "default")
            if not any(m["uuid"] == mat_id for m in materials):
                wall_type = element.get("wall_type", "slab")
                color = material_colors.get(wall_type, "#808080")
                
                materials.append({
                    "uuid": mat_id,
                    "type": "MeshPhongMaterial",
                    "color": color,
                    "emissive": 0x000000,
                    "specular": 0x111111,
                    "shininess": 200
                })
        
        return materials
    
    def _generate_objects(self) -> List[Dict]:
        """Generate object definitions for Three.js"""
        objects = []
        
        for i, element in enumerate(self.elements):
            obj = {
                "uuid": f"element-{i}",
                "type": "Mesh",
                "geometry": "main-geometry",
                "material": element.get("material_id", "default"),
                "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
                "userData": {
                    "type": element["type"],
                    "material": element["material"],
                    "volume": element["volume"]
                }
            }
            objects.append(obj)
        
        return objects
    
    def generate_3d_model(self, graph: Dict, material_recommendations: Dict) -> Dict:
        """
        Generate complete 3D model from graph and material recommendations
        """
        # Extract nodes
        nodes_data = graph["nodes_data"]
        
        # Extract edges and extrude walls
        edges_data = graph["edges_data"]
        for wall_id, wall_data in edges_data.items():
            start_node_id = wall_data["start"]
            end_node_id = wall_data["end"]
            
            x1, y1, _ = nodes_data[start_node_id]
            x2, y2, _ = nodes_data[end_node_id]
            
            # Get material recommendation for this wall
            material = material_recommendations.get(wall_id, "AAC_Blocks")
            
            self.extrude_wall(
                (x1, y1),
                (x2, y2),
                thickness=wall_data["thickness"],
                wall_type=wall_data["type"],
                material_recommendation=material
            )
        
        # Create floor slab from boundary
        all_vertices = [coords[:2] for coords in nodes_data.values()]
        if len(all_vertices) >= 3:
            self.create_floor_slab(all_vertices, material="RCC")
        
        return {
            "vertices": self.vertices,
            "faces": self.faces,
            "elements": self.elements,
            "three_js_scene": self.get_three_js_scene()
        }

def generate_3d_model(graph: Dict, material_recommendations: Dict = None) -> Dict:
    """Convenience function for 3D model generation"""
    if material_recommendations is None:
        material_recommendations = {}
    
    generator = Model3DGenerator()
    return generator.generate_3d_model(graph, material_recommendations)
