"""
Web routes (HTTP endpoints).

- GET  /         -> form (Jira-first)
- POST /generate -> run pipeline from Jira key or manual fields
- GET  /download/{filename} -> ZIP download
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Form, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.config import OUTPUT_DIR, TEMPLATES_DIR
from app.models.schemas import GenerateRequest
from app.services.orchestrator import Orchestrator

router = APIRouter()
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        {"result": None, "error": None, "form": None},
    )


@router.post("/generate", response_class=HTMLResponse)
def generate(
    request: Request,
    input_mode: str = Form("jira"),
    jira_key: str = Form(""),
    application_url: str = Form(""),
    user_story: str = Form(""),
    acceptance_criteria: str = Form(""),
    additional_instructions: str = Form(""),
    language: str = Form("typescript"),
) -> HTMLResponse:
    form = {
        "input_mode": input_mode,
        "jira_key": jira_key,
        "application_url": application_url,
        "user_story": user_story,
        "acceptance_criteria": acceptance_criteria,
        "additional_instructions": additional_instructions,
        "language": language,
    }

    try:
        orchestrator = Orchestrator()
        if (input_mode or "jira").lower().startswith("j") and jira_key.strip():
            result = orchestrator.run_from_jira(
                jira_key.strip(),
                language=(language or "typescript").strip().lower(),
                additional_instructions=additional_instructions.strip(),
                application_url_override=application_url.strip(),
            )
        else:
            if not application_url.strip() or not user_story.strip():
                raise ValueError(
                    "Manual mode requires Application URL and User Story "
                    "(or switch to Jira mode and provide a Jira key)."
                )
            payload = GenerateRequest(
                application_url=application_url.strip(),
                user_story=user_story.strip(),
                acceptance_criteria=acceptance_criteria.strip(),
                additional_instructions=additional_instructions.strip(),
                language=(language or "typescript").strip().lower(),
            )
            result = orchestrator.run(payload)

        return templates.TemplateResponse(
            request,
            "index.html",
            {"result": result, "error": None, "form": form},
        )
    except Exception as exc:  # noqa: BLE001
        return templates.TemplateResponse(
            request,
            "index.html",
            {"result": None, "error": str(exc), "form": form},
            status_code=500,
        )


@router.get("/download/{filename}")
def download(filename: str):
    safe_name = Path(filename).name
    if not safe_name.endswith(".zip"):
        return RedirectResponse("/", status_code=302)

    path = OUTPUT_DIR / safe_name
    if not path.exists():
        return HTMLResponse("File not found. Generate a project first.", status_code=404)

    return FileResponse(path, filename=safe_name, media_type="application/zip")
