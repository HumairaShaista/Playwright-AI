"""
Phase 6 — AI Review + Improve Loop

BEGINNER IDEA:
Never trust the first AI draft blindly.
We send the generated code BACK to the AI and ask:
- What is weak?
- What is missing?
- Please return an improved full project.

This "generate → critique → fix" pattern is a core AI engineering skill.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.schemas import CodeReview, GenerateRequest, PlaywrightProject, ScenarioSuite
from app.services.llm_service import LLMService


class ReviewResponse(BaseModel):
    """Shape returned by the review prompt."""

    review: CodeReview
    improved_project: PlaywrightProject = Field(default_factory=PlaywrightProject)


class ReviewService:
    def __init__(self, llm: LLMService) -> None:
        self.llm = llm

    def review_and_improve(
        self,
        request: GenerateRequest,
        scenarios: ScenarioSuite,
        project: PlaywrightProject,
    ) -> tuple[CodeReview, PlaywrightProject]:
        language = (request.language or "typescript").lower()
        template = self.llm.load_prompt("review_code.txt")
        prompt = self.llm.fill_template(
            template,
            {
                "language": language,
                "application_url": request.application_url,
                "scenarios_json": scenarios.model_dump_json(indent=2),
                "project_json": project.model_dump_json(indent=2),
            },
        )

        try:
            result = self.llm.chat_json(
                system_prompt="You review and improve Playwright projects.",
                user_message=prompt,
                response_model=ReviewResponse,
                step_name="review_code",
                temperature=0.2,
                max_attempts=3,
            )
        except RuntimeError as exc:
            # Local models often break JSON when returning large code blobs.
            # Keep the generated project so the pipeline still finishes.
            fallback = CodeReview(
                summary=(
                    "Automated review could not be parsed from the model reply. "
                    "Kept the original generated project."
                ),
                issues=[str(exc)],
                improvements_made=[],
                missing_scenarios=[],
                best_practice_score=5,
            )
            return fallback, project

        improved = result.improved_project
        if not improved.files:
            improved = project
            result.review.issues.append(
                "Review response had no improved files; kept the original project."
            )

        return result.review, improved
