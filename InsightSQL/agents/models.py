"""Shared data models used across agents."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class QueryPlan:
    """A structured plan produced before SQL generation."""

    question: str
    steps: list[str]
    tables: list[str]
    filters: list[str] = field(default_factory=list)
    metrics: list[str] = field(default_factory=list)
    group_by: list[str] = field(default_factory=list)
    order_by: list[str] = field(default_factory=list)
    limit: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "steps": self.steps,
            "tables": self.tables,
            "filters": self.filters,
            "metrics": self.metrics,
            "group_by": self.group_by,
            "order_by": self.order_by,
            "limit": self.limit,
        }


@dataclass(frozen=True)
class ValidationReport:
    """Validation result for generated SQL."""

    valid: bool
    errors: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Recommendation:
    """Structured recommendation with finding, reasons, and actions."""

    finding: str
    reasons: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    follow_ups: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding": self.finding,
            "reasons": self.reasons,
            "actions": self.actions,
            "follow_ups": self.follow_ups,
        }


@dataclass(frozen=True)
class QueryResult:
    """End-to-end result returned by the orchestration service."""

    question: str
    plan: QueryPlan
    sql: str
    validation: ValidationReport
    rows: list[dict[str, Any]]
    insight: str
    recommendation: Recommendation | None = None

