"""Render the Angular print report to PDF with headless Chromium (Playwright).

The Flask backend stores a temporary report payload, points the browser at the
Angular `/print/<token>` route, waits until the page signals readiness, and
prints the rendered page to PDF. This gives the PDF the same HTML/CSS layout as
the Angular UI (selectable text, proper pagination) instead of drawing it with
ReportLab.
"""

from __future__ import annotations

import threading
from urllib.parse import urlparse

# One Chromium instance at a time keeps memory usage predictable; concurrent
# PDF requests simply queue (the API still serves other requests meanwhile).
_RENDER_LOCK = threading.Lock()


class RenderError(RuntimeError):
    """Raised when the report cannot be rendered by the headless browser."""


def render_report_pdf(url: str, *, landscape: bool = False,
                      credentials: dict | None = None,
                      chrome_path: str = "", timeout_ms: int = 45_000,
                      no_sandbox: bool = False) -> bytes:
    """Load `url` in headless Chromium and return the printed PDF bytes."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:  # pragma: no cover - depends on deployment
        raise RenderError("Playwright is not installed") from exc

    args = ["--disable-dev-shm-usage"]
    port = urlparse(url).port
    if port:
        # Chromium blocks some ports (e.g. 5060, 6000); allow the app's own.
        args.append(f"--explicitly-allowed-ports={port}")
    if no_sandbox:
        args.append("--no-sandbox")

    with _RENDER_LOCK:
        with sync_playwright() as playwright:
            launch_options = {"headless": True, "args": args}
            if chrome_path:
                launch_options["executable_path"] = chrome_path
            try:
                browser = playwright.chromium.launch(**launch_options)
            except Exception as exc:  # noqa: BLE001
                raise RenderError(f"Could not start Chromium: {exc}") from exc
            try:
                context_options = {"viewport": {"width": 1280, "height": 900}}
                if credentials:
                    context_options["http_credentials"] = credentials
                context = browser.new_context(**context_options)
                page = context.new_page()
                page.goto(url, wait_until="load", timeout=timeout_ms)
                page.wait_for_function(
                    "() => document.body && "
                    "document.body.dataset.printReady === 'true'",
                    timeout=timeout_ms,
                )
                error = page.evaluate(
                    "() => document.body.dataset.printError || ''")
                if error:
                    raise RenderError(error)
                page.emulate_media(media="print")
                return page.pdf(
                    format="A4",
                    landscape=landscape,
                    print_background=True,
                    margin={"top": "12mm", "bottom": "14mm",
                            "left": "12mm", "right": "12mm"},
                    display_header_footer=True,
                    header_template="<span></span>",
                    footer_template=(
                        '<div style="width:100%;font-size:8px;color:#5b6b7a;'
                        'font-family:Arial,sans-serif;text-align:center;">'
                        'Page <span class="pageNumber"></span> / '
                        '<span class="totalPages"></span></div>'
                    ),
                )
            finally:
                browser.close()
