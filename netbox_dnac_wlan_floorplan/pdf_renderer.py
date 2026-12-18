"""Print an HTML report to PDF with headless Chromium (Playwright).

The report HTML is self-contained (inline CSS, images as data URLs) and is loaded with
page.set_content(), so the browser makes no request back to NetBox (no auth, no tokens).
"""

from __future__ import annotations

import threading

# One Chromium at a time keeps memory predictable; concurrent PDF requests queue.
_RENDER_LOCK = threading.Lock()

FOOTER = (
    '<div style="width:100%;font-size:8px;color:#5b6b7a;font-family:Arial,sans-serif;text-align:center;">'
    'Page <span class="pageNumber"></span> / <span class="totalPages"></span></div>'
)


class RenderError(RuntimeError):
    """The report cannot be rendered by the headless browser."""


def render_html_pdf(html: str, *, landscape: bool = False, chrome_path: str = '',
                    timeout_ms: int = 45_000, no_sandbox: bool = False) -> bytes:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RenderError('Playwright is not installed') from exc

    args = ['--disable-dev-shm-usage']
    if no_sandbox:
        args.append('--no-sandbox')

    with _RENDER_LOCK, sync_playwright() as playwright:
        options = {'headless': True, 'args': args}
        if chrome_path:
            options['executable_path'] = chrome_path
        try:
            browser = playwright.chromium.launch(**options)
        except Exception as exc:  # noqa: BLE001
            raise RenderError(f'Could not start Chromium: {exc}') from exc
        try:
            context = browser.new_context(java_script_enabled=False, offline=True)
            page = context.new_page()
            page.set_content(html, wait_until='load', timeout=timeout_ms)
            page.emulate_media(media='print')
            return page.pdf(
                format='A4',
                landscape=landscape,
                print_background=True,
                margin={'top': '12mm', 'bottom': '14mm', 'left': '12mm', 'right': '12mm'},
                display_header_footer=True,
                header_template='<span></span>',
                footer_template=FOOTER,
            )
        finally:
            browser.close()
