"""
Phase 3 — UI Inspection

BEGINNER IDEA:
The AI cannot truly "see" a website by itself.
So WE open the page with Playwright (a real browser), collect useful element info,
then hand that summary to the AI in later steps.

This step is mostly automation engineering, not AI.
"""

from __future__ import annotations

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from app.models.schemas import UIElement, UIInspectionResult


class BrowserService:
    def inspect(self, url: str, max_elements: int = 80) -> UIInspectionResult:
        notes: list[str] = []
        elements: list[UIElement] = []

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()

            try:
                page.goto(url, wait_until="domcontentloaded", timeout=45000)
                # Give slow pages a moment for dynamic content
                page.wait_for_timeout(1500)
            except PlaywrightTimeoutError:
                notes.append("Page load timed out; capturing whatever is available.")
            except Exception as exc:  # noqa: BLE001 - beginner-friendly single catch
                browser.close()
                raise RuntimeError(f"Could not open URL '{url}': {exc}") from exc

            title = ""
            try:
                title = page.title()
            except Exception:  # noqa: BLE001
                title = ""

            # JavaScript runs inside the browser and returns a compact element list
            raw_elements = page.evaluate(
                """() => {
                  const interesting = ['input', 'button', 'a', 'select', 'textarea', 'label', 'table', 'form'];
                  const nodes = Array.from(document.querySelectorAll(interesting.join(',')));
                  const seen = new Set();
                  const results = [];

                  function cssPath(el) {
                    if (el.id) return `#${CSS.escape(el.id)}`;
                    const parts = [];
                    let current = el;
                    while (current && current.nodeType === 1 && parts.length < 4) {
                      let part = current.tagName.toLowerCase();
                      if (current.classList && current.classList.length) {
                        part += '.' + Array.from(current.classList).slice(0, 2).map(c => CSS.escape(c)).join('.');
                      }
                      parts.unshift(part);
                      current = current.parentElement;
                    }
                    return parts.join(' > ');
                  }

                  for (const el of nodes) {
                    const tag = el.tagName.toLowerCase();
                    const id = el.id || '';
                    const name = el.getAttribute('name') || '';
                    const placeholder = el.getAttribute('placeholder') || '';
                    const aria = el.getAttribute('aria-label') || '';
                    const role = el.getAttribute('role') || '';
                    const type = el.getAttribute('type') || '';
                    const href = el.getAttribute('href') || '';
                    const text = (el.innerText || el.textContent || '').trim().slice(0, 80);
                    const accessible = aria || el.getAttribute('aria-labelledby') || text || placeholder || name || id;

                    const key = [tag, id, name, placeholder, text, href].join('|');
                    if (seen.has(key)) continue;
                    seen.add(key);

                    results.push({
                      tag,
                      element_type: tag,
                      text,
                      accessible_name: accessible,
                      placeholder,
                      id,
                      name,
                      css_selector: cssPath(el),
                      role,
                      aria_label: aria,
                      href,
                      input_type: type
                    });

                    if (results.length >= 120) break;
                  }
                  return results;
                }"""
            )

            browser.close()

        for item in raw_elements[:max_elements]:
            elements.append(UIElement(**item))

        if not elements:
            notes.append("No interactive elements found. The page may require login or heavy JavaScript.")

        notes.append(f"Captured {len(elements)} UI elements for AI context.")
        return UIInspectionResult(url=url, title=title, elements=elements, notes=notes)
