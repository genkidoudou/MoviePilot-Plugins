# -*- coding: utf-8 -*-
"""SeedHub HTML 搜索客户端：只解析夸克分享。"""

from __future__ import annotations

import html as html_lib
import re
import time
from urllib.parse import parse_qs, quote, unquote, urljoin, urlparse

import requests

from ..pansou.client import is_quark_share, normalize_quark_url
from ..types import SearchSourceError

_MOVIE_HREF_RE = re.compile(
    r"""href=["']([^"']*?/movies/(\d+)/?)["']""",
    re.IGNORECASE,
)
_ANCHOR_RE = re.compile(
    r"""<a\b[^>]*href=["']([^"']+)["'][^>]*>(.*?)</a>""",
    re.IGNORECASE | re.DOTALL,
)
_QUARK_IN_TEXT_RE = re.compile(
    r"https?://pan\.quark\.cn/s/[0-9a-zA-Z]+[^\s\"'<>]*",
    re.IGNORECASE,
)


class SeedHubClient:
    def __init__(
        self,
        base_url: str = "https://seedhub.cc",
        timeout: int = 20,
        session=None,
        deadline: float | None = None,
    ) -> None:
        self.base_url = (base_url or "https://seedhub.cc").rstrip("/")
        self.timeout = max(5, int(timeout or 20))
        self.session = session or requests.Session()
        self.deadline = deadline

    def _remaining(self) -> float:
        if self.deadline is None:
            return float(self.timeout)
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise SearchSourceError("seedhub deadline exceeded")
        return min(float(self.timeout), left)

    def _get(self, url: str, **kwargs):
        timeout = self._remaining()
        try:
            resp = self.session.get(url, timeout=timeout, **kwargs)
        except SearchSourceError:
            raise
        except Exception as exc:
            raise SearchSourceError(str(exc)) from exc
        status = int(getattr(resp, "status_code", 200) or 200)
        if status >= 400:
            raise SearchSourceError(f"HTTP {status}")
        return resp

    def search_movies(self, keyword: str, limit: int) -> list[dict]:
        keyword = (keyword or "").strip()
        cap = max(0, int(limit or 0))
        if not keyword or cap <= 0:
            return []

        url = f"{self.base_url}/s/{quote(keyword)}/"
        resp = self._get(url)
        text = getattr(resp, "text", "") or ""
        movies: list[dict] = []
        seen: set[str] = set()
        for match in _MOVIE_HREF_RE.finditer(text):
            movie_id = match.group(2)
            if movie_id in seen:
                continue
            seen.add(movie_id)
            title = self._title_near(text, match.end())
            movies.append({"id": movie_id, "title": title})
            if len(movies) >= cap:
                break
        return movies

    def fetch_quark_links(self, movie_id: str, limit: int) -> list[dict]:
        movie_id = str(movie_id or "").strip()
        cap = max(0, int(limit or 0))
        if not movie_id or cap <= 0:
            return []

        url = f"{self.base_url}/movies/{movie_id}/"
        resp = self._get(url)
        text = getattr(resp, "text", "") or ""

        results: list[dict] = []
        seen: set[str] = set()
        for href, inner in _ANCHOR_RE.findall(text):
            href = html_lib.unescape(href.strip())
            title = re.sub(r"<[^>]+>", "", html_lib.unescape(inner)).strip()
            resolved = self._resolve_href(href)
            if not resolved:
                continue
            password = self._password_of(resolved)
            clean = normalize_quark_url(resolved, "")
            if not is_quark_share(clean):
                continue
            if clean in seen:
                continue
            seen.add(clean)
            results.append(
                {
                    "title": title,
                    "url": clean,
                    "password": password,
                }
            )
            if len(results) >= cap:
                break
        return results

    def _title_near(self, html: str, href_end: int) -> str:
        rest = html[href_end : href_end + 400]
        close = re.search(r">([^<]+)</a>", rest, re.IGNORECASE)
        if close:
            return html_lib.unescape(close.group(1)).strip()
        return ""

    def _resolve_href(self, href: str) -> str:
        absolute = urljoin(self.base_url + "/", href)
        parsed = urlparse(absolute)
        path = (parsed.path or "").lower()
        if "link_start" in path or "link_start" in absolute.lower():
            try:
                resp = self._get(absolute, allow_redirects=True)
            except SearchSourceError:
                fallback = self._quark_from_redirect_to(absolute)
                if fallback:
                    return fallback
                raise
            final_url = getattr(resp, "url", "") or ""
            if is_quark_share(normalize_quark_url(final_url, "")):
                return final_url
            body = getattr(resp, "text", "") or ""
            found = _QUARK_IN_TEXT_RE.search(body)
            if found:
                return found.group(0)
            return self._quark_from_redirect_to(absolute)
        if "pan.quark.cn" in absolute.lower():
            return absolute
        return ""

    def _quark_from_redirect_to(self, url: str) -> str:
        qs = parse_qs(urlparse(url).query)
        raw = (qs.get("redirect_to") or [""])[0]
        target = unquote(raw or "")
        if "pan.quark.cn" in target.lower():
            return target
        return ""

    def _password_of(self, url: str) -> str:
        qs = parse_qs(urlparse(url).query)
        vals = qs.get("pwd") or qs.get("password") or []
        return str(vals[0]).strip() if vals else ""
