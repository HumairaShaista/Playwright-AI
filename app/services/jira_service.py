"""
Jira Service — fetch a ticket and turn it into a GenerateRequest.

BEGINNER IDEA:
Instead of typing the user story by hand, you give a Jira key like HRM-101.
This service loads:
  - summary / description  → user story
  - acceptance criteria    → acceptance_criteria
  - application URL        → application_url (custom field or default)

Modes:
  - mock  → read examples/jira/<KEY>.json (great for learning)
  - cloud → call real Jira Cloud REST API
"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app.config import JIRA_FIXTURES_DIR, settings
from app.models.schemas import GenerateRequest, JiraIssueContext


class JiraService:
    def fetch_as_request(
        self,
        jira_key: str,
        *,
        language: str = "typescript",
        additional_instructions: str = "",
        application_url_override: str = "",
    ) -> tuple[GenerateRequest, JiraIssueContext]:
        key = jira_key.strip().upper()
        if not re.match(r"^[A-Z][A-Z0-9]+-\d+$", key):
            raise ValueError(
                f"Invalid Jira key '{jira_key}'. Expected format like HRM-101 or PROJ-12."
            )

        mode = (settings.jira_mode or "mock").strip().lower()
        if mode == "mock":
            raw = self._fetch_mock(key)
        elif mode == "cloud":
            raw = self._fetch_cloud(key)
        else:
            raise ValueError(
                f"Unsupported JIRA_MODE='{mode}'. Use mock or cloud."
            )

        context = self._to_context(key, raw)
        request = GenerateRequest(
            jira_key=context.key,
            application_url=(
                application_url_override.strip()
                or context.application_url
                or settings.jira_default_app_url
            ),
            user_story=context.user_story,
            acceptance_criteria=context.acceptance_criteria,
            additional_instructions=additional_instructions
            or (
                f"Source Jira issue: {context.key}. "
                "Prefer getByRole / getByPlaceholder. Use env vars for credentials."
            ),
            language=language or "typescript",
        )
        return request, context

    def _fetch_mock(self, key: str) -> dict[str, Any]:
        path = JIRA_FIXTURES_DIR / f"{key}.json"
        if not path.exists():
            available = sorted(p.stem for p in JIRA_FIXTURES_DIR.glob("*.json"))
            raise FileNotFoundError(
                f"No mock Jira fixture for '{key}'.\n"
                f"Expected file: {path}\n"
                f"Available fixtures: {', '.join(available) or '(none)'}\n"
                "Create one under examples/jira/ or set JIRA_MODE=cloud."
            )
        return json.loads(path.read_text(encoding="utf-8"))

    def _fetch_cloud(self, key: str) -> dict[str, Any]:
        base = settings.jira_base_url.rstrip("/")
        email = settings.jira_email.strip()
        token = settings.jira_api_token.strip()
        if not base or not email or not token or token.startswith("your-"):
            raise ValueError(
                "JIRA_MODE=cloud requires JIRA_BASE_URL, JIRA_EMAIL, and JIRA_API_TOKEN in .env.\n"
                "Create an API token at: https://id.atlassian.com/manage-profile/security/api-tokens"
            )

        url = f"{base}/rest/api/3/issue/{key}"
        fields = [
            "summary",
            "description",
            "issuetype",
            "status",
            "labels",
        ]
        if settings.jira_acceptance_field:
            fields.append(settings.jira_acceptance_field)
        if settings.jira_app_url_field:
            fields.append(settings.jira_app_url_field)

        response = httpx.get(
            url,
            params={"fields": ",".join(fields)},
            auth=(email, token),
            headers={"Accept": "application/json"},
            timeout=30.0,
        )
        if response.status_code == 404:
            raise FileNotFoundError(f"Jira issue '{key}' was not found in {base}.")
        if response.status_code in {401, 403}:
            raise PermissionError(
                f"Jira auth failed ({response.status_code}). Check email/API token/permissions."
            )
        response.raise_for_status()
        return response.json()

    def _to_context(self, key: str, raw: dict[str, Any]) -> JiraIssueContext:
        # Support both our mock shape and real Jira API shape
        fields = raw.get("fields") if isinstance(raw.get("fields"), dict) else raw

        summary = str(fields.get("summary") or raw.get("summary") or key).strip()
        description = self._extract_text(fields.get("description") or raw.get("description") or "")

        acceptance = ""
        if settings.jira_acceptance_field and settings.jira_acceptance_field in fields:
            acceptance = self._extract_text(fields.get(settings.jira_acceptance_field))
        if not acceptance:
            acceptance = self._extract_text(
                fields.get("acceptance_criteria") or raw.get("acceptance_criteria") or ""
            )
        if not acceptance:
            acceptance = self._section_from_text(description, "acceptance criteria")

        app_url = ""
        if settings.jira_app_url_field and settings.jira_app_url_field in fields:
            app_url = self._extract_text(fields.get(settings.jira_app_url_field)).strip()
        if not app_url:
            app_url = str(fields.get("application_url") or raw.get("application_url") or "").strip()
        if not app_url:
            app_url = self._first_url(
                self._section_from_text(description, "application url")
                or self._section_from_text(description, "app url")
                or description
            )

        # Build a clear user story for the LLM
        if description and summary.lower() not in description.lower():
            user_story = f"{summary}\n\n{description}".strip()
        else:
            user_story = description or summary

        issue_type = ""
        if isinstance(fields.get("issuetype"), dict):
            issue_type = str(fields["issuetype"].get("name") or "")
        else:
            issue_type = str(fields.get("issuetype") or raw.get("issuetype") or "")

        status = ""
        if isinstance(fields.get("status"), dict):
            status = str(fields["status"].get("name") or "")
        else:
            status = str(fields.get("status") or raw.get("status") or "")

        labels = fields.get("labels") or raw.get("labels") or []
        if not isinstance(labels, list):
            labels = []

        return JiraIssueContext(
            key=key,
            summary=summary,
            issue_type=issue_type,
            status=status,
            labels=[str(x) for x in labels],
            user_story=user_story,
            acceptance_criteria=acceptance,
            application_url=app_url or settings.jira_default_app_url,
            raw_fields={k: fields.get(k) for k in ("summary", "labels") if k in fields},
        )

    def _extract_text(self, value: Any) -> str:
        """Convert plain string or Jira ADF document into readable text."""
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        if isinstance(value, dict):
            # Atlassian Document Format
            if value.get("type") == "doc" or "content" in value:
                return self._adf_to_text(value).strip()
            if "text" in value:
                return str(value.get("text") or "").strip()
        if isinstance(value, list):
            return "\n".join(self._extract_text(v) for v in value).strip()
        return str(value).strip()

    def _adf_to_text(self, node: Any) -> str:
        if node is None:
            return ""
        if isinstance(node, str):
            return node
        if isinstance(node, list):
            return "".join(self._adf_to_text(n) for n in node)
        if not isinstance(node, dict):
            return str(node)

        node_type = node.get("type")
        text = node.get("text") or ""
        children = self._adf_to_text(node.get("content") or [])

        if node_type in {"paragraph", "heading", "blockquote", "bulletList", "orderedList", "listItem"}:
            return f"{children}\n"
        if node_type == "hardBreak":
            return "\n"
        if text:
            return text
        return children

    def _section_from_text(self, text: str, heading: str) -> str:
        if not text:
            return ""
        pattern = re.compile(
            rf"(?is){re.escape(heading)}\s*:?\s*\n(.*?)(?:\n\s*\n[A-Z][^\n]*:|\Z)"
        )
        match = pattern.search(text)
        return (match.group(1).strip() if match else "")

    def _first_url(self, text: str) -> str:
        if not text:
            return ""
        match = re.search(r"https?://[^\s)\]}\"']+", text)
        return match.group(0) if match else ""
