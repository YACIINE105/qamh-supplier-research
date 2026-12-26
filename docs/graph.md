# Supplier Research Agent — LangGraph Workflow

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	plan(plan)
	research(research)
	finalize_open_questions(finalize_open_questions)
	report(report)
	follow_up(follow_up)
	__end__([<p>__end__</p>]):::last
	__start__ -.-> follow_up;
	__start__ -.-> plan;
	finalize_open_questions --> report;
	plan --> research;
	research -.-> finalize_open_questions;
	follow_up --> __end__;
	report --> __end__;
	research -.-> research;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```

## Node Descriptions
- **`plan`**: Decomposes the procurement request into up to 4 targeted sub-questions for the requested material.
- **`research`**: Queries ChromaDB with a strict `material` metadata filter and extracts structured `Finding` and `ConflictRecord` objects via Gemini.
- **`reflect_decision` (conditional edge)**: Continues the research loop until all sub-questions are covered or `loop_count` reaches `max_loops` (4), enforced alongside `recursion_limit=20`.
- **`finalize_open_questions`**: Moves any unvisited planned sub-questions into `open_questions` when hitting the 4-loop cap.
- **`report`**: Synthesizes a Pydantic-validated supplier comparison report (`StructuredReport`) enforcing citation checks, newer-document precedence, audit overrides, and 90-day certificate expiry alerts.
- **`follow_up`**: When a thread already has checkpointed findings, answers follow-up questions directly from saved state in 1 model call without re-running retrieval.
