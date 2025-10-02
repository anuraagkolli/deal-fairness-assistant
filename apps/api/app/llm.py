# apps/api/app/llm.py
import json
import logging
from typing import Dict, Any
import openai
from .config import Settings, get_settings

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.model = settings.openai_model
        # Only initialize OpenAI client if we have a valid API key
        if settings.openai_api_key and settings.openai_api_key != "your-openai-api-key-here":
            self.client = openai.OpenAI(api_key=settings.openai_api_key)
        else:
            self.client = None

    def call_llm(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Call LLM to judge deal quality based on features"""
        try:
            # If no API key is provided, return a mock response for demo
            if not self.client or not self.settings.openai_api_key or self.settings.openai_api_key == "your-openai-api-key-here":
                return self._get_mock_response(features)
            
            system_prompt = """You are a price-judging assistant. Using the provided features and BeautifulSoup extracted content, decide if the current item price is GOOD, FAIR, or BAD for the buyer right now. 
Criteria: 
- Use the BeautifulSoup extracted content to understand what the product actually is
- Prioritize comparable recent prices (min/median). 
- Prefer precise, explainable judgments based on the actual product information
- If comp_count < 3, be conservative and return FAIR unless price is clearly below likely range
- Consider the product condition, shipping costs, and other factors from the extracted content
Output must be strict JSON following the schema."""

            # Build user content with BeautifulSoup extracted information
            raw_content = features.get("raw_content", {})
            user_content = f"""Product Information (extracted by BeautifulSoup):
Title: {raw_content.get('title', 'Unknown')}
Price Text: {raw_content.get('price_text', 'Not found')}
Condition: {raw_content.get('condition_text', 'Unknown')}
Shipping: {raw_content.get('shipping_text', 'Unknown')}
Page Context: {raw_content.get('page_snippet', 'No context available')}

Market Analysis:
Current Price: ${features['effective_price']/100:.2f}
Market Min: ${features['comp_min']/100:.2f}
Market Median: ${features['comp_median']/100:.2f}
Comparisons: {features['comp_count']}

Based on the BeautifulSoup extracted product information and market data, is this a good deal?"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )

            result = json.loads(response.choices[0].message.content)
            
            # Validate required fields
            required_fields = ["verdict", "confidence", "rationale_bullets", "stats"]
            for field in required_fields:
                if field not in result:
                    logger.warning(f"Missing field {field} in LLM response")
                    if field == "verdict":
                        result[field] = "FAIR"
                    elif field == "confidence":
                        result[field] = 0.5
                    elif field == "rationale_bullets":
                        result[field] = ["Unable to determine deal quality"]
                    elif field == "stats":
                        result[field] = features.get("stats", {})

            # Ensure verdict is valid
            if result["verdict"] not in ["GOOD", "FAIR", "BAD"]:
                result["verdict"] = "FAIR"

            # Ensure confidence is between 0 and 1
            if not isinstance(result["confidence"], (int, float)) or result["confidence"] < 0 or result["confidence"] > 1:
                result["confidence"] = 0.5

            return result

        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            # Return fallback response
            return {
                "verdict": "FAIR",
                "confidence": 0.3,
                "rationale_bullets": [
                    "Unable to analyze deal quality due to technical error",
                    "Please verify pricing manually"
                ],
                "stats": features.get("stats", {})
            }
    
    def _get_mock_response(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a mock response for demo purposes"""
        effective_price = features["effective_price"]
        comp_min = features["comp_min"]
        comp_median = features["comp_median"]
        
        # Simple logic for demo
        if effective_price <= comp_min:
            verdict = "GOOD"
            confidence = 0.9
            rationale = [
                f"Price is at or below the minimum market price of ${comp_min/100:.0f}",
                "This appears to be an excellent deal"
            ]
        elif effective_price <= comp_median:
            verdict = "FAIR"
            confidence = 0.7
            rationale = [
                f"Price is ${effective_price/100:.0f}, between min (${comp_min/100:.0f}) and median (${comp_median/100:.0f})",
                "This is a reasonable market price"
            ]
        else:
            verdict = "BAD"
            confidence = 0.8
            rationale = [
                f"Price is ${effective_price/100:.0f}, above the median market price of ${comp_median/100:.0f}",
                "Consider looking for better deals elsewhere"
            ]
        
        return {
            "verdict": verdict,
            "confidence": confidence,
            "rationale_bullets": rationale,
            "stats": features.get("stats", {})
        }

# Global instance
_llm_service = None

def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        settings = get_settings()
        _llm_service = LLMService(settings)
    return _llm_service
