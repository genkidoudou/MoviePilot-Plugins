# -*- coding: utf-8 -*-
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..util import as_bool

_DEFAULT_SOURCES = ["pansou", "seedhub"]
_DEFAULT_PANSOU_URL = "http://pansou:8085"


def _as_int(value: Any, default: int) -> int:
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_str_list(value: Any, default: list[str]) -> list[str]:
    if value is None:
        return list(default)
    if isinstance(value, str):
        parts = [p.strip() for p in value.split(",")]
        return [p for p in parts if p]
    if isinstance(value, (list, tuple, set)):
        out: list[str] = []
        for item in value:
            s = str(item).strip()
            if s:
                out.append(s)
        return out
    return list(default)


@dataclass
class SearchSourceConfig:
    enabled_sources: list[str] = field(default_factory=lambda: list(_DEFAULT_SOURCES))
    search_concurrency: int = 2
    search_timeout: int = 20
    search_retries: int = 1
    circuit_threshold: int = 3
    circuit_cooldown: int = 60
    pansou_url: str = _DEFAULT_PANSOU_URL
    pansou_token: str = ""
    pansou_refresh: bool = False
    seedhub_base_url: str = "https://seedhub.cc"
    seedhub_movie_limit: int = 5
    seedhub_link_limit: int = 10
    blacklist_ttl: int = 86400
    snapshot_ttl: int = 3600
    drop_tv_titles_for_movie: bool = True


def parse_search_config(raw: dict | None) -> SearchSourceConfig:
    data = raw or {}
    enabled = (
        _as_str_list(data.get("enabled_sources"), _DEFAULT_SOURCES)
        if "enabled_sources" in data
        else list(_DEFAULT_SOURCES)
    )
    blacklist_ttl = _as_int(data.get("blacklist_ttl"), 86400)
    if "blacklist_ttl" not in data and data.get("blacklist_ttl_hours") is not None:
        hours = _as_int(data.get("blacklist_ttl_hours"), 24)
        blacklist_ttl = max(0, hours) * 3600
    pansou_url = str(data.get("pansou_url") or _DEFAULT_PANSOU_URL).rstrip("/")
    seedhub_base_url = str(data.get("seedhub_base_url") or "https://seedhub.cc").rstrip("/")
    return SearchSourceConfig(
        enabled_sources=enabled,
        search_concurrency=_as_int(data.get("search_concurrency"), 2),
        search_timeout=_as_int(data.get("search_timeout"), 20),
        search_retries=_as_int(data.get("search_retries"), 1),
        circuit_threshold=_as_int(data.get("circuit_threshold"), 3),
        circuit_cooldown=_as_int(data.get("circuit_cooldown"), 60),
        pansou_url=pansou_url,
        pansou_token=str(data.get("pansou_token") or "").strip(),
        pansou_refresh=as_bool(data.get("pansou_refresh"), default=False),
        seedhub_base_url=seedhub_base_url,
        seedhub_movie_limit=_as_int(data.get("seedhub_movie_limit"), 5),
        seedhub_link_limit=_as_int(data.get("seedhub_link_limit"), 10),
        blacklist_ttl=blacklist_ttl,
        snapshot_ttl=_as_int(data.get("snapshot_ttl"), 3600),
        drop_tv_titles_for_movie=as_bool(data.get("drop_tv_titles_for_movie"), default=True),
    )
