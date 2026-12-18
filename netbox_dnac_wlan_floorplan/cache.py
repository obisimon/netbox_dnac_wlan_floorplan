"""Short-lived in-process cache for the DNAC site tree (rate-limit friendly)."""

from __future__ import annotations

import hashlib
import threading
import time

from .dnac_client import DnacClient
from .service import SiteData, fetch_site_data
from .settings import get_setting

_LOCK = threading.Lock()
_CACHE: dict[str, tuple[float, SiteData]] = {}


def get_site_data(client: DnacClient | None, *, host: str, username: str, password: str = '') -> SiteData:
    ttl = int(get_setting('site_cache_ttl') or 0)
    # The password is part of the key: a cache hit must not skip DNAC's credential check.
    secret = hashlib.sha256(f'{host}|{username}|{password}'.encode()).hexdigest()
    key = f'{host}|{username}|{secret}'
    now = time.time()
    if ttl > 0:
        with _LOCK:
            hit = _CACHE.get(key)
            if hit and now - hit[0] < ttl:
                return hit[1]
    data = fetch_site_data(client)
    if ttl > 0:
        with _LOCK:
            _CACHE[key] = (now, data)
    return data


def clear_site_cache() -> None:
    with _LOCK:
        _CACHE.clear()
