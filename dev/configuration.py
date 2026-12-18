PLUGINS = ["netbox_dnac_wlan_floorplan"]

PLUGINS_CONFIG = {
    "netbox_dnac_wlan_floorplan": {
        # the fake Catalyst Center of the compose stack (dev/mock_dnac.py)
        "dnac_host": "mock-dnac:8443",
        "dnac_scheme": "http",
        "dnac_username": "mock",
        "dnac_password": "mock",
        "pdf_renderer": "browser",  # no Chromium in the image: exercises the ReportLab fallback
    },
}
