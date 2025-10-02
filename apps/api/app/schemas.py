# apps/api/app/schemas.py
from pydantic import BaseModel
from typing import List

class JudgeRequest(BaseModel):
    pageUrl: str
    pageHtml: str | None = None
    merchant: str | None = None

class JudgeStats(BaseModel):
    effective_price: int
    comp_min: int
    comp_median: int
    comp_count: int

class JudgeResponse(BaseModel):
    verdict: str  # "GOOD" | "FAIR" | "BAD"
    confidence: float
    rationale_bullets: List[str]
    stats: JudgeStats
