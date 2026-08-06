"""
Demo / mock LLM replies.

Used when LLM_PROVIDER=mock so you can run the full pipeline
without OpenAI or Gemini keys.
"""

from __future__ import annotations

import json


def mock_reply(step_name: str, user_message: str) -> str:
    """Return canned text/JSON based on which pipeline step is running."""
    name = step_name.lower()

    if "hello" in name:
        return "Connection works. Mock provider is active — no real API key was used."

    if "analyze_requirement" in name:
        return json.dumps(
            {
                "summary": "HR admin login with valid credentials to reach employee management.",
                "business_objective": "Allow authorized HR staff to access the application securely.",
                "primary_functionality": "Login authentication",
                "preconditions": [
                    "Application login page is reachable",
                    "Valid demo credentials are available",
                ],
                "user_actions": [
                    "Open login page",
                    "Enter username",
                    "Enter password",
                    "Click Login",
                ],
                "expected_results": [
                    "Valid credentials redirect to dashboard",
                    "Invalid credentials show an error",
                    "Blank required fields are blocked or show validation",
                ],
                "edge_cases": [
                    "Very long username",
                    "Special characters in password",
                    "Unicode characters",
                ],
                "assumptions": [
                    "Using OrangeHRM demo environment",
                    "Username and password fields are visible without prior login",
                ],
                "missing_information": [
                    "Exact valid credentials not always provided in the story",
                    "Exact error message text may vary",
                ],
                "potential_risks": [
                    "Demo site availability / rate limits",
                    "Locator changes if UI is updated",
                    "Flaky waits on slow network",
                ],
            },
            indent=2,
        )

    if "generate_scenarios" in name:
        return json.dumps(
            {
                "scenarios": [
                    {
                        "id": "TC-001",
                        "title": "Successful login with valid credentials",
                        "category": "positive",
                        "steps": [
                            "Navigate to login page",
                            "Enter valid username",
                            "Enter valid password",
                            "Click Login",
                        ],
                        "expected_result": "User is redirected to the dashboard",
                        "test_data": {
                            "username": "{{VALID_USERNAME}}",
                            "password": "{{VALID_PASSWORD}}",
                        },
                    },
                    {
                        "id": "TC-002",
                        "title": "Login fails with invalid password",
                        "category": "negative",
                        "steps": [
                            "Navigate to login page",
                            "Enter valid username",
                            "Enter invalid password",
                            "Click Login",
                        ],
                        "expected_result": "Error message is displayed and user stays on login page",
                        "test_data": {
                            "username": "{{VALID_USERNAME}}",
                            "password": "wrong-password",
                        },
                    },
                    {
                        "id": "TC-003",
                        "title": "Login fails with blank username",
                        "category": "negative",
                        "steps": [
                            "Navigate to login page",
                            "Leave username blank",
                            "Enter password",
                            "Click Login",
                        ],
                        "expected_result": "Login is not successful",
                        "test_data": {"username": "", "password": "{{VALID_PASSWORD}}"},
                    },
                    {
                        "id": "TC-004",
                        "title": "Login fails with blank password",
                        "category": "negative",
                        "steps": [
                            "Navigate to login page",
                            "Enter username",
                            "Leave password blank",
                            "Click Login",
                        ],
                        "expected_result": "Login is not successful",
                        "test_data": {"username": "{{VALID_USERNAME}}", "password": ""},
                    },
                    {
                        "id": "TC-005",
                        "title": "Very long username boundary",
                        "category": "boundary",
                        "steps": [
                            "Navigate to login page",
                            "Enter a very long username",
                            "Enter a password",
                            "Click Login",
                        ],
                        "expected_result": "Application handles input without crashing",
                        "test_data": {
                            "username": "user" + ("x" * 200),
                            "password": "admin123",
                        },
                    },
                    {
                        "id": "TC-006",
                        "title": "SQL injection style username is rejected",
                        "category": "security",
                        "steps": [
                            "Navigate to login page",
                            "Enter SQL injection string as username",
                            "Enter any password",
                            "Click Login",
                        ],
                        "expected_result": "Login fails safely without revealing DB errors",
                        "test_data": {
                            "username": "' OR '1'='1",
                            "password": "admin123",
                        },
                    },
                ]
            },
            indent=2,
        )

    if "generate_playwright" in name:
        return json.dumps(_mock_playwright_project(), indent=2)

    if "review_code" in name:
        project = _mock_playwright_project()
        # Small improvement note in README to show review changed something
        for file in project["files"]:
            if file["path"] == "README.md":
                file["content"] += (
                    "\n\n## Review notes\n"
                    "- Prefer getByPlaceholder / getByRole locators\n"
                    "- Credentials come from environment variables\n"
                )
        return json.dumps(
            {
                "review": {
                    "summary": "Mock review completed. Locators and env-based credentials look reasonable.",
                    "issues": [
                        "Original draft could hardcode credentials",
                        "Could add more negative assertions",
                    ],
                    "improvements_made": [
                        "Kept Page Object Model",
                        "Documented env vars in README",
                        "Used stable placeholder/role locators",
                    ],
                    "missing_scenarios": [
                        "XSS payload scenario could be added later"
                    ],
                    "best_practice_score": 8,
                },
                "improved_project": project,
            },
            indent=2,
        )

    # Generic fallback
    return (
        "Mock provider response. "
        f"step={step_name}. "
        f"Received {len(user_message)} characters of user input."
    )


def _mock_playwright_project() -> dict:
    return {
        "files": [
            {
                "path": "package.json",
                "content": """{
  "name": "ai-generated-playwright-tests",
  "version": "1.0.0",
  "private": true,
  "scripts": {
    "test": "playwright test",
    "test:headed": "playwright test --headed"
  },
  "devDependencies": {
    "@playwright/test": "^1.50.0"
  }
}
""",
            },
            {
                "path": "playwright.config.ts",
                "content": """import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  timeout: 60_000,
  use: {
    baseURL: process.env.BASE_URL || 'https://opensource-demo.orangehrmlive.com',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
});
""",
            },
            {
                "path": "pages/LoginPage.ts",
                "content": """import { Page, expect } from '@playwright/test';

export class LoginPage {
  constructor(private readonly page: Page) {}

  async goto() {
    await this.page.goto('/web/index.php/auth/login');
  }

  async login(username: string, password: string) {
    await this.page.getByPlaceholder('Username').fill(username);
    await this.page.getByPlaceholder('Password').fill(password);
    await this.page.getByRole('button', { name: 'Login' }).click();
  }

  async expectDashboard() {
    await expect(this.page).toHaveURL(/dashboard/i);
  }

  async expectLoginError() {
    await expect(this.page.getByText(/invalid|credential|error/i)).toBeVisible();
  }
}
""",
            },
            {
                "path": "fixtures/test-data.ts",
                "content": """export const credentials = {
  validUsername: process.env.VALID_USERNAME || 'Admin',
  validPassword: process.env.VALID_PASSWORD || 'admin123',
  invalidPassword: 'wrong-password',
};
""",
            },
            {
                "path": "utils/logger.ts",
                "content": """export function log(message: string) {
  console.log(`[test] ${message}`);
}
""",
            },
            {
                "path": "tests/login.spec.ts",
                "content": """import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/LoginPage';
import { credentials } from '../fixtures/test-data';
import { log } from '../utils/logger';

test.describe('OrangeHRM Login', () => {
  test('TC-001 successful login', async ({ page }) => {
    const loginPage = new LoginPage(page);
    log('Starting successful login test');
    await loginPage.goto();
    await loginPage.login(credentials.validUsername, credentials.validPassword);
    await loginPage.expectDashboard();
  });

  test('TC-002 invalid password shows error', async ({ page }) => {
    const loginPage = new LoginPage(page);
    await loginPage.goto();
    await loginPage.login(credentials.validUsername, credentials.invalidPassword);
    await loginPage.expectLoginError();
  });

  test('TC-003 blank username does not reach dashboard', async ({ page }) => {
    const loginPage = new LoginPage(page);
    await loginPage.goto();
    await loginPage.login('', credentials.validPassword);
    await expect(page).not.toHaveURL(/dashboard/i);
  });
});
""",
            },
            {
                "path": "README.md",
                "content": """# Generated Playwright Project (Mock Provider)

This project was generated by the AI Playwright pipeline in **mock** mode.

## Setup

```bash
npm install
npx playwright install
```

## Run tests

```bash
export BASE_URL=https://opensource-demo.orangehrmlive.com
export VALID_USERNAME=Admin
export VALID_PASSWORD=admin123
npx playwright test
```
""",
            },
        ],
        "notes": [
            "Generated by mock provider for learning/demo",
            "Replace LLM_PROVIDER=openai or gemini for real AI generation",
        ],
    }
