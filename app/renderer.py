"""Terminal and file rendering for reports."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .schemas import AgentReport

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
except ImportError:  # pragma: no cover - depends on optional display package
    Console = None
    Panel = None
    Table = None


def display_report(report: AgentReport) -> None:
    if Console and Panel and Table:
        _display_with_rich(report)
    else:
        print(render_markdown_report(report))


def save_report(report: AgentReport, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    scope = report.metadata.get("scope", "report")
    json_path = output_dir / f"{timestamp}-{scope}.json"
    markdown_path = output_dir / f"{timestamp}-{scope}.md"

    json_path.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    markdown_path.write_text(render_markdown_report(report), encoding="utf-8")

    return markdown_path, json_path


def render_markdown_report(report: AgentReport) -> str:
    lines = [
        "# BookMe AI Agent Report",
        "",
        "## Executive summary",
        "",
        report.executive_summary,
        "",
        "## Key metrics",
        "",
    ]

    for key, value in report.key_metrics.items():
        lines.append(f"- **{key}**: {value}")

    lines.extend(["", "## Insights", ""])
    lines.extend([f"- {insight}" for insight in report.insights] or ["- No insights."])

    lines.extend(["", "## Recommendations", ""])
    for item in report.recommendations:
        lines.extend(
            [
                f"### {item.priority} - {item.area}",
                "",
                f"- **Audience**: {item.audience}",
                f"- **Recommendation**: {item.recommendation}",
                f"- **Evidence**: {item.evidence}",
                f"- **Expected impact**: {item.expected_impact}",
                f"- **Suggested action**: {item.suggested_action}",
                "",
            ],
        )

    lines.extend(["## Risks", ""])
    for risk in report.risks:
        lines.extend(
            [
                f"- **{risk.priority} / {risk.area}**: {risk.risk}",
                f"  Evidence: {risk.evidence}",
                f"  Mitigation: {risk.mitigation}",
            ],
        )
    if not report.risks:
        lines.append("- No major risks detected.")

    lines.extend(["", "## Next actions", ""])
    lines.extend([f"- {action}" for action in report.next_actions] or ["- No actions."])

    lines.extend(["", "## Limitations", ""])
    lines.extend(
        [f"- {limitation}" for limitation in report.limitations]
        or ["- No limitations reported."],
    )

    return "\n".join(lines) + "\n"


def _display_with_rich(report: AgentReport) -> None:
    console = Console()
    console.print(Panel(report.executive_summary, title="BookMe AI Agent"))

    table = Table(title="Key metrics")
    table.add_column("Metric")
    table.add_column("Value")
    for key, value in report.key_metrics.items():
        table.add_row(key, str(value))
    console.print(table)

    for recommendation in report.recommendations:
        console.print(
            Panel(
                f"{recommendation.recommendation}\n\n"
                f"Evidence: {recommendation.evidence}\n"
                f"Action: {recommendation.suggested_action}",
                title=f"{recommendation.priority} {recommendation.area}",
            ),
        )

