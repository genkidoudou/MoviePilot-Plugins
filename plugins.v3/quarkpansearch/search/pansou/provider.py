# -*- coding: utf-8 -*-
from __future__ import annotations

from search.pansou.client import PanSouClient
from search.types import SearchCandidate


class PanSouSource:
    id = "pansou"

    def __init__(
        self,
        base_url: str,
        token: str = "",
        timeout: int = 20,
        retries: int = 1,
        refresh: bool = False,
    ) -> None:
        self.base_url = base_url
        self.token = token
        self.timeout = timeout
        self.retries = retries
        self.refresh = refresh

    def search(self, keyword: str, **kwargs) -> list[SearchCandidate]:
        timeout = int(kwargs.get("timeout", self.timeout) or self.timeout)
        refresh = bool(kwargs.get("refresh", self.refresh))
        retries = int(kwargs.get("retries", self.retries) or 0)
        client = PanSouClient(
            self.base_url,
            token=self.token,
            timeout=timeout,
            retries=retries,
        )
        rows = client.search(keyword, refresh=refresh)
        return [
            SearchCandidate(
                title=str(row.get("title") or ""),
                link=str(row.get("link") or ""),
                password=str(row.get("password") or ""),
                source=str(row.get("source") or "pansou"),
                datetime=str(row.get("datetime") or ""),
                description=str(row.get("description") or ""),
            )
            for row in rows
        ]
