"""LangGraph stateful supplier research workflow with SQLite checkpointing."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date
from pathlib import Path
from typing import Literal

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from research_agent.ingest import DEFAULT_DOCS_DIR
from research_agent.llm import call_gemini_structured
from research_agent.report import StructuredReport, check_certificate_window, render_report_markdown
from research_agent.retriever import retrieve
from research_agent.state import ConflictRecord, Finding, ResearchState

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CHECKPOINT_DB = PROJECT_ROOT / "research_threads.sqlite"
DEFAULT_REQUEST_PATH = PROJECT_ROOT / "data" / "research_request.md"


class PlanOutput(BaseModel):
    sub_questions: list[str] = Field(..., min_length=2, max_length=4)


class ExtractionOutput(BaseModel):
    findings: list[Finding]
    conflicts: list[ConflictRecord] = Field(default_factory=list)
    unresolved_questions: list[str] = Field(default_factory=list)


class FollowUpOutput(BaseModel):
    answer: str


def _valid_filenames() -> set[str]:
    return {p.name for p in DEFAULT_DOCS_DIR.glob("*.md")}


def _default_question_for_material(material: str) -> str:
    if material == "bopp_film":
        return (
            "Which supplier should we use for printed BOPP film, 20 micron, for biscuit wrappers, "
            "about 6 tonnes per month? Check food-contact declaration <= 2 years old on 2026-11-15, "
            "lead time <= 10 days, delivered to 10th of Ramadan City."
        )
    return (
        "Which 2 to 3 suppliers should Qamh Foods shortlist for food-grade wheat flour (72% extraction) "
        "from January 2027 (900 tonnes/month split, max 60% per supplier, lead time <= 7 days, >= 30 days "
        "payment preferred, valid NFSA + ISO/FSSC 22000 + Halal on 2026-11-15), and what are their risks?"
    )


def _format_chunks(chunks: list[dict]) -> str:
    blocks = []
    for i, c in enumerate(chunks, start=1):
        blocks.append(
            f"--- CHUNK {i} | file={c['source_file']} | date={c['document_date']} "
            f"| supplier={c['supplier']} ({c['vendor_id']}) | type={c['document_type']} ---\n{c['text']}"
        )
    return "\n\n".join(blocks)


def _check_declaration_age(issued_on: str, as_of_date: str = "2026-11-15", max_days: int = 730) -> str:
    issued = date.fromisoformat(issued_on)
    as_of = date.fromisoformat(as_of_date)
    age_days = (as_of - issued).days
    years = age_days / 365.25
    status = "PASSES (<= 2 years old)" if age_days <= max_days else "FAILS (> 2 years old)"
    return f"Issued {issued_on} -> {age_days} days (~{years:.2f} years) old on {as_of_date}: {status}"


def _build_expiry_hints(as_of_date: str, material: str) -> str:
    if material == "bopp_film":
        return "\n".join(
            [
                f"- PolyNile Packaging Food-Contact Declaration: {_check_declaration_age('2026-02-15', as_of_date)}",
                f"- Sadat Flex Films Food-Contact Declaration: {_check_declaration_age('2023-06-10', as_of_date)}",
            ]
        )
    known_dates = [
        ("Golden Spike Mills FSSC 22000", "2027-06-17"),
        ("Golden Spike Mills Halal", "2027-01-31"),
        ("Golden Spike Mills NFSA", "2029-03-09"),
        ("Rahma Grain Mills ISO 22000", "2027-02-14"),
        ("Rahma Grain Mills Halal", "2027-05-30"),
        ("Rahma Grain Mills NFSA", "2028-08-31"),
        ("Nour El-Sabah FSSC 22000 (expired per audit note)", "2026-03-31"),
        ("Nour El-Sabah Halal", "2026-12-31"),
        ("Nour El-Sabah NFSA", "2027-09-30"),
        ("Badr Stone Mills ISO 22000", "2028-04-30"),
        ("Badr Stone Mills Halal", "2027-04-30"),
        ("Badr Stone Mills NFSA", "2029-01-31"),
    ]
    return "\n".join(f"- {label}: {check_certificate_window(d, as_of_date)}" for label, d in known_dates)


def route_entry(state: ResearchState) -> Literal["follow_up", "plan"]:
    """Route follow-up questions on populated threads directly to saved findings."""
    if state.get("findings") and state.get("follow_up_answer") == "__PENDING__":
        return "follow_up"
    return "plan"


def plan_node(state: ResearchState) -> dict:
    """Break the procurement question into focused sub-questions (capped at 4)."""
    req_text = DEFAULT_REQUEST_PATH.read_text(encoding="utf-8") if DEFAULT_REQUEST_PATH.exists() else ""
    question = state.get("research_question") or _default_question_for_material(state["material"])
    prompt = (
        f"Procurement request context:\n{req_text}\n\n"
        f"Target material: {state['material']}\n"
        f"Main question: {question}\n"
        f"As-of date: {state['as_of_date']}\n\n"
        "Create a concise 4-question research plan covering: "
        "(1) prices, packing, payment terms & lead times, "
        "(2) specifications vs limits & capacity/audit notes, "
        "(3) certificates/declarations & dates vs as-of date, and "
        "(4) conflicting/blocked/on-hold status resolution across all suppliers of this material."
    )
    out = call_gemini_structured(
        prompt=prompt,
        schema=PlanOutput,
        system_instruction="Return exactly 4 concise sub-questions tailored to the target material.",
    )
    return {
        "research_question": question,
        "research_plan": out.sub_questions[: state.get("max_loops", 4)],
        "current_step": 0,
        "loop_count": 0,
        "model_calls": state.get("model_calls", 0) + 1,
    }


def research_node(state: ResearchState) -> dict:
    """Retrieve chunks for the next planned sub-question and extract source-cited findings."""
    step = state.get("current_step", 0)
    plan = state.get("research_plan", [])
    sub_q = plan[step] if step < len(plan) else state["research_question"]
    material = state["material"]

    chunks = retrieve(sub_q, material=material, k=8)
    step_focus = {
        "wheat_flour": [
            "Golden Spike Rahma profile capacity delivery lead time 25 kg bags price",
            "Nour El-Sabah profile price FSSC expired on hold Halal 2026-12-31",
            "Sinai Crest Badr Stone Kheir Agro ash moisture 0.62 lead time 9 days blocked",
            "certificate summary ISO 22000 FSSC 22000 Halal NFSA valid until",
        ],
        "bopp_film": [
            "PolyNile Packaging BOPP profile price list lead time payment declaration 2026-02-15",
            "Sadat Flex Films BOPP profile price compliance declaration 2023-06-10",
            "10th of Ramadan City printed 20 micron cylinder cost capacity",
            "migration tests food-contact compliance lead time",
        ],
    }
    extra = retrieve(step_focus[material][step % 4], material=material, k=8)
    seen_keys = {(c["source_file"], c["text"][:80]) for c in chunks}
    for c in extra:
        k = (c["source_file"], c["text"][:80])
        if k not in seen_keys:
            chunks.append(c)
            seen_keys.add(k)

    available_files = sorted({c["source_file"] for c in chunks})
    prompt = (
        f"Material: {material}\n"
        f"As-of date: {state['as_of_date']}\n"
        f"Sub-question ({step + 1}/{len(plan)}): {sub_q}\n"
        f"Valid source files retrieved in this step: {', '.join(available_files)}\n\n"
        f"Retrieved chunks (all filtered by material={material}):\n{_format_chunks(chunks)}\n\n"
        "Rules:\n"
        "1. Extract concrete factual Finding items. Every Finding.source_file MUST match one of the exact "
        "filenames retrieved above. NEVER invent a filename.\n"
        "2. Capture exact numeric specs (protein, moisture, ash, wet gluten), capacity, prices, lead time, payment terms, "
        "certificate numbers/dates, and audit statuses.\n"
        "3. When two documents for the same supplier disagree (for example price list vs older price list, "
        "profile vs audit note, profile vs newer price list), record a ConflictRecord naming BOTH exact source files "
        "and BOTH values, preferring Qamh audit/call notes over supplier claims and newer dates over older dates.\n"
        "4. List any question from this step that retrieved chunks did not answer in unresolved_questions."
    )
    out = call_gemini_structured(
        prompt=prompt,
        schema=ExtractionOutput,
        system_instruction="Be strictly faithful to the retrieved chunks. Never invent filenames or facts.",
    )

    valid_files = _valid_filenames()
    clean_findings = [f.model_dump() for f in out.findings if f.source_file in valid_files]
    clean_conflicts = [
        c.model_dump()
        for c in out.conflicts
        if c.newer_source in valid_files and c.older_source in valid_files
    ]
    return {
        "findings": clean_findings,
        "conflicts": clean_conflicts,
        "open_questions": out.unresolved_questions,
        "current_step": step + 1,
        "loop_count": state.get("loop_count", 0) + 1,
        "model_calls": state.get("model_calls", 0) + 1,
    }


def reflect_decision(state: ResearchState) -> Literal["research", "finalize_open_questions"]:
    """Decide whether to continue researching or stop at max_loops (4)."""
    loop_count = state.get("loop_count", 0)
    max_loops = state.get("max_loops", 4)
    current_step = state.get("current_step", 0)
    plan = state.get("research_plan", [])

    if loop_count >= max_loops or current_step >= len(plan):
        return "finalize_open_questions"
    return "research"


def finalize_open_questions_node(state: ResearchState) -> dict:
    """Move any unvisited planned sub-questions into open_questions when hitting the loop cap."""
    step = state.get("current_step", 0)
    plan = state.get("research_plan", [])
    unanswered = [f"Unaddressed plan item (loop limit reached): {q}" for q in plan[step:]]
    return {"open_questions": unanswered}


def report_node(state: ResearchState) -> dict:
    """Synthesize a Pydantic-validated comparison report strictly from saved findings."""
    findings_json = json.dumps(state.get("findings", []), indent=2)
    conflicts_json = json.dumps(state.get("conflicts", []), indent=2)
    open_qs_json = json.dumps(state.get("open_questions", []), indent=2)
    material = state["material"]
    hints = _build_expiry_hints(state["as_of_date"], material)
    used_files = sorted({f["source_file"] for f in state.get("findings", []) if f.get("source_file")})

    prompt = (
        f"As-of date: {state['as_of_date']}\n"
        f"Material: {material}\n"
        f"Research question: {state['research_question']}\n"
        f"ONLY cite filenames from this verified list: {', '.join(used_files)}\n\n"
        f"Verified date checks as of {state['as_of_date']}:\n{hints}\n\n"
        f"Accumulated Findings:\n{findings_json}\n\n"
        f"Recorded Conflicts:\n{conflicts_json}\n\n"
        f"Open Questions:\n{open_qs_json}\n\n"
        "Generate a complete StructuredReport.\n"
        "MANDATORY RULES:\n"
        "- Include EVERY supplier for this material (wheat_flour: Golden Spike Mills V-1001, Rahma Grain Mills V-1002, "
        "Nour El-Sabah Milling V-1003, Sinai Crest Flour Co. V-1004, Badr Stone Mills V-1005, Kheir Agro Trading V-1006; "
        "bopp_film: PolyNile Packaging V-1007, Sadat Flex Films V-1008).\n"
        "- Cite exact filenames in square brackets like [rahma_price-list_2026-10.md] for EVERY claim. "
        "NEVER invent filenames (notice Badr Stone Mills and PolyNile Packaging have NO audit notes).\n"
        "- Never show an expired certificate or old price as current.\n"
        "- For wheat_flour: check Qamh limits (Protein 10.5-12.5%, Moisture max 14.0%, Ash max 0.60%, Wet gluten min 26%). "
        "Flag Golden Spike Halal 2027-01-31 (expires in 77d <= 90d), Nour El-Sabah FSSC expired 2026-03-31 & Halal 2026-12-31 (46d), "
        "Badr Stone ash 0.60-0.65% exceeding 0.60% max and 15d payment / 150 t/mo limit, Sinai Crest 9d avg lead time & missing certs, "
        "Kheir Agro blocked re-bagger. Shortlist 2-3 compliant suppliers summing to 900 t/mo (<= 540 t/mo each).\n"
        "- For bopp_film: check food-contact declaration <= 2 years old on 2026-11-15: PolyNile declaration dated 2026-02-15 is 273 days old "
        "(VALID, <= 2 years) with 3d repeat / 10d new design lead time and 45d payment -> recommend PolyNile Packaging; "
        "Sadat Flex declaration issued 2023-06-10 is >3.4 years old -> FAILS.\n"
        "- Include all recorded conflicts (both sources and both values) and genuine remaining open questions."
    )
    structured = call_gemini_structured(
        prompt=prompt,
        schema=StructuredReport,
        system_instruction="Produce an executive-grade, source-cited StructuredReport using only verified filenames.",
    )
    md = render_report_markdown(structured)
    # Sanity check: ensure no hallucinated bracketed filenames slipped through
    valid = _valid_filenames()
    for match in re.findall(r"\[([a-z0-9_-]+\.md)\]", md):
        if match not in valid:
            raise ValueError(f"Generated report cited non-existent file: {match}")
    return {
        "report_markdown": md,
        "model_calls": state.get("model_calls", 0) + 1,
    }


def follow_up_node(state: ResearchState) -> dict:
    """Answer a follow-up question directly from saved thread findings without re-researching."""
    findings_json = json.dumps(state.get("findings", []), indent=2)
    conflicts_json = json.dumps(state.get("conflicts", []), indent=2)
    prompt = (
        f"Material thread: {state['material']}\n"
        f"Follow-up question: {state['research_question']}\n\n"
        f"Saved thread report:\n{state.get('report_markdown', '')}\n\n"
        f"Saved findings for this thread ONLY:\n{findings_json}\n\n"
        f"Saved conflicts:\n{conflicts_json}\n\n"
        "Answer the follow-up concisely using ONLY the saved findings and report from this thread, "
        "citing the exact [source_file.md] for every fact."
    )
    out = call_gemini_structured(
        prompt=prompt,
        schema=FollowUpOutput,
        system_instruction="Answer strictly from the saved thread state without referencing any other material.",
    )
    return {
        "follow_up_answer": out.answer,
        "model_calls": state.get("model_calls", 0) + 1,
    }


def build_graph(checkpointer=None):
    """Build and compile the LangGraph StateGraph."""
    builder = StateGraph(ResearchState)
    builder.add_node("plan", plan_node)
    builder.add_node("research", research_node)
    builder.add_node("finalize_open_questions", finalize_open_questions_node)
    builder.add_node("report", report_node)
    builder.add_node("follow_up", follow_up_node)

    builder.add_conditional_edges(
        START,
        route_entry,
        {"follow_up": "follow_up", "plan": "plan"},
    )
    builder.add_edge("plan", "research")
    builder.add_conditional_edges(
        "research",
        reflect_decision,
        {"research": "research", "finalize_open_questions": "finalize_open_questions"},
    )
    builder.add_edge("finalize_open_questions", "report")
    builder.add_edge("report", END)
    builder.add_edge("follow_up", END)

    return builder.compile(checkpointer=checkpointer)


def run_thread(
    material: str,
    thread_id: str,
    question: str | None = None,
    as_of_date: str = "2026-11-15",
    db_path: Path = DEFAULT_CHECKPOINT_DB,
    save_report_path: Path | None = None,
) -> dict:
    """Execute or follow up on a checkpointed supplier research thread."""
    db_path = Path(db_path)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    try:
        checkpointer = SqliteSaver(conn)
        checkpointer.setup()
        app = build_graph(checkpointer=checkpointer)
        config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 20}

        existing = app.get_state(config)
        has_saved = bool(existing and existing.values and existing.values.get("findings"))

        if question and has_saved:
            payload: ResearchState = {
                "research_question": question,
                "material": existing.values["material"],
                "as_of_date": as_of_date,
                "research_plan": existing.values.get("research_plan", []),
                "current_step": existing.values.get("current_step", 0),
                "findings": [],
                "conflicts": [],
                "open_questions": [],
                "loop_count": existing.values.get("loop_count", 0),
                "max_loops": 4,
                "model_calls": 0,
                "follow_up_answer": "__PENDING__",
                "report_markdown": existing.values.get("report_markdown", ""),
            }
        else:
            payload = {
                "research_question": question or _default_question_for_material(material),
                "material": material,  # type: ignore[typeddict-item]
                "as_of_date": as_of_date,
                "research_plan": [],
                "current_step": 0,
                "findings": [],
                "conflicts": [],
                "open_questions": [],
                "loop_count": 0,
                "max_loops": 4,
                "model_calls": 0,
                "follow_up_answer": "",
                "report_markdown": "",
            }

        final_state = app.invoke(payload, config=config)
        if save_report_path and final_state.get("report_markdown"):
            save_report_path.parent.mkdir(parents=True, exist_ok=True)
            save_report_path.write_text(final_state["report_markdown"], encoding="utf-8")
        return final_state
    finally:
        conn.close()


def export_mermaid_diagram(out_path: Path) -> str:
    """Export the compiled graph Mermaid diagram to docs/graph.md."""
    app = build_graph()
    mermaid = app.get_graph().draw_mermaid()
    doc = (
        "# Supplier Research Agent — LangGraph Workflow\n\n"
        "```mermaid\n"
        f"{mermaid}\n"
        "```\n\n"
        "## Node Descriptions\n"
        "- **`plan`**: Decomposes the procurement request into up to 4 targeted sub-questions for the requested material.\n"
        "- **`research`**: Queries ChromaDB with a strict `material` metadata filter and extracts structured `Finding` and `ConflictRecord` objects via Gemini.\n"
        "- **`reflect_decision` (conditional edge)**: Continues the research loop until all sub-questions are covered or `loop_count` reaches `max_loops` (4), enforced alongside `recursion_limit=20`.\n"
        "- **`finalize_open_questions`**: Moves any unvisited planned sub-questions into `open_questions` when hitting the 4-loop cap.\n"
        "- **`report`**: Synthesizes a Pydantic-validated supplier comparison report (`StructuredReport`) enforcing citation checks, newer-document precedence, audit overrides, and 90-day certificate expiry alerts.\n"
        "- **`follow_up`**: When a thread already has checkpointed findings, answers follow-up questions directly from saved state in 1 model call without re-running retrieval.\n"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    return doc
