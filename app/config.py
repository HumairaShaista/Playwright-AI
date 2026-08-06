"""
App settings loaded from .env

LLM_PROVIDER:
  - mock | openai | gemini | ollama

Jira (optional):
  Provide a Jira issue key (e.g. HRM-101) and the app fetches
  the user story / acceptance criteria automatically.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # mock | openai | gemini | ollama
    llm_provider: str = "mock"
    llm_model: str = "gpt-4o-mini"

    openai_api_key: str = ""
    gemini_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    openai_model: str = ""

    # ---- Jira ----
    # mock = read from examples/jira/*.json (no real Jira needed)
    # cloud = Atlassian Jira Cloud REST API
    jira_mode: str = "mock"
    jira_base_url: str = ""  # e.g. https://your-domain.atlassian.net
    jira_email: str = ""
    jira_api_token: str = ""
    # Optional custom field IDs (leave blank to auto-detect from description)
    jira_acceptance_field: str = ""  # e.g. customfield_12345
    jira_app_url_field: str = ""  # e.g. customfield_12346
    jira_default_app_url: str = "https://opensource-demo.orangehrmlive.com"

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resolved_model(self) -> str:
        if self.llm_model:
            return self.llm_model
        if self.openai_model:
            return self.openai_model
        if self.llm_provider == "gemini":
            return "gemini-2.0-flash"
        if self.llm_provider == "ollama":
            return "qwen2.5-coder:14b"
        return "gpt-4o-mini"


settings = Settings()

PROMPTS_DIR = PROJECT_ROOT / "app" / "prompts"
LOGS_DIR = PROJECT_ROOT / "logs"
OUTPUT_DIR = PROJECT_ROOT / "output"
TEMPLATES_DIR = PROJECT_ROOT / "app" / "templates"
EXAMPLES_DIR = PROJECT_ROOT / "examples"
JIRA_FIXTURES_DIR = EXAMPLES_DIR / "jira"
