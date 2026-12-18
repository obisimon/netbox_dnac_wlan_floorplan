# Smoke test inside NetBox (manage.py shell < /src/dev/smoke.py): pages, floors API and PDF
# against the mock DNAC of the compose stack, plus the credential rules.
import json

from django.contrib.auth import get_user_model
from django.test import Client, override_settings

from dcim.models import Site
from netbox_dnac_wlan_floorplan.credentials import CredentialError, resolve_credentials

User = get_user_model()
fails = []


def check(name, ok, detail=''):
    print(('SMOKE ok   ' if ok else 'FAIL ') + name + (f'  ({detail})' if detail and not ok else ''))
    if not ok:
        fails.append(name)


admin = User.objects.get(username='admin')
c = Client(SERVER_NAME='localhost')
c.force_login(admin)
base = '/plugins/wlan-floorplan/'

r = c.get(base + '?q=Building')
check('page renders', r.status_code == 200 and b'fp-load' in r.content, r.status_code)
check('menu entry', b'WLAN Floorplan' in c.get('/').content)

site, _ = Site.objects.get_or_create(name='Building A', slug='building-a')
r = c.get(f'/dcim/sites/{site.pk}/')
check('site button', b'wlan-floorplan/?q=Building%20A' in r.content, r.status_code)

r = c.post(base + 'api/floors/', '{}', content_type='application/json')
data = r.json()
check('floors API via mock DNAC', r.status_code == 200 and data['tree'] and not data['mock'], data)
building = data['tree'][0]['buildings'][0]

for scope, key, target in [('floor', 'floorId', building['floors'][0]['id']),
                           ('building', 'buildingId', building['id']),
                           ('site', 'siteId', data['tree'][0]['id'])]:
    r = c.post(base + 'api/generate/', json.dumps({'scope': scope, key: target, 'apMode': 'both'}),
               content_type='application/json')
    check(f'PDF {scope}', r.status_code == 200 and r.content.startswith(b'%PDF'),
          f'{r.status_code} {r.content[:200]}')

r = c.post(base + 'api/generate/', json.dumps({'scope': 'floor', 'floorId': 'nope'}),
           content_type='application/json')
check('unknown floor 404', r.status_code == 404)

viewer = User.objects.get_or_create(username='nobody')[0]
c2 = Client(SERVER_NAME='localhost')
c2.force_login(viewer)
check('no permission page 403', c2.get(base).status_code == 403)
check('no permission API 403', c2.post(base + 'api/floors/', '{}', content_type='application/json').status_code == 403)
check('anonymous redirected', Client(SERVER_NAME='localhost').get(base).status_code == 302)

# Credential rules
cfg = {'dnac_host': '', 'dnac_username': 'svc', 'dnac_password': 'secret'}
with override_settings(PLUGINS_CONFIG={'netbox_dnac_wlan_floorplan': cfg}):
    try:
        resolve_credentials(host='evil.example.com')
        check('service account not sent to form host', False, 'no error raised')
    except CredentialError:
        check('service account not sent to form host', True)
    creds = resolve_credentials(host='dnac.example.com', username='u', password='p')
    check('form host uses user creds', (creds.username, creds.using_service_account) == ('u', False))
    for bad in ('http://169.254.169.254/', 'a/b', 'host?x=1'):
        try:
            resolve_credentials(host=bad, username='u', password='p')
            check(f'reject form host {bad}', False)
        except CredentialError:
            check(f'reject form host {bad}', True)

print('SMOKE DONE, failures: %d' % len(fails))
