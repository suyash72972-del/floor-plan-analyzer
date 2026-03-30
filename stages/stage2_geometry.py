"""
Stage 2: Geometry Reconstruction
Converts detected elements into a graph with nodes for corners and edges for walls.
Classifies walls as load-bearing vs. partition.
"""

import numpy as np
from typing import List, Dict, Tuple, Set
import math
from collections import defaultdict

class GeometryGraph:
    def __init__(self):
        self.nodes = {}  # corner_id -> (x, y, z)
        self.edges = {}  # wall_id -> {start_node, end_node, properties}
        self.node_counter = 0
        self.wall_counter = 0
        
    def add_node(self, x: float, y: float, z: float = 0) -> int:
        """Add a corner node, return node_id"""
        node_id = self.node_counter
        self.nodes[node_id] = (x, y, z)
        self.node_counter += 1
        return node_id
    
    def add_edge(self, start_node_id: int, end_node_id: int, 
                 wall_type: str = "partition", thickness: float = 0.2) -> int:
        """Add a wall edge between two nodes, return wall_id"""
        wall_id = self.wall_counter
        self.edges[wall_id] = {
            "start": start_node_id,
            "end": end_node_id,
            "type": wall_type,
            "thickness": thickness,  # meters
            "length": self._calculate_length(start_node_id, end_node_id)
        }
        self.wall_counter += 1
        return wall_id
    
    def _calculate_length(self, node1_id: int, node2_id: int) -> float:
        """Calculate distance between two nodes"""
        x1, y1, _ = self.nodes[node1_id]
        x2, y2, _ = self.nodes[node2_id]
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    
    def get_graph_dict(self) -> Dict:
        """Return graph as dictionary representation"""
        return {
            "nodes": len(self.nodes),
            "edges": len(self.edges),
            "nodes_data": self.nodes,
            "edges_data": self.edges
        }

class WallClassifier:
    """Classifies walls as load-bearing or partition based on structural analysis"""
    
    @staticmethod
    def classify_wall(wall: Dict, room_geometry: List[Dict], 
                     building_type: str = "residential") -> str:
        """
        Classify wall as load-bearing or partition
        
        Heuristics:
        - Walls supporting multiple rooms above = load-bearing
        - Walls on perimeter = likely load-bearing
        - Interior walls separating rooms = partition (unless supporting significant span)
        - Walls with small openings = partition
        """
        
        # Simple heuristics for classification
        wall_length = wall.get("length", 0)
        angle = wall.get("angle", 0)
        
        # Walls at perimeter (0° or 90°-like angles) tend to be load-bearing
        if angle < 5 or (85 < angle < 95):
            return "load_bearing"
        
        # Short walls are typically partitions
        if wall_length < 3:
            return "partition"
        
        # Medium to long walls could be load-bearing
        if wall_length >= 6:
            return "load_bearing"
        
        return "partition"
    
    @staticmethod
    def classify_walls_batch(walls: List[Dict], room_geometry: List[Dict]) -> List[str]:
        """Classify multiple walls"""
        classifications = []
        for wall in walls:
            classification = WallClassifier.classify_wall(wall, room_geometry)
            classifications.append(classification)
        return classifications

class GeometryReconstructor:
    """Reconstructs 3D geometry from parsed 2D floor plan"""
    
    WALL_THICKNESS = 0.2  # 20cm standard wall thickness
    CORNER_SNAP_DISTANCE = 10  # pixels, for snapping nearby endpoints
    
    def __init__(self):
        self.graph = GeometryGraph()
        self.room_geometry = []
        
    def snap_endpoints(self, walls: List[Dict]) -> List[Dict]:
        """
        Snap wall endpoints to nearest corners for cleaner geometry
        """
        snapped_walls = []
        endpoints = []
        
        # Collect all endpoints
        for wall in walls:
            endpoints.append(wall["start"])
            endpoints.append(wall["end"])
        
        # Snap endpoints
        for wall in walls:
            start = self._snap_point(wall["start"], endpoints)
            end = self._snap_point(wall["end"], endpoints)
            
            snapped_wall = wall.copy()
            snapped_wall["start"] = start
            snapped_wall["end"] = end
            snapped_walls.append(snapped_wall)
        
        return snapped_walls
    
    def _snap_point(self, point: Tuple, endpoints: List[Tuple]) -> Tuple:
        """Snap a point to nearest endpoint within threshold"""
        best_dist = float('inf')
        best_point = point
        
        for endpoint in endpoints:
            dist = math.sqrt((point[0] - endpoint[0]) ** 2 + (point[1] - endpoint[1]) ** 2)
            if dist < self.CORNER_SNAP_DISTANCE and dist > 0:
                if dist < best_dist:
                    best_dist = dist
                    best_point = endpoint
        
        return best_point
    
    def build_graph_from_walls(self, walls: List[Dict], z_offset: float = 0) -> GeometryGraph:
        """
        Build a graph representation from walls
        Each unique endpoint becomes a node, walls become edges
        """
        # Snap endpoints for cleaner topology
        walls = self.snap_endpoints(walls)
        
        # Map unique points to node IDs
        point_to_node = {}
        
        for wall in walls:
            start = wall["start"]
            end = wall["end"]
            
            # Add start node
            if start not in point_to_node:
                node_id = self.graph.add_node(start[0], start[1], z_offset)
                point_to_node[start] = node_id
            
            # Add end node
            if end not in point_to_node:
                node_id = self.graph.add_node(end[0], end[1], z_offset)
                point_to_node[end] = node_id
            
            # Classify wall
            wall_type = WallClassifier.classify_wall(wall, [])
            
            # Add edge (wall)
            self.graph.add_edge(
                point_to_node[start],
                point_to_node[end],
                wall_type=wall_type,
                thickness=self.WALL_THICKNESS
            )
        
        return self.graph
    
    def detect_structural_concerns(self, graph: GeometryGraph) -> List[Dict]:
        """
        Detect potential structural issues like large unsupported spans
        """
        concerns = []
        
        for wall_id, wall_data in graph.edges.items():
            length = wall_data["length"]
            wall_type = wall_data["type"]
            
            # Check for large unsupported spans
            if wall_type == "load_bearing" and length > 8:
                concerns.append({
                    "type": "large_unsupported_span",
                    "wall_id": wall_id,
                    "length": length,
                    "severity": "high" if length > 10 else "medium",
                    "recommendation": "Consider adding intermediate columns or beams"
                })
            
            # Check partition walls that might need structural support
            if wall_type == "partition" and length > 6:
                concerns.append({
                    "type": "long_partition",
                    "wall_id": wall_id,
                    "length": length,
                    "severity": "low",
                    "recommendation": "Verify support structure above"
                })
        
        return concerns
    
    def reconstruct(self, walls: List[Dict], rooms: List[Dict]) -> Dict:
        """
        Complete geometry reconstruction pipeline
        """
        self.room_geometry = rooms
        
        # Build graph from walls
        graph = self.build_graph_from_walls(walls)
        
        # Detect structural concerns
        concerns = self.detect_structural_concerns(graph)
        
        return {
            "graph": graph.get_graph_dict(),
            "walls": len(graph.edges),
            "corners": len(graph.nodes),
            "structural_concerns": concerns
        }

def reconstruct_geometry(walls: List[Dict], rooms: List[Dict]) -> Dict:
    """Convenience function for geometry reconstruction"""
    reconstructor = GeometryReconstructor()
    return reconstructor.reconstruct(walls, rooms)
