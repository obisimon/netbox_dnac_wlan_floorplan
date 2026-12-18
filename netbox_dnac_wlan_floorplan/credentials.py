"""Resolve DNAC host + credentials from plugin config and/or the request."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .service import is_mock
from .settings import configured_host, get_setting, has_service_account


# A host typed into the form: hostname or IP, optional port. No scheme or path, so users
# cannot point NetBox at arbitrary URLs (full URLs and dnac_scheme are config-only).
_FORM_HOST_RE = re.compile(r'^[A-Za-z0-9]([A-Za-z0-9.-]{0,252})(:[0-9]{1,5})?$')


class CredentialError(Exception):
    """Missing or invalid credentials for Catalyst Center."""


@dataclass(frozen=True)
class DnacCredentials:
    host: str
    username: str
    password: str
    using_service_account: bool

    @property
    def mock(self) -> bool:
        return is_mock(self.host)


def resolve_credentials(*, host: str = '', username: str = '',
                        password: str = '') -> DnacCredentials:
    """Prefer the configured service account; otherwise require user credentials.

    Host: plugin setting when set, otherwise the value from the form.
    """
    cfg_host = configured_host()
    resolved_host = cfg_host or (host or '').strip()
    if not resolved_host:
        raise CredentialError('Catalyst Center host is required')
    if not cfg_host and not is_mock(resolved_host) and not _FORM_HOST_RE.match(resolved_host):
        raise CredentialError('Invalid Catalyst Center host (expected a hostname, optionally :port)')

    if is_mock(resolved_host):
        return DnacCredentials(resolved_host, '', '', using_service_account=False)

    # The service account is only ever sent to the configured host, never to one typed in the form.
    if has_service_account() and cfg_host:
        return DnacCredentials(
            resolved_host,
            str(get_setting('dnac_username') or '').strip(),
            str(get_setting('dnac_password') or ''),
            using_service_account=True,
        )

    user = (username or '').strip()
    pw = password or ''
    if not user or not pw:
        raise CredentialError(
            'DNAC username and password are required '
            '(or configure a service account in PLUGINS_CONFIG)'
        )
    return DnacCredentials(resolved_host, user, pw, using_service_account=False)
