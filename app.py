"""
Integration Server
Serves the 5-stage pipeline analysis via REST API and web interface
"""

from flask import Flask, render_template, jsonify, request, send_file
import json
import os
import sys

# Add stages and data to path
sys.path.insert(0, os.path.dirname(__file__))

from stages.stage1_parsing import FloorPlanParser
from stages.stage2_geometry import GeometryReconstructor
from stages.stage3_3d_generation import Model3DGenerator
from stages.stage4_materials import MaterialAnalyzer
from stages.stage5_explainability import ExplainabilityEngine
from data.sample_plans import get_floor_plan
from data.materials_db import MATERIALS_DATABASE

app = Flask(__name__, static_folder='web')

# Cache for analysis results
analysis_cache = {}

def run_full_pipeline(floor_plan):
    """Execute all 5 stages of the pipeline"""
    
    try:
        # Stage 1: Floor Plan Parsing
        walls = floor_plan.get("walls", [])
        rooms = floor_plan.get("rooms", [])
        
        # Stage 2: Geometry Reconstruction
        reconstructor = GeometryReconstructor()
        geometry_result = reconstructor.reconstruct(walls, rooms)
        graph = geometry_result["graph"]
        concerns = geometry_result["structural_concerns"]
        
        # Stage 3: 3D Model Generation
        generator = Model3DGenerator()
        materials_rec = {}  # Will populate in stage 4
        
        # Stage 4: Material Analysis
        analyzer = MaterialAnalyzer()
        material_result = analyzer.analyze_materials(graph, [])
        materials_rec = material_result["material_map"]
        
        # Now generate 3D model with material recommendations
        model_3d = generator.generate_3d_model(graph, materials_rec)
        
        # Stage 5: Explainability
        explainer = ExplainabilityEngine(llm_provider="mock")
        analysis_results = {
            "graph": graph,
            "structural_concerns": concerns,
            "materials": material_result,
            "model_3d": model_3d
        }
        report = explainer.generate_report(analysis_results)
        
        return {
            "success": True,
            "stage_1_parsing": {
                "walls_detected": len(walls),
                "rooms_detected": len(rooms),
                "openings_detected": 0
            },
            "stage_2_geometry": geometry_result,
            "stage_3_3d_model": {
                "vertices": len(model_3d["vertices"]),
                "faces": len(model_3d["faces"]),
                "elements": len(model_3d["elements"])
            },
            "stage_4_materials": material_result,
            "stage_5_explainability": report,
            "full_model": model_3d
        }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@app.route('/')
def index():
    """Serve main viewer page"""
    return send_file('web/viewer.html')

@app.route('/api/analyze', methods=['POST'])
def analyze():
    """Analyze a floor plan - POST endpoint"""
    data = request.json
    plan_name = data.get('plan_name', 'Plan_A')
    
    # Load floor plan
    floor_plan = get_floor_plan(plan_name)
    if not floor_plan:
        return jsonify({
            "success": False,
            "error": f"Floor plan {plan_name} not found"
        }), 404
    
    # Run pipeline
    result = run_full_pipeline(floor_plan)
    
    if result["success"]:
        cache_key = plan_name
        analysis_cache[cache_key] = result
    
    return jsonify(result)

@app.route('/api/model', methods=['GET'])
def get_model():
    """Get current model data"""
    plan_name = request.args.get('plan_name', 'Plan_A')
    
    # Check cache
    if plan_name in analysis_cache:
        cached = analysis_cache[plan_name]
        model_3d = cached.get("full_model", {})
        material_result = cached.get("stage_4_materials", {})
        geometry = cached.get("stage_2_geometry", {})
        concerns = geometry.get("structural_concerns", [])
        
        cost_breakdown = material_result.get("cost_breakdown", {})
        
        return jsonify({
            "plan_name": plan_name,
            "vertices": model_3d.get("vertices", []),
            "faces": model_3d.get("faces", []),
            "elements": model_3d.get("elements", []),
            "num_walls": geometry.get("walls", 0),
            "num_corners": geometry.get("corners", 0),
            "total_area": 80.0,  # meters squared
            "concerns": concerns,
            "materials": material_result.get("recommendations", {}),
            "total_cost": cost_breakdown.get("total", 0)
        })
    
    # Otherwise, load and analyze
    floor_plan = get_floor_plan(plan_name)
    if not floor_plan:
        return jsonify({
            "success": False,
            "error": f"Floor plan {plan_name} not found"
        }), 404
    
    result = run_full_pipeline(floor_plan)
    
    if result["success"]:
        analysis_cache[plan_name] = result
        model_3d = result.get("full_model", {})
        material_result = result.get("stage_4_materials", {})
        geometry = result.get("stage_2_geometry", {})
        floor_plan_data = floor_plan
        
        return jsonify({
            "plan_name": plan_name,
            "vertices": model_3d.get("vertices", []),
            "faces": model_3d.get("faces", []),
            "elements": model_3d.get("elements", []),
            "num_walls": geometry.get("walls", 0),
            "num_corners": geometry.get("corners", 0),
            "total_area": floor_plan_data.get("total_area", 0) / 10000,  # convert from cm2
            "concerns": geometry.get("structural_concerns", []),
            "materials": material_result.get("recommendations", {}),
            "total_cost": material_result.get("cost_breakdown", {}).get("total", 0)
        })
    
    return jsonify({"success": False, "error": result.get("error", "Unknown error")}), 500

@app.route('/api/report', methods=['GET'])
def get_report():
    """Get explainability report"""
    plan_name = request.args.get('plan_name', 'Plan_A')
    
    if plan_name not in analysis_cache:
        result = run_full_pipeline(get_floor_plan(plan_name))
        if result["success"]:
            analysis_cache[plan_name] = result
        else:
            return jsonify({"success": False, "error": "Analysis failed"}), 500
    
    return jsonify({
        "success": True,
        "report": analysis_cache[plan_name].get("stage_5_explainability", {})
    })

@app.route('/api/materials-db', methods=['GET'])
def get_materials_db():
    """Get material database"""
    materials_list = []
    for mat_name, mat_data in MATERIALS_DATABASE.items():
        materials_list.append({
            "id": mat_name,
            "name": mat_data["name"],
            "type": mat_data["type"],
            "properties": {
                "tensile_strength": mat_data["tensile_strength"],
                "compressive_strength": mat_data["compressive_strength"],
                "cost_per_unit": mat_data["cost_per_unit"],
                "density": mat_data["density"]
            },
            "suitable_for": mat_data["suitable_for"]
        })
    
    return jsonify({
        "success": True,
        "materials": materials_list
    })

@app.route('/api/plans', methods=['GET'])
def get_plans():
    """List available floor plans"""
    return jsonify({
        "success": True,
        "plans": [
            {
                "id": "Plan_A",
                "name": "Simple Rectangular",
                "description": "Baseline 10m x 8m rectangle with central partition"
            },
            {
                "id": "Plan_B",
                "name": "Multi-room Residential",
                "description": "15m x 12m layout with living, 2 bedrooms, kitchen, laundry"
            },
            {
                "id": "Plan_C",
                "name": "L-Shaped Layout",
                "description": "L-shaped layout testing non-rectangular boundary handling"
            }
        ]
    })

@app.route('/api/export/<plan_name>', methods=['GET'])
def export_analysis(plan_name):
    """Export analysis as JSON"""
    if plan_name not in analysis_cache:
        result = run_full_pipeline(get_floor_plan(plan_name))
        if result["success"]:
            analysis_cache[plan_name] = result
        else:
            return jsonify({"success": False, "error": "Analysis failed"}), 500
    
    # Prepare export data
    cached = analysis_cache[plan_name]
    export_data = {
        "plan_name": plan_name,
        "timestamp": __import__('datetime').datetime.now().isoformat(),
        "stage_1_parsing": cached.get("stage_1_parsing", {}),
        "stage_2_geometry": cached.get("stage_2_geometry", {}),
        "stage_3_3d_model": cached.get("stage_3_3d_model", {}),
        "stage_4_materials": cached.get("stage_4_materials", {}),
        "stage_5_explainability": cached.get("stage_5_explainability", {})
    }
    
    # Return as JSON file
    response = jsonify(export_data)
    response.headers["Content-Disposition"] = f"attachment;filename={plan_name}_analysis.json"
    return response

@app.errorhandler(404)
def not_found(error):
    return jsonify({"success": False, "error": "Not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"success": False, "error": "Internal server error"}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("Floor Plan Analyzer - 5-Stage Pipeline")
    print("=" * 60)
    print("\nStarting server on http://localhost:5000")
    print("\nEndpoints:")
    print("  GET  /                    - View 3D visualization")
    print("  POST /api/analyze         - Analyze floor plan")
    print("  GET  /api/model          - Get 3D model data")
    print("  GET  /api/report         - Get explainability report")
    print("  GET  /api/materials-db   - Get material database")
    print("  GET  /api/plans          - List available plans")
    print("  GET  /api/export/<plan>  - Export analysis as JSON")
    print("\nAvailable floor plans:")
    print("  - Plan_A (Simple rectangular)")
    print("  - Plan_B (Multi-room residential)")
    print("  - Plan_C (L-shaped layout)")
    print("\n" + "=" * 60)
    
    app.run(debug=True, host='localhost', port=5000)
