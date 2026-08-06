"""
Phase 6 helper — Packaging

BEGINNER IDEA:
The AI returns file paths + file contents as JSON.
This service:
1) writes them into output/playwright-project-.../
2) creates a ZIP download
3) reads README content for the UI
"""

from __future__ import annotations

import json
import re
import zipfile
from datetime import datetime
from pathlib import Path

from app.config import OUTPUT_DIR
from app.models.schemas import (
    CodeReview,
    GenerateRequest,
    JiraIssueContext,
    PlaywrightProject,
    RequirementAnalysis,
    ScenarioSuite,
    UIInspectionResult,
)


class PackagingService:
    def package(
        self,
        project: PlaywrightProject,
        *,
        analysis: RequirementAnalysis,
        ui: UIInspectionResult,
        scenarios: ScenarioSuite,
        review: CodeReview,
        jira: JiraIssueContext | None = None,
        request: GenerateRequest | None = None,
    ) -> tuple[Path, Path, str]:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        suffix = f"-{jira.key}" if jira and jira.key else ""
        project_dir = OUTPUT_DIR / f"playwright-project{suffix}-{stamp}"
        project_dir.mkdir(parents=True, exist_ok=True)

        readme_text = ""
        for file in project.files:
            safe_path = self._safe_relative_path(file.path)
            target = project_dir / safe_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(file.content, encoding="utf-8")
            if safe_path.name.lower() == "readme.md":
                readme_text = file.content

        # Extra artifacts so learners can inspect each AI step
        artifacts = project_dir / "ai-artifacts"
        artifacts.mkdir(exist_ok=True)
        (artifacts / "requirement-analysis.json").write_text(
            analysis.model_dump_json(indent=2), encoding="utf-8"
        )
        (artifacts / "ui-inspection.json").write_text(
            ui.model_dump_json(indent=2), encoding="utf-8"
        )
        (artifacts / "scenarios.json").write_text(
            scenarios.model_dump_json(indent=2), encoding="utf-8"
        )
        (artifacts / "review.json").write_text(
            review.model_dump_json(indent=2), encoding="utf-8"
        )
        if jira is not None:
            (artifacts / "jira-issue.json").write_text(
                jira.model_dump_json(indent=2), encoding="utf-8"
            )
        if request is not None:
            (artifacts / "generate-request.json").write_text(
                request.model_dump_json(indent=2), encoding="utf-8"
            )
        (artifacts / "pipeline-summary.json").write_text(
            json.dumps(
                {
                    "jira_key": jira.key if jira else "",
                    "scenario_count": len(scenarios.scenarios),
                    "ui_element_count": len(ui.elements),
                    "best_practice_score": review.best_practice_score,
                    "review_summary": review.summary,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        if not readme_text:
            readme_text = self._default_readme()
            (project_dir / "README.md").write_text(readme_text, encoding="utf-8")

        zip_path = OUTPUT_DIR / f"{project_dir.name}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in project_dir.rglob("*"):
                if path.is_file():
                    zf.write(path, path.relative_to(project_dir))

        return project_dir, zip_path, readme_text

    def _safe_relative_path(self, raw_path: str) -> Path:
        """
        Prevent the AI from writing outside the output folder
        (for example with paths like ../../etc/passwd).
        """
        cleaned = raw_path.replace("\\", "/").lstrip("/")
        cleaned = re.sub(r"^\./", "", cleaned)
        path = Path(cleaned)
        if ".." in path.parts:
            raise ValueError(f"Unsafe file path from AI: {raw_path}")
        return path

    def _default_readme(self) -> str:
        return """# Generated Playwright Project

## Run tests

```bash
npm install
npx playwright install
npx playwright test
```

Set credentials with environment variables if the tests expect them.
"""
