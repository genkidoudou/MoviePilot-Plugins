# -*- coding: utf-8 -*-
"""Vue federation page helpers and payload shaping (host-free)."""

from __future__ import annotations

from typing import Any, Iterable

from ..core.circuit import CircuitBreaker, describe_source_status
from ..core.storage import PluginStore
from ..util import as_bool

SIDEBAR_NAV = {
    "nav_key": "main",
    "title": "云盘搜",
    "icon": "mdi-cloud-search-outline",
    "section": "discovery",
    "permission": "discovery",
    "order": 35,
}

_KNOWN_SOURCE_IDS = ["pansou", "seedhub"]

_VUE_CONFIG_KEYS = {
    "enabled",
    "notify",
    "global_interval",
    "savepath",
    "path_with_meta",
    "enabled_sources",
    "search_concurrency",
    "search_timeout",
    "search_retries",
    "circuit_threshold",
    "circuit_cooldown",
    "pansou_url",
    "pansou_token",
    "pansou_refresh",
    "seedhub_base_url",
    "seedhub_movie_limit",
    "seedhub_link_limit",
    "blacklist_ttl_hours",
    "blacklist_ttl",
    "qas_url",
    "qas_token",
    "quark_cookie",
    "sync_cookie_to_qas",
    "smartstrm_webhook",
    "smartstrm_task",
    "smartstrm_path_replace",
    "sync_smartstrm_to_qas",
    "auto_unarchive_enable",
    "auto_unarchive_auto_clean",
    "auto_unarchive_auto_clean_zipdir",
    "auto_unarchive_global",
    "auto_unarchive_max_concurrent",
    "sync_auto_unarchive_to_qas",
    "precheck_share",
    "run_now",
    "persist_task",
    "subscribe_boost",
    "boost_tags",
    "assume_size_mb",
    "assume_seeders",
    "drop_tv_titles_for_movie",
    "auto_transfer_user_message",
    "max_results",
    "black_words",
    "pattern",
    "replace",
    "show_sidebar_nav",
}


def build_sidebar_nav(*, enabled: bool, show: bool = True) -> list[dict[str, Any]]:
    if not enabled or not show:
        return []
    return [dict(SIDEBAR_NAV)]


def build_vue_overview(
    *,
    circuit: CircuitBreaker | None,
    store: PluginStore | None,
    enabled_sources: Iterable[str],
    history: list | None = None,
    source_ids: list[str] | None = None,
) -> dict[str, Any]:
    enabled = [str(x).strip() for x in (enabled_sources or []) if str(x).strip()]
    ids = list(source_ids or _KNOWN_SOURCE_IDS)
    sources = describe_source_status(ids, enabled, circuit)
    blacklist: list[dict] = []
    if store is not None:
        blacklist = store.list_blacklist(limit=20)
    hist = list(history or [])
    ok = sum(1 for row in hist if bool(row.get("ok")))
    fail = sum(1 for row in hist if not bool(row.get("ok")))
    return {
        "sources": sources,
        "blacklist_count": len(blacklist),
        "blacklist_recent": blacklist[:5],
        "history_ok": ok,
        "history_fail": fail,
        "history_total": len(hist),
        "history_recent": hist[:10],
    }


def normalize_vue_config_payload(raw: dict | None) -> dict[str, Any]:
    data = raw or {}
    out: dict[str, Any] = {}
    for key in _VUE_CONFIG_KEYS:
        if key not in data:
            continue
        value = data[key]
        if key in {
            "enabled",
            "notify",
            "path_with_meta",
            "pansou_refresh",
            "sync_cookie_to_qas",
            "sync_smartstrm_to_qas",
            "auto_unarchive_enable",
            "auto_unarchive_auto_clean",
            "auto_unarchive_auto_clean_zipdir",
            "auto_unarchive_global",
            "sync_auto_unarchive_to_qas",
            "precheck_share",
            "run_now",
            "persist_task",
            "subscribe_boost",
            "drop_tv_titles_for_movie",
            "auto_transfer_user_message",
            "show_sidebar_nav",
        }:
            out[key] = as_bool(value, default=False)
        elif key in {
            "global_interval",
            "search_concurrency",
            "search_timeout",
            "search_retries",
            "circuit_threshold",
            "circuit_cooldown",
            "seedhub_movie_limit",
            "seedhub_link_limit",
            "blacklist_ttl_hours",
            "blacklist_ttl",
            "assume_size_mb",
            "assume_seeders",
            "auto_unarchive_max_concurrent",
            "max_results",
        }:
            try:
                out[key] = int(value)
            except (TypeError, ValueError):
                continue
        elif key == "enabled_sources":
            if isinstance(value, str):
                out[key] = [p.strip() for p in value.split(",") if p.strip()]
            elif isinstance(value, (list, tuple, set)):
                out[key] = [str(x).strip() for x in value if str(x).strip()]
        else:
            out[key] = value
    return out
