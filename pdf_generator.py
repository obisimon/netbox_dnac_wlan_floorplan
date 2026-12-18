"""Render a floorplan image + AP positions into a PDF.

The AP x/y coordinates from Catalyst Center are in feet, relative to the
floor's coordinate system with the origin (0,0) at the image's top-left
corner. We map them onto the floorplan image using the floor's width (x axis)
and length (y axis). Note: this assumes the image spans exactly the floor
bounds; if your floorplan has margins/scale offset you may need to calibrate
(see constants below).
"""

from __future__ import annotations

import base64
import io
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape as rl_landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# Calibration: fractional inset applied to the image to account for floorplan
# margins. 0.0 = AP coordinates map to the full image extent.
X_INSET = 0.0
Y_INSET = 0.0

DEPLOYED_COLOR = (46, 125, 50)   # green
PLANNED_COLOR = (230, 126, 34)   # orange


def _ap_color(ap: dict) -> tuple[int, int, int]:
    return PLANNED_COLOR if ap.get("_ap_type") == "planned" else DEPLOYED_COLOR


def _ap_counts(aps: list[dict]) -> tuple[int, int]:
    planned = sum(1 for ap in aps if ap.get("_ap_type") == "planned")
    return len(aps) - planned, planned


def _floor_dimensions(floor: dict) -> tuple[float, float]:
    info = {}
    for item in floor.get("additionalInfo") or []:
        if isinstance(item, dict):
            info.update(item)
            # DNAC nests dimensions under an "attributes" dict (mapGeometry)
            attrs = item.get("attributes")
            if isinstance(attrs, dict):
                info.update(attrs)
    width = float(info.get("width") or 0)
    length = float(info.get("length") or 0)
    if width <= 0 or length <= 0:
        detail = floor.get("_detail") or {}
        width = float(detail.get("width") or 0)
        length = float(detail.get("length") or 0)
    return width, length


def _marker_radius(img_w: int, img_h: int) -> int:
    return max(11, int(min(img_w, img_h) * 0.025))


def _label_font(img_w: int, img_h: int):
    size = max(14, int(min(img_w, img_h) * 0.035))
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _draw_ap_marker(draw, ix: int, iy: int, r: int, name, font, img_w: int,
                    color=DEPLOYED_COLOR) -> None:
    """Solid disc + white crosshair + translucent halo + AP name label."""
    halo = r * 2
    draw.ellipse([ix - halo, iy - halo, ix + halo, iy + halo],
                 fill=color + (45,))
    draw.ellipse([ix - r, iy - r, ix + r, iy + r], fill=color + (220,),
                 outline=(255, 255, 255), width=max(1, r // 3))
    draw.line([ix - r + 2, iy, ix + r - 2, iy], fill=(255, 255, 255), width=2)
    draw.line([ix, iy - r + 2, ix, iy + r - 2], fill=(255, 255, 255), width=2)
    if not name:
        return
    name = str(name)
    tw = draw.textlength(name, font=font)
    th = draw.textbbox((0, 0), name, font=font)[3]
    pad = 3
    lx = ix + r + 4
    if lx + tw + pad * 2 > img_w:
        lx = max(2, ix - r - 4 - tw - pad * 2)
    ly = iy - th // 2
    tb = draw.textbbox((lx, ly), name, font=font)
    draw.rectangle([tb[0] - pad, tb[1] - pad, tb[2] + pad, tb[3] + pad],
                   fill=(255, 255, 255, 215))
    draw.text((lx, ly), name, fill=(25, 25, 25), font=font)


def _blank_floor_canvas(width_ft: float, length_ft: float) -> Image.Image:
    img_w = 1200
    img_h = max(200, int(img_w * length_ft / width_ft))
    img = Image.new("RGB", (img_w, img_h), "white")
    draw = ImageDraw.Draw(img)
    cell = img_w // 12
    for x in range(0, img_w, cell):
        draw.line([(x, 0), (x, img_h)], fill=(225, 225, 225), width=1)
    for y in range(0, img_h, cell):
        draw.line([(0, y), (img_w, y)], fill=(225, 225, 225), width=1)
    draw.rectangle([0, 0, img_w - 1, img_h - 1], outline=(140, 140, 140), width=3)
    draw.text((img_w // 2 - 110, img_h // 2 - 6),
              "Floorplan image not available", fill=(160, 160, 160))
    return img


def _compose_floor_image(image_bytes: bytes, aps: list[dict], floor: dict) -> Image.Image:
    width, length = _floor_dimensions(floor)
    if image_bytes:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    else:
        # graceful degradation: blank grid canvas with the floor aspect ratio
        if width <= 0 or length <= 0:
            width, length = 100.0, 100.0
        img = _blank_floor_canvas(width, length)
    draw = ImageDraw.Draw(img, "RGBA")
    img_w, img_h = img.size
    if width <= 0 or length <= 0:
        raise ValueError("Floor width/length unknown; cannot map AP coordinates")
    r = _marker_radius(img_w, img_h)
    font = _label_font(img_w, img_h)

    for ap in aps:
        pos = ap.get("position") or {}
        x, y = pos.get("x"), pos.get("y")
        if x is None or y is None:
            continue
        nx = (x / width) * (1 - 2 * X_INSET) + X_INSET
        ny = (y / length) * (1 - 2 * Y_INSET) + Y_INSET
        ix = nx * img_w
        iy = ny * img_h  # DNAC origin (0,0) is top-left, same as image Y
        ix = max(r + 1, min(img_w - r - 1, ix))
        iy = max(r + 1, min(img_h - r - 1, iy))
        _draw_ap_marker(draw, ix, iy, r, ap.get("name"), font, img_w,
                        _ap_color(ap))
    return img


def _build_doc(dest, sections, title=None, landscape=False) -> None:
    pagesize = rl_landscape(A4) if landscape else A4
    doc = SimpleDocTemplate(dest, pagesize=pagesize,
                            leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=15 * mm, bottomMargin=15 * mm)
    styles = getSampleStyleSheet()
    story = []
    multi = len(sections) > 1

    if multi:
        story.append(Paragraph(title or "Floorplans", styles["Title"]))
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph(f"{len(sections)} floor(s)", styles["Normal"]))
        story.append(Spacer(1, 3 * mm))
        for floor, _image, aps in sections:
            label = floor.get("siteNameHierarchy") or floor.get("name") or "Floor"
            story.append(Paragraph(f"&bull; {label} &mdash; {len(aps)} AP(s)",
                                   styles["Normal"]))

    for i, (floor, image_bytes, aps) in enumerate(sections):
        if multi or i > 0:
            story.append(PageBreak())
        _append_floor_section(story, styles, floor, image_bytes, aps, pagesize)

    doc.build(story)


def _append_floor_section(story, styles, floor: dict, image_bytes,
                          aps: list[dict], pagesize=A4) -> None:
    width, length = _floor_dimensions(floor)
    floor_title = floor.get("siteNameHierarchy") or floor.get("name") or "Floorplan"
    composed = _compose_floor_image(image_bytes, aps, floor)

    story.append(Paragraph(f"Floorplan: {floor_title}", styles["Title"]))
    story.append(Spacer(1, 4 * mm))
    deployed_n, planned_n = _ap_counts(aps)
    if width and length:
        story.append(Paragraph(
            f"Dimensions: {width:g} x {length:g} ft &nbsp;|&nbsp; "
            f"Access Points: {len(aps)} "
            f"(deployed: {deployed_n}, planned: {planned_n})", styles["Normal"]))
        story.append(Spacer(1, 4 * mm))
    if aps:
        story.append(Paragraph(
            '<font color="#2E7D32">&#9679;</font> deployed &nbsp;&nbsp; '
            '<font color="#E67E22">&#9679;</font> planned', styles["Normal"]))
        story.append(Spacer(1, 2 * mm))

    buf = io.BytesIO()
    composed.save(buf, format="PNG")
    buf.seek(0)
    # the plan fills the page below the header; the AP list flows to the next
    # page when it does not fit
    avail_w = pagesize[0] - 30 * mm
    avail_h = pagesize[1] - 40 * mm
    img_w, img_h = composed.size
    scale = min(avail_w / img_w, avail_h / img_h)
    story.append(Paragraph("<b>Floorplan with access point positions</b>",
                           styles["Heading3"]))
    story.append(RLImage(buf, width=img_w * scale, height=img_h * scale))
    story.append(Spacer(1, 6 * mm))

    if aps:
        story.append(Paragraph("Access point list", styles["Heading3"]))
        rows = [["Name", "Type", "MAC address", "Model", "X (ft)", "Y (ft)"]]
        planned_rows: list[int] = []
        for ap in aps:
            pos = ap.get("position") or {}
            x, y = pos.get("x"), pos.get("y")
            is_planned = ap.get("_ap_type") == "planned"
            if is_planned:
                planned_rows.append(len(rows))
            rows.append([
                ap.get("name") or "", "Planned" if is_planned else "Deployed",
                ap.get("macAddress") or "", ap.get("model") or "",
                f"{x:g}" if isinstance(x, (int, float)) else "",
                f"{y:g}" if isinstance(y, (int, float)) else "",
            ])
        table = Table(rows, repeatRows=1)
        style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#F4F6F7")]),
            ("TEXTCOLOR", (1, 1), (1, -1), colors.HexColor("#2E7D32")),
        ]
        for row in planned_rows:
            style.append(("TEXTCOLOR", (1, row), (1, row),
                          colors.HexColor("#E67E22")))
        table.setStyle(TableStyle(style))
        story.append(table)
    else:
        story.append(Paragraph("No access points found on this floor.",
                               styles["Normal"]))


def _ap_report_entry(ap: dict) -> dict:
    pos = ap.get("position") or {}
    x, y = pos.get("x"), pos.get("y")
    return {
        "name": ap.get("name") or "",
        "type": "planned" if ap.get("_ap_type") == "planned" else "deployed",
        "mac": ap.get("macAddress") or "",
        "model": ap.get("model") or "",
        "x": x if isinstance(x, (int, float)) else None,
        "y": y if isinstance(y, (int, float)) else None,
    }


def build_report_payload(sections, title: str | None = None,
                         landscape: bool = False) -> dict:
    """Build the JSON payload consumed by the Angular print report.

    The floorplan images are pre-composed with the AP markers (same logic as
    the ReportLab renderer) and embedded as data URLs so the print page needs
    no further API calls beyond the payload itself.
    """
    floors = []
    for floor, image_bytes, aps in sections:
        width, length = _floor_dimensions(floor)
        composed = _compose_floor_image(image_bytes, aps, floor)
        buf = io.BytesIO()
        composed.save(buf, format="PNG")
        image_url = ("data:image/png;base64,"
                     + base64.b64encode(buf.getvalue()).decode("ascii"))
        deployed_n, planned_n = _ap_counts(aps)
        floors.append({
            "id": floor.get("id") or "",
            "label": (floor.get("siteNameHierarchy") or floor.get("name")
                      or "Floorplan"),
            "width": width or None,
            "length": length or None,
            "deployed": deployed_n,
            "planned": planned_n,
            "total": len(aps),
            "hasImage": bool(image_bytes),
            "image": image_url,
            "aps": [_ap_report_entry(ap) for ap in aps],
        })
    return {
        "title": title or "Floorplans",
        "landscape": bool(landscape),
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "floors": floors,
    }


def generate_pdf_multi(sections, output: str | None = None,
                       title: str | None = None, landscape: bool = False) -> bytes:
    """Render one or more floors to a PDF.

    `sections` is a list of (floor, image_bytes, aps) tuples. Each floor gets
    its own section (title, annotated plan, AP list); multi-floor PDFs start
    with a cover page listing the floors. With `landscape` the pages are A4
    landscape.
    """
    if output is None:
        buf = io.BytesIO()
        _build_doc(buf, sections, title, landscape)
        return buf.getvalue()
    _build_doc(output, sections, title, landscape)
    return b""


def generate_pdf(floor: dict, image_bytes: bytes, aps: list[dict],
                 output: str | None = None) -> bytes:
    """Render a single floorplan + APs to a PDF (see generate_pdf_multi)."""
    return generate_pdf_multi([(floor, image_bytes, aps)], output)
