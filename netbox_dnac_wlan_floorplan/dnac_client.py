"""Minimal Catalyst Center (DNA Center) REST client.

Endpoints used (verified against Catalyst Center 3.1.6 API reference):
  * POST /dna/system/api/v1/auth/token                       -> token (Basic auth)
  * GET  /dna/intent/api/v1/site?type=floor                  -> floors
  * GET  /dna/intent/api/v2/floors/{id}                      -> floor detail (width/length)
  * GET  /dna/intent/api/v2/floors/{id}/accessPointPositions -> AP x/y positions (feet)
  * GET  /dna/intent/api/v1/site/{siteId}/floor/{floorId}/image  (legacy floorplan image)
  * POST /dna/intent/api/v1/maps/export/{floorId}            -> map archive (image fallback)
"""

from __future__ import annotations

import io
import logging
import time
import zipfile

import requests
import urllib3
from PIL import Image
from requests.auth import HTTPBasicAuth

# DNAC appliances typically use self-signed certificates; verification is
# controlled per-client, so silence urllib3's per-request warning.
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

log = logging.getLogger(__name__)


class DnacError(Exception):
    pass


class DnacClient:
    def __init__(self, host: str, username: str, password: str, verify_tls: bool = False,
                 timeout: int = 30, scheme: str | None = None):
        # Host may be "dnac.example.com", "host:8443", or a full URL
        # ("http://mock-dnac:8443") for local mock services.
        raw = (host or '').strip().rstrip('/')
        if raw.startswith('http://') or raw.startswith('https://'):
            self.base_url = raw
        else:
            use_scheme = (scheme or 'https').rstrip(':/')
            self.base_url = f"{use_scheme}://{raw}"
        self.username = username
        self.password = password
        self.verify = verify_tls
        self.timeout = timeout
        self.session = requests.Session()
        self.session.verify = self.verify
        self._token: str | None = None

    # ------------------------------------------------------------------ auth
    def _get_token(self) -> str:
        url = f"{self.base_url}/dna/system/api/v1/auth/token"
        resp = self.session.post(
            url,
            auth=HTTPBasicAuth(self.username, self.password),
            headers={"Content-Type": "application/json"},
            timeout=self.timeout,
        )
        if resp.status_code != 200:
            log.error("Token request failed: HTTP %s %s", resp.status_code, resp.text[:300])
            raise DnacError(f"Token request failed: HTTP {resp.status_code}")
        self._token = resp.json().get("Token")
        if not self._token:
            raise DnacError("Token request returned no Token")
        return self._token

    def _request(self, method: str, path: str, **kwargs):
        if self._token is None:
            self._get_token()
        url = f"{self.base_url}{path}"
        headers = {"X-Auth-Token": self._token, "Content-Type": "application/json"}
        headers.update(kwargs.pop("headers", {}))
        resp = self.session.request(method, url, headers=headers, timeout=self.timeout, **kwargs)
        for attempt in range(3):  # retry on rate limit (429)
            if resp.status_code != 429:
                break
            wait = self._retry_after(resp, attempt)
            log.warning("Rate limited (HTTP 429) on %s %s; retrying in %.1fs", method, path, wait)
            time.sleep(wait)
            resp = self.session.request(method, url, headers=headers, timeout=self.timeout, **kwargs)
        if resp.status_code == 401:  # token expired -> retry once
            self._token = None
            self._get_token()
            headers["X-Auth-Token"] = self._token
            resp = self.session.request(method, url, headers=headers, timeout=self.timeout, **kwargs)
        return resp

    @staticmethod
    def _retry_after(resp, attempt: int) -> float:
        try:
            retry_after = float(resp.headers.get("Retry-After", 0))
        except ValueError:
            retry_after = 0.0
        return min(max(retry_after, 2.0 * (attempt + 1)), 10.0)

    # ------------------------------------------------------------- site tree
    def get_floors(self) -> list[dict]:
        """Return all floors (site type=floor) as list of dicts."""
        return self.get_site_list("floor")

    def get_site_list(self, stype: str) -> list[dict]:
        """Return sites of a given type (floor|building|area) as list of dicts.

        Plain request first (some appliances reject the limit/offset
        pagination parameters); on failure or page cap, paginate with
        deduplication; last resort: the site topology endpoint.
        """
        result = self._get_site_list_via_endpoint(stype)
        if len(result) >= 500:
            # the appliance ignores `offset` (500-item pages): complete the
            # list via the topology endpoint, which returns the full tree
            result = self._complete_via_topology(stype, result)
        return result

    def _get_site_list_via_endpoint(self, stype: str) -> list[dict]:
        resp = self._request("GET", "/dna/intent/api/v1/site", params={"type": stype})
        if resp.status_code == 200:
            batch = self._parse_site_response(resp)
            if len(batch) < 500:
                return batch
            log.info("Site response may be page-capped; trying pagination")
            try:
                return self._get_site_list_paginated(stype)
            except DnacError:
                log.warning("Pagination not supported; returning the first %d items",
                            len(batch))
                return batch
        log.info("Site endpoint rejected the plain request (HTTP %s); trying pagination",
                 resp.status_code)
        try:
            return self._get_site_list_paginated(stype)
        except DnacError as exc:
            log.warning("Site endpoint failed (%s); falling back to site topology", exc)
            return self._get_sites_via_topology(stype)

    def _complete_via_topology(self, stype: str, result: list[dict]) -> list[dict]:
        log.info("Site list may be capped at %d item(s); completing via site topology",
                 len(result))
        try:
            topo = self._get_sites_via_topology(stype)
        except DnacError as exc:
            log.warning("Topology completion failed (%s); returning the capped list", exc)
            return result
        merged = {s.get("id"): s for s in result if s.get("id")}
        for s in topo:
            sid = s.get("id")
            if sid and sid not in merged:
                merged[sid] = s
        log.info("Site list completed via topology: %d %s(s)", len(merged), stype)
        return list(merged.values())

    def _get_site_list_paginated(self, stype: str) -> list[dict]:
        items: dict[str, dict] = {}
        offset = 1
        limit = 100
        max_rounds = 100  # safety cap: a server ignoring `limit` would loop forever
        for _ in range(max_rounds):
            resp = self._request(
                "GET",
                f"/dna/intent/api/v1/site",
                params={"type": stype, "limit": limit, "offset": offset},
            )
            if resp.status_code != 200:
                log.error("getSites(%s) failed: HTTP %s %s",
                          stype, resp.status_code, resp.text[:300])
                raise DnacError(f"getSites({stype}) failed: HTTP {resp.status_code}")
            batch = self._parse_site_response(resp)
            before = len(items)
            for item in batch:
                iid = item.get("id") if isinstance(item, dict) else None
                if iid and iid not in items:
                    items[iid] = item
            added = len(items) - before
            log.info("Pagination page offset=%s: %d site(s) (%d new, total %d)",
                     offset, len(batch), added, len(items))
            # stop at the last short page, or when the server ignores `offset`
            # and repeats data (no new ids)
            if len(batch) < limit or added == 0:
                break
            offset += limit
        return list(items.values())

    @staticmethod
    def _parse_site_response(resp) -> list[dict]:
        batch = resp.json().get("response") or []
        if isinstance(batch, dict):  # some versions nest sites differently
            batch = batch.get("sites") or []
        return batch

    def _get_sites_via_topology(self, stype: str) -> list[dict]:
        """List sites of a given type via /dna/intent/api/v1/topology/site-topology.

        Works on most Catalyst Center versions when the site endpoint does
        not. Rebuilds `siteNameHierarchy` by walking the parent chain.
        """
        resp = self._request("GET", "/dna/intent/api/v1/topology/site-topology")
        if resp.status_code != 200:
            log.error("Site topology failed: HTTP %s %s", resp.status_code, resp.text[:300])
            raise DnacError(f"Site topology failed: HTTP {resp.status_code}")
        body = resp.json().get("response") or {}
        sites = body.get("sites") if isinstance(body, dict) else body
        sites = sites or []
        by_id = {s.get("id"): s for s in sites if isinstance(s, dict) and s.get("id")}
        result: list[dict] = []
        for site in sites:
            if not isinstance(site, dict):
                continue
            # newer appliances use locationType instead of siteType
            st = site.get("siteType") or site.get("locationType") or ""
            if st.lower() != stype:
                continue
            chain: list[str] = [site.get("name") or ""]
            cur = site.get("parentId")
            seen: set[str] = {site.get("id")}
            while cur and cur in by_id and cur not in seen:
                seen.add(cur)
                chain.append(by_id[cur].get("name") or "")
                cur = by_id[cur].get("parentId")
            site = dict(site)
            site["siteNameHierarchy"] = "/".join(reversed(chain))
            result.append(site)
        result.sort(key=lambda s: s.get("siteNameHierarchy") or "")
        log.info("Site topology returned %d %s(s)", len(result), stype)
        return result

    def get_floor_detail(self, floor_id: str) -> dict:
        resp = self._request("GET", f"/dna/intent/api/v2/floors/{floor_id}")
        if resp.status_code != 200:
            log.error("getFloorDetail failed: HTTP %s %s", resp.status_code, resp.text[:300])
            raise DnacError(f"getFloorDetail failed: HTTP {resp.status_code}")
        body = resp.json().get("response") or {}
        return body

    # ---------------------------------------------------------------- APs
    def get_ap_positions(self, floor_id: str) -> list[dict]:
        aps: list[dict] = []
        offset = 1
        limit = 500  # documented max
        max_rounds = 20  # safety cap: a server ignoring `limit` would loop forever
        for _ in range(max_rounds):
            resp = self._request(
                "GET",
                f"/dna/intent/api/v2/floors/{floor_id}/accessPointPositions",
                params={"limit": limit, "offset": offset},
            )
            if resp.status_code != 200:
                log.error("getApPositions failed: HTTP %s %s",
                          resp.status_code, resp.text[:300])
                raise DnacError(f"getApPositions failed: HTTP {resp.status_code}")
            batch = resp.json().get("response") or []
            aps.extend(batch)
            if len(batch) < limit:
                break
            offset += limit
        else:
            log.warning("AP pagination stopped after %d pages; results may be incomplete",
                        max_rounds)
        return aps

    @staticmethod
    def _normalize_planned_ap(item: dict) -> dict:
        """Normalize a planned AP from the v2 (flat) or v1 (attributes) shape."""
        attrs = item.get("attributes") or {}
        pos = item.get("position") or {}
        return {
            "name": item.get("name") or attrs.get("name"),
            "macAddress": item.get("macAddress") or attrs.get("macAddress"),
            # v2 exposes the planned model as `type`; v1 used `typeString`.
            "model": item.get("type") or attrs.get("typeString") or "",
            "_ap_type": "planned",
            "position": {"x": pos.get("x"), "y": pos.get("y"),
                         "z": pos.get("z")},
        }

    def get_planned_ap_positions(self, floor_id: str) -> list[dict]:
        """Return planned APs normalized to the deployed AP shape.

        Uses the v2 endpoint /dna/intent/api/v2/floors/{id}/
        plannedAccessPointPositions, whose entries expose name, macAddress,
        type and position at the top level. Falls back to the legacy v1
        planned-access-points endpoint (nested `attributes`) on older
        appliances. Each item is tagged with `_ap_type = "planned"`.
        """
        aps: list[dict] = []
        offset = 1
        limit = 500  # documented max
        max_rounds = 20
        for _ in range(max_rounds):
            resp = self._request(
                "GET",
                f"/dna/intent/api/v2/floors/{floor_id}/plannedAccessPointPositions",
                params={"limit": limit, "offset": offset},
            )
            if resp.status_code == 404:
                log.info("v2 planned AP endpoint unavailable for floor %s; "
                         "trying legacy v1 endpoint", floor_id)
                return self._get_planned_ap_positions_v1(floor_id)
            if resp.status_code != 200:
                log.error("getPlannedApPositions failed: HTTP %s %s",
                          resp.status_code, resp.text[:300])
                raise DnacError(
                    f"getPlannedApPositions failed: HTTP {resp.status_code}")
            body = resp.json() or {}
            batch = body.get("response") or []
            aps.extend(self._normalize_planned_ap(item) for item in batch)
            if len(batch) < limit:
                break
            offset += limit
        else:
            log.warning("Planned AP pagination stopped after %d pages; results may be incomplete",
                        max_rounds)
        return aps

    def _get_planned_ap_positions_v1(self, floor_id: str) -> list[dict]:
        """Legacy v1 planned AP endpoint (entries nest fields in attributes)."""
        aps: list[dict] = []
        offset = 1
        limit = 500
        max_rounds = 20
        for _ in range(max_rounds):
            resp = self._request(
                "GET",
                f"/dna/intent/api/v1/floors/{floor_id}/planned-access-points",
                params={"limit": limit, "offset": offset},
            )
            if resp.status_code != 200:
                log.error("getPlannedApPositions (v1) failed: HTTP %s %s",
                          resp.status_code, resp.text[:300])
                raise DnacError(
                    f"getPlannedApPositions failed: HTTP {resp.status_code}")
            body = resp.json() or {}
            batch = body.get("response") or []
            aps.extend(self._normalize_planned_ap(item) for item in batch)
            if len(batch) < limit:
                break
            offset += limit
        else:
            log.warning("Planned AP pagination stopped after %d pages; results may be incomplete",
                        max_rounds)
        return aps

    # --------------------------------------------------------------- image
    def get_floor_image(self, floor: dict) -> bytes:
        """Return floorplan image bytes.

        Tries the dna-maps-service API first (the path the CC UI itself
        uses), then the legacy single-floor image endpoints, then the async
        map-export archive (which contains the floor images).
        """
        image = self._get_floor_image_via_maps_service(floor.get("id"))
        if image:
            return image
        floor_id = floor.get("id")
        parent_id = floor.get("parentId")
        candidates = [
            f"/dna/intent/api/v1/site/{parent_id}/floor/{floor_id}/image",
            f"/dna/intent/api/v1/floor/{floor_id}/image",
        ]
        for path in candidates:
            resp = self._request("GET", path)
            if resp.status_code == 200 and resp.content:
                # some appliances return JSON (site info) with HTTP 200 here;
                # only accept actual image data
                if self._looks_like_image(resp.content):
                    log.info("Floor image retrieved from %s", path)
                    return resp.content
                log.info("Endpoint %s returned non-image content; skipping", path)
        log.info("No single-floor image endpoint worked; trying map archive export")
        return self._get_floor_image_via_archive(floor_id)

    def _get_floor_image_via_maps_service(self, floor_id: str) -> bytes | None:
        """Floorplan image via /api/v1/dna-maps-service/domains/{siteId}.

        Returns imageInfo.image (relative path like /file/{fileId}) resolved
        against /api/v1, or None when the floor has no image / the endpoint
        is unavailable.
        """
        resp = self._request("GET", f"/api/v1/dna-maps-service/domains/{floor_id}")
        if resp.status_code != 200:
            log.info("dna-maps-service returned HTTP %s", resp.status_code)
            return None
        try:
            image_info = (resp.json() or {}).get("imageInfo") or {}
        except ValueError:
            return None
        image_path = image_info.get("image") or ""
        if not image_path:
            log.info("No floorplan image uploaded for this floor (imageInfo.image empty)")
            return None
        if image_path.startswith("/api/v"):
            url = f"{self.base_url}{image_path}"
        else:
            url = f"{self.base_url}/api/v1{image_path}"
        dl = self.session.get(url, headers={"X-Auth-Token": self._token},
                              verify=self.verify, timeout=self.timeout)
        if dl.status_code != 200 or not self._looks_like_image(dl.content):
            log.info("Floorplan image download failed: HTTP %s", dl.status_code)
            return None
        log.info("Floorplan image retrieved from %s (%d bytes)", url, len(dl.content))
        return dl.content

    @staticmethod
    def _looks_like_image(content: bytes) -> bool:
        try:
            with Image.open(io.BytesIO(content)):
                return True
        except Exception:  # noqa: BLE001
            return False

    def _get_floor_image_via_archive(self, floor_id: str) -> bytes:
        # some appliances require a JSON body (HTTP 415 without one), others
        # reject the declared Content-Type on a body-less POST; try the known
        # variants and log the responses
        attempts = [
            (f"/dna/intent/api/v1/maps/export/{floor_id}", {}, False),
            (f"/dna/intent/api/v1/maps/export/{floor_id}", None, True),
            ("/dna/intent/api/v2/maps/export",
             {"siteIds": [floor_id], "types": ["PNG"]}, False),
        ]
        resp = None
        for path, body, strip_ctype in attempts:
            kwargs: dict = {"json": body}
            if strip_ctype:
                # requests removes headers set to None -> plain POST
                kwargs["headers"] = {"Content-Type": None}
            resp = self._request("POST", path, **kwargs)
            if resp.status_code in (200, 202):
                break
            log.info("Map export POST %s returned HTTP %s: %s",
                     path, resp.status_code, str(resp.text[:300]))
        else:
            log.error("Map export failed: HTTP %s", resp.status_code)
            raise DnacError(f"Map export failed: HTTP {resp.status_code}")
        task_id = (resp.json().get("response") or {}).get("taskId")
        if not task_id:
            raise DnacError("Map export did not return a taskId")
        archive_url = self._wait_for_task(task_id)
        if not archive_url:
            raise DnacError("Map export task did not produce a download URL")
        dl = self.session.get(archive_url, headers={"X-Auth-Token": self._token},
                              verify=self.verify, timeout=self.timeout)
        if dl.status_code != 200:
            raise DnacError(f"Map archive download failed: HTTP {dl.status_code}")
        image = self._extract_image_from_archive(dl.content, floor_id)
        if not image:
            raise DnacError("No image found in exported map archive")
        return image

    def _wait_for_task(self, task_id: str, poll: float = 2.0, max_attempts: int = 60) -> str | None:
        for _ in range(max_attempts):
            resp = self._request("GET", f"/dna/intent/api/v1/task/{task_id}")
            if resp.status_code != 200:
                raise DnacError(f"Task poll failed: HTTP {resp.status_code}")
            body = resp.json().get("response") or {}
            if body.get("isError"):
                raise DnacError(f"Map export task failed: {body.get('failureReason')}")
            if body.get("status") == "SUCCESS":
                return body.get("data") or body.get("url")
            time.sleep(poll)
        return None

    @staticmethod
    def _extract_image_from_archive(data: bytes, floor_id: str | None = None) -> bytes | None:
        """Pick the best floorplan image from a map archive.

        Prefers images whose path mentions the floor id or "floor", then the
        largest decoded image (in pixels), so legends/logos are not picked first.
        """
        try:
            zf = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile:
            return None
        best: tuple[int, str, bytes] | None = None
        for name in zf.namelist():
            lower = name.lower()
            if not lower.endswith((".png", ".jpg", ".jpeg")):
                continue
            payload = zf.read(name)
            score = 0
            if floor_id and floor_id.lower() in lower:
                score += 10_000_000_000
            elif "floor" in lower:
                score += 5_000_000_000
            try:
                with Image.open(io.BytesIO(payload)) as im:
                    score += im.width * im.height
            except Exception:  # noqa: BLE001
                continue
            if best is None or score > best[0]:
                best = (score, name, payload)
        if best:
            log.info("Selected floor image %s from map archive", best[1])
            return best[2]
        return None
