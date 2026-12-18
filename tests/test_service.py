import pytest

from netbox_dnac_wlan_floorplan import mock_data
from netbox_dnac_wlan_floorplan.pdf_generator import build_report_payload, generate_pdf_multi
from netbox_dnac_wlan_floorplan.report_html import build_report_html
from netbox_dnac_wlan_floorplan.service import (
    SelectionError, build_site_tree, collect_sections, fetch_site_data, match_floors, select_floors, slugify,
)


@pytest.fixture
def data():
    return fetch_site_data(None)


def test_site_tree_groups_floors_under_buildings_and_sites(data):
    tree = build_site_tree(data)
    assert [s['id'] for s in tree] == ['site-001']
    building = tree[0]['buildings'][0]
    assert building['id'] == 'bldg-001'
    assert [f['id'] for f in building['floors']] == ['floor-001', 'floor-002']


def test_match_floors_is_case_insensitive_substring(data):
    assert [f['id'] for f in match_floors(data.floors, 'floor 2')] == ['floor-002']
    assert len(match_floors(data.floors, 'building a')) == 2


@pytest.mark.parametrize('scope,target,expected', [
    ('floor', 'floor-002', ['floor-002']),
    ('building', 'bldg-001', ['floor-001', 'floor-002']),
    ('site', 'site-001', ['floor-001', 'floor-002']),
])
def test_select_floors(data, scope, target, expected):
    floors, title = select_floors(data, scope, target)
    assert [f['id'] for f in floors] == expected
    assert title


def test_select_floors_unknown_id(data):
    with pytest.raises(SelectionError) as exc:
        select_floors(data, 'floor', 'nope')
    assert exc.value.status == 404


@pytest.mark.parametrize('mode,deployed,planned', [('both', 8, 3), ('deployed', 8, 0), ('planned', 0, 3)])
def test_collect_sections_ap_modes(data, mode, deployed, planned):
    (floor, image, aps), = collect_sections(None, data.floors[:1], mode)
    assert image.startswith(b'\x89PNG')
    assert sum(ap.get('_ap_type') == 'deployed' for ap in aps) == deployed
    assert sum(ap.get('_ap_type') == 'planned' for ap in aps) == planned


def test_collect_sections_does_not_mutate_site_data(data):
    collect_sections(None, data.floors, 'both')
    assert all('_detail' not in f for f in data.floors)
    assert all('_detail' not in f for f in mock_data.get_mock_floors())


def test_report_html_escapes_names(data):
    sections = collect_sections(None, data.floors, 'both')
    sections[0][2][0]['name'] = '<script>x</script>'
    html = build_report_html(build_report_payload(sections, title='A & B'))
    assert '<script>x' not in html
    assert '&lt;script&gt;x' in html
    assert 'A &amp; B' in html


def test_reportlab_pdf(data):
    pdf = generate_pdf_multi(collect_sections(None, data.floors, 'both'), title='Building A')
    assert pdf.startswith(b'%PDF')


def test_slugify():
    assert slugify('Global/SVZ/Building A') == 'Global_SVZ_Building_A'
    assert slugify('///') == 'floorplan'
