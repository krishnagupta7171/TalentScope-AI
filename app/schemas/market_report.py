
from typing import Literal

from pydantic import BaseModel, Field


class MarketInsight(BaseModel):
    insight: str
    confidence: Literal["High", "Medium", "Low"]
    posting_count: int = Field(ge=0)


class MarketRecommendations(BaseModel):
    recommended_job_titles: list[str]
    salary_guidance: str
    top_skills: list[str]


class HiringOutlook(BaseModel):
    status: Literal["Favourable", "Competitive", "Hard to fill"]
    reason: str


class MarketReport(BaseModel):
    summary: str = Field(
        description="A concise 2-3 sentence summary of the job market."
    )
    insights: list[MarketInsight]
    recommendations: MarketRecommendations
    hiring_outlook: HiringOutlook
    run_notes: list[str] = Field(default_factory=list)

