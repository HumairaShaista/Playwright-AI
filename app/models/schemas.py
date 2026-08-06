"""
Pydantic models = "blueprints" for data shapes.

Why we use them:
- The AI must return data in a predictable structure (JSON).
- Pydantic checks that structure automatically.
- If the AI forgets a field, we get a clear error instead of a cryptic crash.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# ---------- What the user types into the form / CLI ----------


class GenerateRequest(BaseModel):
    application_url: str = Field(
        ...,
        description="Live website URL to inspect and test",
        examples=["https://opensource-demo.orangehrmlive.com"],
    )
    user_story: str = Field(..., description="Business requirement / user story")
    acceptance_criteria: str = Field(
        default="",
        description="Optional bullet list of acceptance criteria",
    )
    additional_instructions: str = Field(
        default="",
        description="Optional extra guidance for the AI",
    )
    language: str = Field(
        default="typescript",
        description="Playwright language: typescript or javascript",
    )
    jira_key: str = Field(
        default="",
        description="Optional Jira issue key that produced this request, e.g. HRM-101",
    )


class JiraIssueContext(BaseModel):
    """Normalized fields extracted from a Jira ticket."""

    key: str
    summary: str = ""
    issue_type: str = ""
    status: str = ""
    labels: list[str] = Field(default_factory=list)
    user_story: str = ""
    acceptance_criteria: str = ""
    application_url: str = ""
    raw_fields: dict[str, Any] = Field(default_factory=dict)


# ---------- Step 1: Requirement analysis ----------


class RequirementAnalysis(BaseModel):
    summary: str
    business_objective: str
    primary_functionality: str
    preconditions: list[str] = Field(default_factory=list)
    user_actions: list[str] = Field(default_factory=list)
    expected_results: list[str] = Field(default_factory=list)
    edge_cases: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    potential_risks: list[str] = Field(default_factory=list)


# ---------- Step 2: UI inspection ----------


class UIElement(BaseModel):
    tag: str = ""
    element_type: str = ""
    text: str = ""
    accessible_name: str = ""
    placeholder: str = ""
    id: str = ""
    name: str = ""
    css_selector: str = ""
    role: str = ""
    aria_label: str = ""
    href: str = ""
    input_type: str = ""


class UIInspectionResult(BaseModel):
    url: str
    title: str = ""
    elements: list[UIElement] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


# ---------- Step 3: Test scenarios ----------


class TestScenario(BaseModel):
    id: str
    title: str
    category: str  # positive | negative | boundary | security
    steps: list[str] = Field(default_factory=list)
    expected_result: str = ""
    test_data: dict[str, Any] = Field(default_factory=dict)


class ScenarioSuite(BaseModel):
    scenarios: list[TestScenario] = Field(default_factory=list)


# ---------- Step 4 / 5: Generated Playwright project ----------


class ProjectFile(BaseModel):
    path: str
    content: str


class PlaywrightProject(BaseModel):
    files: list[ProjectFile] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


# ---------- Step 5: AI review ----------


class CodeReview(BaseModel):
    summary: str
    issues: list[str] = Field(default_factory=list)
    improvements_made: list[str] = Field(default_factory=list)
    missing_scenarios: list[str] = Field(default_factory=list)
    best_practice_score: int = Field(default=0, ge=0, le=10)


# ---------- Final pipeline response ----------


class PipelineResult(BaseModel):
    analysis: RequirementAnalysis
    ui_inspection: UIInspectionResult
    scenarios: ScenarioSuite
    review: CodeReview
    project_dir: str
    zip_path: str
    readme: str = ""
    jira: JiraIssueContext | None = None
    request: GenerateRequest | None = None
