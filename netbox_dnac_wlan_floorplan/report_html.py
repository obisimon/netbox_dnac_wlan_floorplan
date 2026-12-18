"""Self-contained HTML report for headless Chromium PDF rendering."""

from __future__ import annotations

from html import escape


_CSS = """
html, body { margin: 0; padding: 0; background: #fff; color: #1b2a38;
  font-family: Arial, Helvetica, sans-serif; font-size: 10pt; line-height: 1.4; }
.report { width: 100%; padding: 0; }
h1 { margin: 0 0 5mm; color: #0b5a8c; font-size: 17pt; line-height: 1.2; }
h2 { margin: 5mm 0 2mm; color: #0b5a8c; font-size: 11pt; }
.cover { display: flex; flex-direction: column; justify-content: center;
  min-height: 120mm; break-after: page; page-break-after: always; }
.cover .subtitle { margin: 0 0 6mm; color: #5b6b7a; font-size: 11pt; }
.cover ul { margin: 0; padding: 0; list-style: none; }
.cover li { display: flex; justify-content: space-between; gap: 8mm;
  padding: 2mm 0; border-bottom: 1px solid #dce3e9; }
.floor + .floor { break-before: page; page-break-before: always; }
.meta { margin: 0 0 2mm; color: #5b6b7a; font-size: 9pt; }
.legend { display: flex; gap: 6mm; margin: 0 0 3mm; color: #2f4356; font-size: 9pt; }
.dot { display: inline-block; width: 3mm; height: 3mm; margin-right: 1.5mm;
  border-radius: 50%; vertical-align: middle; }
.dot.deployed { background: #2e7d32; }
.dot.planned { background: #e67e22; }
figure { margin: 0 0 4mm; text-align: center; break-inside: avoid; page-break-inside: avoid; }
figure figcaption { margin-bottom: 2mm; color: #5b6b7a; font-size: 9pt; text-align: left; }
figure img { display: block; max-width: 100%; max-height: 52vh; margin: 0 auto;
  border: 1px solid #dce3e9; }
.report.landscape figure img { max-height: 44vh; }
table { width: 100%; border-collapse: collapse; font-size: 7.5pt; }
thead { display: table-header-group; }
th { padding: 1.5mm 2mm; background: #2c3e50; color: #fff; text-align: left; }
td { padding: 1.2mm 2mm; border-bottom: 1px solid #dce3e9; }
tbody tr:nth-child(even) { background: #f4f6f7; }
tr { break-inside: avoid; page-break-inside: avoid; }
.type.planned { color: #e67e22; font-weight: 600; }
.type.deployed { color: #2e7d32; }
.report-footer { margin-top: 6mm; color: #8494a3; font-size: 8pt; }
"""


def _coord(value) -> str:
    if value is None:
        return ''
    return f'{value:g}' if isinstance(value, float) else str(value)


def build_report_html(report: dict) -> str:
    """Render a report payload (from build_report_payload) to self-contained HTML."""
    landscape = bool(report.get('landscape'))
    floors = report.get('floors') or []
    title = escape(str(report.get('title') or 'Floorplans'))
    generated = escape(str(report.get('generatedAt') or ''))

    parts: list[str] = [
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">',
        f'<title>{title}</title><style>{_CSS}</style></head><body>',
        f'<article class="report{" landscape" if landscape else ""}">',
    ]

    if len(floors) > 1:
        parts.append('<section class="cover">')
        parts.append(f'<h1>{title}</h1>')
        parts.append(f'<p class="subtitle">{len(floors)} floor(s)</p><ul>')
        for floor in floors:
            label = escape(str(floor.get('label') or ''))
            total = floor.get('total') or 0
            parts.append(f'<li><span>{label}</span><span>{total} AP(s)</span></li>')
        parts.append('</ul></section>')

    for floor in floors:
        label = escape(str(floor.get('label') or 'Floorplan'))
        parts.append('<section class="floor">')
        parts.append(f'<h1>Floorplan: {label}</h1>')
        width, length = floor.get('width'), floor.get('length')
        total = floor.get('total') or 0
        deployed = floor.get('deployed') or 0
        planned = floor.get('planned') or 0
        if width and length:
            parts.append(
                f'<p class="meta">Dimensions: {escape(str(width))} × {escape(str(length))} ft'
                f' &nbsp;|&nbsp; Access Points: {total} '
                f'(deployed: {deployed}, planned: {planned})</p>'
            )
        else:
            parts.append(
                f'<p class="meta">Access Points: {total} '
                f'(deployed: {deployed}, planned: {planned})</p>'
            )
        if total:
            parts.append(
                '<p class="legend">'
                '<span><span class="dot deployed"></span>deployed</span>'
                '<span><span class="dot planned"></span>planned</span>'
                '</p>'
            )
        image = floor.get('image') or ''
        parts.append(
            f'<figure><figcaption>Floorplan with access point positions</figcaption>'
            f'<img src="{escape(image, quote=True)}" alt="Floorplan: {label}" /></figure>'
        )
        aps = floor.get('aps') or []
        if aps:
            parts.append('<h2>Access point list</h2><table><thead><tr>')
            parts.append(
                '<th>Name</th><th>Type</th><th>MAC address</th>'
                '<th>Model</th><th>X (ft)</th><th>Y (ft)</th></tr></thead><tbody>'
            )
            for ap in aps:
                ap_type = ap.get('type') or 'deployed'
                type_label = 'Planned' if ap_type == 'planned' else 'Deployed'
                parts.append(
                    '<tr>'
                    f'<td>{escape(str(ap.get("name") or ""))}</td>'
                    f'<td class="type {escape(ap_type)}">{type_label}</td>'
                    f'<td>{escape(str(ap.get("mac") or ""))}</td>'
                    f'<td>{escape(str(ap.get("model") or ""))}</td>'
                    f'<td>{escape(_coord(ap.get("x")))}</td>'
                    f'<td>{escape(_coord(ap.get("y")))}</td>'
                    '</tr>'
                )
            parts.append('</tbody></table>')
        else:
            parts.append('<p>No access points found on this floor.</p>')
        parts.append('</section>')

    parts.append(f'<footer class="report-footer">Generated {generated}</footer>')
    parts.append('</article></body></html>')
    return ''.join(parts)
