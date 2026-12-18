"""Buttons on NetBox object pages that open the floorplan UI."""

from __future__ import annotations

from urllib.parse import quote

from django.urls import reverse
from netbox.plugins import PluginTemplateExtension

from .settings import get_setting


class _FloorplanButton(PluginTemplateExtension):
    def buttons(self):
        obj = self.context.get('object')
        if obj is None or not hasattr(obj, '_meta'):
            return ''
        models = get_setting('button_models') or []
        model_label = obj._meta.label_lower
        if model_label not in models:
            return ''
        name = getattr(obj, 'name', None) or str(obj)
        url = reverse('plugins:netbox_dnac_wlan_floorplan:floorplan')
        href = f'{url}?q={quote(str(name))}'
        return (
            f'<a href="{href}" class="btn btn-sm btn-outline-primary">'
            f'<i class="mdi mdi-floor-plan"></i> WLAN Floorplan</a>'
        )


# NetBox discovers subclasses; one extension per model listed in button_models.
class SiteFloorplanButton(_FloorplanButton):
    models = ['dcim.site']


class LocationFloorplanButton(_FloorplanButton):
    models = ['dcim.location']


class CampusNetworkFloorplanButton(_FloorplanButton):
    """Same button on DAKO Campus Network detail pages (when netbox_dako is installed)."""

    models = ['netbox_dako.campusnetwork']


template_extensions = [SiteFloorplanButton, LocationFloorplanButton]

# Only register when the DAKO plugin is present so installs without it still load.
try:
    from netbox_dako.models import CampusNetwork  # noqa: F401
except ImportError:
    pass
else:
    template_extensions.append(CampusNetworkFloorplanButton)
