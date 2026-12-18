"""Web app to export a Catalyst Center floorplan + AP positions to PDF."""

from __future__ import annotations

import base64
import hmac
import logging
import os
import re
import secrets
import threading
import time
from urllib.parse import quote

from flask import (
    Flask,
    Response,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
)

import config
import mock_data
from dnac_client import DnacClient, DnacError
from pdf_generator import build_report_payload, generate_pdf_multi

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("app")

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH
# pick up template edits without a restart (cheap for this small app)
app.config["TEMPLATES_AUTO_RELOAD"] = True


def _app_auth_enabled() -> bool:
    return bool(config.APP_BASIC_AUTH_USERNAME and config.APP_BASIC_AUTH_PASSWORD)


@app.before_request
def _require_app_auth():
    """Optional app-level HTTP Basic auth. Disabled when no credentials are set."""
    if not _app_auth_enabled():
        return None
    header = request.headers.get("Authorization", "")
    if header.startswith("Basic "):
        try:
            raw = base64.b64decode(header[6:]).decode("utf-8")
        except Exception:  # noqa: BLE001
            raw = ""
        username, _, password = raw.partition(":")
        user_ok = hmac.compare_digest(username, config.APP_BASIC_AUTH_USERNAME)
        pass_ok = hmac.compare_digest(password, config.APP_BASIC_AUTH_PASSWORD)
        if user_ok and pass_ok:
            return None
    resp = Response("Authentication required", 401,
                    headers={"WWW-Authenticate": 'Basic realm="floorplan"'})
    return resp


@app.after_request
def _security_headers(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    resp.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; style-src 'self' 'unsafe-inline'; "
        "script-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:;",
    )
    return resp


def _is_mock(host: str) -> bool:
    return (host or "").strip().lower() in config.MOCK_HOSTS


def _slugify(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_")


def _creds() -> tuple[str, str, str]:
    body = request.get_json(silent=True) or {}
    return (
        body.get("host") or config.DEFAULT_HOST,
        body.get("username") or config.DEFAULT_USERNAME,
        body.get("password") or config.DEFAULT_PASSWORD,
    )


def _client(host: str, username: str, password: str):
    return DnacClient(host, username, password, verify_tls=config.VERIFY_TLS)


# Catalyst Center rate-limits "Get Site" (typically 100/min); cache the site
# tree briefly so repeated UI loads / PDF generations stay under it.
FLOORS_CACHE_TTL = 60  # seconds
_FLOORS_CACHE: dict[str, tuple[float, tuple[list[dict], list[dict], list[dict]]]] = {}


def _get_site_data_cached(client, host: str, username: str):
    """Return (areas, buildings, floors), cached briefly per (host, username)."""
    key = f"{host}|{username}"
    hit = _FLOORS_CACHE.get(key)
    if hit and time.time() - hit[0] < FLOORS_CACHE_TTL:
        log.info("Site data served from cache (age %.0fs)", time.time() - hit[0])
        return hit[1]
    data = (client.get_site_list("area"), client.get_site_list("building"),
            client.get_floors())
    _FLOORS_CACHE[key] = (time.time(), data)
    return data


def _floor_label(floor: dict) -> str:
    return floor.get("siteNameHierarchy") or floor.get("name") or floor.get("id") or "?"


def _match_floor(floors: list[dict], query: str) -> list[dict]:
    """Case-insensitive substring match on hierarchy / floor name."""
    q = (query or "").strip().lower()
    return [f for f in floors
            if q in (f.get("siteNameHierarchy") or "").lower()
            or q in (f.get("name") or "").lower()]


def _pick_floor(floors: list[dict], floor_id: str, site_name: str):
    """Pick one floor by id, or uniquely by (partial) site name.

    Returns (floor, error_message, http_status).
    """
    if floor_id:
        floor = next((f for f in floors if f.get("id") == floor_id), None)
        if not floor:
            return None, "Floor not found", 404
        return floor, None, 0
    matches = _match_floor(floors, site_name)
    if not matches:
        return None, f"No floor matching site name '{site_name}'", 404
    if len(matches) > 1:
        names = "; ".join(_floor_label(f) for f in matches[:5])
        return None, (f"Site name '{site_name}' matches {len(matches)} floors; "
                      f"be more specific ({names})"), 400
    return matches[0], None, 0


def _build_site_tree(areas: list[dict], buildings: list[dict],
                     floors: list[dict]) -> list[dict]:
    """Group floors under buildings and buildings under their parent site.

    Returns [{"id", "name", "buildings": [{"id", "name", "floors": [...]}]}].
    Only includes buildings that have floors and sites that have buildings.
    """
    floors_by_building: dict[str, list[dict]] = {}
    for f in floors:
        floors_by_building.setdefault(f.get("parentId") or "", []).append(f)

    buildings_by_site: dict[str, list[dict]] = {}
    for b in buildings:
        site_floors = floors_by_building.get(b.get("id") or "", [])
        if not site_floors:
            continue
        entry = {"id": b.get("id"), "name": b.get("name") or b.get("id"),
                 "floors": sorted(site_floors, key=_floor_label)}
        buildings_by_site.setdefault(b.get("parentId") or "", []).append(entry)

    sites_by_id = {a.get("id"): a for a in areas if a.get("id")}
    tree: list[dict] = []
    for site_id, site_buildings in buildings_by_site.items():
        site = sites_by_id.get(site_id) or {"id": site_id, "name": site_id}
        tree.append({
            "id": site.get("id"),
            "name": site.get("name") or site.get("id"),
            "buildings": sorted(site_buildings, key=lambda e: e["name"] or ""),
        })
    tree.sort(key=lambda s: s["name"] or "")
    return tree


# Temporary report payloads consumed by the Angular print route. Tokens are
# unguessable, short-lived and only reachable through the (optionally
# authenticated) app; the payload is discarded once the PDF is rendered.
_REPORTS: dict[str, tuple[float, dict]] = {}
_REPORTS_LOCK = threading.Lock()


def _store_report(payload: dict) -> str:
    token = secrets.token_urlsafe(32)
    now = time.time()
    with _REPORTS_LOCK:
        for key, (stored_at, _) in list(_REPORTS.items()):
            if now - stored_at > config.PDF_REPORT_TTL:
                _REPORTS.pop(key, None)
        _REPORTS[token] = (now, payload)
    return token


def _get_report(token: str) -> dict | None:
    with _REPORTS_LOCK:
        hit = _REPORTS.get(token)
        if hit is None:
            return None
        if time.time() - hit[0] > config.PDF_REPORT_TTL:
            _REPORTS.pop(token, None)
            return None
        return hit[1]


def _discard_report(token: str) -> None:
    with _REPORTS_LOCK:
        _REPORTS.pop(token, None)


def _print_base_url() -> str:
    base = config.PDF_RENDER_BASE_URL
    if not base:
        base = f"http://127.0.0.1:{os.environ.get('PORT', '5000')}/app/"
    return base if base.endswith("/") else base + "/"


def _render_credentials() -> dict | None:
    if not _app_auth_enabled():
        return None
    return {
        "username": config.APP_BASIC_AUTH_USERNAME,
        "password": config.APP_BASIC_AUTH_PASSWORD,
    }


def _render_pdf_via_browser(report: dict, landscape: bool) -> bytes:
    from pdf_renderer import render_report_pdf

    token = _store_report(report)
    try:
        return render_report_pdf(
            f"{_print_base_url()}print/{token}",
            landscape=landscape,
            credentials=_render_credentials(),
            chrome_path=config.PDF_CHROME_PATH,
            timeout_ms=config.PDF_RENDER_TIMEOUT,
            no_sandbox=config.PDF_CHROME_NO_SANDBOX,
        )
    finally:
        _discard_report(token)


ANGULAR_DIST = os.path.join(app.static_folder or "static", "app")


def _render_classic_ui():
    """Legacy Flask-rendered form (kept as a fallback / reference)."""
    from flask import make_response
    resp = make_response(render_template("index.html",
                                         default_host=config.DEFAULT_HOST,
                                         default_username=config.DEFAULT_USERNAME))
    # the UI evolves; make sure browsers always revalidate the page
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.route("/")
def index():
    # Serve the Angular/BIT UI when it has been built, otherwise fall back to
    # the legacy template so the app still works before the first build.
    if os.path.isfile(os.path.join(ANGULAR_DIST, "index.html")):
        return redirect("/app/")
    return _render_classic_ui()


@app.route("/classic")
def classic_ui():
    return _render_classic_ui()


@app.route("/app/")
@app.route("/app/<path:filename>")
def angular_app(filename: str = ""):
    dist = os.path.abspath(ANGULAR_DIST)
    if not os.path.isdir(dist):
        abort(404)
    if filename:
        target = os.path.abspath(os.path.join(dist, filename))
        if os.path.commonpath([dist, target]) == dist and os.path.isfile(target):
            return send_from_directory(dist, filename)
        # Do not return index.html for missing assets: a wrong MIME type would
        # hide the real 404 from the Angular translator/loader.
        if os.path.splitext(filename)[1]:
            abort(404)
    resp = send_from_directory(dist, "index.html")
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.get("/api/config")
def api_config():
    """Non-sensitive defaults for the Angular UI."""
    return jsonify({
        "defaultHost": config.DEFAULT_HOST,
        "defaultUsername": config.DEFAULT_USERNAME,
    })


@app.get("/api/report/<token>")
def api_report(token: str):
    """Temporary payload rendered by the Angular print route."""
    report = _get_report(token)
    if report is None:
        return jsonify({"error": "Report not found or expired"}), 404
    return jsonify(report)


@app.route("/api/floors", methods=["POST"])
def api_floors():
    try:
        host, username, password = _creds()
        body = request.get_json(silent=True) or {}
        site_name = (body.get("siteName") or "").strip()
        mock = _is_mock(host)
        if mock:
            areas = mock_data.get_mock_areas()
            buildings = mock_data.get_mock_buildings()
            floors = mock_data.get_mock_floors()
        else:
            client = _client(host, username, password)
            areas, buildings, floors = _get_site_data_cached(client, host, username)
        tree = _build_site_tree(areas, buildings, floors)
        if site_name:
            floors = _match_floor(floors, site_name)
            if not floors and not mock:
                areas, buildings, floors = _get_site_data_cached(client, host, username)
                floors = _match_floor(floors, site_name)
            tree = _build_site_tree(areas, buildings, floors)
        return jsonify({"mock": mock, "floors": floors, "tree": tree})
    except DnacError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:  # noqa: BLE001
        log.exception("floors failed")
        return jsonify({"error": "An unexpected error occurred."}), 500


@app.route("/api/generate", methods=["POST"])
def api_generate():
    try:
        body = request.get_json(silent=True) or {}
        host, username, password = _creds()
        scope = (body.get("scope") or "floor").strip().lower()
        floor_id = (body.get("floorId") or "").strip()
        building_id = (body.get("buildingId") or "").strip()
        site_id = (body.get("siteId") or "").strip()
        site_name = (body.get("siteName") or "").strip()
        ap_mode = (body.get("apMode") or "deployed").strip().lower()
        if ap_mode not in ("deployed", "planned", "both"):
            ap_mode = "deployed"
        want_deployed = ap_mode in ("deployed", "both")
        want_planned = ap_mode in ("planned", "both")

        if _is_mock(host):
            client = None
            site_data = (mock_data.get_mock_areas(), mock_data.get_mock_buildings(),
                         mock_data.get_mock_floors())
        else:
            client = _client(host, username, password)
            site_data = _get_site_data_cached(client, host, username)
        areas, buildings, floors = site_data

        if scope == "building":
            target_floors = sorted((f for f in floors
                                    if f.get("parentId") == building_id),
                                   key=_floor_label)
            if not target_floors:
                return jsonify({"error": "No floors in this building"}), 404
            label = next((b.get("name") or b.get("id") for b in buildings
                          if b.get("id") == building_id), "building")
        elif scope == "site":
            building_ids = {b.get("id") for b in buildings
                            if b.get("parentId") == site_id}
            target_floors = sorted((f for f in floors
                                    if f.get("parentId") in building_ids),
                                   key=_floor_label)
            if not target_floors:
                return jsonify({"error": "No floors in this site"}), 404
            label = next((s.get("name") or s.get("id") for s in areas
                          if s.get("id") == site_id), "site")
        else:
            scope = "floor"
            if floor_id:
                floor, err, status = _pick_floor(floors, floor_id, "")
            else:
                floor, err, status = _pick_floor(_match_floor(floors, site_name),
                                                 "", site_name)
            if err:
                return jsonify({"error": err}), status
            target_floors = [floor]
            label = _floor_label(floor)

        sections = []
        for fl in target_floors:
            if client is not None:
                try:
                    fl["_detail"] = client.get_floor_detail(fl["id"])
                except DnacError:
                    fl["_detail"] = {}
                try:
                    image_bytes = client.get_floor_image(fl)
                except DnacError as exc:
                    log.warning("No floorplan image for %s (%s); blank plan",
                                _floor_label(fl), exc)
                    image_bytes = b""
                aps = []
                if want_deployed:
                    try:
                        deployed = client.get_ap_positions(fl["id"])
                        for ap in deployed:
                            ap["_ap_type"] = "deployed"
                        aps.extend(deployed)
                    except DnacError as exc:
                        log.warning("No deployed AP positions for %s (%s)",
                                    _floor_label(fl), exc)
                if want_planned:
                    try:
                        aps.extend(client.get_planned_ap_positions(fl["id"]))
                    except DnacError as exc:
                        log.warning("No planned AP positions for %s (%s)",
                                    _floor_label(fl), exc)
            else:
                fl["_detail"] = (fl.get("additionalInfo") or [{}])[0]
                image_bytes = mock_data.get_mock_floor_image(fl["id"])
                aps = []
                if want_deployed:
                    deployed = mock_data.get_mock_aps(fl["id"])
                    for ap in deployed:
                        ap["_ap_type"] = "deployed"
                    aps.extend(deployed)
                if want_planned:
                    aps.extend(mock_data.get_mock_planned_aps(fl["id"]))
            sections.append((fl, image_bytes, aps))

        landscape = bool(body.get("landscape"))
        pdf_bytes = None
        if config.PDF_RENDER_MODE == "browser":
            try:
                report = build_report_payload(sections, title=label,
                                              landscape=landscape)
                pdf_bytes = _render_pdf_via_browser(report, landscape)
            except Exception:  # noqa: BLE001
                log.warning("Headless PDF rendering failed; falling back to "
                            "ReportLab", exc_info=True)
        if pdf_bytes is None:
            pdf_bytes = generate_pdf_multi(sections, title=label,
                                           landscape=landscape)
        fname = f"{_slugify(label)}.pdf"
        resp = Response(pdf_bytes, mimetype="application/pdf")
        resp.headers["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(fname)}"
        return resp
    except DnacError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:  # noqa: BLE001
        log.exception("generate failed")
        return jsonify({"error": "An unexpected error occurred."}), 500


if __name__ == "__main__":
    # Dev server: bind to loopback by default; use HOST/PORT env to override.
    app.run(host=os.environ.get("HOST", "127.0.0.1"),
            port=int(os.environ.get("PORT", "5000")), debug=False)
