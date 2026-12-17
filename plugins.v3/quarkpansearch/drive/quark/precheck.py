# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Any, Callable

from core.storage import PluginStore
from drive.quark.blacklist import (
    blacklist_share,
    get_blacklist_reason,
    is_share_blacklisted,
)

CheckFn = Callable[[str], tuple[bool, str, dict]]

_EXPIRED = ("失效", "过期", "不存在", "取消", "deleted", "expired")
_RISK = ("429", "频繁", "风控")
_FORBIDDEN = ("禁止", "无权", "违规")


def classify_share_error(ok: bool, msg: str) -> str:
    if ok:
        return "ok"
    text = str(msg or "")
    folded = text.casefold()
    if any(k.casefold() in folded for k in _EXPIRED):
        return "expired"
    if any(k.casefold() in folded for k in _RISK):
        return "risk"
    if any(k.casefold() in folded for k in _FORBIDDEN):
        return "forbidden"
    return "other"


def _snapshot_payload(detail: dict | None) -> dict:
    src = detail if isinstance(detail, dict) else {}
    title = src.get("title")
    file_count = src.get("file_count")
    if file_count is None:
        file_count = src.get("count")
    payload: dict[str, Any] = {}
    if title is not None:
        payload["title"] = title
    if file_count is not None:
        payload["file_count"] = file_count
    return payload


def precheck_share(
    store: PluginStore,
    check_fn: CheckFn,
    url: str,
    *,
    blacklist_ttl: int = 86400,
    snapshot_ttl: int = 3600,
) -> tuple[bool, str, dict]:
    if is_share_blacklisted(store, url):
        reason = get_blacklist_reason(store, url) or url
        return False, f"分享已拉黑: {reason}", {}

    snap = store.get_share_snapshot(url)
    if snap is not None:
        return True, "snapshot", snap

    ok, msg, detail = check_fn(url)
    if not isinstance(detail, dict):
        detail = {}
    kind = classify_share_error(ok, msg)
    if kind == "expired":
        blacklist_share(store, url, reason=msg, ttl_seconds=blacklist_ttl)
        return False, msg, {}
    if kind == "ok":
        payload = _snapshot_payload(detail)
        if payload:
            store.put_share_snapshot(url, payload, ttl_seconds=snapshot_ttl)
        return True, msg, payload or dict(detail)
    return False, msg, {}
