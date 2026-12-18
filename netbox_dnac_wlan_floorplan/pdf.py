"""Generate a PDF from collected floor sections (browser or ReportLab)."""

from __future__ import annotations

import logging

from .pdf_generator import build_report_payload, generate_pdf_multi
from .pdf_renderer import RenderError, render_html_pdf
from .report_html import build_report_html
from .settings import get_setting

log = logging.getLogger(__name__)


def generate_floorplan_pdf(sections, *, title: str, landscape: bool = False) -> bytes:
    mode = str(get_setting('pdf_renderer') or 'browser').strip().lower()
    if mode == 'browser':
        try:
            report = build_report_payload(sections, title=title, landscape=landscape)
            html = build_report_html(report)
            return render_html_pdf(
                html,
                landscape=landscape,
                chrome_path=str(get_setting('chrome_path') or ''),
                timeout_ms=int(get_setting('render_timeout_ms') or 45_000),
                no_sandbox=bool(get_setting('chrome_no_sandbox')),
            )
        except (RenderError, Exception) as exc:  # noqa: BLE001
            log.warning('Headless PDF rendering failed; falling back to ReportLab: %s', exc)
    return generate_pdf_multi(sections, title=title, landscape=landscape)
