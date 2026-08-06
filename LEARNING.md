# Beginner Learning Guide

This document explains the whole project in plain English.
Read it slowly. You do **not** need to be a Python expert.

---

## 1. What are we building?

A small AI application that helps QA engineers.

**You give it:**
- a website URL
- a user story (business requirement)
- optional acceptance criteria

**It gives you back:**
- test scenarios
- a review summary
- a ready-to-run Playwright project (and a ZIP)

Important: the AI does **not** magically browse the web by itself.
Our Python code browses with Playwright, then sends that information to the AI.

---

## 2. AI words you will see again and again

| Word | Simple meaning |
|------|----------------|
| LLM | Large Language Model (like GPT). A text-in / text-out brain |
| Prompt | Instructions + data you send to the LLM |
| API | A way for your program to call OpenAI over the internet |
| API key | Your secret password for OpenAI |
| Token | Roughly a word-piece. More text = more cost/time |
| Structured output | Asking the AI for JSON in a fixed shape |
| Orchestration | Your code deciding: do step A, then B, then C |
| Context | Extra information given to the AI (UI elements, previous answers) |

---

## 3. The pipeline (factory line)

```
User input
   ↓
1. Requirement Analysis     (AI)
   ↓
2. UI Inspection            (Playwright browser, not AI)
   ↓
3. Scenario Generation      (AI)
   ↓
4. Playwright Code Gen      (AI)
   ↓
5. Code Review + Improve    (AI)
   ↓
6. Package files + ZIP      (Python)
```

Why split into steps?
- Easier to debug
- Better quality than one giant prompt
- Matches real AI engineering practice

---

## 4. Project map (what each folder means)

```
playwright-ai/
├── .env                      # your secret API key (never share)
├── .env.example              # template for .env
├── requirements.txt          # Python packages to install
├── hello_llm.py              # Phase 1 test: "can we talk to OpenAI?"
├── run_cli.py                # run the full pipeline in the terminal
├── LEARNING.md               # this guide
├── README.md                 # quick start
├── logs/llm.log              # every AI request/response saved here
├── output/                   # generated Playwright projects + ZIPs
└── app/
    ├── config.py             # reads settings from .env
    ├── main.py               # starts the web app
    ├── prompts/              # prompt text files (outside code)
    ├── models/schemas.py     # data shapes (Pydantic)
    ├── services/             # the real brain of the app
    ├── routes/               # web endpoints
    └── templates/            # HTML form
```

---

## 5. Phase-by-phase explanation

### Phase 0 — Setup
You create a virtual environment (`.venv`) so this project's packages
do not mess up other Python projects on your computer.

Then you install packages listed in `requirements.txt`.

### Phase 1 — LLM Service
File: `app/services/llm_service.py`

This is the shared phone line to OpenAI.
Every later AI step uses it.

It can:
- load a prompt file
- fill `{{placeholders}}`
- call OpenAI
- parse JSON into Pydantic models
- log everything into `logs/llm.log`

Checkpoint script: `python hello_llm.py`

### Phase 2 — Requirement Analysis
Files:
- `app/prompts/analyze_requirement.txt`
- `app/services/requirement_service.py`

The AI reads the user story and returns:
summary, assumptions, missing information, risks, actions, expected results, etc.

### Phase 3 — UI Inspection
File: `app/services/browser_service.py`

Playwright opens the URL in Chromium and collects buttons, inputs, links, labels, etc.
We keep a compact list (not the whole HTML page), because huge HTML wastes money and confuses models.

### Phase 4 — Scenario Generation
Files:
- `app/prompts/generate_scenarios.txt`
- `app/services/scenario_service.py`

The AI invents positive / negative / boundary / security cases using:
- the analysis from Phase 2
- the UI inventory from Phase 3

### Phase 5 — Playwright Code Generation
Files:
- `app/prompts/generate_playwright.txt`
- `app/services/playwright_generator.py`

The AI returns many files as JSON:
`[{ "path": "tests/login.spec.ts", "content": "..." }, ...]`

### Phase 6 — Review Loop
Files:
- `app/prompts/review_code.txt`
- `app/services/review_service.py`

The generated code is sent back to the AI for critique and improvement.
This teaches the important pattern: **generate → review → improve**.

### Phase 6b — Packaging
File: `app/services/packaging_service.py`

Writes files to `output/`, saves AI artifacts as JSON, and creates a ZIP.

### Phase 7 — UI + CLI + Orchestrator
Files:
- `app/services/orchestrator.py` (step order)
- `app/routes/generate.py` + `app/templates/index.html` (web form)
- `run_cli.py` (terminal version)

The web UI stays thin. The orchestrator owns the workflow.

---

## 6. Why prompts are in separate files

Assignment requirement: keep prompts external.

Benefits:
- You can improve AI quality without rewriting Python
- Easier to compare prompt versions
- Clearer for learning

Placeholders look like: `{{user_story}}`

---

## 7. Why Pydantic models matter

Without structure, the AI might reply with messy prose.
With Pydantic, we say:

> "Your JSON must include these fields."

If a field is missing, Python tells us clearly.

See: `app/models/schemas.py`

---

## 8. How to run (no OpenAI key needed for first run)

Set provider in `.env`:

```bash
LLM_PROVIDER=mock          # no key needed
# LLM_PROVIDER=gemini      # free key from Google AI Studio
# LLM_PROVIDER=openai      # OpenAI key
LLM_MODEL=gpt-4o-mini      # or gemini-2.0-flash, etc.
```

### A) Test Phase 1 only
```bash
source .venv/bin/activate
python hello_llm.py
```

### B) Full pipeline (one command, no prompts)
```bash
source .venv/bin/activate
python run_e2e.py
```

### C) Interactive CLI
```bash
python run_cli.py
```

### D) Browser UI
```bash
uvicorn app.main:app --reload
```
Then open http://127.0.0.1:8000

---

## 9. After generation, run the Playwright tests

```bash
cd output/playwright-project-XXXXXXXX
npm install
npx playwright install
npx playwright test
```

If tests need login credentials, set env vars as described in that project's README.

---

## 10. Debugging tips for beginners

1. Read `logs/llm.log` — it shows exactly what was sent/received.
2. Open `output/.../ai-artifacts/` — analysis, UI, scenarios, review JSON.
3. If OpenAI fails, check:
   - key in `.env`
   - billing/quota on OpenAI account
   - model name in `.env`
4. If UI inspection finds 0 elements, the site may be blocked, slow, or login-walled.
5. If JSON parse fails, the LLM service already retries once automatically.

---

## 11. What you should be able to explain after this project

1. How an app calls an LLM through an API
2. Why prompt quality matters
3. How browser automation + AI work together
4. How to chain multiple AI steps
5. Why structured JSON outputs are safer
6. Why a review-and-improve loop beats one-shot generation
7. How AI assists QA engineers instead of replacing them

---

## 12. Suggested learning order (if you want to re-read the code)

1. `hello_llm.py`
2. `app/services/llm_service.py`
3. `app/prompts/*.txt`
4. `app/services/requirement_service.py`
5. `app/services/browser_service.py`
6. `app/services/scenario_service.py`
7. `app/services/playwright_generator.py`
8. `app/services/review_service.py`
9. `app/services/packaging_service.py`
10. `app/services/orchestrator.py`
11. `app/main.py` + `app/routes/generate.py`
