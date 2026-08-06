"""
Phase 2 — Requirement Analysis

BEGINNER IDEA:
We give the AI the user story and ask it to think like a QA analyst.
The result is structured JSON (not free-form chat), so later steps can use it.
"""

from __future__ import annotations

from app.models.schemas import GenerateRequest, RequirementAnalysis
from app.services.llm_service import LLMService


class RequirementService:
    def __init__(self, llm: LLMService) -> None:
        self.llm = llm

    def analyze(self, request: GenerateRequest) -> RequirementAnalysis:
        template = self.llm.load_prompt("analyze_requirement.txt")
        prompt = self.llm.fill_template(
            template,
            {
                "application_url": request.application_url,
                "user_story": request.user_story,
                "acceptance_criteria": request.acceptance_criteria or "None provided",
                "additional_instructions": request.additional_instructions or "None",
            },
        )

        return self.llm.chat_json(
            system_prompt="You analyze software requirements for QA automation.",
            user_message=prompt,
            response_model=RequirementAnalysis,
            step_name="analyze_requirement",
        )
