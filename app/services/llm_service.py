"""
LLM Service — shared phone line to the chosen AI provider.

Supported providers (set in .env as LLM_PROVIDER):
  - mock   → no API key; built-in demo answers
  - openai → OpenAI Chat Completions API
  - gemini → Google Gemini API
  - ollama → local models via Ollama (Qwen, Llama, Mistral, ...)

BEGINNER IDEA:
The rest of the app always calls llm.chat() / llm.chat_json().
Only this file cares which backend answers.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import LOGS_DIR, PROMPTS_DIR, settings
from app.services.mock_responses import mock_reply

T = TypeVar("T", bound=BaseModel)


class LLMService:
    """Talks to the configured LLM provider and logs every prompt/response."""

    def __init__(self) -> None:
        self.provider = (settings.llm_provider or "mock").strip().lower()
        self.model = settings.resolved_model
        self.openai_client = None
        self.gemini_model = None
        self.ollama_base_url = settings.ollama_base_url.rstrip("/")

        LOGS_DIR.mkdir(parents=True, exist_ok=True)

        if self.provider == "mock":
            return
        if self.provider == "openai":
            self._init_openai()
            return
        if self.provider == "gemini":
            self._init_gemini()
            return
        if self.provider == "ollama":
            self._init_ollama()
            return

        raise ValueError(
            f"Unsupported LLM_PROVIDER='{self.provider}'. "
            "Use one of: mock, openai, gemini, ollama"
        )

    def _init_openai(self) -> None:
        from openai import OpenAI

        key = settings.openai_api_key.strip()
        if not key or key.startswith("sk-your-key"):
            raise ValueError(
                "LLM_PROVIDER=openai but OPENAI_API_KEY is missing.\n"
                "Add it to .env or set LLM_PROVIDER=mock / gemini / ollama."
            )
        self.openai_client = OpenAI(api_key=key)

    def _init_gemini(self) -> None:
        import google.generativeai as genai

        key = settings.gemini_api_key.strip()
        if not key or key.startswith("your-gemini"):
            raise ValueError(
                "LLM_PROVIDER=gemini but GEMINI_API_KEY is missing.\n"
                "Get a free key at https://aistudio.google.com/apikey\n"
                "Or set LLM_PROVIDER=mock / ollama."
            )
        genai.configure(api_key=key)
        self.gemini_model = genai.GenerativeModel(self.model)

    def _init_ollama(self) -> None:
        """Check that the local Ollama server is reachable."""
        try:
            response = httpx.get(f"{self.ollama_base_url}/api/tags", timeout=5.0)
            response.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            raise ValueError(
                "LLM_PROVIDER=ollama but Ollama is not reachable.\n"
                f"Tried: {self.ollama_base_url}\n"
                "1. Install from https://ollama.com\n"
                "2. Open the Ollama app / run: ollama serve\n"
                f"3. Pull your model: ollama pull {self.model}"
            ) from exc

    def load_prompt(self, filename: str) -> str:
        path = PROMPTS_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f"Prompt file not found: {path}")
        return path.read_text(encoding="utf-8").strip()

    def fill_template(self, template: str, values: dict[str, str]) -> str:
        result = template
        for key, value in values.items():
            result = result.replace("{{" + key + "}}", value or "")
        return result

    def chat(
        self,
        *,
        system_prompt: str,
        user_message: str,
        step_name: str = "chat",
        temperature: float = 0.2,
    ) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
        self._log(
            step_name,
            "request",
            {
                "provider": self.provider,
                "model": self.model,
                "messages": messages,
            },
        )

        try:
            if self.provider == "mock":
                reply = mock_reply(step_name, user_message)
            elif self.provider == "openai":
                reply = self._chat_openai(messages, temperature)
            elif self.provider == "gemini":
                reply = self._chat_gemini(system_prompt, user_message, temperature)
            elif self.provider == "ollama":
                reply = self._chat_ollama(messages, temperature)
            else:
                raise ValueError(f"Unsupported provider: {self.provider}")

            reply = (reply or "").strip()
            self._log(step_name, "response", {"reply": reply})
            return reply

        except Exception as exc:  # noqa: BLE001 - normalize provider errors
            message = f"{self.provider} error: {exc}"
            self._log(step_name, "error", {"error": message})
            raise RuntimeError(message) from exc

    def _chat_openai(self, messages: list[dict[str, str]], temperature: float) -> str:
        assert self.openai_client is not None
        response = self.openai_client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
        )
        return response.choices[0].message.content or ""

    def _chat_gemini(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float,
    ) -> str:
        assert self.gemini_model is not None
        prompt = (
            f"SYSTEM INSTRUCTIONS:\n{system_prompt}\n\n"
            f"USER MESSAGE:\n{user_message}"
        )
        response = self.gemini_model.generate_content(
            prompt,
            generation_config={"temperature": temperature},
        )
        return getattr(response, "text", None) or str(response)

    def _chat_ollama(self, messages: list[dict[str, str]], temperature: float) -> str:
        """
        Call Ollama's native chat API.
        Docs: POST /api/chat  { model, messages, stream: false }
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        response = httpx.post(
            f"{self.ollama_base_url}/api/chat",
            json=payload,
            timeout=300.0,  # local models can be slow on first run
        )
        response.raise_for_status()
        data = response.json()
        message = data.get("message") or {}
        return message.get("content") or ""

    def chat_json(
        self,
        *,
        system_prompt: str,
        user_message: str,
        response_model: type[T],
        step_name: str = "chat_json",
        temperature: float = 0.2,
        max_attempts: int = 2,
    ) -> T:
        json_instruction = (
            "\n\nIMPORTANT: Reply with valid JSON only. "
            "No markdown fences. No commentary outside JSON. "
            "Inside string values that contain code, escape every backslash "
            "as \\\\ and every double-quote as \\\"."
        )
        full_system = system_prompt + json_instruction
        current_user_message = user_message
        last_error = ""

        for attempt in range(1, max_attempts + 1):
            raw = self.chat(
                system_prompt=full_system,
                user_message=current_user_message,
                step_name=f"{step_name}_attempt{attempt}",
                temperature=temperature,
            )
            try:
                data = self._extract_json(raw)
                return response_model.model_validate(data)
            except (json.JSONDecodeError, ValidationError, ValueError) as exc:
                last_error = str(exc)
                self._log(
                    step_name,
                    "parse_error",
                    {"attempt": attempt, "error": last_error, "raw": raw},
                )
                current_user_message = (
                    f"{user_message}\n\n"
                    f"Your previous reply could not be parsed.\n"
                    f"Error: {last_error}\n"
                    f"Return ONLY corrected valid JSON matching the required schema.\n"
                    f"Remember: in code strings use \\\\ for backslashes "
                    f"(example: regex \\\\d becomes \\\\\\\\d inside JSON)."
                )

        raise RuntimeError(
            f"LLM did not return valid JSON for step '{step_name}'. Last error: {last_error}"
        )

    def _extract_json(self, text: str) -> dict | list:
        cleaned = text.strip()

        if cleaned.startswith("```"):
            fenced = re.match(r"```(?:json)?\s*([\s\S]*?)\s*```\s*$", cleaned)
            if fenced:
                cleaned = fenced.group(1).strip()

        candidates = [cleaned]
        start_obj, end_obj = cleaned.find("{"), cleaned.rfind("}")
        if start_obj != -1 and end_obj > start_obj:
            candidates.append(cleaned[start_obj : end_obj + 1])
        start_arr, end_arr = cleaned.find("["), cleaned.rfind("]")
        if start_arr != -1 and end_arr > start_arr:
            candidates.append(cleaned[start_arr : end_arr + 1])

        last_error: Exception | None = None
        for candidate in candidates:
            for variant in (candidate, self._fix_invalid_escapes(candidate)):
                try:
                    return json.loads(variant)
                except json.JSONDecodeError as exc:
                    last_error = exc

            # Last resort: library that repairs common LLM JSON mistakes
            try:
                import json_repair

                repaired = json_repair.loads(candidate)
                if isinstance(repaired, (dict, list)):
                    return repaired
            except Exception as exc:  # noqa: BLE001
                last_error = exc

        if last_error:
            raise last_error
        raise ValueError("Could not extract JSON from model reply")

    def _fix_invalid_escapes(self, text: str) -> str:
        """
        LLMs often put code like \\s or \\d into JSON strings without
        doubling backslashes. JSON then fails with Invalid \\escape.
        Valid escapes: \\" \\\\ \\/ \\b \\f \\n \\r \\t \\uXXXX
        """
        # Match a backslash that does NOT start a valid JSON escape
        pattern = re.compile(r'\\(?!(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))')
        return pattern.sub(r"\\\\", text)

    def _log(self, step_name: str, event: str, payload: dict) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": step_name,
            "event": event,
            "payload": payload,
        }
        log_file: Path = LOGS_DIR / "llm.log"
        with log_file.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
