"""Probe Catalyst Center endpoints to find out which ones work on your appliance.

Usage:
    python3 debug_dnac.py <host> <username> <password> [verify_tls]

or with env defaults (DNAC_HOST / DNAC_USERNAME / DNAC_PASSWORD):
    python3 debug_dnac.py

Prints HTTP status and a body snippet per endpoint. Never prints your token.
"""
from __future__ import annotations

import json
import sys

import config
from dnac_client import DnacClient, DnacError


def probe(client: DnacClient, label: str, method: str, path: str, **kwargs) -> dict:
    try:
        resp = client._request(method, path, **kwargs)
        snippet = " ".join((resp.text or "").split())[:220]
        print(f"  {label:<42} HTTP {resp.status_code}  {snippet}")
        try:
            return json.loads(resp.text)
        except ValueError:
            return {}
    except DnacError as exc:
        print(f"  {label:<42} EXC  {exc}")
        return {}


def count(data: dict) -> str:
    resp = data.get("response")
    if isinstance(resp, list):
        return f"{len(resp)} item(s), top-level keys: {sorted(data.keys())}"
    if isinstance(resp, dict):
        return f"response is a dict -> keys: {sorted(resp.keys())}"
    return "no 'response' key"


def main() -> None:
    host = sys.argv[1] if len(sys.argv) > 1 else config.DEFAULT_HOST
    username = sys.argv[2] if len(sys.argv) > 2 else config.DEFAULT_USERNAME
    password = sys.argv[3] if len(sys.argv) > 3 else config.DEFAULT_PASSWORD
    verify_tls = (sys.argv[4].lower() in ("1", "true", "yes")) if len(sys.argv) > 4 else config.VERIFY_TLS

    client = DnacClient(host, username, password, verify_tls=verify_tls)
    print(f"Probing https://{host} (verify_tls={verify_tls})\n")

    print("Auth:")
    try:
        client._get_token()
        print("  token OK")
    except DnacError as exc:
        print(f"  token FAILED: {exc}")
        return

    print("\nSystem:")
    probe(client, "GET /dna/system/api/v1/version", "GET", "/dna/system/api/v1/version")

    print("\nFloor listings:")
    site = probe(client, "GET site?type=floor",
                 "GET", "/dna/intent/api/v1/site", params={"type": "floor"})
    if site:
        print(f"    -> {count(site)}")
    topo = probe(client, "GET topology/site-topology",
                 "GET", "/dna/intent/api/v1/topology/site-topology")
    if topo:
        body = topo.get("response")
        sites = body.get("sites") if isinstance(body, dict) else body
        n = sum(1 for s in (sites or []) if isinstance(s, dict)
                and (s.get("siteType") or s.get("locationType") or "").lower() == "floor")
        print(f"    -> {n} floor(s) in topology")

    floors = (site.get("response") or []) if site else []
    if not floors:
        body = topo.get("response") or {}
        sites = body.get("sites") if isinstance(body, dict) else body
        floors = [s for s in (sites or []) if isinstance(s, dict)
                  and (s.get("siteType") or s.get("locationType") or "").lower() == "floor"]
    if not floors:
        print("\nNo floors found via any listing endpoint.")
        return

    floor_id = floors[0].get("id")
    parent_id = floors[0].get("parentId")
    print(f"\nFloor detail (using id={floor_id}):")
    detail = probe(client, "GET v2/floors/{id}", "GET", f"/dna/intent/api/v2/floors/{floor_id}")
    if detail:
        print(f"    -> {count(detail)}")
    probe(client, "GET v2/floors/{id}/accessPointPositions",
          "GET", f"/dna/intent/api/v2/floors/{floor_id}/accessPointPositions")
    probe(client, "GET v2/floors/{id}/plannedAccessPointPositions",
          "GET",
          f"/dna/intent/api/v2/floors/{floor_id}/plannedAccessPointPositions",
          params={"limit": 500, "offset": 1})
    probe(client, "GET v1/floors/{id}/planned-access-points",
          "GET", f"/dna/intent/api/v1/floors/{floor_id}/planned-access-points",
          params={"limit": 500, "offset": 1})
    probe(client, "GET /api/v1/dna-maps-service/domains/{id}",
          "GET", f"/api/v1/dna-maps-service/domains/{floor_id}")
    probe(client, "GET v1/site/{p}/floor/{id}/image",
          "GET", f"/dna/intent/api/v1/site/{parent_id}/floor/{floor_id}/image")
    probe(client, "GET v1/floor/{id}/image", "GET", f"/dna/intent/api/v1/floor/{floor_id}/image")

    print("\nMap export (image fallback; triggers an async task):")
    probe(client, "POST v1/maps/export/{id} (body {})",
          "POST", f"/dna/intent/api/v1/maps/export/{floor_id}", json={})
    probe(client, "POST v2/maps/export (siteIds+types)",
          "POST", "/dna/intent/api/v2/maps/export",
          json={"siteIds": [floor_id], "types": ["PNG"]})


if __name__ == "__main__":
    main()
