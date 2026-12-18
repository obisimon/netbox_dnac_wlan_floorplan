from netbox.plugins import PluginMenuItem

from .settings import get_setting

_perm = get_setting('required_permission')

menu_items = (
    PluginMenuItem(
        link='plugins:netbox_dnac_wlan_floorplan:floorplan',
        link_text='WLAN Floorplan',
        permissions=(_perm,) if _perm else (),
    ),
)
