"""Pydantic report schema, certificate expiry helper, and markdown renderer."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


def check_certificate_window(valid_until: str, as_of_date: str = "2026-11-15") -> str:
    """Evaluate a YYYY-MM-DD expiry date against the as-of date."""
    exp = date.fromisoformat(valid_until)
    as_of = date.fromisoformat(as_of_date)
    days = (exp - as_of).days
    if days < 0:
        return f"EXPIRED ({abs(days)}d ago on {valid_until})"
    if days <= 90:
        return f"EXPIRING WITHIN 90 DAYS ({days}d remaining, until {valid_until})"
    return f"Valid ({days}d remaining, until {valid_until})"


class SupplierComparisonRow(BaseModel):
    supplier: str
    vendor_id: str
    delivered_price_egp_per_tonne: str = Field(..., description="Current price and packing with [source_file].")
    capacity: str = Field(..., description="Current usable capacity with [source_file].")
    certificates_and_expiry: str = Field(..., description="Certificates, numbers, expiry dates & 90d risk flags with [source_file].")
    spec_vs_limits: str = Field(..., description="Protein, moisture, ash, wet gluten vs Qamh limits with [source_file].")
    lead_time: str = Field(..., description="Verified lead time with [source_file].")
    payment_terms: str = Field(..., description="Payment terms with [source_file].")
    status: Literal["Approved / Shortlist Candidate", "On Hold", "Backup Only", "Not Recommended", "Blocked"]
    status_citation: str = Field(..., description="Source file supporting status, e.g. [golden-spike_audit-note_2026-09.md].")


class ShortlistEntry(BaseModel):
    supplier: str
    vendor_id: str
    monthly_tonnes: int = Field(..., le=540, ge=0)
    share_percent: float = Field(..., le=60.0, ge=0.0)
    reasons_and_risks: str = Field(..., description="Selection rationale, risk mitigations, and [source_file] citations.")


class ConflictItem(BaseModel):
    supplier: str
    topic: str
    newer_source: str
    newer_value: str
    older_source: str
    older_value: str
    resolution: str


class StructuredReport(BaseModel):
    title: str
    as_of_date: str
    executive_summary: str
    supplier_rows: list[SupplierComparisonRow]
    shortlist: list[ShortlistEntry]
    conflicts: list[ConflictItem]
    open_questions: list[str]


def render_report_markdown(report: StructuredReport) -> str:
    """Render a StructuredReport Pydantic object to clean Markdown."""
    lines: list[str] = [
        f"# {report.title}",
        "",
        f"**As-of Date:** {report.as_of_date}",
        "",
        "## Executive Summary",
        report.executive_summary,
        "",
        "## Supplier Comparison",
        "",
        "| Supplier (ID) | Delivered Price (EGP/t) | Capacity | Certificates & Expiry | Specification vs Limits | Lead Time | Payment Terms | Status |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in report.supplier_rows:
        status_cell = f"{row.status} {row.status_citation}" if row.status_citation not in row.status else row.status
        lines.append(
            f"| {row.supplier} ({row.vendor_id}) | {row.delivered_price_egp_per_tonne} | "
            f"{row.capacity} | {row.certificates_and_expiry} | {row.spec_vs_limits} | "
            f"{row.lead_time} | {row.payment_terms} | {status_cell} |"
        )

    lines.extend(["", "## Shortlist & Monthly Volume Split", ""])
    total_t = sum(s.monthly_tonnes for s in report.shortlist)
    for entry in report.shortlist:
        lines.append(
            f"- **{entry.supplier} ({entry.vendor_id})** — **{entry.monthly_tonnes} tonnes/month ({entry.share_percent:.1f}%)**: "
            f"{entry.reasons_and_risks}"
        )
    if report.shortlist:
        lines.append(f"- **Total Allocated Volume:** {total_t} tonnes/month")

    lines.extend(["", "## Document Conflicts & Out-of-Date Sources Resolved", ""])
    if not report.conflicts:
        lines.append("- None identified.")
    else:
        for c in report.conflicts:
            lines.append(
                f"- **{c.supplier} — {c.topic}:** Newer [{c.newer_source}] reports `{c.newer_value}` "
                f"vs older/contradicted [{c.older_source}] `{c.older_value}`. Resolution: {c.resolution}"
            )

    lines.extend(["", "## Open Questions & Risks", ""])
    if not report.open_questions:
        lines.append("- None remaining.")
    else:
        for q in report.open_questions:
            lines.append(f"- {q}")

    return "\n".join(lines).strip() + "\n"
