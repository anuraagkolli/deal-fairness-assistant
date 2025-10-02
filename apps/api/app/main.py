# apps/api/app/main.py
from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging

from .config import Settings, get_settings
from .schemas import JudgeRequest, JudgeResponse, JudgeStats
from .llm import get_llm_service
from .product_extractor import get_product_extractor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Deal Judge API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def require_api_key(x_api_key: str | None = Header(default=None), settings: Settings = Depends(get_settings)):
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return True

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    try:
        logger.info("Deal Judge API starting up...")
        logger.info("API ready!")
    except Exception as e:
        logger.error(f"Startup error: {e}")
        raise

@app.post("/debug-extract")
async def debug_extract(req: JudgeRequest, ok=Depends(require_api_key)):
    """Debug endpoint to see what's being extracted"""
    try:
        product_extractor = get_product_extractor()
        product_data = product_extractor.extract_from_html(req.pageUrl, req.pageHtml or "")
        
        # Also try to find some common elements
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(req.pageHtml or "", 'html.parser')
        
        # Look for common elements across different sites
        debug_elements = {
            # eBay elements
            'ebay_title': soup.select_one('h1[id="x-title-label-lbl"]'),
            'ebay_title_alt': soup.select_one('h1[data-testid="x-title-label-lbl"]'),
            'ebay_price': soup.select_one('div.x-price-primary'),
            'ebay_price_span': soup.select_one('div.x-price-primary span.ux-textspans'),
            'ebay_condition': soup.select_one('div[data-testid="x-condition-label"]'),
            
            # Amazon elements
            'amazon_title': soup.select_one('#productTitle'),
            'amazon_price': soup.select_one('.a-price-whole'),
            
            # Generic elements
            'h1_elements': soup.select('h1'),
            'title_tag': soup.select_one('title'),
            'all_prices': soup.select('[class*="price"]'),
            'all_titles': soup.select('[class*="title"]')
        }
        
        # Convert to text for debugging
        debug_info = {}
        for key, element in debug_elements.items():
            if element:
                if key in ['h1_elements', 'all_prices', 'all_titles']:
                    debug_info[key] = [elem.get_text().strip()[:100] for elem in element]
                else:
                    debug_info[key] = element.get_text().strip()[:100]  # First 100 chars
            else:
                debug_info[key] = None
        
        return {
            "extracted_data": product_data,
            "debug_elements": debug_info,
            "html_length": len(req.pageHtml or ""),
            "url": req.pageUrl
        }
        
    except Exception as e:
        logger.error(f"Debug extract error: {e}")
        return {"error": str(e)}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/judge", response_model=JudgeResponse)
async def judge(req: JudgeRequest, ok=Depends(require_api_key), settings: Settings = Depends(get_settings)):
    """Judge deal quality using LLM based on extracted product features"""
    try:
        logger.info(f"Processing judge request for URL: {req.pageUrl}")
        logger.info(f"HTML length: {len(req.pageHtml or '')}")
        
        # Extract product information from HTML
        product_extractor = get_product_extractor()
        product_data = product_extractor.extract_from_html(req.pageUrl, req.pageHtml or "")
        logger.info(f"Extracted product data: {product_data}")
        
        # Debug: Log the first 500 chars of HTML to see what we're working with
        html_preview = (req.pageHtml or "")[:500]
        logger.info(f"HTML preview: {html_preview}")
        
        # For MVP, create synthetic comparison data
        # In a real implementation, this would query the database for actual comps
        effective_price = product_data["price_cents"]
        
        # Generate synthetic comp data for demo
        comp_min = max(50000, int(effective_price * 0.85))  # 15% below current price
        comp_median = int(effective_price * 1.05)  # 5% above current price
        comp_count = 7  # Synthetic count
        
        # Build features object for LLM with BeautifulSoup extracted content
        features = {
            "effective_price": effective_price,
            "currency": "USD",
            "comp_min": comp_min,
            "comp_median": comp_median,
            "comp_count": comp_count,
            "attrs": product_data["attrs"],
            "brand": product_data["brand"],
            "model": product_data["model"],
            "title": product_data["title"],
            "stats": {
                "effective_price": effective_price,
                "comp_min": comp_min,
                "comp_median": comp_median,
                "comp_count": comp_count
            },
            # Add BeautifulSoup extracted raw content for LLM context
            "raw_content": product_data.get("raw_content", {})
        }
        logger.info(f"Built features: {features}")
        
        # Call LLM to judge the deal
        llm_service = get_llm_service()
        llm_result = llm_service.call_llm(features)
        logger.info(f"LLM result: {llm_result}")
        
        # Build response
        response = JudgeResponse(
            verdict=llm_result["verdict"],
            confidence=llm_result["confidence"],
            rationale_bullets=llm_result["rationale_bullets"],
            stats=JudgeStats(
                effective_price=features["stats"]["effective_price"],
                comp_min=features["stats"]["comp_min"],
                comp_median=features["stats"]["comp_median"],
                comp_count=features["stats"]["comp_count"]
            )
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error in judge endpoint: {e}", exc_info=True)
        # Return fallback response
        return JudgeResponse(
            verdict="FAIR",
            confidence=0.3,
            rationale_bullets=[
                "Unable to analyze deal quality due to technical error",
                "Please verify pricing manually"
            ],
            stats=JudgeStats(
                effective_price=99900,
                comp_min=85000,
                comp_median=105000,
                comp_count=0
            )
        )