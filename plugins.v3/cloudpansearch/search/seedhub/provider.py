# -*- coding: utf-8 -*-
from __future__ import annotations

import time

from ..pansou.client import is_quark_share
from .client import SeedHubClient
from ..types import SearchCandidate


class SeedHubSource:
    id = "seedhub"

    def __init__(
        self,
        base_url: str = "https://seedhub.cc",
        timeout: int = 20,
        movie_limit: int = 5,
        link_limit: int = 10,
        session=None,
    ) -> None:
        self.base_url = base_url
        self.timeout = timeout
        self.movie_limit = movie_limit
        self.link_limit = link_limit
        self.session = session

    def search(self, keyword: str, **kwargs) -> list[SearchCandidate]:
        timeout = int(kwargs.get("timeout", self.timeout) or self.timeout)
        deadline = time.monotonic() + max(1, timeout)
        client = SeedHubClient(
            base_url=self.base_url,
            timeout=timeout,
            session=self.session,
            deadline=deadline,
        )
        movies = client.search_movies(keyword, limit=self.movie_limit)
        out: list[SearchCandidate] = []
        seen: set[str] = set()
        for movie in movies:
            rows = client.fetch_quark_links(str(movie.get("id") or ""), limit=self.link_limit)
            for row in rows:
                link = str(row.get("url") or "")
                if not is_quark_share(link) or link in seen:
                    continue
                seen.add(link)
                title = str(row.get("title") or movie.get("title") or "")
                out.append(
                    SearchCandidate(
                        title=title,
                        link=link,
                        password=str(row.get("password") or ""),
                        source=self.id,
                    )
                )
        return out
