"""NetBox views for the WLAN floorplan plugin."""

from __future__ import annotations

import json
import logging

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.views.generic import TemplateView

from .cache import get_site_data
from .credentials import CredentialError, resolve_credentials
from .dnac_client import DnacClient, DnacError
from .pdf import generate_floorplan_pdf
from .service import (
    AP_MODES,
    SCOPES,
    SelectionError,
    build_site_tree,
    collect_sections,
    match_floors,
    select_floors,
    slugify,
)
from . import __version__
from .settings import configured_host, get_setting, service_account_active

log = logging.getLogger(__name__)


def _permission_denied():
    return JsonResponse({'error': 'Permission denied'}, status=403)


def _user_allowed(user) -> bool:
    if not user.is_authenticated:
        return False
    perm = get_setting('required_permission')
    if not perm:
        return True
    return user.has_perm(perm)


def _json_body(request) -> dict:
    try:
        return json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, ValueError):
        return {}


def _client_for(creds):
    if creds.mock:
        return None
    return DnacClient(
        creds.host,
        creds.username,
        creds.password,
        verify_tls=bool(get_setting('verify_tls')),
        timeout=int(get_setting('timeout') or 30),
        scheme=str(get_setting('dnac_scheme') or 'https'),
    )


class FloorplanView(LoginRequiredMixin, TemplateView):
    template_name = 'netbox_dnac_wlan_floorplan/floorplan.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not _user_allowed(request.user):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        host = configured_host()
        context.update({
            'configured_host': host,
            'host_locked': bool(host),
            'needs_credentials': not service_account_active(),
            'default_search': (self.request.GET.get('q') or '').strip(),
            'plugin_version': __version__,
        })
        return context


class FloorsAPIView(LoginRequiredMixin, View):
    """POST JSON → site tree + floors for the cascading selectors."""

    def post(self, request):
        if not _user_allowed(request.user):
            return _permission_denied()
        body = _json_body(request)
        try:
            creds = resolve_credentials(
                host=body.get('host') or '',
                username=body.get('username') or '',
                password=body.get('password') or '',
            )
            client = _client_for(creds)
            data = get_site_data(client, host=creds.host, username=creds.username,
                                 password=creds.password)
            site_name = (body.get('siteName') or '').strip()
            floors = match_floors(data.floors, site_name) if site_name else data.floors
            # When filtering, rebuild the tree from the matched floors only.
            if site_name:
                filtered = type(data)(data.areas, data.buildings, floors)
                tree = build_site_tree(filtered)
            else:
                tree = build_site_tree(data)
            return JsonResponse({
                'mock': creds.mock,
                'usingServiceAccount': creds.using_service_account,
                'floors': [
                    {
                        'id': f.get('id'),
                        'name': f.get('name'),
                        'parentId': f.get('parentId'),
                        'siteNameHierarchy': f.get('siteNameHierarchy'),
                    }
                    for f in floors
                ],
                'tree': tree,
            })
        except CredentialError as exc:
            return JsonResponse({'error': str(exc)}, status=400)
        except DnacError as exc:
            return JsonResponse({'error': str(exc)}, status=400)
        except Exception:  # noqa: BLE001
            log.exception('floors failed')
            return JsonResponse({'error': 'An unexpected error occurred.'}, status=500)


class GenerateAPIView(LoginRequiredMixin, View):
    """POST JSON → PDF download."""

    def post(self, request):
        if not _user_allowed(request.user):
            return _permission_denied()
        body = _json_body(request)
        try:
            creds = resolve_credentials(
                host=body.get('host') or '',
                username=body.get('username') or '',
                password=body.get('password') or '',
            )
            scope = (body.get('scope') or 'floor').strip().lower()
            if scope not in SCOPES:
                scope = 'floor'
            ap_mode = (body.get('apMode') or 'deployed').strip().lower()
            if ap_mode not in AP_MODES:
                ap_mode = 'deployed'

            if scope == 'building':
                target_id = (body.get('buildingId') or '').strip()
            elif scope == 'site':
                target_id = (body.get('siteId') or '').strip()
            else:
                target_id = (body.get('floorId') or '').strip()

            client = _client_for(creds)
            data = get_site_data(client, host=creds.host, username=creds.username,
                                 password=creds.password)

            if not target_id and scope == 'floor':
                site_name = (body.get('siteName') or '').strip()
                if not site_name:
                    return JsonResponse({'error': 'floor id is required'}, status=400)
                matches = match_floors(data.floors, site_name)
                if not matches:
                    return JsonResponse(
                        {'error': f"No floor matching '{site_name}'"}, status=404
                    )
                if len(matches) > 1:
                    return JsonResponse(
                        {
                            'error': (
                                f"'{site_name}' matches {len(matches)} floors; "
                                'be more specific'
                            )
                        },
                        status=400,
                    )
                floors, title = select_floors(data, 'floor', matches[0].get('id') or '')
            else:
                if not target_id:
                    return JsonResponse({'error': f'{scope} id is required'}, status=400)
                floors, title = select_floors(data, scope, target_id)

            sections = collect_sections(client, floors, ap_mode)
            landscape = bool(body.get('landscape'))
            pdf_bytes = generate_floorplan_pdf(
                sections, title=title, landscape=landscape
            )
            filename = f'{slugify(title)}.pdf'
            response = HttpResponse(pdf_bytes, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        except CredentialError as exc:
            return JsonResponse({'error': str(exc)}, status=400)
        except SelectionError as exc:
            return JsonResponse({'error': str(exc)}, status=exc.status)
        except DnacError as exc:
            return JsonResponse({'error': str(exc)}, status=400)
        except Exception:  # noqa: BLE001
            log.exception('generate failed')
            return JsonResponse({'error': 'An unexpected error occurred.'}, status=500)
