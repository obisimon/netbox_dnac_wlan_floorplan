"""Probe Catalyst Center endpoints used by the floorplan plugin.

Usage (inside the NetBox venv / manage.py context):

    python manage.py dnac_floorplan_probe
    python manage.py dnac_floorplan_probe --host dnac.example.com --username u --password p
"""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand, CommandError

from netbox_dnac_wlan_floorplan.credentials import CredentialError, resolve_credentials
from netbox_dnac_wlan_floorplan.dnac_client import DnacClient, DnacError
from netbox_dnac_wlan_floorplan.settings import get_setting


class Command(BaseCommand):
    help = 'Probe Catalyst Center endpoints for the WLAN floorplan plugin'

    def add_arguments(self, parser):
        parser.add_argument('--host', default='', help='DNAC host (default: plugin setting)')
        parser.add_argument('--username', default='', help='DNAC username')
        parser.add_argument('--password', default='', help='DNAC password')
        parser.add_argument(
            '--verify-tls',
            action='store_true',
            default=None,
            help='Verify TLS (default: plugin setting)',
        )

    def handle(self, *args, **options):
        try:
            creds = resolve_credentials(
                host=options['host'],
                username=options['username'],
                password=options['password'],
            )
        except CredentialError as exc:
            raise CommandError(str(exc)) from exc

        if creds.mock:
            raise CommandError('Host is mock — nothing to probe')

        verify = options['verify_tls']
        if verify is None:
            verify = bool(get_setting('verify_tls'))

        client = DnacClient(
            creds.host,
            creds.username,
            creds.password,
            verify_tls=verify,
            timeout=int(get_setting('timeout') or 30),
            scheme=str(get_setting('dnac_scheme') or 'https'),
        )
        self.stdout.write(f'Probing {client.base_url} (verify_tls={verify})\n')

        self.stdout.write('Auth:')
        try:
            client._get_token()
            self.stdout.write(self.style.SUCCESS('  token OK'))
        except DnacError as exc:
            raise CommandError(f'token FAILED: {exc}') from exc

        self.stdout.write('\nSystem:')
        self._probe(client, 'GET /dna/system/api/v1/version', 'GET',
                    '/dna/system/api/v1/version')

        self.stdout.write('\nFloor listings:')
        site = self._probe(client, 'GET site?type=floor', 'GET',
                           '/dna/intent/api/v1/site', params={'type': 'floor'})
        if site:
            self.stdout.write(f'    -> {self._count(site)}')
        topo = self._probe(client, 'GET topology/site-topology', 'GET',
                           '/dna/intent/api/v1/topology/site-topology')
        if topo:
            body = topo.get('response')
            sites = body.get('sites') if isinstance(body, dict) else body
            n = sum(
                1 for s in (sites or [])
                if isinstance(s, dict)
                and (s.get('siteType') or s.get('locationType') or '').lower() == 'floor'
            )
            self.stdout.write(f'    -> {n} floor(s) in topology')

        floors = (site.get('response') or []) if site else []
        if not floors and topo:
            body = topo.get('response') or {}
            sites = body.get('sites') if isinstance(body, dict) else body
            floors = [
                s for s in (sites or [])
                if isinstance(s, dict)
                and (s.get('siteType') or s.get('locationType') or '').lower() == 'floor'
            ]

        if not floors:
            self.stdout.write(self.style.WARNING('\nNo floors found; stopping.'))
            return

        floor = floors[0]
        floor_id = floor.get('id') or floor.get('siteId') or ''
        self.stdout.write(f'\nFirst floor: {floor.get("name") or floor_id}')

        self.stdout.write('\nFloor detail / APs / image:')
        self._probe(client, 'GET floors/{id}', 'GET', f'/dna/intent/api/v2/floors/{floor_id}')
        self._probe(
            client, 'GET accessPointPositions', 'GET',
            f'/dna/intent/api/v2/floors/{floor_id}/accessPointPositions',
        )
        self._probe(
            client, 'GET plannedAccessPointPositions', 'GET',
            f'/dna/intent/api/v2/floors/{floor_id}/plannedAccessPointPositions',
        )
        self._probe(
            client, 'GET dna-maps-service/domains/{id}', 'GET',
            f'/api/v1/dna-maps-service/domains/{floor_id}',
        )

    def _probe(self, client: DnacClient, label: str, method: str, path: str, **kwargs) -> dict:
        try:
            resp = client._request(method, path, **kwargs)
            snippet = ' '.join((resp.text or '').split())[:220]
            self.stdout.write(f'  {label:<42} HTTP {resp.status_code}  {snippet}')
            try:
                return json.loads(resp.text)
            except ValueError:
                return {}
        except DnacError as exc:
            self.stdout.write(f'  {label:<42} EXC  {exc}')
            return {}

    @staticmethod
    def _count(data: dict) -> str:
        resp = data.get('response')
        if isinstance(resp, list):
            return f'{len(resp)} item(s), top-level keys: {sorted(data.keys())}'
        if isinstance(resp, dict):
            return f'response is a dict -> keys: {sorted(resp.keys())}'
        return "no 'response' key"
