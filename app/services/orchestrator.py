"""
Orchestrator — the factory manager.

New Jira-first workflow:
0) Fetch Jira issue (optional) → build GenerateRequest
1) Analyze requirement
2) Inspect UI
3) Generate scenarios
4) Generate Playwright code
5) Review + improve
6) Package files + ZIP
"""

from __future__ import annotations

from collections.abc import Callable

from app.models.schemas import GenerateRequest, JiraIssueContext, PipelineResult
from app.services.browser_service import BrowserService
from app.services.jira_service import JiraService
from app.services.llm_service import LLMService
from app.services.packaging_service import PackagingService
from app.services.playwright_generator import PlaywrightGenerator
from app.services.requirement_service import RequirementService
from app.services.review_service import ReviewService
from app.services.scenario_service import ScenarioService

ProgressCallback = Callable[[str], None]


class Orchestrator:
    def __init__(self) -> None:
        self.llm = LLMService()
        self.jira_service = JiraService()
        self.requirement_service = RequirementService(self.llm)
        self.browser_service = BrowserService()
        self.scenario_service = ScenarioService(self.llm)
        self.playwright_generator = PlaywrightGenerator(self.llm)
        self.review_service = ReviewService(self.llm)
        self.packaging_service = PackagingService()

    def run_from_jira(
        self,
        jira_key: str,
        *,
        language: str = "typescript",
        additional_instructions: str = "",
        application_url_override: str = "",
        on_progress: ProgressCallback | None = None,
    ) -> PipelineResult:
        def progress(message: str) -> None:
            if on_progress:
                on_progress(message)
            print(f"→ {message}")

        progress(f"Step 0/6: Fetching Jira issue {jira_key}...")
        request, jira_ctx = self.jira_service.fetch_as_request(
            jira_key,
            language=language,
            additional_instructions=additional_instructions,
            application_url_override=application_url_override,
        )
        progress(
            f"Loaded {jira_ctx.key}: {jira_ctx.summary} "
            f"(URL={request.application_url})"
        )
        return self.run(request, on_progress=on_progress, jira=jira_ctx)

    def run(
        self,
        request: GenerateRequest,
        on_progress: ProgressCallback | None = None,
        jira: JiraIssueContext | None = None,
    ) -> PipelineResult:
        def progress(message: str) -> None:
            if on_progress:
                on_progress(message)
            print(f"→ {message}")

        progress("Step 1/6: Analyzing requirement with the LLM...")
        analysis = self.requirement_service.analyze(request)

        progress("Step 2/6: Inspecting the live website with Playwright...")
        ui = self.browser_service.inspect(request.application_url)

        progress("Step 3/6: Generating test scenarios with the LLM...")
        scenarios = self.scenario_service.generate(request, analysis, ui)

        progress("Step 4/6: Generating Playwright project files with the LLM...")
        project = self.playwright_generator.generate(request, analysis, ui, scenarios)

        progress("Step 5/6: Reviewing and improving the generated code...")
        review, improved = self.review_service.review_and_improve(
            request, scenarios, project
        )

        progress("Step 6/6: Packaging project folder + ZIP...")
        project_dir, zip_path, readme = self.packaging_service.package(
            improved,
            analysis=analysis,
            ui=ui,
            scenarios=scenarios,
            review=review,
            jira=jira,
            request=request,
        )

        progress("Done!")
        return PipelineResult(
            analysis=analysis,
            ui_inspection=ui,
            scenarios=scenarios,
            review=review,
            project_dir=str(project_dir),
            zip_path=str(zip_path),
            readme=readme,
            jira=jira,
            request=request,
        )
