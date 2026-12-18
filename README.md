# Catalyst Center Floorplan PDF Exporter

A small web app that connects to Cisco Catalyst Center (DNA Center), reads a
floor's floorplan image and the positions of its access points, and renders
them to a downloadable PDF. The UI follows the BIT / Oblique design language.
The PDF itself is rendered from an Angular print route by headless Chromium, so
the export uses the same HTML/CSS design system as the UI (ReportLab remains as
an automatic fallback).

## Quick start

```bash
# build the Angular/BIT UI (required once, and after frontend changes)
cd frontend
npm install
npm run build
cd ..

# install dependencies (Python 3.10+)
python3 -m pip install --user --break-system-packages -r requirements.txt

# install the headless browser used for PDF rendering
python3 -m playwright install chromium
# (alternative: use an existing Chrome/Chromium via PDF_CHROME_PATH, see below)

# run the web app (binds on 127.0.0.1:5000)
python3 app.py
```

Open `http://<host>:5000` (redirects to `/app/`), enter the Catalyst Center
host, username and password, click **Load floors**, then narrow the tree with
the **search** field and/or pick a **Site**, a **Building** and a **Floor**
(cascading dropdowns built from the DNAC site tree), choose the access points
to draw (**Deployed + planned**, **Deployed only** or **Planned only**) and a
**Scope** (single floor, whole building or whole site), then click
**Generate PDF**. Multi-floor PDFs start with a cover page listing the floors,
then one section per floor. Deployed APs are drawn in green and planned APs in
orange.

The legacy Flask-rendered form remains available at `/classic`.

### Frontend development

The Angular 21 app lives in `frontend/` and uses the BIT/Oblique design system.
For a live-reload workflow, run the Flask API on port 5000 and the Angular dev
server (proxying `/api` to Flask):

```bash
python3 app.py          # terminal 1
cd frontend && npm start # terminal 2, http://localhost:4200
```

The PDF is printed from a dedicated Angular route (`/print/<token>`). Browser
rendering requires a built app, so run `npm run build` after frontend changes.
For `ng serve`, point the renderer at the dev server instead:

```bash
PDF_RENDER_BASE_URL=http://127.0.0.1:4200/ python3 app.py
```

Floors without an image or without APs are still exported (blank grid plan /
empty AP list).

Instead of browsing the whole tree, you can type a (partial) **site name**
in the API (`siteName` field): the floor list is filtered client-side, and if
the name matches exactly one floor you can generate the PDF directly.

You can also test the whole PDF pipeline **without** a live Catalyst Center by
entering `mock` as the host.

## HTTP API

| Endpoint | Body | Response |
|---|---|---|
| `GET /api/config` | — | `{"defaultHost", "defaultUsername"}` (non-sensitive defaults for the UI) |
| `POST /api/floors` | `{"host", "username", "password", "siteName"?}` | `{"floors": [...], "tree": [...]}` (filtered by `siteName` when given) |
| `POST /api/generate` | `{"host", "username", "password", "scope", "floorId" \| "buildingId" \| "siteId", "apMode"?}` | PDF (or JSON error) |
| `GET /api/report/<token>` | — | Temporary report payload used by the Angular print route (internal; short-lived token) |

`/api/generate` accepts `scope` = `floor` (default), `building` or `site`;
with `building`/`site` all floors of the building/site are rendered into one
PDF (cover page + one section per floor). `apMode` selects which access points
to draw: `deployed` (default), `planned`, or `both`. Deployed APs are drawn in
green and planned APs in orange.

## Configuration

Settings can be supplied as environment variables (used as defaults in the web
form):

| Variable           | Default               | Purpose                          |
|--------------------|-----------------------|----------------------------------|
| `DNAC_HOST`        | `dnac1.svz.admin.ch`  | Catalyst Center hostname         |
| `DNAC_USERNAME`    | *(empty)*             | API user                         |
| `DNAC_PASSWORD`    | *(empty)*             | API password                     |
| `DNAC_VERIFY_TLS`  | `false`               | Set `true` if the appliance cert is trusted |
| `SECRET_KEY`       | *(dev value)*         | Flask session signing key; set a long random value in production |
| `APP_BASIC_AUTH_USERNAME` | *(empty)*      | Optional app-level HTTP Basic auth user (disable by leaving empty) |
| `APP_BASIC_AUTH_PASSWORD` | *(empty)*      | Optional app-level HTTP Basic auth password |
| `HOST` / `PORT`    | `127.0.0.1` / `5000`  | Bind address/port used by `serve.py` |
| `MAX_CONTENT_LENGTH` | `1000000`           | Max accepted request body (bytes) |
| `PDF_RENDER_MODE`  | `browser`             | `browser` (Angular print route in headless Chromium) or `reportlab` (legacy) |
| `PDF_RENDER_BASE_URL` | *(local `/app/`)*  | Base URL of the Angular app used by the headless browser; set `http://127.0.0.1:4200/` for `ng serve` |
| `PDF_CHROME_PATH`  | *(Playwright Chromium)* | Path to a Chrome/Chromium binary |
| `PDF_CHROME_NO_SANDBOX` | `false`          | Disable the Chromium sandbox (only for hardened containers where it cannot start) |
| `PDF_RENDER_TIMEOUT` | `45000`             | Page load/render timeout in milliseconds |
| `PDF_REPORT_TTL`   | `300`                 | Lifetime (seconds) of the temporary report payload |

Typical appliances use a self-signed certificate, so TLS verification is off by
default (`verify=False`).

When browser rendering fails (Chromium/Playwright missing, render error), the
app logs a warning and falls back to the ReportLab renderer automatically.

## API endpoints used

| Endpoint | Purpose |
|---|---|
| `POST /dna/system/api/v1/auth/token` | Obtain API token (HTTP Basic auth) |
| `GET /dna/intent/api/v1/site?type=floor` | List floors (paged) |
| `GET /dna/intent/api/v2/floors/{id}` | Floor detail (width/length/units) |
| `GET /dna/intent/api/v2/floors/{id}/accessPointPositions` | Deployed AP names, MACs, models and `position.x/y` (in **feet**) |
| `GET /dna/intent/api/v2/floors/{id}/plannedAccessPointPositions` | Planned AP names, MACs, models and `position.x/y` (in **feet**); falls back to the legacy v1 `planned-access-points` endpoint |
| `GET /dna/intent/api/v1/site/{parentId}/floor/{id}/image` | Floorplan image (legacy) |
| `GET /api/v1/dna-maps-service/domains/{id}` | Floorplan image reference (`imageInfo.image`, the path the CC UI uses) |
| `GET /api/v1/file/{fileId}` | Floorplan image download (PNG) |
| `GET /dna/intent/api/v1/topology/site-topology` | Full site tree (used to complete the 500-item page cap of `/dna/intent/api/v1/site`, which ignores `offset` on some appliances) |
| `POST /dna/intent/api/v1/maps/export/{id}` | Fallback: async map-archive export containing floor images |

### Floorplan image availability

The current public Catalyst Center API reference does **not** guarantee a
single-floor image-download endpoint. The client tries the `dna-maps-service`
API first (the path the Catalyst Center UI itself uses:
`/api/v1/dna-maps-service/domains/{siteId}` → `imageInfo.image` →
`/api/v1/file/{fileId}`), then two legacy paths, and, if none returns an
image, falls back to the task-based map-archive export
(`/dna/intent/api/v1/maps/export/{id}`) and extracts the image from the
resulting ZIP. If your appliance doesn't expose any of these, the PDF is still
generated — with a blank grid plan showing the AP positions.

## Coordinate mapping (calibration)

AP `x`/`y` values from Catalyst Center are in feet relative to the floor's
coordinate system with the origin (0,0) at the image's top-left corner. The
tool maps them onto the image using the floor's `width` (x axis) and `length`
(y axis) — no axis flip needed, DNAC and image Y both grow downward.

This assumes the floorplan image spans exactly the floor bounds. If your
floorplans have margins or a scale offset, adjust `X_INSET` / `Y_INSET` at the
top of `pdf_generator.py`.

## Layout

```
app.py              Flask web app (/api/floors + /api/generate + /api/config)
config.py           Defaults from environment
dnac_client.py      Catalyst Center REST client
pdf_generator.py    Floorplan + AP markers, report payload, ReportLab fallback
pdf_renderer.py     Angular print route -> PDF via headless Chromium (Playwright)
mock_data.py        Offline sample data for testing (host = "mock")
serve.py            Production entry point (waitress WSGI server)
frontend/           Angular 21 + Oblique/BIT UI (built into static/app)
static/app/         Angular build output served at /app/
templates/          Legacy Flask UI (served at /classic)
static/css/         Vendored Oblique CSS used by the legacy UI
deploy/             systemd unit + nginx reverse-proxy example
requirements.txt    Python dependencies
```

## Production deployment (internal BIT)

Run behind a reverse proxy that terminates HTTPS. The app should never be
exposed directly without TLS, because users send Catalyst Center credentials to
it.

```bash
# 1. Install the production server + dependencies
python3 -m pip install --user --break-system-packages -r requirements.txt
PLAYWRIGHT_BROWSERS_PATH=/opt/wlan-floorplanning/.playwright \
  python3 -m playwright install chromium

# 2. Set a secret key and (optionally) app-level auth, then start waitress
export SECRET_KEY="$(openssl rand -hex 32)"
python3 serve.py           # binds 127.0.0.1:5000 by default
```

If your host already ships Chrome/Chromium, skip the Playwright browser
download and set `PDF_CHROME_PATH=/usr/bin/chromium` instead. When installing
the Playwright browser to a shared path, export the same
`PLAYWRIGHT_BROWSERS_PATH` at runtime (the systemd unit example does this) so
the service user can find it. Headless rendering loads the app from
`PDF_RENDER_BASE_URL` (default `http://127.0.0.1:5000/app/`) in a second request
served by another waitress thread, so keep `WAITRESS_THREADS` at 2 or more (the
default is 4).

- Terminate HTTPS at nginx/Apache and proxy to `127.0.0.1:5000` — see
  `deploy/nginx.conf`.
- Run it as a service with the systemd unit in `deploy/wlan-floorplanning.service`.
- Optionally set `APP_BASIC_AUTH_USERNAME` / `APP_BASIC_AUTH_PASSWORD` to add
  HTTP Basic auth in front of the app (many internal deployments put OIDC/SSO at
  the reverse proxy instead).
- `SECRET_KEY` must be set in production.

### Frontend / design system

The UI is a lightweight Flask-served page that applies the **BIT / Oblique**
design language. The current published `@oblique/oblique` CSS is
Angular/Material-oriented, so we vendor its core stylesheets
(`static/css/oblique-*.css`) and layer the BIT palette on top.

> The official Angular-free package **`@oblique/design-system`** (web components
> + design tokens) is **not yet published to npm**. When it becomes available,
> migrate `templates/index.html` and `static/css/` to it for the fully supported
> non-Angular integration.

## Security notes

- Credentials are sent from the browser to this app and on to Catalyst Center.
  In production, terminate this app behind HTTPS and restrict access.
- Per-user Catalyst Center credentials are used and never stored server-side.
- Catalyst Center error bodies are logged server-side only; API clients receive
  a short error message (HTTP status or action hint), never the DNAC response.
- The dev server (`python3 app.py`) binds to `127.0.0.1` by default; use the
  `HOST`/`PORT` env vars to override, and prefer `serve.py` in production.
- Never hardcode credentials; prefer `DNAC_USERNAME` / `DNAC_PASSWORD` env vars.
