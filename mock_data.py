"""Offline/mock Catalyst Center data so the PDF pipeline can be tested
without reaching a live Catalyst Center (e.g. host = "mock").
"""

from __future__ import annotations

import io
import random

from PIL import Image, ImageDraw


def _synthetic_floor_image(width_ft: int, length_ft: int) -> bytes:
    img_w, img_h = 1200, 800
    img = Image.new("RGB", (img_w, img_h), "white")
    draw = ImageDraw.Draw(img)
    # room grid
    cell = 100
    for x in range(0, img_w, cell):
        draw.line([(x, 0), (x, img_h)], fill=(210, 210, 210), width=1)
    for y in range(0, img_h, cell):
        draw.line([(0, y), (img_w, y)], fill=(210, 210, 210), width=1)
    draw.rectangle([0, 0, img_w - 1, img_h - 1], outline=(120, 120, 120), width=4)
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
            "additionalInfo": [{"width": 120, "length": 80, "height": 3.5,
                                "unitsOfMeasure": "feet", "floorNumber": 1}],
        },
        {
            "id": "floor-002",
            "name": "Floor 2",
            "parentId": "bldg-001",
            "siteNameHierarchy": "Global/SVZ/Building A/Floor 2",
            "additionalInfo": [{"width": 120, "length": 80, "height": 3.5,
                                "unitsOfMeasure": "feet", "floorNumber": 2}],
        },
    ]


def _mock_aps(floor_id: str) -> list[dict]:
    random.seed(floor_id)
    floor = next(f for f in _mock_floors() if f["id"] == floor_id)
    info = floor["additionalInfo"][0]
    width, length = info["width"], info["length"]
    aps = []
    for i in range(8):
        aps.append({
            "name": f"AP-{floor_id[-3:]}-{i+1:02d}",
            "macAddress": f"aa:bb:cc:00:{floor_id[-3:]}:{i:02x}",
            "model": "C9120AXI-B",
            "type": "WIRELESS",
            "position": {"x": round(random.uniform(5, width - 5), 1),
                         "y": round(random.uniform(5, length - 5), 1),
                         "z": 3.2},
        })
    return aps


def _mock_planned_aps(floor_id: str) -> list[dict]:
    random.seed(floor_id + "-planned")
    floor = next(f for f in _mock_floors() if f["id"] == floor_id)
    info = floor["additionalInfo"][0]
    width, length = info["width"], info["length"]
    aps = []
    for i in range(3):
        aps.append({
            "name": f"PAP-{floor_id[-3:]}-{i+1:02d}",
            "macAddress": "",
            "model": "Planned AP",
            "_ap_type": "planned",
            "position": {"x": round(random.uniform(5, width - 5), 1),
                         "y": round(random.uniform(5, length - 5), 1),
                         "z": 3.2},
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
    floor = next(f for f in _mock_floors() if f["id"] == floor_id)
    info = floor["additionalInfo"][0]
    return _synthetic_floor_image(int(info["width"]), int(info["length"]))
