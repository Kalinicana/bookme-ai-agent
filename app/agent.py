"""BookMe business recommendation agent."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from .config import Settings
from .errors import LLMError
from .llm import create_llm
from .schemas import AgentReport, BusinessMetrics, Recommendation, Risk


SYSTEM_PROMPT = """You are the BookMe business analyst agent.
Use only the provided BookMe metrics.
Do not invent data.
If data is missing, write it under limitations.
Recommendations must be practical and tied to salons, bookings, services,
revenue, cancellations, approval flow, data quality, and platform risks.
Return only valid JSON that matches this shape:
{
  "metadata": {},
  "executive_summary": "...",
  "key_metrics": {},
  "insights": ["..."],
  "recommendations": [
    {
      "priority": "P0|P1|P2",
      "audience": "admin|owner",
      "area": "booking|revenue|salon|services|risk|data_quality",
      "recommendation": "...",
      "evidence": "...",
      "expected_impact": "...",
      "suggested_action": "..."
    }
  ],
  "risks": [
    {
      "priority": "P0|P1|P2",
      "area": "...",
      "risk": "...",
      "evidence": "...",
      "mitigation": "..."
    }
  ],
  "next_actions": ["..."],
  "limitations": ["..."]
}
"""


def generate_agent_report(
    metrics: BusinessMetrics,
    settings: Settings | None = None,
    question: str | None = None,
    use_llm: bool = True,
) -> AgentReport:
    """Generate a report with LLM support and deterministic fallback."""

    fallback_report = build_rule_based_report(metrics, question)

    if not use_llm:
        fallback_report.limitations.append(
            "LLM was disabled with --no-llm; report uses deterministic rules.",
        )
        return fallback_report

    if settings is None:
        fallback_report.limitations.append(
            "LLM settings were not provided; report uses deterministic rules.",
        )
        return fallback_report

    try:
        llm = create_llm(settings)
        payload = {
            "question": question,
            "metrics": metrics.model_dump(mode="json"),
            "fallback_recommendations": fallback_report.model_dump(mode="json"),
        }
        response = llm.invoke(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    "Generate a BookMe business recommendation report from this JSON:\n"
                    + json.dumps(payload, ensure_ascii=False),
                ),
            ],
        )
        content = getattr(response, "content", response)
        report = _parse_llm_report(str(content))
        report.metadata.setdefault("llm_provider", settings.llm_provider)
        return report
    except Exception as exc:
        fallback_report.limitations.append(f"LLM report failed: {exc}")
        return fallback_report


def build_rule_based_report(
    metrics: BusinessMetrics,
    question: str | None = None,
) -> AgentReport:
    """Build a useful deterministic report even without an LLM."""

    scope = metrics.scope
    audience = "admin" if scope == "admin" else "owner"
    summary = metrics.summary
    insights = [
        f"Confirmed bookings: {summary.get('confirmed_bookings', 0)}.",
        f"Cancelled bookings: {summary.get('cancelled_bookings', 0)}.",
        f"Gross revenue: {summary.get('gross_revenue_rsd', 0)} RSD.",
        f"Cancellation rate: {summary.get('cancellation_rate_percent', 0)}%.",
    ]
    recommendations: list[Recommendation] = []
    risks: list[Risk] = []
    next_actions: list[str] = []
    limitations = list(metrics.limitations)

    if question:
        insights.insert(0, f"User question: {question}")

    if metrics.duplicate_booking_risks:
        risks.append(
            Risk(
                priority="P0",
                area="booking",
                risk="Duplicate confirmed bookings exist for the same salon/date/slot.",
                evidence=f"{len(metrics.duplicate_booking_risks)} duplicate slot group(s) detected.",
                mitigation="Add transaction or server-side validation before creating bookings.",
            ),
        )
        recommendations.append(
            Recommendation(
                priority="P0",
                audience=audience,
                area="risk",
                recommendation="Prioritize fixing double-booking protection.",
                evidence="Duplicate confirmed booking groups were detected.",
                expected_impact="Prevents conflicting reservations and protects trust in the platform.",
                suggested_action="Validate slot availability atomically immediately before Firestore write.",
            ),
        )

    if metrics.pending_approval_salons and scope == "admin":
        recommendations.append(
            Recommendation(
                priority="P1",
                audience="admin",
                area="salon",
                recommendation="Review and approve or reject pending salons.",
                evidence=f"Pending salons: {', '.join(metrics.pending_approval_salons[:5])}.",
                expected_impact="Improves marketplace supply and keeps owner onboarding moving.",
                suggested_action="Open the admin salon approval flow and process pending salons.",
            ),
        )
        next_actions.append("Process pending salon approvals.")

    if metrics.salons_without_active_services:
        recommendations.append(
            Recommendation(
                priority="P1",
                audience=audience,
                area="services",
                recommendation="Add or activate services for salons that cannot receive bookings.",
                evidence=", ".join(metrics.salons_without_active_services[:5]),
                expected_impact="Makes affected salons bookable and improves conversion.",
                suggested_action="Ask owners to add active services with valid duration, price, and slots.",
            ),
        )
        risks.append(
            Risk(
                priority="P1",
                area="data_quality",
                risk="Some salons have no active services.",
                evidence=", ".join(metrics.salons_without_active_services[:5]),
                mitigation="Validate salon setup before approval and highlight missing services to owners.",
            ),
        )

    if metrics.salons_without_bookings:
        recommendations.append(
            Recommendation(
                priority="P2",
                audience=audience,
                area="revenue",
                recommendation="Investigate salons with no confirmed bookings in the selected period.",
                evidence=", ".join(metrics.salons_without_bookings[:5]),
                expected_impact="Can improve demand, pricing, services, or visibility for weak salons.",
                suggested_action="Review service mix, prices, images, location, and available time slots.",
            ),
        )

    cancellation_rate = float(summary.get("cancellation_rate_percent", 0))
    if cancellation_rate >= 30:
        recommendations.append(
            Recommendation(
                priority="P1",
                audience=audience,
                area="booking",
                recommendation="Investigate high cancellation rate.",
                evidence=f"Cancellation rate is {cancellation_rate}%.",
                expected_impact="Reducing cancellations improves revenue predictability.",
                suggested_action="Review cancellation reasons, reminder flow, and booking confirmation UX.",
            ),
        )
        risks.append(
            Risk(
                priority="P1",
                area="booking",
                risk="High cancellation rate reduces reliable occupancy.",
                evidence=f"Cancellation rate is {cancellation_rate}%.",
                mitigation="Introduce reminders, clearer booking details, and owner follow-up process.",
            ),
        )

    if metrics.revenue_by_salon:
        top = metrics.revenue_by_salon[0]
        insights.append(f"Top revenue salon: {top.label} with {top.value} RSD.")

    if not recommendations:
        recommendations.append(
            Recommendation(
                priority="P2",
                audience=audience,
                area="revenue",
                recommendation="Collect more booking data before making strong operational changes.",
                evidence="No high-priority operational signal was detected.",
                expected_impact="Avoids overreacting to insufficient data.",
                suggested_action="Continue tracking bookings, cancellations, favorites, and salon activity.",
            ),
        )

    if not next_actions:
        next_actions.extend(
            [
                "Review the highest-priority recommendation.",
                "Compare this report with the next reporting period.",
                "Create JIRA tasks for accepted recommendations.",
            ],
        )

    return AgentReport(
        metadata={
            "source": "bookme-ai-agent",
            "scope": metrics.scope,
            "period_days": metrics.period_days,
            "owner_email": metrics.owner_email,
            "llm_provider": "rule_based",
        },
        executive_summary=_build_executive_summary(metrics),
        key_metrics=summary,
        insights=insights,
        recommendations=recommendations,
        risks=risks,
        next_actions=next_actions,
        limitations=limitations,
    )


def _build_executive_summary(metrics: BusinessMetrics) -> str:
    summary = metrics.summary
    scope_label = "platform" if metrics.scope == "admin" else "owner portfolio"
    return (
        f"BookMe {scope_label} report for the last {metrics.period_days} days: "
        f"{summary.get('confirmed_bookings', 0)} confirmed bookings, "
        f"{summary.get('cancelled_bookings', 0)} cancelled bookings, "
        f"{summary.get('gross_revenue_rsd', 0)} RSD gross revenue."
    )


def _parse_llm_report(content: str) -> AgentReport:
    try:
        return AgentReport.model_validate_json(content)
    except (ValidationError, ValueError):
        json_text = _extract_json_object(content)
        if not json_text:
            raise LLMError("LLM did not return parseable JSON.")
        try:
            return AgentReport.model_validate(json.loads(json_text))
        except (json.JSONDecodeError, ValidationError) as exc:
            raise LLMError("LLM JSON did not match AgentReport schema.") from exc


def _extract_json_object(content: str) -> str | None:
    match = re.search(r"\{.*\}", content, flags=re.DOTALL)
    return match.group(0) if match else None

