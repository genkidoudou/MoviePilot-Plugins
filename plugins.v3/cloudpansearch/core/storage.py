# -*- coding: utf-8 -*-
from __future__ import annotations

import time
from typing import Any, Callable
from urllib.parse import urlparse, urlunparse

BLACKLIST_KEY = "share_blacklist"
SNAPSHOT_KEY = "share_snapshots"


def _now(now: float | None) -> float:
    return float(now if now is not None else time.time())


def normalize_url_key(url: str) -> str:
    """scheme + lower host + path；去掉 query/fragment（与夸克分享清洗一致）。"""
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    netloc = (parsed.netloc or "").lower()
    scheme = parsed.scheme or "https"
    path = (parsed.path or "").rstrip("/")
    return urlunparse((scheme, netloc, path, "", "", ""))


class PluginStore:
    def __init__(self, get_data: Callable, save_data: Callable) -> None:
        self._get = get_data
        self._save = save_data

    def _load(self, key: str) -> dict:
        data = self._get(key)
        return dict(data) if isinstance(data, dict) else {}

    def is_blacklisted(self, url: str, now: float | None = None) -> bool:
        key = normalize_url_key(url)
        if not key:
            return False
        item = self._load(BLACKLIST_KEY).get(key)
        if not isinstance(item, dict):
            return False
        until = float(item.get("until") or 0)
        return _now(now) < until

    def get_blacklist_reason(self, url: str, now: float | None = None) -> str:
        key = normalize_url_key(url)
        if not key:
            return ""
        item = self._load(BLACKLIST_KEY).get(key)
        if not isinstance(item, dict):
            return ""
        until = float(item.get("until") or 0)
        if _now(now) >= until:
            return ""
        return str(item.get("reason") or "")

    def blacklist(
        self,
        url: str,
        reason: str,
        ttl_seconds: int = 86400,
        now: float | None = None,
    ) -> None:
        key = normalize_url_key(url)
        if not key:
            return
        table = self._load(BLACKLIST_KEY)
        ts = _now(now)
        table[key] = {
            "reason": str(reason or ""),
            "until": ts + max(0, int(ttl_seconds or 0)),
        }
        self._save(BLACKLIST_KEY, table)

    def list_blacklist(self, limit: int = 20) -> list[dict]:
        table = self._load(BLACKLIST_KEY)
        now = time.time()
        rows: list[dict] = []
        for url, item in table.items():
            if not isinstance(item, dict):
                continue
            until = float(item.get("until") or 0)
            if now >= until:
                continue
            rows.append(
                {
                    "url": url,
                    "reason": str(item.get("reason") or ""),
                    "until": until,
                }
            )
        rows.sort(key=lambda r: r["until"], reverse=True)
        return rows[: max(0, int(limit or 0))]

    def get_share_snapshot(
        self, url: str, now: float | None = None
    ) -> dict | None:
        key = normalize_url_key(url)
        if not key:
            return None
        item = self._load(SNAPSHOT_KEY).get(key)
        if not isinstance(item, dict):
            return None
        until = float(item.get("until") or 0)
        if _now(now) >= until:
            return None
        data = item.get("data")
        return dict(data) if isinstance(data, dict) else None

    def put_share_snapshot(
        self,
        url: str,
        data: dict,
        ttl_seconds: int = 3600,
        now: float | None = None,
    ) -> None:
        key = normalize_url_key(url)
        if not key:
            return
        table = self._load(SNAPSHOT_KEY)
        ts = _now(now)
        table[key] = {
            "data": dict(data or {}),
            "until": ts + max(0, int(ttl_seconds or 0)),
        }
        self._save(SNAPSHOT_KEY, table)
