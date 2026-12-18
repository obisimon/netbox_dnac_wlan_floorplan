"""Site tree, floor selection and data collection. Pure Python (no Django), so it is unit-testable."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from . import mock_data
from .dnac_client import DnacClient, DnacError

log = logging.getLogger(__name__)

AP_MODES = ('both', 'deployed', 'planned')
SCOPES = ('floor', 'building', 'site')


class SelectionError(Exception):
    """The requested floor/building/site cannot be resolved. Carries an HTTP status."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def is_mock(host: str) -> bool:
    return (host or '').strip().lower() == 'mock'


def slugify(text: str) -> str:
    return re.sub(r'[^A-Za-z0-9._-]+', '_', text).strip('_') or 'floorplan'


def floor_label(floor: dict) -> str:
    return floor.get('siteNameHierarchy') or floor.get('name') or floor.get('id') or '?'


@dataclass
class SiteData:
    areas: list[dict]
    buildings: list[dict]
    floors: list[dict]


def fetch_site_data(client: DnacClient | None) -> SiteData:
    """Areas, buildings and floors from DNAC (or the mock data when client is None)."""
    if client is None:
        return SiteData(mock_data.get_mock_areas(), mock_data.get_mock_buildings(),
                        mock_data.get_mock_floors())
    return SiteData(client.get_site_list('area'), client.get_site_list('building'),
                    client.get_floors())


def match_floors(floors: list[dict], query: str) -> list[dict]:
    """Case-insensitive substring match on hierarchy / floor name."""
    q = (query or '').strip().lower()
    return [f for f in floors
            if q in (f.get('siteNameHierarchy') or '').lower()
            or q in (f.get('name') or '').lower()]


def build_site_tree(data: SiteData) -> list[dict]:
    """[{"id", "name", "buildings": [{"id", "name", "floors": [{"id", "name", "label"}]}]}].

    Only buildings with floors and sites with buildings are included.
    """
    floors_by_building: dict[str, list[dict]] = {}
    for f in data.floors:
        floors_by_building.setdefault(f.get('parentId') or '', []).append(f)

    buildings_by_site: dict[str, list[dict]] = {}
    for b in data.buildings:
        floors = floors_by_building.get(b.get('id') or '', [])
        if not floors:
            continue
        buildings_by_site.setdefault(b.get('parentId') or '', []).append({
            'id': b.get('id'),
            'name': b.get('name') or b.get('id'),
            'floors': [{'id': f.get('id'), 'name': f.get('name') or f.get('id'), 'label': floor_label(f)}
                       for f in sorted(floors, key=floor_label)],
        })

    sites_by_id = {a.get('id'): a for a in data.areas if a.get('id')}
    tree = []
    for site_id, buildings in buildings_by_site.items():
        site = sites_by_id.get(site_id) or {'id': site_id, 'name': site_id}
        tree.append({
            'id': site.get('id'),
            'name': site.get('name') or site.get('id'),
            'buildings': sorted(buildings, key=lambda e: e['name'] or ''),
        })
    tree.sort(key=lambda s: s['name'] or '')
    return tree


def select_floors(data: SiteData, scope: str, target_id: str) -> tuple[list[dict], str]:
    """Floors to render for scope floor/building/site and the report title."""
    if scope == 'building':
        floors = sorted((f for f in data.floors if f.get('parentId') == target_id), key=floor_label)
        if not floors:
            raise SelectionError('No floors in this building', 404)
        title = next((b.get('name') or b.get('id') for b in data.buildings if b.get('id') == target_id),
                     'building')
        return floors, title
    if scope == 'site':
        building_ids = {b.get('id') for b in data.buildings if b.get('parentId') == target_id}
        floors = sorted((f for f in data.floors if f.get('parentId') in building_ids), key=floor_label)
        if not floors:
            raise SelectionError('No floors in this site', 404)
        title = next((a.get('name') or a.get('id') for a in data.areas if a.get('id') == target_id), 'site')
        return floors, title
    floor = next((f for f in data.floors if f.get('id') == target_id), None)
    if floor is None:
        raise SelectionError('Floor not found', 404)
    return [floor], floor_label(floor)


def collect_sections(client: DnacClient | None, floors: list[dict], ap_mode: str):
    """[(floor, image_bytes, aps)] for the PDF generator. client None means mock data."""
    want_deployed = ap_mode in ('deployed', 'both')
    want_planned = ap_mode in ('planned', 'both')
    sections = []
    for source in floors:
        fl = dict(source)  # never mutate the cached site data
        if client is None:
            fl['_detail'] = (fl.get('additionalInfo') or [{}])[0]
            image = mock_data.get_mock_floor_image(fl['id'])
            aps = []
            if want_deployed:
                aps += [{**ap, '_ap_type': 'deployed'} for ap in mock_data.get_mock_aps(fl['id'])]
            if want_planned:
                aps += mock_data.get_mock_planned_aps(fl['id'])
            sections.append((fl, image, aps))
            continue

        try:
            fl['_detail'] = client.get_floor_detail(fl['id'])
        except DnacError:
            fl['_detail'] = {}
        try:
            image = client.get_floor_image(fl)
        except DnacError as exc:
            log.warning('No floorplan image for %s (%s); blank plan', floor_label(fl), exc)
            image = b''
        aps = []
        if want_deployed:
            try:
                aps += [{**ap, '_ap_type': 'deployed'} for ap in client.get_ap_positions(fl['id'])]
            except DnacError as exc:
                log.warning('No deployed AP positions for %s (%s)', floor_label(fl), exc)
        if want_planned:
            try:
                aps += client.get_planned_ap_positions(fl['id'])
            except DnacError as exc:
                log.warning('No planned AP positions for %s (%s)', floor_label(fl), exc)
        sections.append((fl, image, aps))
    return sections
