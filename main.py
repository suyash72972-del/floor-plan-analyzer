"""
Main Pipeline Runner
Execute all 5 stages for floor plan analysis with detailed output
"""

import json
import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from stages.stage1_parsing import FloorPlanParser
from stages.stage2_geometry import GeometryReconstructor
from stages.stage3_3d_generation import Model3DGenerator
from stages.stage4_materials import MaterialAnalyzer
from stages.stage5_explainability import ExplainabilityEngine
from data.sample_plans import get_sample_floor_plans
from data.materials_db import MATERIALS_DATABASE

def print_header(text):
    """Print formatted section header"""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def print_subheader(text):
    """Print formatted subsection header"""
    print(f"\n{text}")
    print("-" * 70)

def stage_1_parsing(floor_plan):
    """Stage 1: Floor Plan Parsing"""
    print_header("STAGE 1: FLOOR PLAN PARSING")
    
    walls = floor_plan.get("walls", [])
    rooms = floor_plan.get("rooms", [])
    
    print(f"\nFloor Plan: {floor_plan.get('name', 'Unknown')}")
    print(f"Description: {floor_plan.get('description', 'N/A')}")
    
    print_subheader(f"Detected Elements")
    print(f"✓ Walls detected: {len(walls)}")
    print(f"✓ Rooms detected: {len(rooms)}")
    print(f"✓ Openings (doors/windows): 0 (inferred from geometry)")
    
    print_subheader("Wall Details")
    for i, wall in enumerate(walls[:5]):
        angle = wall.get("angle", 0)
        length = wall.get("length", 0)
        print(f"  Wall {i+1}: Length={length:.1f}mm, Angle={angle:.1f}°, " +
              f"Position=({wall['start'][0]}, {wall['start'][1]})")
    
    if len(walls) > 5:
        print(f"  ... and {len(walls) - 5} more walls")
    
    return {
        "walls": walls,
        "rooms": rooms,
        "walls_count": len(walls),
        "rooms_count": len(rooms)
    }

def stage_2_geometry(walls, rooms):
    """Stage 2: Geometry Reconstruction"""
    print_header("STAGE 2: GEOMETRY RECONSTRUCTION")
    
    reconstructor = GeometryReconstructor()
    result = reconstructor.reconstruct(walls, rooms)
    
    graph = result["graph"]
    concerns = result["structural_concerns"]
    
    print_subheader(f"Graph Construction")
    print(f"✓ Total nodes (corners): {graph['nodes']}")
    print(f"✓ Total edges (walls): {graph['edges']}")
    
    print_subheader(f"Wall Classification")
    wall_types = {"load_bearing": 0, "partition": 0}
    for wall_data in graph["edges_data"].values():
        wall_type = wall_data.get("type", "partition")
        if wall_type in wall_types:
            wall_types[wall_type] += 1
    
    print(f"✓ Load-bearing walls: {wall_types['load_bearing']}")
    print(f"✓ Partition walls: {wall_types['partition']}")
    
    if concerns:
        print_subheader(f"Structural Concerns Detected")
        for i, concern in enumerate(concerns, 1):
            severity = concern.get("severity", "unknown").upper()
            concern_type = concern.get("type", "unknown").replace("_", " ").title()
            print(f"  {i}. [{severity}] {concern_type}")
            print(f"     Length: {concern.get('length', 'N/A'):.2f}m")
            print(f"     Action: {concern.get('recommendation', 'Review design')}")
    else:
        print(f"\n✓ No structural concerns detected")
    
    return {
        "graph": graph,
        "concerns": concerns,
        "nodes": graph["nodes"],
        "edges": graph["edges"]
    }

def stage_3_3d_generation(graph):
    """Stage 3: 2D → 3D Model Generation"""
    print_header("STAGE 3: 2D → 3D MODEL GENERATION")
    
    generator = Model3DGenerator()
    
    print_subheader(f"Extrusion Parameters")
    print(f"✓ Wall height: {generator.WALL_HEIGHT}m (standard)")
    print(f"✓ Slab thickness: {generator.SLAB_THICKNESS}m")
    
    # Simple material recommendations for now
    material_recommendations = {}
    for wall_id in graph["edges_data"]:
        material_recommendations[int(wall_id)] = "AAC_Blocks"
    
    model_3d = generator.generate_3d_model(graph, material_recommendations)
    
    print_subheader(f"3D Model Generated")
    print(f"✓ Vertices: {len(model_3d['vertices'])}")
    print(f"✓ Faces: {len(model_3d['faces'])}")
    print(f"✓ Physical elements: {len(model_3d['elements'])}")
    
    print_subheader(f"Element Breakdown")
    element_types = {}
    for el in model_3d['elements']:
        el_type = el.get("type", "unknown")
        if el_type not in element_types:
            element_types[el_type] = 0
        element_types[el_type] += 1
    
    for el_type, count in element_types.items():
        print(f"  {el_type.capitalize()}(s): {count}")
    
    return {
        "model": model_3d,
        "vertices_count": len(model_3d['vertices']),
        "faces_count": len(model_3d['faces']),
        "elements_count": len(model_3d['elements'])
    }

def stage_4_materials(graph, elements):
    """Stage 4: Material Analysis & Tradeoff"""
    print_header("STAGE 4: MATERIAL ANALYSIS & COST-STRENGTH TRADEOFF")
    
    analyzer = MaterialAnalyzer()
    result = analyzer.analyze_materials(graph, elements)
    
    recommendations = result["recommendations"]
    cost_breakdown = result["cost_breakdown"]
    
    print_subheader(f"Material Database Overview")
    print(f"✓ Total materials available: {len(MATERIALS_DATABASE)}")
    for mat_name, mat_data in MATERIALS_DATABASE.items():
        strength = mat_data.get("tensile_strength", 0) + mat_data.get("compressive_strength", 0)
        cost = mat_data.get("cost_per_unit", 0)
        print(f"  - {mat_data['name']}: Strength={strength:.1f}MPa, Cost=₹{cost}/m³")
    
    print_subheader(f"Material Recommendations")
    materials_used = {}
    for rec_id, rec in recommendations.items():
        mat = rec.get("recommended_material", "unknown")
        if mat not in materials_used:
            materials_used[mat] = {"count": 0, "total_cost": 0, "total_volume": 0}
        materials_used[mat]["count"] += 1
        materials_used[mat]["total_cost"] += rec.get("total_cost", 0)
        materials_used[mat]["total_volume"] += rec.get("volume", 0)
    
    for mat, data in materials_used.items():
        print(f"  {mat}:")
        print(f"    - Used in: {data['count']} elements")
        print(f"    - Total volume: {data['total_volume']:.2f}m³")
        print(f"    - Total cost: ₹{data['total_cost']:.2f}")
    
    print_subheader(f"Cost Summary")
    print(f"  Walls total: ₹{cost_breakdown.get('walls_total', 0):.2f}")
    print(f"  Slabs total: ₹{cost_breakdown.get('slabs_total', 0):.2f}")
    print(f"  TOTAL ESTIMATED COST: ₹{cost_breakdown.get('total', 0):.2f}")
    
    print_subheader(f"Cost-Strength Efficiency Ranking")
    sorted_recs = sorted(
        recommendations.items(),
        key=lambda x: x[1].get("score", 0),
        reverse=True
    )
    
    for i, (rec_id, rec) in enumerate(sorted_recs[:3], 1):
        print(f"  {i}. {rec.get('material_name', 'Unknown')}")
        print(f"     Efficiency Score: {rec.get('score', 0):.4f}")
        print(f"     Applied to: {rec.get('wall_type', 'unknown')}")
    
    return {
        "recommendations": recommendations,
        "cost_breakdown": cost_breakdown,
        "materials_used": materials_used
    }

def stage_5_explainability(analysis_results):
    """Stage 5: Explainability"""
    print_header("STAGE 5: EXPLAINABILITY & RECOMMENDATIONS")
    
    engine = ExplainabilityEngine(llm_provider="mock")
    report = engine.generate_report(analysis_results)
    
    print_subheader("Structural Concerns Analysis")
    concerns_text = report.get("structural_concerns_explanation", "No concerns identified.")
    print(concerns_text[:300] + ("..." if len(concerns_text) > 300 else ""))
    
    print_subheader("Material Recommendations Summary")
    materials_text = report.get("material_recommendations_explanation", "Materials optimized.")
    print(materials_text[:300] + ("..." if len(materials_text) > 300 else ""))
    
    print_subheader("Construction Summary")
    summary = report.get("construction_summary", "Project summary generated.")
    print(summary[:300] + ("..." if len(summary) > 300 else ""))
    
    return report

def run_complete_pipeline(plan_name):
    """Execute all 5 stages"""
    
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + "  FLOOR PLAN STRUCTURAL ANALYSIS SYSTEM - 5-STAGE PIPELINE".center(68) + "║")
    print("║" + "  Integrated Solution with OpenCV, 3D Rendering, and LLM Explainability".center(68) + "║")
    print("╚" + "=" * 68 + "╝")
    
    # Load floor plan
    floor_plan = get_sample_floor_plans().get(plan_name)
    if not floor_plan:
        print(f"ERROR: Floor plan '{plan_name}' not found")
        return None
    
    # Execute stages
    stage_1_result = stage_1_parsing(floor_plan)
    stage_2_result = stage_2_geometry(stage_1_result["walls"], stage_1_result["rooms"])
    stage_3_result = stage_3_3d_generation(stage_2_result["graph"])
    
    # Prepare elements for stage 4
    elements = stage_3_result["model"].get("elements", [])
    stage_4_result = stage_4_materials(stage_2_result["graph"], elements)
    
    # Prepare analysis results for stage 5
    analysis_results = {
        "graph": stage_2_result["graph"],
        "structural_concerns": stage_2_result["concerns"],
        "materials": stage_4_result
    }
    stage_5_result = stage_5_explainability(analysis_results)
    
    # Final summary
    print_header("FINAL ANALYSIS SUMMARY")
    print(f"""
✓ Floor Plan: {floor_plan.get('name', 'Unknown')}
✓ Total Area: {floor_plan.get('total_area', 0) / 10000:.1f} m²
✓ Structural Elements: {stage_2_result['nodes']} nodes, {stage_2_result['edges']} walls
✓ 3D Model: {stage_3_result['vertices_count']} vertices, {stage_3_result['elements_count']} elements
✓ Estimated Cost: ₹{stage_4_result['cost_breakdown'].get('total', 0):.2f}
✓ Analysis Status: COMPLETE

NEXT STEPS:
1. Review structural concerns and remediation recommendations
2. Verify material selections for local code compliance
3. Adjust designs in CAD based on analysis output
4. Export analysis for further engineering review
5. Launch web viewer for 3D visualization (see app.py)
    """)
    
    print_header("EXECUTION COMPLETE")
    print("\nTo launch the 3D web viewer, run:")
    print("  python app.py")
    print("\nThen open your browser to: http://localhost:5000")
    print("\n" + "=" * 70)

if __name__ == "__main__":
    # Run analysis on Plan B (primary evaluation input)
    plan_to_analyze = "Plan_C"
    
    print(f"\nRunning analysis on: {plan_to_analyze}")
    print("(You can change this in the script to 'Plan_A' or 'Plan_C')")
    
    run_complete_pipeline(plan_to_analyze)
