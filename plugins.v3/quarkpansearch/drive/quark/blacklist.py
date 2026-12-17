# -*- coding: utf-8 -*-
from __future__ import annotations

from core.storage import PluginStore, normalize_url_key


def is_share_blacklisted(
    store: PluginStore, url: str, now: float | None = None
) -> bool:
    return store.is_blacklisted(url, now=now)


def blacklist_share(
    store: PluginStore,
    url: str,
    reason: str,
    ttl_seconds: int = 86400,
    now: float | None = None,
) -> None:
    store.blacklist(url, reason, ttl_seconds=ttl_seconds, now=now)


def get_blacklist_reason(store: PluginStore, url: str) -> str:
    key = normalize_url_key(url)
    if not key:
        return ""
    for row in store.list_blacklist(limit=10_000):
        if normalize_url_key(row.get("url") or "") == key:
            return str(row.get("reason") or "")
    return ""
