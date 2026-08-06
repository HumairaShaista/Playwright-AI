"""
Command-line version of the generator.

Prefer Jira key input. Manual story entry is still available as a fallback.
"""

from __future__ import annotations

from app.models.schemas import GenerateRequest
from app.services.orchestrator import Orchestrator


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value or default


def main() -> None:
    print("\n=== AI Playwright Test Generator (CLI) ===\n")
    mode = ask("Input mode: jira / manual", "jira").lower()
    language = ask("Language (typescript/javascript)", "typescript")
    instructions = ask(
        "Additional instructions",
        "Prefer getByRole / getByPlaceholder. Use env vars for credentials.",
    )

    if mode.startswith("j"):
        jira_key = ask("Jira key", "HRM-101")
        url_override = ask("Application URL override (optional)", "")
        print("\nStarting Jira-driven AI workflow...\n")
        result = Orchestrator().run_from_jira(
            jira_key,
            language=language,
            additional_instructions=instructions,
            application_url_override=url_override,
        )
    else:
        application_url = ask(
            "Application URL",
            "https://opensource-demo.orangehrmlive.com",
        )
        print("\nPaste the user story. End with an empty line:")
        story_lines: list[str] = []
        while True:
            line = input()
            if line.strip() == "" and story_lines:
                break
            if line.strip() == "" and not story_lines:
                break
            story_lines.append(line)
        user_story = "\n".join(story_lines).strip()
        if not user_story:
            raise SystemExit("User story is required in manual mode.")

        print("\nPaste acceptance criteria (optional). End with an empty line:")
        criteria_lines: list[str] = []
        while True:
            line = input()
            if line.strip() == "":
                break
            criteria_lines.append(line)

        request = GenerateRequest(
            application_url=application_url,
            user_story=user_story,
            acceptance_criteria="\n".join(criteria_lines).strip(),
            additional_instructions=instructions,
            language=language,
        )
        print("\nStarting AI workflow...\n")
        result = Orchestrator().run(request)

    print("\n========== RESULTS ==========")
    if result.jira:
        print(f"Jira: {result.jira.key} — {result.jira.summary}")
    print(f"Summary: {result.analysis.summary}")
    print(f"Scenarios: {len(result.scenarios.scenarios)}")
    print(f"Review score: {result.review.best_practice_score}/10")
    print(f"Project folder: {result.project_dir}")
    print(f"ZIP file: {result.zip_path}")


if __name__ == "__main__":
    main()
