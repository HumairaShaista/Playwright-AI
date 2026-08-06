"""
FastAPI application entrypoint.

BEGINNER IDEA:
This file creates the web app and attaches our routes.
Run it with:

    uvicorn app.main:app --reload
"""

from fastapi import FastAPI

from app.routes.generate import router

app = FastAPI(
    title="AI-Powered Playwright Test Generator",
    description="Turn a user story + URL into a Playwright project using an LLM workflow.",
    version="1.0.0",
)

app.include_router(router)
