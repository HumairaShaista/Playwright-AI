# AI-Powered Playwright Test Generator

Turn a **user story + website URL** into a runnable Playwright project using a multi-step LLM workflow.

If you are new to AI/Python, start with [`LEARNING.md`](LEARNING.md).

## What it does

1. Analyzes the requirement with an LLM  
2. Inspects the live UI with Playwright  
3. Generates test scenarios  
4. Generates a Playwright project (Page Object Model)  
5. Reviews and improves the generated code  
6. Packages a folder + ZIP download  

## Quick start

### 1) Activate the virtual environment

```bash
cd /Users/jahoorullashaik/playwright-ai
source .venv/bin/activate
```

### 2) Install packages (already done once; safe to repeat)

```bash
pip install -r requirements.txt
playwright install chromium
```

### 3) Choose an LLM provider in `.env`

```bash
# mock = no API key (best for first run)
# openai | gemini = real models
LLM_PROVIDER=mock
LLM_MODEL=gpt-4o-mini
```

| Provider | What you need |
|----------|----------------|
| `mock` | Nothing — built-in demo answers |
| `openai` | `OPENAI_API_KEY` from https://platform.openai.com/api-keys |
| `gemini` | Free `GEMINI_API_KEY` from https://aistudio.google.com/apikey |

### 4) Phase 1 check

```bash
python hello_llm.py
```

### 5) Full end-to-end (Jira-first)

```bash
# Uses mock fixture examples/jira/HRM-101.json when JIRA_MODE=mock
python run_e2e.py --jira HRM-101

# Another mock ticket
python run_e2e.py --jira HRM-202

# Old hardcoded sample (no Jira)
python run_e2e.py --sample
```

**Or Web UI:**

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 and enter a Jira key.

**Or interactive CLI:**

```bash
python run_cli.py
```

### Jira configuration

In `.env`:

```bash
JIRA_MODE=mock   # or cloud
JIRA_BASE_URL=https://your-domain.atlassian.net
JIRA_EMAIL=you@company.com
JIRA_API_TOKEN=...
```

- `mock`: reads `examples/jira/<KEY>.json` (no Jira account needed)
- `cloud`: fetches real issues from Jira Cloud REST API

## Example input

- URL: `https://opensource-demo.orangehrmlive.com`
- Story: HR admin can log in with valid credentials
- Criteria: username/password required, invalid login shows error, valid login goes to dashboard

## Output

Generated projects land in:

- `output/playwright-project-YYYYMMDD-HHMMSS/`
- `output/playwright-project-YYYYMMDD-HHMMSS.zip`
- `output/.../ai-artifacts/` (analysis, UI, scenarios, review JSON)

Debug AI calls in: `logs/llm.log`

## Project structure

```
app/
  prompts/                 # external prompts
  services/                # LLM, browser, generator, review, packaging, orchestrator
  models/schemas.py        # structured data shapes
  routes/                  # FastAPI endpoints
  templates/               # HTML UI
  main.py
```

## Notes for beginners

- AI orchestration lives in `app/services/orchestrator.py` (not in the HTML).
- Prompts live in `app/prompts/` (not hardcoded in Python).
- The browser inspection step is Playwright code, not the LLM.
- Generation can take 1–3 minutes because it makes several AI calls.
