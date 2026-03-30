"""
Stage 1: Floor Plan Parsing
Uses OpenCV to detect and extract walls, rooms, and openings (doors/windows)
"""

import cv2
import numpy as np
from typing import List, Tuple, Dict
import math

class FloorPlanParser:
    def __init__(self, image_path: str = None):
        self.image = None
        self.image_path = image_path
        self.gray = None
        self.edges = None
        self.contours = None
        self.walls = []
        self.rooms = []
        self.openings = []  # doors and windows
        
    def load_image(self, image_path: str):
        """Load floor plan image"""
        self.image_path = image_path
        self.image = cv2.imread(image_path)
        if self.image is None:
            raise ValueError(f"Cannot load image from {image_path}")
        return self.image
    
    def preprocess(self):
        """Preprocess image for wall detection"""
        if self.image is None:
            raise ValueError("Image not loaded")
        
        # Convert to grayscale
        self.gray = cv2.cvtColor(self.image, cv2.COLOR_BGR2GRAY)
        
        # Apply thresholding to binarize
        _, self.binary = cv2.threshold(self.gray, 127, 255, cv2.THRESH_BINARY)
        
        # Apply morphological operations to clean up
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        self.binary = cv2.morphologyEx(self.binary, cv2.MORPH_CLOSE, kernel)
        self.binary = cv2.morphologyEx(self.binary, cv2.MORPH_OPEN, kernel)
        
        return self.binary
    
    def detect_edges(self):
        """Detect edges using Canny"""
        if self.binary is None:
            raise ValueError("Preprocess image first")
        
        self.edges = cv2.Canny(self.binary, 50, 150)
        return self.edges
    
    def detect_walls(self) -> List[Dict]:
        """
        Detect walls from edges using Hough line transform
        Returns list of walls with coordinates and orientation
        """
        if self.edges is None:
            self.detect_edges()
        
        lines = cv2.HoughLinesP(
            self.edges,
            rho=1,
            theta=np.pi / 180,
            threshold=50,
            minLineLength=50,
            maxLineGap=10
        )
        
        self.walls = []
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                length = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
                
                # Normalize angle to 0-180
                if angle < 0:
                  angle += 180
                
                wall = {
                    "start": (x1, y1),
                    "end": (x2, y2),
                    "length": length,
                    "angle": angle,
                    "center": ((x1 + x2) / 2, (y1 + y2) / 2)
                }
                self.walls.append(wall)
        
        return self.walls
    
    def detect_rooms(self) -> List[Dict]:
        """
        Detect rooms (rectangular enclosures) using contour analysis
        Returns list of rooms with approximate area and centroid
        """
        if self.binary is None:
            self.preprocess()
        
        contours, _ = cv2.findContours(self.binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        
        self.rooms = []
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Filter small contours (likely noise)
            if area < 500:
                continue
            
            # Approximate contour to polygon
            epsilon = 0.02 * cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, epsilon, True)
            
            # Calculate centroid
            M = cv2.moments(contour)
            if M["m00"] != 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
            else:
                cx, cy = 0, 0
            
            room = {
                "area": area,
                "centroid": (cx, cy),
                "vertices": approx.reshape(-1, 2).tolist(),
                "num_vertices": len(approx)
            }
            self.rooms.append(room)
        
        return self.rooms
    
    def detect_openings(self, threshold=20) -> List[Dict]:
        """
        Detect openings (doors/windows) as gaps in walls
        threshold: minimum gap size to consider
        """
        self.openings = []
        
        if len(self.walls) < 2:
            return self.openings
        
        # Sort walls by position to find near-parallel walls that might be interrupted
        for i, wall1 in enumerate(self.walls):
            for j, wall2 in enumerate(self.walls[i+1:], start=i+1):
                # Check if walls are parallel (similar angles)
                angle_diff = abs(wall1["angle"] - wall2["angle"])
                if angle_diff < 5 or angle_diff > 175:  # Nearly parallel
                    # Check if they're close in space
                    dist = math.sqrt(
                        (wall1["center"][0] - wall2["center"][0]) ** 2 +
                        (wall1["center"][1] - wall2["center"][1]) ** 2
                    )
                    
                    if dist < 100:  # Arbitrary close threshold
                        opening = {
                            "between_walls": (i, j),
                            "distance": dist,
                            "type": "inferred_opening"
                        }
                        self.openings.append(opening)
        
        return self.openings
    
    def parse(self, image_path: str = None) -> Dict:
        """
        Complete pipeline: load, preprocess, detect walls and rooms
        """
        if image_path:
            self.load_image(image_path)
        
        self.preprocess()
        self.detect_walls()
        self.detect_rooms()
        self.detect_openings()
        
        return {
            "walls": self.walls,
            "rooms": self.rooms,
            "openings": self.openings
        }

def parse_floor_plan(image_path: str) -> Dict:
    """Convenience function to parse a floor plan image"""
    parser = FloorPlanParser()
    return parser.parse(image_path)
