"""Read plugin settings from NetBox PLUGINS_CONFIG."""

from __future__ import annotations

from django.conf import settings


def plugin_settings() -> dict:
    cfg = getattr(settings, 'PLUGINS_CONFIG', {}) or {}
    return dict(cfg.get('netbox_dnac_wlan_floorplan') or {})


def get_setting(key: str, default=None):
    from netbox_dnac_wlan_floorplan import config as plugin_config
    defaults = plugin_config.default_settings
    value = plugin_settings().get(key, defaults.get(key, default))
    return defaults.get(key, default) if value is None else value


def has_service_account() -> bool:
    """True when DNAC username and password are configured (used only together with dnac_host)."""
    return bool(str(get_setting('dnac_username') or '').strip()
                and str(get_setting('dnac_password') or ''))


def configured_host() -> str:
    return str(get_setting('dnac_host') or '').strip()


def service_account_active() -> bool:
    """The service account is used: credentials and a fixed host are configured."""
    return has_service_account() and bool(configured_host())
