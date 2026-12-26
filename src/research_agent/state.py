"""Typed LangGraph state definitions with append reducers for supplier research."""

from __future__ import annotations

import operator
from typing import Annotated, Literal
from typing_extensions import TypedDict

from pydantic import BaseModel, Field


class Finding(BaseModel):
    """A single source-grounded supplier finding extracted from retrieved documents."""

    claim: str = Field(..., description="Concise factual claim verified from source text.")
    supplier: str = Field(..., description="Exact supplier name.")
    vendor_id: str = Field(default="", description="Qamh vendor ID (e.g., V-1001).")
    category: Literal[
        "price",
        "capacity",
        "specification",
        "certificate",
        "logistics",
        "terms",
        "audit",
        "status",
        "other",
    ] = Field(default="other", description="Fact domain.")
    source_file: str = Field(..., description="Markdown filename containing this fact.")
    document_date: str = Field(..., description="Document date YYYY-MM-DD.")


class ConflictRecord(BaseModel):
    """Recorded discrepancy across supplier documents or against audit/call notes."""

    supplier: str
    topic: str
    newer_source: str
    newer_date: str
    newer_value: str
    older_source: str
    older_date: str
    older_value: str
    resolution: str


class ResearchState(TypedDict):
    """LangGraph workflow state persisted per thread_id."""

    research_question: str
    material: Literal["wheat_flour", "bopp_film"]
    as_of_date: str
    research_plan: list[str]
    current_step: int
    findings: Annotated[list[dict], operator.add]
    conflicts: Annotated[list[dict], operator.add]
    open_questions: Annotated[list[str], operator.add]
    loop_count: int
    max_loops: int
    model_calls: int
    follow_up_answer: str
    report_markdown: str
