"""CLI entrypoint for the BookMe AI agent."""

from __future__ import annotations

import argparse
import sys

from app.agent import generate_agent_report
from app.config import Settings
from app.errors import BookMeAgentError, ConfigurationError
from app.firebase_client import create_firestore_client
from app.metrics import build_business_metrics
from app.renderer import display_report, save_report
from app.repositories import FirestoreBookMeRepository


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        settings = Settings.from_env().with_provider(args.provider)
        period_days = args.period_days or settings.default_period_days
        if period_days <= 0:
            raise ConfigurationError("--period-days must be a positive integer.")

        db = create_firestore_client(settings)
        dataset = FirestoreBookMeRepository(db).load_dataset()

        if args.command == "admin":
            metrics = build_business_metrics(
                dataset=dataset,
                scope="admin",
                period_days=period_days,
            )
            question = None
        elif args.command == "owner":
            owner_email = args.owner_email or input("Owner email: ").strip()
            metrics = build_business_metrics(
                dataset=dataset,
                scope="owner",
                owner_email=owner_email,
                period_days=period_days,
            )
            question = None
        elif args.command == "ask":
            question = args.question or input("Question: ").strip()
            metrics = build_business_metrics(
                dataset=dataset,
                scope="admin",
                period_days=period_days,
            )
        else:
            parser.print_help()
            return 2

        report = generate_agent_report(
            metrics=metrics,
            settings=settings,
            question=question,
            use_llm=not args.no_llm,
        )
        display_report(report)
        markdown_path, json_path = save_report(report, settings.report_output_dir)
        print(f"\nSaved report: {markdown_path}")
        print(f"Saved JSON: {json_path}")
        return 0
    except BookMeAgentError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="BookMe AI agent for owner/admin business recommendations.",
    )
    _add_common_options(parser)

    subparsers = parser.add_subparsers(dest="command", required=True)

    admin_parser = subparsers.add_parser(
        "admin",
        help="Generate admin platform report.",
    )
    _add_common_options(admin_parser, suppress_defaults=True)

    owner_parser = subparsers.add_parser("owner", help="Generate owner report.")
    _add_common_options(owner_parser, suppress_defaults=True)
    owner_parser.add_argument(
        "--owner-email",
        default=None,
        help="Owner email used to filter salons.",
    )

    ask_parser = subparsers.add_parser("ask", help="Ask a custom admin question.")
    _add_common_options(ask_parser, suppress_defaults=True)
    ask_parser.add_argument("question", nargs="?", help="Question for the agent.")

    return parser


def _add_common_options(
    parser: argparse.ArgumentParser,
    suppress_defaults: bool = False,
) -> None:
    default = argparse.SUPPRESS if suppress_defaults else None
    no_llm_default = argparse.SUPPRESS if suppress_defaults else False

    parser.add_argument(
        "--provider",
        choices=["openai", "ollama"],
        default=default,
        help="Override LLM_PROVIDER from .env.",
    )
    parser.add_argument(
        "--period-days",
        type=int,
        default=default,
        help="Reporting period in days. Defaults to DEFAULT_PERIOD_DAYS.",
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        default=no_llm_default,
        help="Skip LLM call and generate deterministic rule-based report.",
    )


if __name__ == "__main__":
    raise SystemExit(main())
