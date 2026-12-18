from netbox.plugins import PluginConfig

__version__ = '0.1.0'


class DnacFloorplanConfig(PluginConfig):
    name = 'netbox_dnac_wlan_floorplan'
    verbose_name = 'WLAN Floorplan'
    description = 'Export Catalyst Center (DNAC) floorplans with AP positions to PDF'
    version = __version__
    author = 'BIT'
    base_url = 'wlan-floorplan'
    min_version = '4.3.0'
    default_settings = {
        # Catalyst Center appliance. "mock" serves built-in sample data (no DNAC needed).
        # Empty → users enter the host in the form.
        'dnac_host': '',
        # "https" (default) or "http" (local mock DNAC). Ignored when dnac_host
        # is already a full URL (http://… / https://…).
        'dnac_scheme': 'https',
        # Service account. When both username and password are set, they are used
        # automatically and the form hides credential fields. Otherwise users enter
        # their own DNAC credentials.
        'dnac_username': '',
        'dnac_password': '',
        'verify_tls': False,
        'timeout': 30,
        # NetBox permission needed for the plugin pages (None: any logged-in user).
        'required_permission': 'dcim.view_site',
        # Seconds the DNAC site tree is cached (DNAC rate-limits "Get Site").
        'site_cache_ttl': 300,
        # "browser" (self-contained HTML printed by headless Chromium, needs Playwright)
        # or "reportlab". Browser rendering falls back to ReportLab when Chromium is missing.
        'pdf_renderer': 'browser',
        'chrome_path': '',
        'chrome_no_sandbox': False,
        'render_timeout_ms': 45000,
        # Show a "WLAN floorplan" button on these NetBox objects (search prefilled).
        'button_models': [
            'dcim.site',
            'dcim.location',
            'netbox_dako.campusnetwork',
        ],
    }


config = DnacFloorplanConfig
