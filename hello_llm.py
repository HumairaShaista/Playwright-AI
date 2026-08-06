"""
Phase 1 checkpoint: prove the configured LLM provider works.

    source .venv/bin/activate
    python hello_llm.py
"""

from app.config import settings
from app.services.llm_service import LLMService


def main() -> None:
    print(f"Provider : {settings.llm_provider}")
    print(f"Model    : {settings.resolved_model}")
    print("Connecting...\n")

    llm = LLMService()
    system_prompt = llm.load_prompt("hello.txt")
    user_message = (
        "Please confirm our AI Playwright Test Generator can reach you."
    )

    reply = llm.chat(
        system_prompt=system_prompt,
        user_message=user_message,
        step_name="hello",
    )

    print("✅ Success! Reply:\n")
    print(f"   {reply}")
    print("\n📄 Logged to logs/llm.log")


if __name__ == "__main__":
    main()
