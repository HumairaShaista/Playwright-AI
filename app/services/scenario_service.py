"""
Phase 4 — Test Scenario Generation

BEGINNER IDEA:
Now the AI has:
1) the business requirement analysis
2) the real UI elements from the website

It invents meaningful test cases (positive, negative, boundary, security).
"""

from __future__ import annotations

from app.models.schemas import GenerateRequest, RequirementAnalysis, ScenarioSuite, UIInspectionResult
from app.services.llm_service import LLMService


class ScenarioService:
    def __init__(self, llm: LLMService) -> None:
        self.llm = llm

    def generate(
        self,
        request: GenerateRequest,
        analysis: RequirementAnalysis,
        ui: UIInspectionResult,
    ) -> ScenarioSuite:
        template = self.llm.load_prompt("generate_scenarios.txt")
        prompt = self.llm.fill_template(
            template,
            {
                "application_url": request.application_url,
                "analysis_json": analysis.model_dump_json(indent=2),
                "ui_json": ui.model_dump_json(indent=2),
                "additional_instructions": request.additional_instructions or "None",
            },
        )

        return self.llm.chat_json(
            system_prompt="You design practical Playwright test scenarios.",
            user_message=prompt,
            response_model=ScenarioSuite,
            step_name="generate_scenarios",
        )
