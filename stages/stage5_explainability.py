"""
Stage 5: Explainability
Generates plain-language summaries of recommendations and structural concerns using LLM.
Supports multiple LLM providers (OpenAI GPT-4o, Anthropic Claude Sonnet, etc.)
"""

import json
from typing import Dict, List, Optional
import os

class LLMExplainer:
    """Generate explanations using Language Models"""
    
    def __init__(self, provider: str = "mock", api_key: str = None):
        """
        Initialize LLM explainer
        provider: 'openai', 'anthropic', or 'mock'
        api_key: API key for the provider (optional for mock)
        """
        self.provider = provider
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.client = None
        
        if provider == "openai":
            try:
                import openai
                openai.api_key = self.api_key
                self.client = openai
            except ImportError:
                print("OpenAI library not installed. Using mock mode.")
                self.provider = "mock"
        
        elif provider == "anthropic":
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=self.api_key)
            except ImportError:
                print("Anthropic library not installed. Using mock mode.")
                self.provider = "mock"
    
    def _call_llm(self, prompt: str, max_tokens: int = 500) -> str:
        """Call LLM with given prompt"""
        
        if self.provider == "mock":
            return self._generate_mock_response(prompt)
        
        elif self.provider == "openai":
            try:
                response = self.client.ChatCompletion.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    temperature=0.7
                )
                return response.choices[0].message.content
            except Exception as e:
                print(f"OpenAI API error: {e}. Using mock mode.")
                return self._generate_mock_response(prompt)
        
        elif self.provider == "anthropic":
            try:
                message = self.client.messages.create(
                    model="claude-3-5-sonnet-20241022",
                    max_tokens=max_tokens,
                    messages=[{"role": "user", "content": prompt}]
                )
                return message.content[0].text
            except Exception as e:
                print(f"Anthropic API error: {e}. Using mock mode.")
                return self._generate_mock_response(prompt)
        
        return ""
    
    def _generate_mock_response(self, prompt: str) -> str:
        """Generate mock response for testing"""
        if "concerns" in prompt.lower():
            return """Based on the structural analysis, the following concerns have been identified:

1. **Large Unsupported Span in Wall 3 (Length: 11.5m)**
   - This load-bearing wall exceeds recommended span limits for typical masonry construction.
   - **Recommendation:** Install a column at the mid-span or design a reinforced beam above to distribute loads properly.
   - **Severity:** High - Requires structural engineer review.

2. **Long Interior Partition Wall 7 (Length: 8.2m)**
   - While classified as partition, this length may require intermediate support depending on loads above.
   - **Recommendation:** Verify floor load distribution and consider adding a bottom plate for stability.
   - **Severity:** Medium - Monitor structural adequacy during design development."""
        
        elif "material" in prompt.lower():
            return """Material selections have been optimized using a cost-strength tradeoff analysis:

**Load-Bearing Walls:**
- **Primary Recommendation:** Red Brick Masonry
- **Reasoning:** Red brick offers a balance of compressive strength (3.5 MPa) at reasonable cost (₹200/m³).
- **Alternative:** RCC columns at strategic points for problematic spans.

**Partition Walls:**
- **Primary Recommendation:** AAC Blocks
- **Reasoning:** Excellent cost-effectiveness with adequate strength for partition duty (0.5 MPa tensile).
- **Benefit:** Reduced self-weight results in smaller foundation loads.

**Floor Slab:**
- **Recommendation:** M25 RCC (25 MPa characteristic strength)
- **Reasoning:** Standard choice for residential construction with proven durability.

**Cost Analysis:** Estimated total material cost ₹85,000-95,000 for typical 100m² residential unit."""
        
        else:
            return """The floor plan analysis is complete. The structure has been evaluated for geometric validity, structural adequacy, and material efficiency. All recommendations follow recognized building codes and structural principles."""
    
    def explain_concerns(self, concerns: List[Dict]) -> str:
        """Generate explanation for structural concerns"""
        
        if not concerns:
            return "No structural concerns detected. The floor plan meets standard geometric and structural requirements."
        
        concern_text = "\n".join([
            f"- {c.get('type', 'concern').replace('_', ' ').title()}: {c.get('description', c.get('wall_id', 'unknown'))} "
            f"(Severity: {c.get('severity', 'unknown').upper()})"
            for c in concerns
        ])
        
        prompt = f"""Analyze these structural concerns from a floor plan analysis and provide practical, actionable recommendations in 2-3 sentences per concern:

{concern_text}

For each concern, explain:
1. Why it's a concern for residential construction
2. Specific remediation steps
3. Impact if left unaddressed

Keep explanations simple and avoid excessive technical jargon."""
        
        return self._call_llm(prompt)
    
    def explain_materials(self, material_analysis: Dict) -> str:
        """Generate explanation for material recommendations"""
        
        recommendations = material_analysis.get("recommendations", {})
        cost_breakdown = material_analysis.get("cost_breakdown", {})
        
        if not recommendations:
            return "No material recommendations available."
        
        # Summarize material selections
        materials_summary = {}
        for rec_id, rec in recommendations.items():
            mat = rec.get("recommended_material", "unknown")
            if mat not in materials_summary:
                materials_summary[mat] = {"count": 0, "total_cost": 0}
            materials_summary[mat]["count"] += 1
            materials_summary[mat]["total_cost"] += rec.get("total_cost", 0)
        
        materials_text = "\n".join([
            f"- {mat}: {data['count']} elements, ₹{data['total_cost']:.0f}"
            for mat, data in materials_summary.items()
        ])
        
        total_cost = cost_breakdown.get("total", 0)
        
        prompt = f"""Provide a 3-4 sentence summary explaining the material selections for this floor plan construction:

Selected Materials:
{materials_text}

Total Estimated Material Cost: ₹{total_cost:.0f}

Explain:
1. Why these materials were chosen
2. Key advantages for residential construction
3. Cost-effectiveness of the selection
4. Durability and maintenance implications"""
        
        return self._call_llm(prompt)
    
    def generate_construction_summary(self, analysis_results: Dict) -> str:
        """Generate comprehensive construction summary"""
        
        graph = analysis_results.get("graph", {})
        concerns = analysis_results.get("structural_concerns", [])
        materials = analysis_results.get("materials", {})
        
        num_walls = graph.get("edges", 0)
        num_corners = graph.get("nodes", 0)
        critical_concerns = len([c for c in concerns if c.get("severity") == "high"])
        
        prompt = f"""Provide a professional 4-5 sentence summary of this residential floor plan construction project:

Project Metrics:
- Walls: {num_walls}
- Structural Corners: {num_corners}
- Critical Issues Identified: {critical_concerns}

Summarize:
1. Overall structural feasibility
2. Key construction challenges (if any)
3. Material efficiency
4. Estimated cost range impact of issues
5. Next steps for detailed design

Use professional but accessible language suitable for a homeowner or builder."""
        
        return self._call_llm(prompt)
    
    def explain_design_decisions(self, analysis_results: Dict) -> str:
        """Explain key design decisions and trade-offs"""
        
        prompt = """Based on a floor plan analyzed for structural adequacy and material efficiency, explain the 3-4 most important design considerations for this residential structure:

Consider:
- Load distribution patterns
- Wall classification (load-bearing vs partition)
- Material efficiency vs cost
- Code compliance requirements
- Lifespan and maintenance

Provide a balanced view of trade-offs made during the design process."""
        
        return self._call_llm(prompt, max_tokens=400)

class ExplainabilityEngine:
    """Complete explainability pipeline"""
    
    def __init__(self, llm_provider: str = "mock", api_key: str = None):
        self.explainer = LLMExplainer(provider=llm_provider, api_key=api_key)
    
    def generate_report(self, analysis_results: Dict) -> Dict:
        """Generate complete explainability report"""
        
        # Extract components
        concerns = analysis_results.get("structural_concerns", [])
        materials = analysis_results.get("materials", {})
        
        # Generate explanations
        concern_explanation = self.explainer.explain_concerns(concerns)
        material_explanation = self.explainer.explain_materials(materials)
        construction_summary = self.explainer.generate_construction_summary(analysis_results)
        design_summary = self.explainer.explain_design_decisions(analysis_results)
        
        report = {
            "structural_concerns_explanation": concern_explanation,
            "material_recommendations_explanation": material_explanation,
            "construction_summary": construction_summary,
            "design_decisions_summary": design_summary,
            "timestamp": __import__('datetime').datetime.now().isoformat(),
            "analysis_complete": True
        }
        
        return report

def generate_report(analysis_results: Dict, llm_provider: str = "mock") -> Dict:
    """Convenience function for report generation"""
    engine = ExplainabilityEngine(llm_provider=llm_provider)
    return engine.generate_report(analysis_results)
