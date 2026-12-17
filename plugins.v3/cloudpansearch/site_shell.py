# -*- coding: utf-8 -*-
"""云盘搜站点壳：纯逻辑，无 MoviePilot 宿主依赖。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

SITE_DOMAIN = "cloudpansearch.local"
SITE_URL = "http://cloudpansearch.local/"
INDEXER_ID = "cloudpansearch"

LEGACY_SITE_DOMAINS = ("quarkpansearch.local",)


def normalize_domain(value: str) -> str:
    raw = (value or "").strip().lower()
    raw = raw.replace("https://", "").replace("http://", "").rstrip("/")
    return raw


def build_indexer_dict(site_name: str) -> Dict[str, Any]:
    """最小 indexer 配置：只为出现在站点目录，不依赖内建爬虫出结果。"""
    return {
        "id": INDEXER_ID,
        "name": site_name,
        "domain": SITE_DOMAIN,
        "encoding": "UTF-8",
        "public": True,
        "proxy": False,
        "result_num": 50,
        "timeout": 30,
        "search": {
            "paths": [{"path": "/", "method": "get"}],
        },
        "torrents": {
            "list": {"selector": "body"},
            "fields": {
                "title": {"selector": "title"},
                "downloadvolumefactor": {"case": {"*": 0}},
                "uploadvolumefactor": {"case": {"*": 1}},
            },
        },
    }


def build_site_row(site_name: str) -> Dict[str, Any]:
    """站点库落库字段。"""
    return {
        "name": site_name,
        "domain": SITE_DOMAIN,
        "url": SITE_URL,
        "public": 1,
        "is_active": True,
        "pri": 1,
        "timeout": 15,
    }


def is_our_site(
    site: Optional[Dict[str, Any]],
    *,
    site_id: Optional[int],
    site_name: str,
) -> bool:
    if not isinstance(site, dict) or not site:
        return False
    sid = site.get("id")
    if site_id is not None and sid is not None:
        try:
            if int(sid) == int(site_id):
                return True
        except (TypeError, ValueError):
            pass
    name = str(site.get("name") or "").strip()
    if name and name == site_name:
        return True
    domain = normalize_domain(str(site.get("domain") or ""))
    return domain == SITE_DOMAIN or domain in {normalize_domain(d) for d in LEGACY_SITE_DOMAINS}


def should_participate_search(
    *,
    enabled: bool,
    keyword: str,
    site: Optional[Dict[str, Any]],
    site_id: Optional[int],
    selected_site_ids: Optional[List[int]],
    site_name: str,
) -> bool:
    if not enabled or not (keyword or "").strip():
        return False
    if site_id is None:
        return False

    # 非空 site：仅本站站点继续（兼容按站调用）
    if isinstance(site, dict) and site:
        return is_our_site(site, site_id=site_id, site_name=site_name)

    # 全局插件入口 site 为空 / {}
    selected = list(selected_site_ids or [])
    if not selected:
        return True
    try:
        return int(site_id) in {int(x) for x in selected}
    except (TypeError, ValueError):
        return False
