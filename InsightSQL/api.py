"""FastAPI backend for InsightSQL AI."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from agents.orchestrator import InsightSQLOrchestrator
from utils.db import DatabaseClient


app = FastAPI(
    title="InsightSQL AI",
    description="AI-powered natural language analytics over PostgreSQL.",
    version="1.0.0",
)


class QuestionRequest(BaseModel):
    """Request payload for analytics questions."""

    question: str = Field(..., min_length=3, examples=["Which branch had the highest average placement package in 2025?"])


@app.get("/health")
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/analyze")
def analyze(payload: QuestionRequest) -> dict[str, object]:
    """Run the full multi-agent analytics workflow."""
    try:
        orchestrator = InsightSQLOrchestrator(db_client=DatabaseClient())
        response = orchestrator.analyze(payload.question)
        return {
            "question": response.result.question,
            "plan": response.result.plan.to_dict(),
            "sql": response.result.sql,
            "validation": {
                "valid": response.result.validation.valid,
                "errors": response.result.validation.errors,
                "categories": response.result.validation.categories,
            },
            "rows": response.result.rows,
            "insight": response.result.insight,
            "recommendation": response.result.recommendation.to_dict() if response.result.recommendation else None,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
