"""
Phase 5 — Playwright Code Generation

BEGINNER IDEA:
The AI writes a whole mini project:
- package.json
- playwright.config
- page objects
- tests
- fixtures
- README

We ask for JSON like:
{ "files": [ {"path": "...", "content": "..."} ] }

Then packaging_service writes those files to disk.
"""

from __future__ import annotations

from app.models.schemas import (
    GenerateRequest,
    PlaywrightProject,
    RequirementAnalysis,
    ScenarioSuite,
    UIInspectionResult,
)
from app.services.llm_service import LLMService


class PlaywrightGenerator:
    def __init__(self, llm: LLMService) -> None:
        self.llm = llm

    def generate(
        self,
        request: GenerateRequest,
        analysis: RequirementAnalysis,
        ui: UIInspectionResult,
        scenarios: ScenarioSuite,
    ) -> PlaywrightProject:
        language = (request.language or "typescript").lower()
        if language not in {"typescript", "javascript"}:
            language = "typescript"

        template = self.llm.load_prompt("generate_playwright.txt")
        prompt = self.llm.fill_template(
            template,
            {
                "language": language,
                "application_url": request.application_url,
                "analysis_json": analysis.model_dump_json(indent=2),
                "ui_json": ui.model_dump_json(indent=2),
                "scenarios_json": scenarios.model_dump_json(indent=2),
                "additional_instructions": request.additional_instructions or "None",
            },
        )

        project = self.llm.chat_json(
            system_prompt="You generate complete Playwright automation projects.",
            user_message=prompt,
            response_model=PlaywrightProject,
            step_name="generate_playwright",
            temperature=0.3,
        )

        if not project.files:
            raise RuntimeError("AI returned an empty Playwright project.")

        return project
