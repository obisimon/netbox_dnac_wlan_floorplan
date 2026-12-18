"""Offline/mock Catalyst Center data so the PDF pipeline can be tested
without reaching a live Catalyst Center (e.g. host = "mock").
"""

from __future__ import annotations

import io

from PIL import Image, ImageDraw, ImageFont


# Floor dimensions in feet (match DNAC coordinate system: origin top-left).
FLOOR_WIDTH_FT = 120
FLOOR_LENGTH_FT = 80

# Image size used for the floorplan PNG (aspect ≈ width/length).
IMG_W, IMG_H = 1200, 800


def _ft_to_px(x_ft: float, y_ft: float) -> tuple[int, int]:
    return (
        int(round(x_ft / FLOOR_WIDTH_FT * IMG_W)),
        int(round(y_ft / FLOOR_LENGTH_FT * IMG_H)),
    )


def _font(size: int):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        try:
            return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
        except OSError:
            return ImageFont.load_default()


def _room(draw: ImageDraw.ImageDraw, x0, y0, x1, y1, label: str, *,
          fill=(248, 248, 252), outline=(70, 70, 90), font=None) -> None:
    p0 = _ft_to_px(x0, y0)
    p1 = _ft_to_px(x1, y1)
    draw.rectangle([p0, p1], fill=fill, outline=outline, width=3)
    if label:
        cx = (p0[0] + p1[0]) // 2
        cy = (p0[1] + p1[1]) // 2
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((cx - tw // 2, cy - th // 2), label, fill=(90, 90, 110), font=font)


def _door(draw: ImageDraw.ImageDraw, x0, y0, x1, y1) -> None:
    """Erase a short wall segment to suggest a doorway."""
    p0 = _ft_to_px(x0, y0)
    p1 = _ft_to_px(x1, y1)
    draw.line([p0, p1], fill=(248, 248, 252), width=6)


def _synthetic_floor_image(floor_id: str) -> bytes:
    """Draw a schematic office floorplan (rooms + corridor)."""
    img = Image.new("RGB", (IMG_W, IMG_H), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    title_font = _font(22)
    room_font = _font(16)
    small_font = _font(13)

    # Outer building outline
    draw.rectangle([0, 0, IMG_W - 1, IMG_H - 1], outline=(40, 40, 55), width=6)

    # Light floor tint
    draw.rectangle([4, 4, IMG_W - 5, IMG_H - 5], fill=(242, 244, 248))

    # Central corridor (horizontal band)
    _room(draw, 0, 34, 120, 46, "", fill=(230, 233, 240), outline=(180, 185, 200))
    # Corridor label
    cx, cy = _ft_to_px(60, 40)
    draw.text((cx - 40, cy - 8), "Corridor", fill=(120, 125, 140), font=small_font)

    # North wing — offices / meeting
    _room(draw, 2, 2, 28, 32, "Office 1.01", font=room_font)
    _room(draw, 28, 2, 54, 32, "Office 1.02", font=room_font)
    _room(draw, 54, 2, 80, 32, "Meeting A", fill=(235, 242, 250), font=room_font)
    _room(draw, 80, 2, 118, 32, "Open Office", fill=(245, 250, 240), font=room_font)

    # South wing
    _room(draw, 2, 48, 30, 78, "Server", fill=(250, 240, 235), font=room_font)
    _room(draw, 30, 48, 58, 78, "Lab", fill=(240, 245, 250), font=room_font)
    _room(draw, 58, 48, 88, 78, "Meeting B", fill=(235, 242, 250), font=room_font)
    _room(draw, 88, 48, 118, 78, "Cafeteria", fill=(250, 248, 235), font=room_font)

    # Doors onto corridor
    for x in (12, 40, 66, 95):
        _door(draw, x, 32, x + 4, 32)
    for x in (12, 40, 70, 100):
        _door(draw, x, 48, x + 4, 48)

    # Stair / elevator cores
    _room(draw, 2, 34, 12, 46, "Stairs", fill=(220, 220, 228), font=small_font)
    _room(draw, 108, 34, 118, 46, "Elev.", fill=(220, 220, 228), font=small_font)

    # Title strip
    floor = next(f for f in _mock_floors() if f["id"] == floor_id)
    title = floor.get("siteNameHierarchy") or floor.get("name") or floor_id
    draw.rectangle([0, 0, IMG_W, 28], fill=(55, 65, 90))
    draw.text((12, 5), title, fill=(245, 245, 250), font=title_font)

    # Scale bar (bottom-right), ~20 ft
    sx0, sy0 = _ft_to_px(95, 76)
    sx1, _ = _ft_to_px(115, 76)
    draw.line([(sx0, sy0), (sx1, sy0)], fill=(60, 60, 70), width=3)
    draw.line([(sx0, sy0 - 4), (sx0, sy0 + 4)], fill=(60, 60, 70), width=2)
    draw.line([(sx1, sy0 - 4), (sx1, sy0 + 4)], fill=(60, 60, 70), width=2)
    draw.text((sx0 + 8, sy0 + 6), "20 ft", fill=(60, 60, 70), font=small_font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _mock_areas() -> list[dict]:
    return [
        {"id": "site-001", "name": "Global/SVZ", "parentId": "global",
         "siteType": "area"},
    ]


def _mock_buildings() -> list[dict]:
    return [
        {"id": "bldg-001", "name": "Building A", "parentId": "site-001",
         "siteType": "building"},
    ]


def _mock_floors() -> list[dict]:
    return [
        {
            "id": "floor-001",
            "name": "Floor 1",
            "parentId": "bldg-001",
            "siteNameHierarchy": "Global/SVZ/Building A/Floor 1",
            "additionalInfo": [{"width": FLOOR_WIDTH_FT, "length": FLOOR_LENGTH_FT,
                                "height": 3.5, "unitsOfMeasure": "feet",
                                "floorNumber": 1}],
        },
        {
            "id": "floor-002",
            "name": "Floor 2",
            "parentId": "bldg-001",
            "siteNameHierarchy": "Global/SVZ/Building A/Floor 2",
            "additionalInfo": [{"width": FLOOR_WIDTH_FT, "length": FLOOR_LENGTH_FT,
                                "height": 3.5, "unitsOfMeasure": "feet",
                                "floorNumber": 2}],
        },
    ]


# AP positions in feet, aligned with rooms on the schematic.
_DEPLOYED_APS = {
    "floor-001": [
        ("AP-001-01", 15, 17),   # Office 1.01
        ("AP-001-02", 41, 17),   # Office 1.02
        ("AP-001-03", 67, 17),   # Meeting A
        ("AP-001-04", 99, 12),   # Open Office N
        ("AP-001-05", 99, 24),   # Open Office S
        ("AP-001-06", 16, 63),   # Server
        ("AP-001-07", 44, 63),   # Lab
        ("AP-001-08", 103, 63),  # Cafeteria
    ],
    "floor-002": [
        ("AP-002-01", 15, 17),
        ("AP-002-02", 41, 17),
        ("AP-002-03", 67, 17),
        ("AP-002-04", 99, 17),
        ("AP-002-05", 16, 63),
        ("AP-002-06", 44, 63),
        ("AP-002-07", 73, 63),
        ("AP-002-08", 103, 63),
    ],
}

_PLANNED_APS = {
    "floor-001": [
        ("PAP-001-01", 54, 40),  # corridor mid
        ("PAP-001-02", 73, 63),  # Meeting B
        ("PAP-001-03", 85, 17),  # Open Office edge
    ],
    "floor-002": [
        ("PAP-002-01", 54, 40),
        ("PAP-002-02", 30, 40),
        ("PAP-002-03", 90, 40),
    ],
}


def _mock_aps(floor_id: str) -> list[dict]:
    aps = []
    for i, (name, x, y) in enumerate(_DEPLOYED_APS.get(floor_id, [])):
        aps.append({
            "name": name,
            "macAddress": f"aa:bb:cc:00:{floor_id[-3:]}:{i:02x}",
            "model": "C9120AXI-B",
            "type": "WIRELESS",
            "position": {"x": float(x), "y": float(y), "z": 3.2},
        })
    return aps


def _mock_planned_aps(floor_id: str) -> list[dict]:
    aps = []
    for name, x, y in _PLANNED_APS.get(floor_id, []):
        aps.append({
            "name": name,
            "macAddress": "",
            "model": "Planned AP",
            "_ap_type": "planned",
            "position": {"x": float(x), "y": float(y), "z": 3.2},
        })
    return aps


def get_mock_floors() -> list[dict]:
    return _mock_floors()


def get_mock_areas() -> list[dict]:
    return _mock_areas()


def get_mock_buildings() -> list[dict]:
    return _mock_buildings()


def get_mock_aps(floor_id: str) -> list[dict]:
    return _mock_aps(floor_id)


def get_mock_planned_aps(floor_id: str) -> list[dict]:
    return _mock_planned_aps(floor_id)


def get_mock_floor_image(floor_id: str) -> bytes:
    # Ensure the floor exists (raises StopIteration otherwise).
    next(f for f in _mock_floors() if f["id"] == floor_id)
    return _synthetic_floor_image(floor_id)
