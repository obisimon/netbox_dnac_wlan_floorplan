# NetBox plugin: WLAN Floorplan (Catalyst Center)

NetBox plugin that connects to Cisco Catalyst Center (DNA Center), reads a
floor's floorplan image and access-point positions, and exports them as a PDF.

Deployed APs are drawn in green, planned APs in orange. Multi-floor exports
(building or site scope) start with a cover page, then one section per floor.

## Requirements

- NetBox **4.3+**
- Python packages: `requests`, `pillow`, `reportlab`, and (optional) `playwright`
- For browser-rendered PDFs: Chromium via Playwright
  (`playwright install chromium`) or a system Chrome/Chromium binary

## Install

```bash
# from the plugin source (editable) or a built wheel
pip install /path/to/netbox_dnac_wlan_floorplan

# optional: headless Chromium for the HTML PDF renderer
pip install '/path/to/netbox_dnac_wlan_floorplan[browser]'
playwright install chromium
```

In `configuration.py`:

```python
PLUGINS = [
    # ...
    'netbox_dnac_wlan_floorplan',
]

PLUGINS_CONFIG = {
    'netbox_dnac_wlan_floorplan': {
        'dnac_host': 'dnac.example.com',       # optional; empty → form field
        'dnac_username': 'svc-floorplan',      # service account (optional)
        'dnac_password': '***',                # when both user+pass are set → used automatically
        'verify_tls': False,
        'pdf_renderer': 'browser',             # or 'reportlab'
        # 'chrome_path': '/usr/bin/chromium',
        # 'chrome_no_sandbox': True,           # only in locked-down containers
        # 'required_permission': 'dcim.view_site',
        # 'button_models': ['dcim.site', 'dcim.location', 'netbox_dako.campusnetwork'],
        # Local mock DNAC (see dev/mock_dnac.py):
        # 'dnac_host': 'mock-dnac:8443',
        # 'dnac_scheme': 'http',
        # 'dnac_username': 'mock',
        # 'dnac_password': 'mock',
    },
}
```

Restart NetBox. The plugin appears under **Plugins → WLAN Floorplan**.
Site, Location, and (when DAKO is installed) Campus Network detail pages get a
**WLAN Floorplan** button (search prefilled).

### Credentials

| Plugin config                         | Form behaviour                                      |
|---------------------------------------|-----------------------------------------------------|
| `dnac_host`, `dnac_username` **and** `dnac_password` set | Service account used; credential fields hidden |
| otherwise                             | User must enter DNAC username and password          |

Host: configured `dnac_host` when set (readonly in the form); otherwise the
user enters it (hostname or IP, optional `:port`; no URLs). The service account
is never sent to a host typed into the form. Use host `mock` for an offline
sample PDF.

The DNAC site tree is cached in-process for `site_cache_ttl` seconds per
host + credentials.

## Usage

1. Open **Plugins → WLAN Floorplan** (or the button on a Site/Location).
2. Enter host / credentials if not configured.
3. **Load floors**, optionally narrow with search, pick site → building → floor.
4. Choose AP mode (deployed / planned / both) and scope (floor / building / site).
5. **Generate PDF**.

## Management command

```bash
python manage.py dnac_floorplan_probe
python manage.py dnac_floorplan_probe --host dnac.example.com --username u --password p
```

Prints HTTP status snippets for the DNAC endpoints the plugin uses (never the token).

## PDF rendering

- **`browser`** (default): builds a self-contained HTML report and prints it with
  headless Chromium (Playwright). Falls back to ReportLab if Chromium/Playwright
  is unavailable.
- **`reportlab`**: server-side PDF only (no browser dependency).

## Layout

```
netbox_dnac_wlan_floorplan/
  __init__.py          PluginConfig
  urls.py / views.py   UI + JSON API (floors / generate)
  navigation.py        Plugins menu
  template_content.py  Site / Location buttons
  credentials.py       Service account vs user credentials
  service.py           Site tree, selection, section collection
  dnac_client.py       Catalyst Center REST client
  pdf_generator.py     Image composition + ReportLab PDF
  report_html.py       Self-contained HTML report
  pdf_renderer.py      Playwright HTML → PDF
  pdf.py               Renderer selection + fallback
  mock_data.py         Offline sample data (host = mock)
  templates/…          NetBox UI
  management/commands/ dnac_floorplan_probe
```

## Development

```bash
python3 -m pytest              # pure-Python tests (no NetBox needed)
cd dev && docker compose up -d # NetBox with the plugin on http://localhost:8013 (admin / admin)
```

The dev stack also starts `dev/mock_dnac.py` as a fake Catalyst Center, so the
real client code path runs end to end.

## Coordinate mapping

AP `x`/`y` values from Catalyst Center are in feet relative to the floor's
coordinate system (origin top-left). They are mapped onto the image using the
floor's `width` (x) and `length` (y). Adjust `X_INSET` / `Y_INSET` in
`pdf_generator.py` if your images have margins.
