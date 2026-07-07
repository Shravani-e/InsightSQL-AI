"""End-to-end orchestration for InsightSQL AI."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import pandas as pd

from utils.config import settings
from utils.db import DatabaseClient, TableInfo

from .correction_agent import SQLCorrectionAgent
from .insight_agent import InsightAgent
from .models import QueryResult
from .planner_agent import QueryPlannerAgent
from .recommendation_agent import RecommendationAgent
from .schema_agent import SchemaAgent
from .sql_agent import SQLGenerationAgent, create_gemini_model
from .validator_agent import SQLValidationAgent
from .visualization_agent import VisualizationAgent


@dataclass
class PipelineMetrics:
    """Timing metrics for each agent in the pipeline."""

    schema_ms: float = 0.0
    planner_ms: float = 0.0
    sql_generation_ms: float = 0.0
    validation_ms: float = 0.0
    correction_ms: float = 0.0
    db_execution_ms: float = 0.0
    visualization_ms: float = 0.0
    insight_ms: float = 0.0
    recommendation_ms: float = 0.0
    total_ms: float = 0.0
    llm_provider: str = ""
    llm_model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0

    def to_dict(self) -> dict:
        return {
            "schema_ms": round(self.schema_ms, 1),
            "planner_ms": round(self.planner_ms, 1),
            "sql_generation_ms": round(self.sql_generation_ms, 1),
            "validation_ms": round(self.validation_ms, 1),
            "correction_ms": round(self.correction_ms, 1),
            "db_execution_ms": round(self.db_execution_ms, 1),
            "visualization_ms": round(self.visualization_ms, 1),
            "insight_ms": round(self.insight_ms, 1),
            "recommendation_ms": round(self.recommendation_ms, 1),
            "total_ms": round(self.total_ms, 1),
            "llm_provider": self.llm_provider,
            "llm_model": self.llm_model,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
        }


@dataclass
class AnalyticsResponse:
    """Full response including DataFrame and optional chart for UI use."""

    result: QueryResult
    dataframe: pd.DataFrame
    figure: object | None
    metrics: PipelineMetrics = field(default_factory=PipelineMetrics)


class InsightSQLOrchestrator:
    """Coordinates the full multi-agent pipeline:

    Question → Schema → Planner → SQL → Validator → Correction
    → Database → Visualization → Insight → Recommendation
    """

    def __init__(self, db_client: DatabaseClient | None = None, schema_metadata: dict[str, TableInfo] | None = None) -> None:
        self.db_client = db_client
        self.schema_metadata = schema_metadata or (db_client.get_schema_metadata() if db_client else {})
        self.model = create_gemini_model(settings.gemini_api_key, settings.gemini_model)
        self.schema_agent = SchemaAgent(self.schema_metadata)
        self.planner_agent = QueryPlannerAgent(model=self.model)
        self.sql_agent = SQLGenerationAgent(self.model)
        self.validator_agent = SQLValidationAgent(self.schema_metadata)
        self.correction_agent = SQLCorrectionAgent(self.sql_agent, self.model)
        self.visualization_agent = VisualizationAgent()
        self.insight_agent = InsightAgent(model=self.model)
        self.recommendation_agent = RecommendationAgent(model=self.model)

    def analyze(self, question: str) -> AnalyticsResponse:
        """Run the full multi-agent workflow for a user question."""
        metrics = PipelineMetrics(
            llm_provider=settings.llm_provider,
            llm_model=settings.deepseek_model if settings.llm_provider == "deepseek" else settings.gemini_model,
        )
        pipeline_start = time.perf_counter()

        # 1. Schema Agent — pick relevant tables
        t0 = time.perf_counter()
        relevant_schema = self.schema_agent.run(question)
        schema_context = SchemaAgent.format_schema(relevant_schema)
        metrics.schema_ms = (time.perf_counter() - t0) * 1000

        # 2. Planner Agent — build structured query plan
        t0 = time.perf_counter()
        plan = self.planner_agent.run(question, list(relevant_schema), schema_context=schema_context)
        metrics.planner_ms = (time.perf_counter() - t0) * 1000

        # 3. SQL Agent — generate SQL from plan
        t0 = time.perf_counter()
        sql = self.sql_agent.run(plan, schema_context)
        metrics.sql_generation_ms = (time.perf_counter() - t0) * 1000

        # 4. Validator Agent — check SQL correctness
        t0 = time.perf_counter()
        validation = self.validator_agent.run(sql)
        metrics.validation_ms = (time.perf_counter() - t0) * 1000

        # 5. Correction Agent — fix invalid SQL
        if not validation.valid:
            t0 = time.perf_counter()
            sql = self.correction_agent.run(sql, validation, plan, schema_context)
            validation = self.validator_agent.run(sql)
            metrics.correction_ms = (time.perf_counter() - t0) * 1000

        if not validation.valid:
            raise ValueError(f"Generated SQL failed validation: {validation.errors}")

        # 6. Database — execute query
        t0 = time.perf_counter()
        if self.db_client is None:
            dataframe = pd.DataFrame()
        else:
            dataframe = self.db_client.execute_query(sql)
        metrics.db_execution_ms = (time.perf_counter() - t0) * 1000

        # 7. Visualization Agent — generate chart
        t0 = time.perf_counter()
        figure = self.visualization_agent.run(dataframe, question)
        metrics.visualization_ms = (time.perf_counter() - t0) * 1000

        # 8. Insight Agent — generate business insight
        t0 = time.perf_counter()
        insight = self.insight_agent.run(dataframe, question)
        metrics.insight_ms = (time.perf_counter() - t0) * 1000

        # 9. Recommendation Agent — analyze results and suggest actions
        t0 = time.perf_counter()
        recommendation = self.recommendation_agent.run(
            dataframe=dataframe,
            question=question,
            insight=insight,
            tables_used=plan.tables,
            schema_context=schema_context,
        )
        metrics.recommendation_ms = (time.perf_counter() - t0) * 1000

        metrics.total_ms = (time.perf_counter() - pipeline_start) * 1000
        metrics.input_tokens = getattr(self.model, "input_tokens", 0) if self.model else 0
        metrics.output_tokens = getattr(self.model, "output_tokens", 0) if self.model else 0

        result = QueryResult(
            question=question,
            plan=plan,
            sql=sql,
            validation=validation,
            rows=dataframe.to_dict(orient="records"),
            insight=insight,
            recommendation=recommendation,
        )
        return AnalyticsResponse(result=result, dataframe=dataframe, figure=figure, metrics=metrics)

