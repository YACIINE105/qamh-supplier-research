"""CLI entrypoint: python -m research_agent --material wheat_flour --thread flour-jan27."""

from __future__ import annotations

import argparse
from pathlib import Path

from research_agent.graph import PROJECT_ROOT, export_mermaid_diagram, run_thread


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Qamh Foods stateful supplier research agent.")
    parser.add_argument("--material", choices=["wheat_flour", "bopp_film"], default="wheat_flour")
    parser.add_argument("--thread", required=True, help="Persistent thread_id for SQLite memory.")
    parser.add_argument("--question", default=None, help="Initial question or follow-up in existing thread.")
    parser.add_argument("--as-of", default="2026-11-15")
    parser.add_argument("--out", type=Path, default=None, help="Optional output markdown path.")
    parser.add_argument("--export-graph", action="store_true", help="Export Mermaid diagram to docs/graph.md.")
    args = parser.parse_args()

    if args.export_graph:
        export_mermaid_diagram(PROJECT_ROOT / "docs" / "graph.md")
        print("Exported Mermaid graph to docs/graph.md")
        return

    out_path = args.out
    if out_path is None and args.material == "wheat_flour" and not args.question:
        out_path = PROJECT_ROOT / "reports" / "wheat_flour_report.md"

    state = run_thread(
        material=args.material,
        thread_id=args.thread,
        question=args.question,
        as_of_date=args.as_of,
        save_report_path=out_path,
    )

    print(f"Thread: {args.thread} | Material: {state['material']}")
    print(f"Research loops: {state.get('loop_count', 0)}/{state.get('max_loops', 4)}")
    print(f"Saved findings in thread: {len(state.get('findings', []))}")
    print(f"Model calls in this run: {state.get('model_calls', 0)} (limit: <= 15)")
    print()
    if state.get("follow_up_answer") and state["follow_up_answer"] != "__PENDING__":
        print("=== Follow-up Answer (from saved thread findings) ===")
        print(state["follow_up_answer"])
    else:
        print(state.get("report_markdown", ""))
        if out_path:
            print(f"Saved report to {out_path}")


if __name__ == "__main__":
    main()
