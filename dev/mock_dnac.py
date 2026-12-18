#!/usr/bin/env python3
"""Minimal Catalyst Center (DNAC) HTTP mock for local NetBox floorplan testing.

Implements the endpoints used by netbox_dnac_wlan_floorplan.dnac_client so the
real client path can be exercised without a live appliance.

  python dev/mock_dnac.py
  # or: PORT=8443 python dev/mock_dnac.py

Auth: any Basic credentials for /dna/system/api/v1/auth/token; any X-Auth-Token
thereafter. Point the plugin at host ``localhost:8443`` (or the docker service
name) with verify_tls=False — the client must use HTTP (see dnac_scheme).
"""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

# Allow `python dev/mock_dnac.py` from the repo root without importing the
# NetBox plugin package (__init__ pulls in netbox.plugins).
_ROOT = os.path.join(os.path.dirname(__file__), '..')
_PKG = os.path.join(_ROOT, 'netbox_dnac_wlan_floorplan')
sys.path.insert(0, _PKG)

import mock_data  # noqa: E402


def _json(handler: BaseHTTPRequestHandler, status: int, body) -> None:
    payload = json.dumps(body).encode('utf-8')
    handler.send_response(status)
    handler.send_header('Content-Type', 'application/json')
    handler.send_header('Content-Length', str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def _bytes(handler: BaseHTTPRequestHandler, status: int, data: bytes,
           content_type: str) -> None:
    handler.send_response(status)
    handler.send_header('Content-Type', content_type)
    handler.send_header('Content-Length', str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


class MockDnacHandler(BaseHTTPRequestHandler):
    server_version = 'MockDNAC/0.1'

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write(f'[mock-dnac] {self.address_string()} - {fmt % args}\n')

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == '/dna/system/api/v1/auth/token':
            _json(self, 200, {'Token': 'mock-token'})
            return
        _json(self, 404, {'response': {'errorCode': 'NotFound', 'message': path}})

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == '/dna/intent/api/v1/site':
            stype = (qs.get('type') or ['floor'])[0]
            if stype == 'area':
                sites = mock_data.get_mock_areas()
            elif stype == 'building':
                sites = mock_data.get_mock_buildings()
            else:
                sites = mock_data.get_mock_floors()
            _json(self, 200, {'response': sites})
            return

        # /dna/intent/api/v2/floors/{id}/…
        # ['', 'dna', 'intent', 'api', 'v2', 'floors', '{id}', …]
        if path.startswith('/dna/intent/api/v2/floors/'):
            parts = path.split('/')
            floor_id = parts[6] if len(parts) > 6 else ''
            if path.endswith('/accessPointPositions'):
                try:
                    aps = mock_data.get_mock_aps(floor_id)
                except StopIteration:
                    _json(self, 404, {'response': []})
                    return
                _json(self, 200, {'response': aps})
                return
            if path.endswith('/plannedAccessPointPositions'):
                try:
                    planned = mock_data.get_mock_planned_aps(floor_id)
                except StopIteration:
                    _json(self, 404, {'response': []})
                    return
                clean = [
                    {k: v for k, v in ap.items() if k != '_ap_type'}
                    for ap in planned
                ]
                _json(self, 200, {'response': clean})
                return
            floors = {f['id']: f for f in mock_data.get_mock_floors()}
            floor = floors.get(floor_id)
            if not floor:
                _json(self, 404, {'response': None})
                return
            info = (floor.get('additionalInfo') or [{}])[0]
            _json(self, 200, {
                'response': {
                    'id': floor['id'],
                    'name': floor['name'],
                    'parentId': floor.get('parentId'),
                    'width': info.get('width'),
                    'length': info.get('length'),
                    'height': info.get('height'),
                    'unitsOfMeasure': info.get('unitsOfMeasure', 'feet'),
                }
            })
            return

        if path.startswith('/api/v1/dna-maps-service/domains/'):
            floor_id = path.rstrip('/').split('/')[-1]
            _json(self, 200, {
                'imageInfo': {'image': f'/file/{floor_id}.png'},
            })
            return

        if path.startswith('/api/v1/file/'):
            floor_id = path.rsplit('/', 1)[-1].removesuffix('.png')
            try:
                image = mock_data.get_mock_floor_image(floor_id)
            except StopIteration:
                _json(self, 404, {'response': None})
                return
            _bytes(self, 200, image, 'image/png')
            return

        # Legacy image path used as fallback.
        if '/floor/' in path and path.endswith('/image'):
            parts = path.strip('/').split('/')
            try:
                floor_id = parts[parts.index('floor') + 1]
                image = mock_data.get_mock_floor_image(floor_id)
            except (ValueError, IndexError, StopIteration):
                _json(self, 404, {'response': None})
                return
            _bytes(self, 200, image, 'image/png')
            return

        _json(self, 404, {'response': {'errorCode': 'NotFound', 'message': path}})


def main() -> None:
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', '8443'))
    httpd = ThreadingHTTPServer((host, port), MockDnacHandler)
    print(f'mock DNAC listening on http://{host}:{port}', flush=True)
    httpd.serve_forever()


if __name__ == '__main__':
    main()
