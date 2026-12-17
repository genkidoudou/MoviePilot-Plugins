# -*- coding: utf-8 -*-
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Protocol

from ..core.circuit import CircuitBreaker
from ..core.config import SearchSourceConfig
from .types import SearchCandidate


class SearchSource(Protocol):
    id: str

    def search(
        self, keyword: str, *, timeout: int, refresh: bool = False
    ) -> list[SearchCandidate]:
        ...


class SearchRegistry:
    def __init__(self) -> None:
        self._sources: list[SearchSource] = []

    def register(self, source: SearchSource) -> None:
        self._sources.append(source)

    def run(
        self,
        keyword: str,
        *,
        config: SearchSourceConfig,
        circuit: CircuitBreaker,
    ) -> list[SearchCandidate]:
        enabled = set(config.enabled_sources or [])
        pending: list[SearchSource] = []
        for source in self._sources:
            if source.id not in enabled:
                continue
            if not circuit.allow(source.id):
                continue
            pending.append(source)

        if not pending:
            return []

        workers = max(1, int(config.search_concurrency or 1))
        raw_timeout = config.search_timeout
        http_timeout = max(1, int(raw_timeout or 1))
        wait_timeout = float(raw_timeout) if raw_timeout else float(http_timeout)
        if wait_timeout <= 0:
            wait_timeout = float(http_timeout)
        refresh = bool(config.pansou_refresh)

        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [
                (
                    source,
                    pool.submit(
                        source.search,
                        keyword,
                        timeout=http_timeout,
                        refresh=refresh,
                    ),
                )
                for source in pending
            ]
            merged: list[SearchCandidate] = []
            seen: set[str] = set()
            for source, fut in futures:
                try:
                    items = fut.result(timeout=wait_timeout) or []
                    circuit.record_success(source.id)
                except Exception:
                    circuit.record_failure(source.id)
                    items = []
                for item in items:
                    link = getattr(item, "link", "") or ""
                    if not link or link in seen:
                        continue
                    seen.add(link)
                    merged.append(item)
            return merged
