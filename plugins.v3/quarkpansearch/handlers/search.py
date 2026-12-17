# -*- coding: utf-8 -*-
from __future__ import annotations

import logging
from typing import Any, Callable

from core.circuit import CircuitBreaker
from core.config import SearchSourceConfig
from core.matching import filter_candidates
from core.storage import PluginStore
from drive.quark.blacklist import is_share_blacklisted
from search.registry import SearchRegistry
from search.types import SearchCandidate
from site_shell import should_participate_search

logger = logging.getLogger(__name__)

ConfigLike = SearchSourceConfig | Callable[[], SearchSourceConfig]
SiteIdProvider = Callable[[], int | None]
TorrentBuilder = Callable[[SearchCandidate, Any], Any]
EnabledProvider = Callable[[], bool]


def _pick(obj: Any, *names: str, default: Any = None) -> Any:
    if obj is None:
        return default
    for name in names:
        if isinstance(obj, dict) and name in obj:
            value = obj.get(name)
            if value is not None:
                return value
        if hasattr(obj, name):
            value = getattr(obj, name)
            if value is not None:
                return value
    return default


def _as_optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, (list, tuple)) and value:
        value = value[0]
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class SearchHandler:
    def __init__(
        self,
        *,
        registry: SearchRegistry,
        circuit: CircuitBreaker,
        store: PluginStore,
        config: ConfigLike,
        site_id_provider: SiteIdProvider,
        torrent_builder: TorrentBuilder,
        enabled_provider: EnabledProvider | None = None,
        site_name: str = "夸克盘搜",
    ) -> None:
        self._registry = registry
        self._circuit = circuit
        self._store = store
        self._config = config
        self._site_id = site_id_provider
        self._torrent_builder = torrent_builder
        self._enabled = enabled_provider or (lambda: True)
        self._site_name = site_name

    def _resolve_config(self) -> SearchSourceConfig:
        cfg = self._config
        return cfg() if callable(cfg) else cfg

    def search(
        self,
        keyword: str,
        *,
        site,
        mediainfo=None,
        selected_site_ids=None,
    ) -> list:
        if not should_participate_search(
            enabled=bool(self._enabled()),
            keyword=keyword or "",
            site=site if isinstance(site, dict) else None,
            site_id=self._site_id(),
            selected_site_ids=list(selected_site_ids or []),
            site_name=self._site_name,
        ):
            return []

        cfg = self._resolve_config()
        try:
            candidates = self._registry.run(
                keyword, config=cfg, circuit=self._circuit
            ) or []
        except Exception:
            logger.exception("quarkpansearch search failed")
            return []

        kept: list[SearchCandidate] = []
        for item in candidates:
            link = getattr(item, "link", "") or ""
            if not link or is_share_blacklisted(self._store, link):
                continue
            kept.append(item)

        if mediainfo is not None:
            media_title = str(_pick(mediainfo, "title", "name", default="") or "")
            media_type = str(_pick(mediainfo, "type", default="") or "")
            kept = filter_candidates(
                kept,
                media_title=media_title,
                media_type=media_type,
                season=_as_optional_int(_pick(mediainfo, "season")),
                episode=_as_optional_int(_pick(mediainfo, "episode")),
                drop_tv_titles_for_movie=bool(cfg.drop_tv_titles_for_movie),
            )

        out: list = []
        for item in kept:
            torrent = self._torrent_builder(item, mediainfo)
            if torrent is not None:
                out.append(torrent)
        return out
