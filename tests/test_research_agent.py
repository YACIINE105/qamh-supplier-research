"""Offline unit tests for ingestion, retrieval, certificate expiry checks, and LangGraph loop caps."""

from __future__ import annotations

import tempfile
from pathlib import Path

from langgraph.checkpoint.memory import MemorySaver

from research_agent.graph import build_graph, reflect_decision
from research_agent.ingest import DEFAULT_DOCS_DIR, ingest_documents
from research_agent.report import check_certificate_window
from research_agent.retriever import retrieve


def test_ingest_idempotent_and_filtered_retrieve() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        s1 = ingest_documents(docs_dir=DEFAULT_DOCS_DIR, persist_dir=tmp, collection_name="test_col")
        s2 = ingest_documents(docs_dir=DEFAULT_DOCS_DIR, persist_dir=tmp, collection_name="test_col")
        assert s1["files"] == 25
        assert s1["collection_count"] == s2["collection_count"] == s1["chunks_upserted"]

        bopp_hits = retrieve("printed 20 micron BOPP", material="bopp_film", k=4, persist_dir=tmp, collection_name="test_col")
        assert len(bopp_hits) == 4
        assert all(h["material"] == "bopp_film" for h in bopp_hits)


def test_certificate_window_90_day_and_expiry() -> None:
    assert "EXPIRING WITHIN 90 DAYS" in check_certificate_window("2027-01-31", "2026-11-15")
    assert "EXPIRED" in check_certificate_window("2026-03-31", "2026-11-15")
    assert check_certificate_window("2028-04-30", "2026-11-15").startswith("Valid")


def test_reflect_stops_at_max_loops() -> None:
    state = {
        "research_question": "q",
        "material": "wheat_flour",
        "as_of_date": "2026-11-15",
        "research_plan": ["q1", "q2", "q3", "q4", "q5"],
        "current_step": 4,
        "findings": [],
        "conflicts": [],
        "open_questions": [],
        "loop_count": 4,
        "max_loops": 4,
        "model_calls": 0,
        "follow_up_answer": "",
        "report_markdown": "",
    }
    assert reflect_decision(state) == "finalize_open_questions"
    app = build_graph(checkpointer=MemorySaver())
    assert "research" in app.get_graph().nodes


if __name__ == "__main__":
    test_ingest_idempotent_and_filtered_retrieve()
    test_certificate_window_90_day_and_expiry()
    test_reflect_stops_at_max_loops()
    print("ALL_SPRINT3_TESTS_PASSED")
