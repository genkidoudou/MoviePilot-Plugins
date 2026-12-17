# -*- coding: utf-8 -*-
from __future__ import annotations

from ...core.storage import PluginStore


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


def get_blacklist_reason(
    store: PluginStore, url: str, now: float | None = None
) -> str:
    return store.get_blacklist_reason(url, now=now)
