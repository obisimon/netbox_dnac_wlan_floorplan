"""
service.py, pdf_generator.py, report_html.py and mock_data.py are pure Python. A stand-in package
lets the tests import them without running netbox_dnac_wlan_floorplan/__init__.py, which needs NetBox.
"""
import sys
import types
from pathlib import Path

ROOT = Path(__file__).parent.parent / 'netbox_dnac_wlan_floorplan'

if 'netbox_dnac_wlan_floorplan' not in sys.modules:
    _pkg = types.ModuleType('netbox_dnac_wlan_floorplan')
    _pkg.__path__ = [str(ROOT)]
    sys.modules['netbox_dnac_wlan_floorplan'] = _pkg
