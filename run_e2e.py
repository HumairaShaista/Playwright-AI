"""
One-command end-to-end run.

Jira-first (recommended):
    python run_e2e.py --jira HRM-101

Manual sample (old behavior):
    python run_e2e.py --sample

Uses LLM_PROVIDER / JIRA_MODE from .env.
"""

from __future__ import annotations

import argparse

from app.config import settings
from app.models.schemas import GenerateRequest
from app.services.orchestrator import Orchestrator


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the AI Playwright generator end-to-end"
    )
    parser.add_argument(
        "--jira",
        dest="jira_key",
        default="",
        help="Jira issue key, e.g. HRM-101 (uses examples/jira in mock mode)",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Run the built-in OrangeHRM sample without Jira",
    )
    parser.add_argument(
        "--url",
        default="",
        help="Optional application URL override",
    )
    parser.add_argument(
        "--language",
        default="typescript",
        choices=["typescript", "javascript"],
        help="Generated Playwright language",
    )
    parser.add_argument(
        "--instructions",
        default="",
        help="Optional extra instructions for the LLM",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()

    print("\n=== AI Playwright Test Generator — End to End ===")
    print(f"Provider : {settings.llm_provider}")
    print(f"Model    : {settings.resolved_model}")
    print(f"Jira mode: {settings.jira_mode}")
    print("================================================\n")

    orchestrator = Orchestrator()

    if args.jira_key:
        result = orchestrator.run_from_jira(
            args.jira_key,
            language=args.language,
            additional_instructions=args.instructions,
            application_url_override=args.url,
        )
    elif args.sample:
        request = GenerateRequest(
            application_url=args.url
            or "https://opensource-demo.orangehrmlive.com",
            user_story=(
                "As an HR administrator,\n"
                "I should be able to log into the application using valid credentials\n"
                "so that I can access employee management features."
            ),
            acceptance_criteria=(
                "- Username is mandatory\n"
                "- Password is mandatory\n"
                "- Invalid credentials display an error\n"
                "- Valid login redirects to dashboard"
            ),
            additional_instructions=args.instructions
            or "Prefer getByRole / getByPlaceholder. Use env vars for credentials.",
            language=args.language,
        )
        result = orchestrator.run(request)
    else:
        # Default to the mock Jira ticket so the new workflow is the main path
        print("No --jira provided; defaulting to mock ticket HRM-101.")
        print("Tip: python run_e2e.py --jira HRM-101\n")
        result = orchestrator.run_from_jira(
            "HRM-101",
            language=args.language,
            additional_instructions=args.instructions,
            application_url_override=args.url,
        )

    print("\n========== RESULTS ==========")
    if result.jira:
        print(f"Jira             : {result.jira.key} — {result.jira.summary}")
    if result.request:
        print(f"Application URL  : {result.request.application_url}")
    print(f"Summary          : {result.analysis.summary}")
    print(f"UI elements      : {len(result.ui_inspection.elements)}")
    print(f"Scenarios        : {len(result.scenarios.scenarios)}")
    print(f"Review score     : {result.review.best_practice_score}/10")
    print(f"Project folder   : {result.project_dir}")
    print(f"ZIP file         : {result.zip_path}")
    print("\nNext (optional — run generated Playwright tests):")
    print(f"  cd {result.project_dir}")
    print("  npm install")
    print("  npx playwright install")
    print("  VALID_USERNAME=Admin VALID_PASSWORD=admin123 npx playwright test")


if __name__ == "__main__":
    main()
