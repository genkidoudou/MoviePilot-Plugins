# -*- coding: utf-8 -*-
"""PanSou 搜索客户端：只拉夸克分享结果。"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse, urlunparse

import requests

from ..types import SearchSourceError

QUARK_LINK_RE = re.compile(
    r"^https?://pan\.quark\.cn/s/[0-9a-zA-Z]+",
    re.IGNORECASE,
)


def normalize_quark_url(url: str, password: str = "") -> str:
    """清洗夸克分享链接，可选附带提取码。"""
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    clean = urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", ""))
    clean = clean.rstrip("/")
    pwd = (password or "").strip()
    if pwd and "pwd=" not in clean.lower():
        sep = "&" if "?" in clean else "?"
        clean = f"{clean}{sep}pwd={pwd}"
    return clean


def is_quark_share(url: str) -> bool:
    """判断是否为夸克分享链接。"""
    return bool(QUARK_LINK_RE.match((url or "").strip()))


class PanSouClient:
    """调用自建 / 公共 PanSou 的夸克搜索。"""

    def __init__(
        self,
        base_url: str,
        token: str = "",
        timeout: int = 20,
        retries: int = 1,
    ) -> None:
        self.base_url = (base_url or "").rstrip("/")
        self.token = (token or "").strip()
        self.timeout = max(5, int(timeout or 20))
        self.retries = max(0, int(retries if retries is not None else 1))
        self.last_error = ""

    def search(self, keyword: str, refresh: bool = False) -> List[Dict[str, Any]]:
        """搜索夸克资源，返回标准化字典列表。"""
        keyword = (keyword or "").strip()
        if not keyword or not self.base_url:
            return []

        headers: Dict[str, str] = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        payload = {
            "kw": keyword,
            "cloud_types": ["quark"],
            "res": "merge",
            "src": "all",
            "refresh": bool(refresh),
        }
        url = f"{self.base_url}/api/search"
        params = {
            "kw": keyword,
            "cloud_types": "quark",
            "res": "merge",
            "src": "all",
            "refresh": "true" if refresh else "false",
        }

        data = None
        last_error: Exception | None = None
        attempts = self.retries + 1
        for _ in range(attempts):
            last_error = None
            try:
                data = self._request_json("POST", url, headers=headers, json_body=payload)
            except SearchSourceError as exc:
                last_error = exc
                data = None
            if data is None:
                try:
                    data = self._request_json("GET", url, headers=headers, params=params)
                except SearchSourceError as exc:
                    last_error = exc
                    data = None
            if data:
                break
        if not data:
            if last_error:
                raise last_error
            return []

        items = self._extract_quark_items(data)
        results: List[Dict[str, Any]] = []
        seen = set()
        for item in items:
            share = normalize_quark_url(
                str(item.get("url") or item.get("link") or ""),
                str(item.get("password") or ""),
            )
            if not is_quark_share(share) or share in seen:
                continue
            seen.add(share)
            title = (
                str(item.get("note") or item.get("title") or item.get("work_title") or "")
                .strip()
                or share
            )
            results.append(
                {
                    "title": title,
                    "link": share,
                    "password": str(item.get("password") or "").strip(),
                    "source": str(item.get("source") or "pansou"),
                    "datetime": str(item.get("datetime") or ""),
                    "description": str(item.get("content") or item.get("note") or ""),
                }
            )
        return results

    def _request_json(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        try:
            resp = requests.request(
                method,
                url,
                headers=headers or {},
                params=params,
                json=json_body,
                timeout=self.timeout,
            )
            if resp.status_code >= 400:
                raise SearchSourceError(f"HTTP {resp.status_code}")
            body = resp.json()
            if not isinstance(body, dict):
                raise SearchSourceError("响应不是 JSON 对象")
            self.last_error = ""
            return body
        except SearchSourceError as exc:
            self.last_error = str(exc)
            raise
        except Exception as exc:
            self.last_error = str(exc)
            raise SearchSourceError(str(exc)) from exc

    @staticmethod
    def _extract_quark_items(body: Dict[str, Any]) -> List[Dict[str, Any]]:
        """兼容 merge / results / 扁平 data 三种返回。"""
        data = body.get("data") if isinstance(body.get("data"), dict) else body
        if not isinstance(data, dict):
            if isinstance(body.get("data"), list):
                return [x for x in body["data"] if isinstance(x, dict)]
            return []

        merged = data.get("merged_by_type") or {}
        if isinstance(merged, dict):
            quark = merged.get("quark") or []
            if isinstance(quark, list) and quark:
                return [x for x in quark if isinstance(x, dict)]

        results = data.get("results") or []
        items: List[Dict[str, Any]] = []
        if isinstance(results, list):
            for row in results:
                if not isinstance(row, dict):
                    continue
                links = row.get("links") or []
                if isinstance(links, list):
                    for link in links:
                        if not isinstance(link, dict):
                            continue
                        if str(link.get("type") or "").lower() not in ("", "quark"):
                            if "quark.cn" not in str(link.get("url") or ""):
                                continue
                        note = link.get("work_title") or row.get("title") or ""
                        items.append(
                            {
                                "url": link.get("url"),
                                "password": link.get("password"),
                                "note": note,
                                "datetime": link.get("datetime") or row.get("datetime"),
                                "source": row.get("channel") or row.get("source"),
                                "content": row.get("content"),
                            }
                        )
        if items:
            return items

        flat = data.get("data") if isinstance(data.get("data"), list) else None
        if isinstance(flat, list):
            return [x for x in flat if isinstance(x, dict)]
        return []
